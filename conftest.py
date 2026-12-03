"""Shared pytest fixtures for LabCairn.

This is the **repository root** ``conftest.py``, owned by T02 of LC-P1-01. It holds
the three fixtures every other test is expected to build on, and nothing else:

* repository-root discovery,
* an isolated temporary workspace,
* a frozen clock.

Deliberately small. A fixture that grows a second responsibility is a fixture that
later tests cannot reason about; and the project principle is that a test which
needs more than these should build its own, locally and visibly.

Determinism rule (docs/plans/LC-P1-01-task-breakdown.md §5.2): no wall clock, no
RNG, no ``uuid4``. Tests that need a time read :data:`FROZEN_NOW` through the
``frozen_now`` fixture. ``ruff``'s ``DTZ`` rules are on, so a naive
``datetime.now()`` fails the lint gate rather than the byte-identity assertion.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from labcairn.db.migrations import upgrade_to_head

#: The single wall-clock value tests are allowed to observe.
#: Chosen as a round UTC instant so a rendered timestamp is recognisable at a glance.
FROZEN_NOW: datetime = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="session")
def migrated_database_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database with the schema at head, migrated **once** for the whole session.

    **Why this exists.** Migrating the database takes about two seconds on a
    development machine and rather more on a CI runner. Copying one that is
    already at head takes half a millisecond — and the copy is
    **byte-identical** to the migration's result, so nothing a test sees
    changes.

    A suite that gives every test its own freshly-migrated database pays that
    two seconds hundreds of times. Measured on the CI's Windows runner on
    2026-10-24, the fixtures' setup was **71% of the whole suite's work** —
    1582 seconds of setup against 640 seconds of the tests themselves — and
    one file, ``tests/test_material_schema.py``, spent 374 of its 383 seconds
    migrating the same schema 373 times.

    **A test that is about the migration must still migrate.** This template
    is for tests that want a database *at head*, not tests that want to watch
    it arrive there. ``tests/test_store_migrations.py`` is the one that does
    the latter, and it keeps calling ``upgrade_to_head`` itself.
    """
    template = tmp_path_factory.mktemp("migrated-template") / "template.db"
    upgrade_to_head(template)
    return template


#: The registry of every database this process gave out through the copy
#: channel, keyed by the target path a database was copied *to*.
_COPIED_DATABASES: dict[Path, None] = {}


def databases_copied_from_template() -> set[Path]:
    """The target paths of every database handed out by
    :func:`migrated_database_from` in this process.

    **Why this exists.** A copy of the migrated template and a fresh
    ``upgrade_to_head`` are **byte-identical schemas**, so no witness that
    looks at the schema can tell the two apart. This registry is the
    accounting that can: a fixture that stops copying the template and
    migrates again empties the channel, and a witness that asserts its
    database's path is here goes red. It is process-local, so it cannot be
    spoofed by a test that migrates a file at the same path instead.
    """
    return set(_COPIED_DATABASES)


def migrated_database_from(template: Path, target: Path) -> Path:
    """``target``, a copy of a database already at head.

    **The copy is the point.** A test that wants a database at head does not
    need the schema built in front of it; it needs the schema. Copying the
    template gives each test its own database, exactly as migrating gave each
    test its own database, and does it in a thousandth of the time.
    """
    shutil.copy2(template, target)
    _COPIED_DATABASES[target] = None
    return target


def give_this_worker_its_own_temp() -> None:
    """Point this process's temporary directory at a directory of its own.

    **Why this is here.** The product pins ``MPLCONFIGDIR`` to
    ``tempfile.gettempdir() / "labcairn-matplotlib"`` — a path derived from the
    *ambient* temp directory, not from the test's own ``tmp_path``. Matplotlib
    writes its font cache there, and two processes building that cache at the
    same moment can read a half-written one.

    That is not a hypothetical: it is the shape of F38, where two runs sharing
    one temp directory fight over the same file. ``pytest-xdist`` gives every
    worker its own ``tmp_path`` automatically, but it cannot fix a path the
    product computes from the environment — so this does.

    **It must run before the product is imported**, because the product reads
    ``tempfile.gettempdir()`` at import time and ``tempfile`` caches the answer
    in a module global. This module is imported by pytest before any test
    module, which is early enough; the cache is cleared so the answer is
    computed again from the environment this has just set.

    **It sets ``TMPDIR`` as well as ``TEMP`` and ``TMP``, and that is not
    optional.** ``tempfile.gettempdir()`` consults ``TMPDIR`` **before** the
    other two, on every platform — the candidate list is built from the
    environment first and only then from the operating system's own
    locations. So an ambient ``TMPDIR`` would win over the two variables
    this function sets, every worker would be given the *same* directory, and
    the font cache this function exists to keep apart would be written by
    several processes at once. On a machine where ``TMPDIR`` points at
    another project's directory, the product's ``MPL_CONFIG_DIR`` would land
    there too.

    A run without ``pytest-xdist`` has no worker id, and this does nothing:
    one process keeps the ambient temp directory it already had.

    **It is watched by a test of its own**
    (``tests/test_parallel_temp_isolation.py``): a mechanism that nobody
    watches can be removed, and then two workers would share a font cache
    again — and the failure would be a rare, timing-dependent one, which is
    the hardest kind to notice and the easiest to misread.
    """
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    if worker is None:
        return
    root = Path(os.environ.get("LABCAIRN_TEMP_ROOT", tempfile.gettempdir()))
    own = root / f"labcairn-worker-{worker}"
    own.mkdir(parents=True, exist_ok=True)
    # `TMPDIR` first, because `tempfile` reads it first. See the docstring.
    for name in ("TMPDIR", "TEMP", "TMP"):
        os.environ[name] = str(own)
    # `tempfile` caches the directory it chose; clearing the cache makes the
    # next reader recompute it from the environment set above. One assignment
    # clears the cache for all three variables — the cache is a single
    # module global, not one entry per variable.
    tempfile.tempdir = None


give_this_worker_its_own_temp()


@pytest.fixture(scope="session")
def repo_root() -> Path:
    """Absolute path of the LabCairn repository root.

    Derived from this file's location, not from the working directory, so a test
    run from a subdirectory still finds the right root. Asserts ``pyproject.toml``
    is there: a wrong root fails loudly here instead of producing a confusing
    "no such file" three tests later.
    """
    root = Path(__file__).resolve().parent
    if not (root / "pyproject.toml").is_file():
        msg = f"expected a pyproject.toml at the repository root, found none in {root}"
        raise RuntimeError(msg)
    return root


@pytest.fixture
def frozen_now() -> datetime:
    """The injected clock. UTC, microsecond-exact, constant."""
    return FROZEN_NOW


@pytest.fixture
def tmp_workspace(tmp_path: Path) -> Iterator[Path]:
    """An isolated, empty directory for one test to write into.

    Named ``workspace`` rather than reusing ``tmp_path`` directly so tests read as
    *what the directory is for*, and so the future read-only-source /
    task-controlled-output split (docs/ARCHITECTURE.md "Privacy and security
    invariants") can be added here without rewriting every call site.
    """
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    yield workspace

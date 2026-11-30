"""A number about the tree is measured in an environment the tree declares.

**What this watches.** A whole-suite count is a measurement **of an
environment measuring a tree**, and the count only means something when the
environment is the one the tree declares. Three declarations have to hold
at once, and each of them fails **silently** — the suite runs, and the
missing thing shows up as a failure in the tree that is not the tree's:

* **the dependency closure.** ``uv.lock`` says what every runner gets, and
  the NOTICE census closes against **the installed closure**. An
  environment that installed a fraction of the lock answers a fraction of
  the census, and the census's own witness reports the difference as a
  defect in the record.
* **the dev group.** ``git filter-repo`` is a **declared dev dependency**;
  without it the ten rewrite arms **skip**, and the witness that watches
  the skip goes red. A skip is a check that did not run.
* **the type markers.** ``mypy --strict`` reads ``py.typed``. A package
  installed **without** its marker is invisible to the checker, so the
  tree reads as untyped when it is not.

**The instance it is written from.** On 2026-11-30, on a tree whose content
was identical to ``main``'s, a whole-suite run reported **4 failed, 6928
passed, 50 skipped** — and all four were the environment: the rewrite arms
skipped for a missing dev dependency, the NOTICE census closing against
half the lockfile, and **42 packages installed without their ``py.typed``
marker**, so ``mypy`` reported *"module is installed, but missing library
stubs or py.typed marker"*. **All four reproduce on a tree the change does
not touch**, which is what shows they are the machine's questions.

**And the sharper half, which is why this file watches the environment's
own declarations.** The type-check failure was **repaired by hand** first:
the missing markers were copied out of the uv cache. That made the witness
**green** — and it **broke the suite**, because copying created **26
directories holding nothing but a ``py.typed``**, and those directories
**shadowed** the real packages. ``logfire`` most visibly:
``ImportError: cannot import name 'Logfire' from 'logfire'``, and **seven
test modules died at collection**. A repair that makes a failure go away
without explaining it is not a repair; the rebuild — delete the
environment, let ``uv sync`` make it again — put **118** markers in place
and says why.

**What this file does and does not hold.** It holds the **environment's
declarations** to the environment: every file an installed distribution's
``RECORD`` lists exists on disk, and the environment carries what the tree
says it needs. It does **not** decide whether a package is a good package,
and it does not re-implement what ``uv sync`` does — it asks what the
tree's own files say and checks that the environment agrees with them.
"""

from __future__ import annotations

import csv
import importlib.metadata
import re
import sys
from pathlib import Path
from typing import Final, NamedTuple

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The lockfile. **What a runner installs** — ``uv sync --frozen`` installs
#: it and fails if it disagrees with ``pyproject.toml``.
LOCK: Final[Path] = Path("uv.lock")

#: The project's own declaration of what it wants.
PYPROJECT: Final[Path] = Path("pyproject.toml")

#: The workflow that installs it on the runners.
WORKFLOW: Final[Path] = Path(".github") / "workflows" / "python.yml"


class Installed(NamedTuple):
    """One installed distribution, and what its ``RECORD`` says it carries."""

    name: str
    version: str
    record: Path | None
    missing: tuple[str, ...]


def _site_packages() -> Path:
    """The site-packages directory this interpreter installs into.

    **Read from the interpreter, not guessed.** The environment is the
    one the tests are running in, and asking the interpreter is the only
    way to know which one that is.
    """
    for path in sys.path:
        if path.endswith("site-packages") and Path(path).is_dir():
            return Path(path)
    raise AssertionError(
        "this interpreter has no site-packages directory, so the environment cannot be measured"
    )


def _installed() -> list[Installed]:
    """Every distribution installed into this interpreter."""
    site = _site_packages()
    found: list[Installed] = []
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata["Name"] or ""
        version = distribution.version or ""
        record = site / f"{distribution.metadata['Name']}.dist-info" / "RECORD"
        if not record.is_file():
            # The dist-info directory can be named differently from the
            # distribution, so the real one is found by its own directory.
            for candidate in site.glob("*.dist-info"):
                if (candidate / "METADATA").is_file():
                    try:
                        other = importlib.metadata.PathDistribution(candidate)
                    except Exception:  # pragma: no cover - a broken install
                        continue
                    if other.metadata["Name"] == name:
                        record = candidate / "RECORD"
                        break
        missing: tuple[str, ...] = ()
        if record.is_file():
            missing = tuple(
                entry for entry in _record_entries(record) if not (site / entry).exists()
            )
        found.append(Installed(name, version, record if record.is_file() else None, missing))
    return found


def _record_entries(record: Path) -> tuple[str, ...]:
    """The files one ``RECORD`` says the distribution installed.

    **The paths in a ``RECORD`` are relative to site-packages.** They are
    read with the csv reader the format is written for, because a path can
    contain a comma and splitting on the line would be wrong.
    """
    entries: list[str] = []
    with record.open(encoding="utf-8", errors="replace", newline="") as handle:
        for row in csv.reader(handle):
            if not row:
                continue
            entries.append(row[0].replace("/", "\\").replace("\\", "/"))
    return tuple(entries)


def _lock_names() -> set[str]:
    """Every distribution name ``uv.lock`` carries.

    **Read off the lock, not assumed.** ``pyproject.toml`` says what the
    tree wants; ``uv.lock`` says what every runner gets.
    """
    lock = REPO / LOCK
    if not lock.is_file():
        return set()
    names: set[str] = set()
    for line in lock.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith('name = "') and stripped.endswith('"'):
            names.add(stripped[len('name = "') : -1].lower())
    return names


def _dev_names() -> set[str]:
    """Every distribution the project's dev group declares.

    **The name, without its version specifier.** A dev entry reads
    ``"git-filter-repo>=2.47,<3"``, and the name is what the lockfile and
    the installed environment are keyed by.
    """
    pyproject = REPO / PYPROJECT
    if not pyproject.is_file():
        return set()
    text = pyproject.read_text(encoding="utf-8")
    names: set[str] = set()
    in_dev = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_dev = stripped in {"[dependency-groups]", "[project.optional-dependencies]"}
            continue
        if not in_dev:
            continue
        if stripped.startswith(('"', "'")) and "=" in stripped:
            name = stripped.split("=", 1)[0].strip().strip("\"'")
            # The specifier starts at the first comparison character, so
            # `git-filter-repo>=2.47,<3` yields `git-filter-repo`.
            name = re.split(r"[<>=!~ ]", name, maxsplit=1)[0].strip()
            if name:
                names.add(name.lower())
    return names


# --------------------------------------------------------------------------- #
# the witnesses
# --------------------------------------------------------------------------- #


def test_every_file_an_installed_distribution_lists_is_on_disk() -> None:
    """What an installed distribution says it installed is installed.

    **Why it needs watching.** ``py.typed`` is the file that tells a type
    checker that a package ships its own types. A package installed
    **without** it is invisible to the checker, and ``mypy --strict``
    reports *"module is installed, but missing library stubs or py.typed
    marker"* — which reads like a defect in the tree's typing and is not
    one.

    **Measured on 2026-11-30.** An environment built by hand had **42**
    packages installed without their marker, and the tree's own
    type-check witness was red because of it.

    **What it does not say.** It does not say a marker should exist. It
    says that when a distribution's own ``RECORD`` lists a file, that file
    is on disk — which is what an installation is.
    """
    site = _site_packages()
    missing: list[str] = []
    for distribution in _installed():
        if distribution.record is None:
            continue
        for entry in distribution.missing:
            missing.append(
                f"  {distribution.name} {distribution.version} lists {entry}, and it is not on disk"
            )
    assert not missing, (
        f"{len(missing)} file(s) an installed distribution lists are not on "
        f"disk in {site}. A distribution that lists a file it did not "
        "install is an installation that is half done, and the type "
        "markers are the ones that make it visible:\n" + "\n".join(missing)
    )


def test_the_environment_carries_the_dev_dependencies_the_tree_declares() -> None:
    """A declared dev dependency is installed.

    **Why it needs watching.** ``git filter-repo`` is declared in the dev
    group and locked in ``uv.lock``, and the ten rewrite arms **skip**
    without it. A skip is a check that did not run, and the witness that
    watches the skip is the one that goes red — so the absence shows up
    as a failure in a file that has nothing to do with the dependency.

    **What this checks.** The distribution the tree declares is the one
    that is installed here.
    """
    missing = [name for name in sorted(_dev_names()) if not _is_installed(name)]
    assert not missing, (
        "the dev group declares "
        + ", ".join(missing)
        + ", and it is not installed in this environment. The arms that need "
        "it will skip, and a skip is a check that did not run. Build the "
        "environment with `uv sync --all-extras --group dev`, which "
        "installs the lockfile rather than a hand-picked set."
    )


def test_the_lockfile_carries_the_dev_dependencies_the_tree_declares() -> None:
    """A declared dev dependency is locked, so a runner that syncs gets it.

    **Why it needs watching.** ``uv sync --frozen`` installs the lock and
    fails if it disagrees with ``pyproject.toml``. A dependency that is
    declared but not locked is a claim nothing installs.
    """
    locked = _lock_names()
    missing = [name for name in sorted(_dev_names()) if name not in locked]
    assert not missing, (
        "the dev group declares "
        + ", ".join(missing)
        + ", and uv.lock does not carry it, so a runner that installs the "
        "lockfile never gets it"
    )


def test_the_workflow_installs_the_dev_group() -> None:
    """The runners install the dev group.

    **Read off the workflow, not assumed.** A workflow that changed to
    ``uv sync --no-dev`` would leave every runner without a dev
    dependency while the declaration and the lock both still named it.
    """
    workflow = REPO / WORKFLOW
    assert workflow.is_file(), f"{WORKFLOW.as_posix()} is not there"
    syncs = [
        line
        for line in workflow.read_text(encoding="utf-8").splitlines()
        if "uv sync" in line and not line.strip().startswith("#")
    ]
    assert syncs, f"{WORKFLOW.as_posix()} installs nothing with `uv sync`"
    excluded = [line.strip() for line in syncs if "--no-dev" in line]
    assert not excluded, (
        "the workflow excludes the dev group from its sync:\n"
        + "\n".join(f"  {line}" for line in excluded)
        + "\nThe dev group carries the dependencies the test-time witnesses "
        "need, and a runner without them skips the checks that use them."
    )


def test_the_environment_is_not_the_main_checkout() -> None:
    """This environment resolves the tree it is measuring.

    **Why it needs watching.** The shared virtualenv at
    ``E:\\LabCairn\\.venv`` carries a ``.pth`` pointing at the **main
    checkout's** ``src``. A window that measures in it is measuring the
    main checkout while believing it measures its own worktree, and the
    tree's own witness
    (``tests/test_scaffolding.py::test_core_resolves_inside_the_source_tree``)
    is the one that catches it.

    **What it checks.** That the package this interpreter imports is the
    one in this checkout.
    """
    import labcairn

    resolved = Path(labcairn.__file__).resolve()
    expected = (REPO / "src").resolve()
    assert resolved.is_relative_to(expected), (
        f"labcairn resolved to {resolved}, which is outside this checkout's "
        f"{expected}. The environment is measuring another tree. Build a "
        "worktree-local environment with `uv sync --all-extras --group dev` "
        "rather than sharing the main checkout's."
    )


# --------------------------------------------------------------------------- #
# the arms: each mechanism, shown to decide
# --------------------------------------------------------------------------- #


def test_a_listed_file_that_is_on_disk_is_not_reported(tmp_path: Path) -> None:
    """The reader finds the files a ``RECORD`` lists, and only those.

    **Why a file of its own.** The tree's own sources are not edited to
    make a witness go red; a witness that could be made red by editing
    the product is a witness that can be edited green. A throwaway
    environment with the same shape gives the same answer without
    touching the product.
    """
    site = tmp_path / "site-packages"
    dist = site / "demo-1.0.dist-info"
    dist.mkdir(parents=True)
    (site / "demo").mkdir()
    (site / "demo" / "__init__.py").write_text("", encoding="utf-8")
    (site / "demo" / "py.typed").write_text("", encoding="utf-8")
    (dist / "RECORD").write_text("demo/__init__.py,,\ndemo/py.typed,,\n", encoding="utf-8")
    (dist / "METADATA").write_text("Name: demo\nVersion: 1.0\n", encoding="utf-8")

    entries = _record_entries(dist / "RECORD")
    assert set(entries) == {"demo/__init__.py", "demo/py.typed"}, entries
    absent = [e for e in entries if not (site / e).exists()]
    assert not absent, f"a file that is on disk was reported missing: {absent}"


def test_a_listed_file_that_is_absent_is_reported(tmp_path: Path) -> None:
    """A file a ``RECORD`` lists but that is not on disk **is** reported.

    **Both directions, because the rule has two sides.** A detector that
    only ever reported absences would be green for the wrong reason, and
    one that reported everything would be noise.
    """
    site = tmp_path / "site-packages"
    dist = site / "demo-1.0.dist-info"
    dist.mkdir(parents=True)
    (site / "demo").mkdir()
    (site / "demo" / "__init__.py").write_text("", encoding="utf-8")
    (dist / "RECORD").write_text("demo/__init__.py,,\ndemo/py.typed,,\n", encoding="utf-8")
    (dist / "METADATA").write_text("Name: demo\nVersion: 1.0\n", encoding="utf-8")

    entries = _record_entries(dist / "RECORD")
    absent = [e for e in entries if not (site / e).exists()]
    assert absent == ["demo/py.typed"], f"the absent marker was not reported: {entries}"


def _is_installed(name: str) -> bool:
    """Whether a distribution is installed in this environment."""
    try:
        importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        return False
    return True

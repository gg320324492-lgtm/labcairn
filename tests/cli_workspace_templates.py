"""Workspace templates for the CLI tests: init once, hand every test a copy.

**Why this module exists.** ``labcairn init`` costs about 2.4 seconds on this
machine, and it was being paid once per test. Measured locally on 2026-12-03
over the three CLI files that were heaviest in setup — ``test_cli_workspace_refusals.py``
(146.93 s of setup), ``test_cli_init_doctor.py`` (90.10 s) and
``test_cli_parameters.py`` (80.89 s) — setup was **317.92 s against 283.60 s
of the tests themselves**. A workspace is a directory tree (``labcairn.db``,
``.labcairn/workspace.json``, ``.labcairn/policy.json``, ``materials/``,
``output/``), so the fix is the one the suite already made for the database:
build it once, copy it per test.

**The copy is a real copy, not a link.** ``shutil.copytree`` writes every byte
under the target, so a test that writes a file, edits the configuration or
deletes a source root changes only its own tree. A hard link would be one file
under two names, and the first test that wrote to it would be writing to the
next test's workspace.

**The WAL question is settled by when the template is built.** The template is
made by a **one-shot CLI subprocess** that has exited by the time the fixture
returns, so no connection is open on the template's store and the WAL has been
checkpointed into ``labcairn.db``. ``copytree`` copies whatever the template
directory holds, sidecar files included: if a ``-wal`` file were ever left
behind, it would be copied together with the database it belongs to, which is
the one combination that opens correctly.

**The template is built once per run, not once per module.** pytest treats an
imported fixture as its own definition — measured on this tree on 2026-12-03,
a fixture imported into two modules runs its body twice — so a fixture in this
file would still ``init`` once per importing file. The memo below, keyed on
the run's base temp directory, is what makes the second and third reader use
the first one's template.

**A test that is about ``init`` still runs ``init``.** The template is for
tests that want a workspace *to exist*, not tests that want to watch it come
into being. ``test_cli_init_doctor.py``'s tests of ``init`` itself keep
calling the command, and the ones that need an empty directory use
``tmp_path`` directly.

**The isolation and the single build are watched.** ``tests/test_cli_workspace_refusals.py``
holds three witnesses: the template is built once, every test is handed a
workspace of its own, and a write into one test's workspace is not visible to
the next. Handing out the template itself, or ``init``-ing per test, turns
one of them red.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from test_cli_support import run_cli

from labcairn.cli.workspace import (
    CONFIG_DIR_NAME,
    CONFIG_FILE_NAME,
    locate,
    read_config,
)

#: The template directory names, under the run's base temp directory.
PLAIN_TEMPLATE_NAME = "cli-workspace-template"
TASK_TEMPLATE_NAME = "cli-task-workspace-template"

#: The fixtures that mean "this test wants a workspace with a task in it".
#:
#: ``artifacts`` is here because ``test_cli_support`` builds it on
#: ``task_id``; a test that asks for it asks for a task, whether or not it
#: names ``task_id`` itself.
TASK_FIXTURES = frozenset({"task_id", "artifacts"})

#: How many ``init`` runs this process has made, and how many templates it
#: has built. The witness in ``tests/test_cli_workspace_refusals.py`` reads
#: both: a fixture that went back to ``init``-ing per test makes the first
#: grow and leaves the second where it was.
#:
#: Module-level rather than a fixture's scope, because a fixture imported into
#: several modules is several fixtures as far as pytest is concerned.
_INITS = 0
_BUILDS = 0

#: The templates built so far, by their absolute path.
_TEMPLATES: dict[str, Path] = {}


def inits() -> int:
    """How many ``init`` runs this process has made."""
    return _INITS


def template_builds() -> int:
    """How many templates this process has built."""
    return _BUILDS


def make_workspace(root: Path) -> Path:
    """A workspace the CLI itself made, at *root*."""
    global _INITS
    result = run_cli("--workspace", str(root), "init")
    _INITS += 1
    assert result.returncode == 0, f"init failed: {result.stderr}"
    return root


def make_task_workspace(root: Path) -> Path:
    """*root*, holding a workspace the CLI made and one task in it.

    The task is what a task-scoped command is about: ``task status``,
    ``doctor`` and the policy refusals all need one to have something to
    govern.
    """
    result = run_cli(
        "--workspace",
        str(root),
        "task",
        "create",
        "--title",
        "Read the literature",
        "--objective",
        "Establish what the corpus says about the question.",
        "--criterion",
        "A cited answer, or an honest 'not established'.",
        "--json",
    )
    assert result.returncode == 0, f"task create failed: {result.stderr}"
    return root


def copy_workspace(template: Path, target: Path) -> Path:
    """*target*, a copy of *template*.

    The copy is the point: it gives each test its own tree for the price of
    writing 831 KB, rather than the price of building the schema, the policy
    and the configuration again.
    """
    shutil.copytree(template, target)
    return target


def _template(
    tmp_path_factory: pytest.TempPathFactory,
    name: str,
    build: Callable[[Path], Path],
) -> Path:
    """The template *name*, built by *build* on first use in this run.

    The base temp directory is the run's own, and pytest clears it on the way
    in, so a template found here was built by this run. A directory left by a
    half-finished build has no configuration file — the marker ``init`` writes
    last — and is removed before the build is retried.
    """
    global _BUILDS
    root = tmp_path_factory.getbasetemp() / name
    key = str(root)
    if key not in _TEMPLATES:
        if not (root / CONFIG_DIR_NAME / CONFIG_FILE_NAME).exists():
            shutil.rmtree(root, ignore_errors=True)
            build(root)
            _BUILDS += 1
        _TEMPLATES[key] = root
    return _TEMPLATES[key]


def plain_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A workspace with no task in it, built once for this run."""
    return _template(tmp_path_factory, PLAIN_TEMPLATE_NAME, make_workspace)


def task_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A workspace holding one task, built once for this run."""
    return _template(
        tmp_path_factory,
        TASK_TEMPLATE_NAME,
        lambda root: make_task_workspace(make_workspace(root)),
    )


# --------------------------------------------------------------------------- #
# the fixtures
# --------------------------------------------------------------------------- #


@pytest.fixture
def workspace(
    request: pytest.FixtureRequest,
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> Path:
    """This test's own workspace, copied from the template the test needs.

    **A test that asks for a task gets the template that holds one.** The
    choice is read off the fixtures the test requested rather than off a
    marker a test would have to remember to set, so ``workspace`` and
    ``task_id`` cannot disagree about which workspace they are talking about.
    ``request.fixturenames`` names every fixture the test's closure will use,
    the ones it asks for only through another fixture included, which is why
    ``test_cli_init_doctor.py``'s ``test_init_leaves_an_existing_workspace_unchanged``
    is served the task template although it names ``task_id`` beside
    ``workspace`` rather than inside it.

    **The copy is at ``tmp_path / "workspace"``**, the path the fixtures
    handed out before the template existed, so a test that compares the
    workspace's path with the product's output sees the same shape it did.
    """
    template = (
        task_template(tmp_path_factory)
        if TASK_FIXTURES & set(request.fixturenames)
        else plain_template(tmp_path_factory)
    )
    return copy_workspace(template, tmp_path / "workspace")


@pytest.fixture
def task_workspace(tmp_path: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """This test's own workspace, copied from the template that holds a task."""
    return copy_workspace(task_template(tmp_path_factory), tmp_path / "workspace")


@pytest.fixture
def task_id(workspace: Path) -> str:
    """The task the workspace's template holds, and its current task.

    Read out of the copy's configuration rather than created here: the task
    was made once, when the template was built, and a copy of the workspace
    carries it. A test that needs a *second* task creates one with
    ``task create``, as the tests that are about that command do.
    """
    current = read_config(locate(workspace)).current_task
    assert current is not None, (
        "this test asked for a task, but its workspace holds none: the "
        "workspace fixture should have copied the task template"
    )
    return current

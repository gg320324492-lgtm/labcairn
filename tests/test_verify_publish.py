r"""The publish-verification tool, run against a fixture repository.

**Why this file exists.** The rewrite of this repository's own published
history was rehearsed once, by hand, on 2026-11-30. The rehearsal's
measurements are in
``docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md``, and
they are worth keeping -- but the *procedure* lived in one window's context
and in scripts outside the repository, so a reader of this tree could not
run it, read it or check it, and the next publish would have to be
improvised again. So the procedure is now ``scripts/verify_publish.py``,
and this file is its witness.

**The fixture is a small repository built here, not this one.** A witness
that measured the real history would cost minutes a run and would make the
suite depend on the tree it measures. The fixture is a repository with a
published branch, a second branch, a name-shaped run in its history and a
record that cites a revision only one of the branches reaches.

**What the witness holds.** Each arm is a property of the *measurement*,
not of this repository's own history:

* the candidate is built **outside** the repository, and the report says
  how it was built;
* the checkout holds **exactly** the refs it was told to hold -- a
  measurement that inherited the working repository's branches would
  resolve revisions a reader's clone cannot reach;
* the exposure is measured with the tree's **own** rule, and both shapes
  are reported -- a tool that reported one shape would hide a run the other
  catches;
* the citation question is asked of the tree the publish **leaves
  behind**, and a revision only a doomed branch reaches is reported;
* the report names **what the publish replaces** and **how it is undone**;
* the tree's own witnesses are run **against the tree that would be
  published**, in the environment that tree declares, and the ones that went
  red are named -- the step the 2026-12-01 publish did not take;
* the tool prints **no name**, and no run's characters anywhere in its
  output.

**And the arms have teeth.** Each of the properties above has a mutation
that makes it red, and the mutation is what shows the arm is not a green
report nobody questions.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Final

import pytest
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    GIT_OUTPUT_ENCODING,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_git, bounded_run

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "scripts" / "verify_publish.py"

#: The mechanism that runs the tree's own witnesses against the tree that
#: would be published. It is a separate file because it is a separate
#: job: the verifier measures, and this asks the tree whether it agrees
#: with itself.
WITNESS_TOOL = REPO_ROOT / "scripts" / "publish_witness_run.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches. The tree's own rule matches a three-character Han run that is
#: exactly one surname followed by one title.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
LEAKING = "docs/adr/ADR-0001-example.md"

#: The document that cites the revision only the second branch reaches.
CITING = "docs/acceptance/fixture-citation.md"

#: The bound on a run of the tool against a fixture. The tool clones the
#: fixture twice, measures its objects and reads its records; on a fixture
#: of a few commits that is seconds, and the bound is generous because the
#: bound that matters is the one that is stated.
TOOL_TIMEOUT_SECONDS: Final[float] = 600.0


# ---------------------------------------------------------------------------
# The fixture
# ---------------------------------------------------------------------------


def _git(repo: Path, *args: str, check: bool = True) -> str:
    """A git command in ``repo``, with an identity that is not the machine's."""
    finished = bounded_git(
        [
            "git",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "user.name=The Fixture",
            *args,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=check,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )
    if check:
        assert finished.returncode == 0, f"git {' '.join(args)} failed: {finished.stderr}"
    return finished.stdout


def _write(repo: Path, rel: str, text: str) -> None:
    """Write a file into the fixture, creating its directory."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def _commit(repo: Path, message: str) -> str:
    """Commit everything in the fixture, and return the new commit's id."""
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


#: The session's fixture template, built once and copied per test.
#:
#: **Why a memo and not a session-scoped fixture.** The arms call
#: ``_build_fixture`` as a plain function from the test body, not as a
#: fixture, so the template has to be reachable without threading a factory
#: through twenty call sites. The session's base temp directory is recorded
#: by the autouse fixture below and used as the memo's key, so two runs in
#: one process never share a template.
_FIXTURE_TEMPLATE: dict[Path, tuple[Path, dict[str, str]]] = {}

#: The run's base temp directory, set by the autouse fixture below.
_BASETEMP: Path | None = None

#: The target paths of every fixture this process handed out by **copy**,
#: keyed by the path a fixture was copied *to*. The isolation witness reads
#: it: a fixture that arrived by copy is in the registry, and a fixture that
#: was built fresh (the two arms that edit theirs) is not.
_COPIED_FIXTURES: dict[Path, None] = {}


@pytest.fixture(scope="session", autouse=True)
def _record_basetemp(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Record the run's base temp directory so the template memo can key on it."""
    global _BASETEMP
    _BASETEMP = tmp_path_factory.getbasetemp()


def fixtures_copied_from_template() -> set[Path]:
    """The target paths of every fixture handed out by the copy channel.

    **Why this exists.** A copy of the template and a fresh ``_build_fixture``
    are the *same repository* -- byte-identical trees, identical refs -- so
    no assertion about the fixture's shape can tell them apart. The registry
    is the accounting that can: re-point a fixture at a fresh build and its
    path leaves the channel, and the witness goes red.
    """
    return set(_COPIED_FIXTURES)


def _template() -> tuple[Path, dict[str, str]]:
    """The session's fixture, built once on first ask."""
    assert _BASETEMP is not None, "the base temp directory was not recorded"
    if _BASETEMP not in _FIXTURE_TEMPLATE:
        root = _BASETEMP / "fixture-template" / "fixture"
        ids = _build_fixture(root, edit=True)
        _FIXTURE_TEMPLATE[_BASETEMP] = (root, ids)
    return _FIXTURE_TEMPLATE[_BASETEMP]


def _build_fixture(root: Path, *, edit: bool = False) -> dict[str, str]:
    """A small repository with the shape the measurement has to answer for.

    **Built once per run, copied per test.** The fixture is a directory tree
    with a ``.git`` directory, so the fix is the one the suite already made
    for the database and the CLI workspace: build it once into a session
    template, ``shutil.copytree`` it per test. Measured locally on 2026-12-03
    (Windows 11), the 18 read-only arms paid a full build -- including a
    ``uv lock`` of about a second -- each; the copy is milliseconds.

    **A copy of a git repository is a real repository.** ``shutil.copytree``
    writes every byte under the target, ``.git`` included, so the copy has
    its own object store and its own refs; a commit in the copy is invisible
    to the template and to every other test's fixture. The isolation witness
    is what holds this: it writes a branch into one test's fixture and
    asserts another test's fixture never sees it.

    **The two arms that edit their fixture pass ``edit=True``.** A test that
    commits to the fixture, deletes a branch or edits a record needs a tree
    of its own that no other test shares -- so it gets a fresh build rather
    than a copy, and its edits cannot leak into the template the copies come
    from. The isolation witness proves the leak does not happen.

    **Four things the measurement has to tell apart.**

    * The **old** published line carries a name-shaped run, so the exposure
      of the tree that is published today is not zero.
    * A **branch that descends from the old line** carries the name too, so
      the push alone does not move the exposure -- the deletion of the
      branches that descend from the old ``main`` is what moves it.
    * A **commit on the old line** is cited by a record on the candidate's
      line, and nothing that survives the publish reaches it -- so it is
      dangling in the tree the publish leaves behind, and resolvable while
      the doomed branch is still there.
    * The **candidate** is a different line: it carries no name, and it
      does not reach the old commit.

    So the fixture is the real shape: a rewrite that took the name out of
    a published line, and the publish that would install it.
    """
    if not edit:
        # The common case: a copy of the session's template. The copy is a
        # real repository (its own object store, its own refs), so the test
        # that holds it can commit, branch and delete without the template
        # or any other test's fixture noticing.
        template, ids = _template()
        shutil.copytree(template, root)
        _COPIED_FIXTURES[root] = None
        return dict(ids)

    source = root
    source.mkdir(parents=True, exist_ok=True)
    _git(source, "init", "--initial-branch=main")
    _git(source, "config", "user.email", "fixture@example.invalid")
    _git(source, "config", "user.name", "The Fixture")

    # The tree's own rule, and the files the tool loads it from. The
    # citation judge is the tree's own too -- the tool loads it from the
    # candidate's copy rather than re-implementing it, so a candidate
    # without it cannot be measured at all.
    rule = (REPO_ROOT / "tests" / "test_chinese_run_classes.py").read_text(encoding="utf-8")
    judge = (REPO_ROOT / "tests" / "test_record_citations.py").read_text(encoding="utf-8")
    _write(source, "tests/test_chinese_run_classes.py", rule)
    _write(source, "tests/test_record_citations.py", judge)
    _write(source, "docs/UPSTREAM_REFERENCES.md", "| project | revision |\n|---|---|\n")
    _write(source, "README.md", "# The fixture\n")
    # **The fixture's own reading of the required status checks.** The
    # mechanism reads the *candidate's* reading of them, and the candidate
    # here is the fixture -- so the fixture carries one, and it is this
    # tree's own reading rather than a list invented here.
    _write(source, "docs/ci/required-checks-reading.json", FIXTURE_REQUIRED_READING)
    base = _commit(source, "The base commit")

    # **The old published line**: ``main``, carrying a name-shaped run.
    _write(source, "docs/adr/ADR-0001-example.md", f"# An example\n\nThe name is {NAME}.\n")
    old = _commit(source, "The commit the old line carries")

    # **The branch that descends from the old line.** It carries the name
    # too, so a reader of the published set still sees it -- and the
    # deletion of the branches that descend from the old ``main`` is what
    # makes the rewrite visible.
    _git(source, "checkout", "-b", "doomed")
    _write(source, "docs/acceptance/doomed.md", "# The doomed branch\n")
    doomed = _commit(source, "The doomed branch's own commit")

    # **The candidate's line**: branched from the base, so it does not
    # reach the old line's commit. It carries no name, and it cites the
    # old commit in a record.
    _git(source, "checkout", "-b", "candidate", base)
    _write(source, "docs/adr/ADR-0001-example.md", "# An example\n\nThe name is withdrawn.\n")
    _write(
        source,
        "docs/acceptance/fixture-citation.md",
        f"# A citation\n\nThe commit `{old}` is the one.\n",
    )
    candidate = _commit(source, "The candidate's own commit")

    # The published set, as the host serves it today: ``main`` and the
    # branches that descend from it.
    _git(
        source,
        "update-ref",
        "refs/remotes/origin/main",
        _git(source, "rev-parse", "main").strip(),
    )
    _git(source, "update-ref", "refs/remotes/origin/doomed", doomed)
    # **A branch that survives the deletions.** It does not descend from
    # the old ``main`` -- so it is not deleted -- and it does not reach the
    # old line's commit either, so the record's citation is dangling in
    # the tree the publish leaves behind. The two facts are separate, and
    # the fixture needs both.
    _git(source, "checkout", "-b", "survivor", base)
    _write(source, "docs/acceptance/survivor.md", "# The surviving branch\n")
    survivor = _commit(source, "The surviving branch's own commit")
    _git(source, "checkout", "candidate")
    _git(source, "update-ref", "refs/remotes/origin/survivor", survivor)

    return {
        "main": _git(source, "rev-parse", "main").strip(),
        "candidate": candidate,
        "doomed": doomed,
        "survivor": survivor,
        "old": old,
        "base": base,
    }


# ---------------------------------------------------------------------------
# The fixture for the tree's own witnesses
# ---------------------------------------------------------------------------


#: A witness file for the fixture tree. **It is a real pytest file**, so
#: the mechanism runs it the way it runs the tree's own: with pytest, in
#: the tree, with the tree as the working directory.
FIXTURE_WITNESS: Final[str] = """
import pytest


def test_the_fixture_tree_is_itself_consistent() -> None:
    assert 2 + 2 == 4


def test_the_fixture_tree_reads_its_own_file() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    assert (root / "MARKER.txt").is_file(), "the fixture tree does not hold its own marker"
"""

#: The same witness, with the assertion broken. **This is what the tree
#: would have published on 2026-12-01**: a tree whose own witness is red,
#: and nothing about the tree says so until the witness is run.
BROKEN_FIXTURE_WITNESS: Final[str] = """
import pytest


def test_the_fixture_tree_is_itself_consistent() -> None:
    assert 2 + 2 == 5


def test_the_fixture_tree_reads_its_own_file() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    assert (root / "MARKER.txt").is_file(), "the fixture tree does not hold its own marker"
"""


def _build_witness_fixture(root: Path, broken: bool = False) -> dict[str, str]:
    """A repository that carries its own witness, and its own marker.

    **The fixture is what the tree that would be published looks like to
    the mechanism.** It has a ``tests/`` directory holding a witness file,
    a ``pyproject.toml`` declaring a dependency, and a ``uv.lock`` -- so
    the environment the tree declares can be built from it -- and the
    witness is green unless *broken* is true.

    **The witness resolves the tree from its own location**, exactly as the
    tree's own witnesses do: ``Path(__file__).resolve().parents[1]``. So a
    witness run against this tree measures *this* tree, and one run against
    another tree measures that one.
    """
    source = root
    source.mkdir(parents=True, exist_ok=True)
    _git(source, "init", "--initial-branch=main")
    _git(source, "config", "user.email", "fixture@example.invalid")
    _git(source, "config", "user.name", "The Fixture")

    _write(source, "MARKER.txt", "the fixture tree's own marker\n")
    _write(source, ".gitignore", FIXTURE_GITIGNORE)
    _write(source, "pyproject.toml", FIXTURE_PYPROJECT)
    _write(source, "fixture/__init__.py", "")
    _write(
        source,
        "tests/test_fixture_witness.py",
        BROKEN_FIXTURE_WITNESS if broken else FIXTURE_WITNESS,
    )
    _write(source, "scripts/publish_witness_run.py", FIXTURE_SUBSET_MODULE)
    _write(source, "uv.lock", _fixture_lock(source))
    base = _commit(source, "The fixture tree's base commit")
    return {"main": base, "base": base}


def _fixture_lock(source: Path) -> str:
    """The fixture's lockfile, **written by uv**.

    **It is written by the same tool that would read it.** A hand-written
    lockfile drifts from the manifest it locks -- the moment the manifest
    names a dependency the lockfile does not have, ``uv sync --frozen``
    refuses and the fixture cannot be measured at all, for a reason that
    has nothing to do with the property under test.

    So the lockfile is produced by ``uv lock`` against the fixture's own
    manifest. It is written into the fixture and then committed with the
    rest, so the tree the mechanism measures carries it.

    **The lock is resolved with the network, and that is what the runners
    do.** An earlier version of this fixture passed ``--offline``, on the
    reasoning that a witness should not reach the network. **That was
    right on a development machine and wrong on a runner**: resolving
    pytest for a *new* project needs it in the cache, and a runner's cache
    holds what *this* project's lockfile needs, not what a project nobody
    has locked before needs. The witness was red on both runners on
    2026-12-02 with *"pytest was not found in the cache"* -- and red for
    a reason that has nothing to do with the property under test.

    **The tree's own lockfile check already resolves with the network**:
    ``uv lock --check`` in ``lockfiles.yml`` re-resolves every run and
    fails if the result differs. So a resolution that reaches the network
    is what this tree already does, and this fixture now does the same.
    """
    locked = bounded_run(
        ["uv", "lock", "--project", str(source)],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )
    if locked.returncode != 0:
        pytest.fail(
            "the fixture's lockfile could not be written "
            f"({locked.stderr.strip() or locked.stdout.strip()}); the fixture "
            "declares no environment to build, so the mechanism cannot be "
            "measured"
        )
    return (source / "uv.lock").read_text(encoding="utf-8")


#: The fixture tree's own ``.gitignore``.
#:
#: **A real tree ignores what its tools leave behind**, and the fixture has to
#: be one. Without it the witness is red on a runner and green on a
#: development machine, for a reason that has nothing to do with the
#: property under test: pytest writes ``__pycache__`` into the tree it runs
#: in, and **those directories are written after the fixture's commit**, so
#: they are untracked -- and the tree's own status, which is how the witness
#: reads "the mechanism left nothing behind", says so.
#:
#: It was red on both runners on 2026-12-02 with *"the mechanism changed
#: the tree it measured"*. The entries are the tree's own, and the tree's own
#: ``.gitignore`` carries the same ones.
FIXTURE_GITIGNORE: Final[str] = """__pycache__/
*.py[cod]
.venv/
.pytest_cache/
"""


#: The fixture's own reading of the required status checks.
#:
#: **The fixture carries a reading of its own**, because the mechanism
#: reads the *candidate's* reading and the candidate here is the fixture.
#: A tree with no reading is a tree the host's answer cannot be judged
#: against -- so the fixture has one.
#:
#: **It is this tree's own reading, copied.** The fixture is a stand-in
#: for the tree that would be published, and the contexts the host's
#: protection waits for are the tree's. A fixture that named contexts of
#: its own inventing would make the arms test a list the tree does not
#: hold, and the reading is the tree's own record of the host's setting.
FIXTURE_REQUIRED_READING: Final[str] = (
    REPO_ROOT / "docs" / "ci" / "required-checks-reading.json"
).read_text(encoding="utf-8")


#: The fixture's manifest. It declares **no runtime dependency**, so the
#: environment the tree declares is built from the lockfile without
#: reaching the network -- which is what keeps the witness cheap.
#:
#: **The package is a plain directory, not a ``src`` layout.** The fixture
#: has no source to ship, and an editable install of a project whose
#: package cannot be built is a build failure -- so the manifest names a
#: directory that exists and says the build has nothing to do.
#:
#: **pytest is a declared dev dependency**, exactly as it is in this
#: tree: a witness is run by pytest, so a tree that declares no pytest has
#: no way to run its own witnesses, and the environment the tree declares
#: would have no pytest in it.
FIXTURE_PYPROJECT: Final[str] = """[project]
name = "fixture-witness"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = []

[dependency-groups]
dev = ["pytest>=8.3,<9"]

[tool.hatch.build.targets.wheel]
packages = ["fixture"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
"""

#: The candidate's own copy of the mechanism's table. **It names one
#: witness file**, and it is the file the fixture carries -- so the subset
#: the mechanism runs is the candidate's own choice.
FIXTURE_SUBSET_MODULE: Final[str] = '''"""The fixture's own copy of the publish witness table."""

WITNESS_SUBSET: Final[tuple[tuple[str, str], ...]] = (
    (
        "tests/test_fixture_witness.py",
        "the fixture tree's own witness, which is the one this fixture is for",
    ),
)
'''


# ---------------------------------------------------------------------------
# Running the tool
# ---------------------------------------------------------------------------


def _run_tool(
    source: Path,
    work: Path,
    *args: str,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """The tool, run over the fixture.

    **The child writes UTF-8, and the parent decodes UTF-8.** A Python
    child writes in the host's code page unless it is told otherwise, and
    this machine's code page is cp936. So the environment pins the child's
    encoding and the parent decodes what the child wrote -- both halves,
    because pinning only one turns the failure around. Without this the
    tool's output would arrive mangled, and the arm that looks for a name
    in it would find nothing **because it could not read the output**,
    which is the green report nobody questions.
    """
    finished = bounded_run(
        [
            sys.executable,
            str(TOOL),
            "--repo",
            str(source),
            "--work",
            str(work),
            *args,
        ],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=TOOL_TIMEOUT_SECONDS,
        env=python_child_environment(),
    )
    if check:
        assert finished.returncode in (0, 1), (
            f"the tool failed: {finished.returncode}\n{finished.stderr}"
        )
    return finished


def _load_tool() -> Any:
    """Load the tool's module, so its own functions can be driven directly."""
    spec = importlib.util.spec_from_file_location("_verify_publish_under_test", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _load_witness_module() -> Any:
    """Load the mechanism's module, so its own functions can be driven directly."""
    spec = importlib.util.spec_from_file_location("_publish_witness_run_under_test", WITNESS_TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _report(source: Path, work: Path, candidate: str) -> dict[str, Any]:
    """The tool's report, as JSON."""
    finished = _run_tool(source, work, "--candidate", candidate, "--json")
    parsed: Any = json.loads(finished.stdout)
    assert isinstance(parsed, dict), "the tool's report is not a JSON object"
    return parsed


# ---------------------------------------------------------------------------
# The measured report, built once and handed out per arm
# ---------------------------------------------------------------------------


#: The measured reports this process has built, keyed by the run's base temp
#: directory and the candidate the measurement was of. A fixture handed out by
#: the copy channel is byte-identical to every other copy of the same template,
#: so the measurement of one copy is the measurement of every copy -- and the
#: report is a value that can be copied like any other.
_MEASURED_REPORTS: dict[str, dict[str, Any]] = {}

#: How many times each measured report has been **built** (a real tool call).
_MEASURED_REPORT_BUILDS: dict[str, int] = {}

#: How many times each measured report has been **handed out**.
_MEASURED_REPORT_HANDOUTS: dict[str, int] = {}


def measured_reports() -> dict[str, dict[str, int]]:
    """The accounting of the measured-report channel, keyed like the memo.

    **Why this exists.** A report handed out from the memo and a report built
    by a fresh tool call are the *same measurement* -- so no assertion about
    the report's content can tell them apart. The accounting is what can:
    re-point an arm at a fresh build and its key's build count rises, and the
    witness goes red.
    """
    return {
        key: {
            "builds": _MEASURED_REPORT_BUILDS.get(key, 0),
            "handouts": _MEASURED_REPORT_HANDOUTS.get(key, 0),
        }
        for key in set(_MEASURED_REPORTS) | set(_MEASURED_REPORT_BUILDS)
    }


def _report_measured(fixture: Path, work: Path, candidate: str) -> dict[str, Any]:
    """The tool's report of ``candidate``, **measured once and handed out per arm**.

    **Why the report is shared.** A full measurement costs about 2.8 seconds,
    of which the checkout builds are about 2.0 -- one git subprocess per
    checkout command, over a hundred of them per run -- and three arms read
    the *same* measurement of the *same* fixture: the exposure of the four
    sets, the dangling citations, and what the publish replaces. Each arm
    asking the tool again pays the same 2.8 seconds to read the same report.

    **The shared thing is a real measurement, not a saved one.** The report
    in the memo is built by one real call of the tool against a real copy of
    the fixture, and every arm receives a copy of *that* -- so an arm still
    measures a tree the tool measured, and the mutation that hands every
    arm a fresh build is the one the witness catches.

    **The handed-out report is a copy, not the memo.** What one arm writes
    into its report must not reach the memo the next arm is handed from, so
    every handout is a fresh ``json`` round-trip of the measurement.
    """
    assert _BASETEMP is not None, "the base temp directory was not recorded"
    key = f"{_BASETEMP}:{candidate}"
    if key not in _MEASURED_REPORTS:
        _MEASURED_REPORTS[key] = _report(fixture, work, candidate)
        _MEASURED_REPORT_BUILDS[key] = 1
    _MEASURED_REPORT_HANDOUTS[key] = _MEASURED_REPORT_HANDOUTS.get(key, 0) + 1

    # A copy, not the memo: what one arm writes into its report must not
    # reach the next arm's (witness above).
    handed: Any = json.loads(json.dumps(_MEASURED_REPORTS[key]))
    assert isinstance(handed, dict), "the measurement is not a JSON object"
    return handed


# ---------------------------------------------------------------------------
# The arms
# ---------------------------------------------------------------------------


def test_the_tool_builds_the_candidate_outside_the_repository(tmp_path: Path) -> None:
    """The candidate is built outside the repository, and the report says so.

    **A workspace inside the checkout makes the run depend on the tree it
    measures and leaves the tree dirty.** So the checkout is built in the
    work directory the caller named, and the report carries both the path
    and the recipe -- because how the tree was built is what makes the
    measurement mean anything.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    work = tmp_path / "work"
    report = _report(fixture, work, ids["candidate"])

    candidate = report["candidate"]
    assert candidate["path"].startswith(str(work)), (
        "the candidate's checkout was not built under the work directory "
        f"the caller named: {candidate['path']}"
    )
    assert str(fixture) not in candidate["path"], (
        "the candidate's checkout was built inside the repository it measures"
    )
    assert "clone" in candidate["method"], "the report does not say how the candidate was built"


def test_the_tool_refuses_a_workspace_inside_the_repository(tmp_path: Path) -> None:
    """A work directory inside the repository is refused, not used.

    **The refusal is the point.** A tool that built its checkout inside
    the repository would leave the tree it measured dirty, and the next
    run would measure the mess the last run made.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    finished = _run_tool(
        fixture,
        fixture / "inside",
        "--candidate",
        ids["candidate"],
        check=False,
    )
    assert finished.returncode == 2, finished.stdout
    assert "inside the repository" in finished.stderr, finished.stderr


def test_the_tool_holds_exactly_the_refs_it_was_told_to_hold(
    tmp_path: Path,
) -> None:
    """The checkout holds the stated refs and no others.

    **This is the property that makes the measurement the clone's
    question.** A clone of a repository with several branches carries a
    **ref for every one of them** -- a remote-tracking ref for each
    branch, and a local branch for the one it checked out -- and a
    measurement that kept them would resolve revisions a reader's clone
    cannot reach, and would count the same history several times over. So
    the tool deletes the clone's refs and re-creates only the ones it was
    told to hold, and the report says which they are.

    **Every ref is checked, not only the remote ones.** The clone's local
    branch is the one that survives the deletion of the remote-tracking
    refs, so an arm that looked only at ``refs/remotes/`` would not see a
    checkout that kept it.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture, edit=True)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    published = report["published"]
    assert "refs/heads/main" in published["refs"]
    assert "refs/remotes/origin/doomed" in published["refs"], published["refs"]
    assert "refs/remotes/origin/survivor" in published["refs"], published["refs"]

    # The checkout holds exactly the refs it was told to hold, and the
    # source repository has branches it was not told about -- the clone
    # would have carried each of them.
    allowed = {
        "refs/heads/main",
        "refs/remotes/origin/doomed",
        "refs/remotes/origin/survivor",
    }
    extra = set(published["refs"]) - allowed
    assert not extra, f"the checkout carries refs it was not told to hold: {sorted(extra)}"

    # And the fixture really does have a branch the published set does not
    # name, so the arm is not vacuous.
    source_refs = _git(fixture, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()
    assert len(source_refs) > 1, (
        "the fixture has only one branch, so the arm cannot tell a checkout "
        "that kept the clone's refs from one that did not"
    )


def test_the_tool_measures_the_exposure_with_the_trees_own_rule(
    tmp_path: Path,
) -> None:
    """The exposure is measured by the tree's rule, and both shapes are reported.

    **The rule is loaded, not copied.** A copy would drift, and a drifted
    copy would report zero on a history that still holds the name -- which
    is the failure the whole exercise exists to prevent. So the fixture
    carries the tree's own rule file, and the tool loads it from the
    candidate's tree.

    **The fixture's name is caught.** The fixture's ``main`` carries a
    name-shaped run, so the exposure of the tree that is published today
    is not zero, and the report has to say so rather than report the
    candidate's own clean history.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report_measured(fixture, tmp_path / "work", ids["candidate"])

    today = report["today_exposure"]
    assert today["strict_runs"] >= 1, (
        "the fixture's published set carries a name-shaped run and the tool "
        "did not measure it: the rule is not the tree's own"
    )
    # Both shapes are reported, and both are zero for a fixture whose name
    # is exactly the name shape.
    assert "wide_runs" in today, "the wide shape is not reported"
    assert today["strict_files"] >= 1


def test_the_tool_reports_the_exposure_of_the_tree_the_publish_leaves_behind(
    tmp_path: Path,
) -> None:
    """The four sets are measured apart, and the push alone is not enough.

    **The push and the deletion have to happen together.** The rehearsal
    found that publishing the rewritten tip alone changes nothing a reader
    can see, because the other branches still hold the old line -- the
    exposure only moves when the branches that descend from the old
    ``main`` are deleted too. A tool that reported one number would hide
    that, so each set is measured on its own and the report says which is
    which.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report_measured(fixture, tmp_path / "work", ids["candidate"])

    # The branch that descends from the old line is the one the checklist
    # deletes, and the report says which branch that is.
    assert report["doomed_branches"] == ["doomed"], report["doomed_branches"]

    # **The candidate carries no name**, so the tree the publish leaves
    # behind carries none either.
    assert report["candidate_exposure"]["strict_runs"] == 0, (
        "the candidate's own history carries a name-shaped run"
    )
    assert report["alone_exposure"]["strict_runs"] == 0, (
        "the tree the publish leaves behind carries a name-shaped run"
    )

    # **The push alone does not move it.** The doomed branch still holds the
    # old line, so the tree a clone would receive after the push alone
    # still carries the name -- and that is the whole of the rehearsal's
    # finding: the push and the deletion have to happen together.
    assert report["published_exposure"]["strict_runs"] >= 1, (
        "the tree published after the push alone carries no name: the "
        "doomed branch was not measured"
    )
    assert report["today_exposure"]["strict_runs"] >= 1


def test_the_tool_reports_a_revision_that_only_a_doomed_branch_reaches(
    tmp_path: Path,
) -> None:
    """The citation question is asked of the tree the publish leaves behind.

    **A revision that only a branch which is about to be deleted reaches
    is not in a reader's clone of the published repository.** The
    rehearsal's finding was exactly this: a claim the citation witness
    accepts in a working repository, and a build that fails on a reader's
    machine once the branch is gone.

    So the tool asks the question of the tree after the deletions, and
    reports the answer the push alone would give beside it. The two
    differ by exactly the revisions the deletions remove.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report_measured(fixture, tmp_path / "work", ids["candidate"])

    dangling = report["dangling_citations"]
    assert dangling, (
        "the fixture's record cites a revision only the doomed branch "
        "reaches, and the tool did not report it as dangling"
    )
    tokens = {item["token"] for item in dangling}
    assert ids["old"] in tokens, (
        f"the dangling citations do not name the cited revision: {sorted(tokens)}"
    )
    # And the push alone resolves it, because the side branch is still
    # there -- which is the difference the report has to show.
    after_push = report["dangling_citations_after_push"]
    assert len(after_push) < len(dangling), (
        "the push alone resolves the citation and the tool does not say so"
    )


def test_the_tool_names_what_the_publish_replaces_and_how_it_is_undone(
    tmp_path: Path,
) -> None:
    """The report says what moves, and what makes the publish reversible.

    **The undo has a window.** The old tip stays reachable while the refs
    that reach it exist, and the deletion of the branches and the
    host-side purge are what make the publish irreversible. A report that
    named neither the old tip nor the command would leave the reader
    without a way back.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report_measured(fixture, tmp_path / "work", ids["candidate"])

    replacement = report["replacement"]
    assert replacement["old_tip"] == ids["main"], replacement
    assert replacement["new_tip"] == ids["candidate"], replacement
    assert replacement["undo_command"], "the report names no way to undo the publish"
    assert ids["main"] in replacement["undo_command"], replacement["undo_command"]
    assert "force-with-lease" in replacement["undo_command"], (
        "the undo is an unconditional force-push: it would overwrite a "
        "publish that happened in the meantime"
    )


def test_the_tool_prints_no_name(tmp_path: Path) -> None:
    """Nothing the tool writes carries the name.

    The tool measures the exposure in order to keep the material out of
    the tree's own records -- so a tool that printed the material it
    measured would put it back, and the one thing this whole exercise
    exists to prevent would happen in the report.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    finished = _run_tool(fixture, tmp_path / "work", "--candidate", ids["candidate"])
    assert NAME not in finished.stdout, "the tool printed the name"
    assert NAME not in finished.stderr, "the tool printed the name"

    # And nothing it wrote to the work directory carries it either.
    for path in sorted((tmp_path / "work").rglob("*")):
        if path.is_file():
            body = path.read_bytes()
            assert NAME.encode("utf-8") not in body, f"the tool wrote the name into {path.name}"


def test_the_tool_measures_the_candidate_rather_than_the_working_repository(
    tmp_path: Path,
) -> None:
    """The measurement is of the candidate's tree, not the working one.

    **The rule comes from the tree that would be published.** The rule is
    a file in the repository, so the published tree's copy of it is the
    rule that applies to the published tree. Reading it from the working
    repository would measure the published history with a rule the
    published tree does not have.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    tool = _load_tool()
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)

    checkout = tool.build_checkout(
        fixture, work, "candidate", {"refs/heads/main": ids["candidate"]}
    )
    rule = tool.load_rule(checkout.path)
    assert rule is not None, "the tree's own rule could not be loaded from the candidate"

    # And the rule really is the candidate's copy: it finds the fixture's
    # name, which only exists in the candidate's tree.
    assert rule.strict_runs(f"The name is {NAME}."), (
        "the rule loaded from the candidate did not find the fixture's name"
    )


def test_the_tool_measures_the_published_set_and_not_one_branch(
    tmp_path: Path,
) -> None:
    """The published set is measured over every ref a clone would receive.

    **A clone receives the branches the host serves, not one branch.** A
    tool that measured ``main`` alone would report the exposure of the
    tree after the deletions while claiming to report the published set --
    and the two differ by exactly the history the other branches still
    hold.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    tool = _load_tool()
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)

    checkout = tool.build_checkout(
        fixture,
        work,
        "published",
        {
            "refs/heads/main": ids["candidate"],
            "refs/remotes/origin/survivor": ids["base"],
        },
    )
    rule = tool.load_rule(checkout.path)
    published = tool.measure_published_exposure(checkout, rule)
    main_only = tool.measure_exposure(checkout.path, "refs/heads/main", rule)

    assert published.objects_read >= main_only.objects_read, (
        "the published set measured fewer objects than main alone: the "
        "other branch was not measured"
    )


# ---------------------------------------------------------------------------
# The tree's own witnesses, run against the tree that would be published
# ---------------------------------------------------------------------------
#
# **Why these arms exist.** The publish of 2026-12-01 turned the published
# ``main`` red -- the shell witnesses, the lint, and all six shards -- and
# the publish verified the exposure and the citations and verified neither
# the tree's own witnesses nor a CI run. The incident record is
# ``docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md``,
# and its §5 says what would have caught it: *the tree's own witnesses, run
# against the tree that would be published*.
#
# **So the tree now runs them, and this file is the witness that it does.**
# The arms below are about the *mechanism*, not about this repository's own
# history: they are driven against a fixture tree, so they cost seconds and
# they do not make the suite depend on the tree it measures.
#
# **The arms have teeth.** Each property has a mutation that makes it red,
# and the mutation is what shows the arm is not a green report nobody
# questions. The mutations are listed beside the arms.


def test_the_failed_line_carries_the_witness_name_and_not_its_assertion() -> None:
    """The report names the witness that failed and carries no assertion text.

    **A witness's failure message can carry the material the exposure
    witness exists to keep out of the tree**, so the report takes pytest's
    summary line and not its evidence.

    **pytest prints the summary in two shapes.** The same failure reads
    ``FAILED tests/x.py::test_y`` on one version and
    ``FAILED tests/x.py::test_y - assert (2 + 2) == 5`` on another, and the
    report has to drop the assertion on both. **This was red on the runners
    on 2026-12-02** -- the development machine's pytest prints the short
    shape, and the runners' prints the long one, so the property held here
    and not there.

    **The mutation.** A reader that takes the line whole carries the
    assertion text, and this arm is red.
    """
    module = _load_witness_module()
    short = "FAILED tests/test_fixture_witness.py::test_the_fixture_witness_is_green"
    long = f"{short} - assert (2 + 2) == 5"

    assert module._failed_line(short) == short
    assert module._failed_line(long) == short
    assert "assert" not in module._failed_line(long).lower()
    assert module._failed_line("a line that is not a summary") == ""


def test_the_tool_runs_the_trees_own_witnesses_against_the_candidate(
    tmp_path: Path,
) -> None:
    """The tree's own witnesses are run against the tree that would be published.

    **This is the step the 2026-12-01 publish did not take.** The publish
    measured the exposure and the citations of the tree it was about to
    publish, and it never asked that tree whether it agreed with itself --
    and the published ``main`` was red on the shell witnesses, on the lint
    and on six shards.

    **The fixture tree carries its own witness, and the witness is red.** So
    a mechanism that ran the tree's own witnesses would find it, and a
    mechanism that did not would report a tree that is ready to publish.

    **The witness is run against the *candidate*, not against this
    repository.** The candidate is the tree that would be published, so the
    measurement is a property of the candidate and not of the working tree.

    **The mutation.** Making the mechanism run the subset of *this* tree
    instead of the candidate's makes this arm red: the fixture's own
    witness would not be run at all.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=True)
    module = _load_witness_module()

    run = module.run_witnesses(
        fixture,
        tmp_path / "work",
        subset=module.witness_subset(fixture),
    )

    assert run.environment_built, (
        f"the tree's declared environment was not built: {run.environment_note}"
    )
    assert run.red, (
        "the candidate tree's own witness is red and the mechanism reported "
        "no red witness: the tree was not asked whether it agrees with itself"
    )
    assert any("test_fixture_witness.py" in finding.file for finding in run.red), (
        f"the red witness is not the one the fixture carries: {run.red}"
    )
    # **The report names the witness, not its message.** A witness's failure
    # message can carry the material the exposure witness exists to keep
    # out of the tree.
    assert "assert" not in run.red[0].witness.lower(), (
        f"the finding carries the witness's own assertion text: {run.red[0].witness!r}"
    )


def test_the_tool_reports_a_green_tree_as_green(tmp_path: Path) -> None:
    """A tree whose own witnesses pass is reported as passing.

    **The arm is the other half of the one above.** A mechanism that
    reported "red" over every tree would be a mechanism nobody would run,
    and a green report has to be green for a reason.

    **The same fixture, with the witness green.** So the difference between
    the two runs is the witness and nothing else.

    **The mutation.** Making the mechanism report a red finding for every
    file it runs makes this arm red.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=False)
    module = _load_witness_module()

    run = module.run_witnesses(
        fixture,
        tmp_path / "work",
        subset=module.witness_subset(fixture),
    )

    assert run.environment_built, run.environment_note
    assert not run.red, (
        f"the fixture tree's own witness is green and the mechanism reported it red: {run.red}"
    )
    assert run.ran, "the mechanism ran no witness at all"


def test_the_mechanism_runs_the_subset_the_candidate_declares(tmp_path: Path) -> None:
    """The subset is the candidate's own, not this tree's.

    **A subset chosen here would answer a question about this tree.** The
    tree that would be published is a different tree, and it is the one
    whose defects matter -- so the table is read from the candidate.

    **The fixture declares one witness file**, and it is the file the
    fixture carries. So the mechanism runs it, and not this repository's
    subset.

    **The mutation.** Making the mechanism read this tree's table instead of
    the candidate's makes this arm red.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=True)
    module = _load_witness_module()

    subset = module.witness_subset(fixture)

    assert subset == (
        (
            "tests/test_fixture_witness.py",
            "the fixture tree's own witness, which is the one this fixture is for",
        ),
    ), f"the subset is not the candidate's own: {subset}"
    assert module.witness_subset(REPO_ROOT) == module.WITNESS_SUBSET, (
        "this repository's own subset is not the one the module declares"
    )


def test_a_witness_the_tree_does_not_hold_is_a_finding_not_a_shrug(
    tmp_path: Path,
) -> None:
    """A subset naming a file the tree does not have is reported.

    **A file in no subset is a witness that never runs**, and a subset that
    names a file the tree does not have cannot cover what it claims to
    cover. So the missing file is a finding, and the run is not green.

    **The mutation.** Making the mechanism skip a file it cannot find
    quietly makes this arm red.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=False)
    module = _load_witness_module()

    run = module.run_witnesses(
        fixture,
        tmp_path / "work",
        subset=(("tests/test_a_file_the_tree_does_not_hold.py", "a file that is not there"),),
    )

    assert run.missing == ["tests/test_a_file_the_tree_does_not_hold.py"], (
        f"the missing witness file was not reported: {run.missing}"
    )
    assert run.returncode != 0, "the mechanism reported a green run over a subset it could not run"


def test_a_tree_that_could_not_be_measured_is_neither_green_nor_red(
    tmp_path: Path,
) -> None:
    """A tree whose environment cannot be built is not measured, and says so.

    **A report that said "red" over a measurement that was never taken
    would be the green report nobody questions, with the arrow turned
    round.** So the run is refused, the note says why, and the verdict is
    about the *measurement* rather than about the tree.

    **The tree has no lockfile**, so it declares no environment to build --
    which is a refusal, not a failure of the tree.

    **The mutation.** Making the mechanism report a red finding over a
    refused run makes this arm red, and the verdict arm below with it.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=False)
    (fixture / "uv.lock").unlink()
    module = _load_witness_module()

    run = module.run_witnesses(
        fixture,
        tmp_path / "work",
        subset=module.witness_subset(fixture),
    )

    assert not run.environment_built, "the environment was built for a tree that declares none"
    assert "uv.lock" in run.environment_note, run.environment_note
    assert run.returncode == 2, f"a refused measurement is not a red one: {run.returncode}"


def test_the_verdict_names_the_red_witnesses_and_the_lint(
    tmp_path: Path,
) -> None:
    """The verdict says which witnesses were red, and how many lint findings.

    **A verdict that says "something was wrong" is not a measurement.** The
    publish of 2026-12-01 had two of the three defects in the tree's own
    witnesses and the third on the lint, and a reader has to be able to see
    which was which -- because the fix for one is not the fix for another.

    **The mutation.** Making the verdict pass over a run with red witnesses
    makes this arm red.
    """
    tool = _load_tool()
    module = _load_witness_module()

    run = module.WitnessRun(
        environment_built=True,
        environment="E:/somewhere/venv",
        interpreter="E:/somewhere/venv/bin/python",
        red=[
            module.WitnessFinding(
                witness="FAILED tests/test_record_citations.py::test_no_absence_is_declared_twice",
                file="tests/test_record_citations.py",
            )
        ],
        lint_findings=68,
        ledger_lost=5,
    )

    _name, passed, detail = tool._judge_witnesses(run)

    assert not passed, "a tree with red witnesses and 68 lint findings passed"
    assert "1 witness file(s) red" in detail, detail
    assert "68 lint finding(s)" in detail, detail
    assert "5 witness function(s) lost" in detail, detail

    # And a green run passes, with a detail that says what was run.
    green = module.WitnessRun(
        environment_built=True,
        environment="E:/somewhere/venv",
        interpreter="E:/somewhere/venv/bin/python",
        ran=["tests/test_record_citations.py"],
    )
    _name, passed, detail = tool._judge_witnesses(green)
    assert passed, f"a green run did not pass: {detail}"
    assert "1 witness file(s) run" in detail, detail


def test_a_run_that_was_not_made_fails_the_verdict(
    tmp_path: Path,
) -> None:
    """The verdict fails when the run was not made.

    **A publish that was not measured is a publish that is not yet good.**
    The verdict says the run was not made -- rather than passing on a tree
    nobody asked -- and the detail tells a reader which of the two they are
    looking at.

    **The mutation.** Making the verdict pass when the run was not made
    makes this arm red, and it is the failure the 2026-12-01 publish would
    have made: nothing was run, and nothing said so.
    """
    tool = _load_tool()
    module = _load_witness_module()

    _name, passed, detail = tool._judge_witnesses(None)
    assert not passed, "a tree nobody measured passed the witness verdict"
    assert "not run" in detail, detail

    refused = module.WitnessRun(
        environment_built=False,
        environment_note="uv is not on PATH, so the tree's declared environment could not be built",
    )
    _name, passed, detail = tool._judge_witnesses(refused)
    assert not passed, "a tree whose environment could not be built passed the verdict"
    assert "uv is not on PATH" in detail, detail


def test_the_mechanism_leaves_nothing_in_the_tree_it_measures(
    tmp_path: Path,
) -> None:
    """The environment, the temporary files and the base temp are all outside.

    **A workspace inside the checkout makes the run depend on the tree it
    measures and leaves the tree dirty.** The tree's own rule says the
    temporary directory is outside the repository, and the mechanism builds
    the environment there too -- so the candidate's tree is exactly as it
    was before the run.

    **The check is the tree's own status**, read with git, so it is the
    tree's own answer rather than a scan for stray files.

    **The condition is made, not waited for.** pytest writes
    ``__pycache__`` into the tree it imports a witness from, and it does so
    **after** the tree's commit -- so those directories are untracked, and
    the tree's own status says the mechanism changed the tree it measured.
    That is what the runners saw on 2026-12-02, and a development machine
    that has already cached the fixture's witness does not see it at all.
    **So the arm writes the ``__pycache__`` itself**, and the property is
    checked on every machine rather than on the ones whose interpreter
    happens to write bytecode.

    **The claim is that the tree is clean, not that it did not change.** A
    comparison of before and after passes when the same stray file is
    present in both, and the point is that **nothing is there at all** --
    a tree the mechanism measures must be the tree it was handed.

    **The mutation.** A fixture that ignores nothing leaves the
    ``__pycache__`` untracked, and this arm is red.
    """
    fixture = tmp_path / "fixture"
    _build_witness_fixture(fixture, broken=False)
    module = _load_witness_module()

    # **The condition the runners had**, made deliberately.
    cache = fixture / "tests" / "__pycache__"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "test_fixture_witness.cpython-312.pyc").write_bytes(b"\x00")

    module.run_witnesses(
        fixture,
        tmp_path / "work",
        subset=module.witness_subset(fixture),
    )

    after = _git(fixture, "status", "--porcelain").strip()
    assert after == "", "the mechanism changed the tree it measured:\n" + after
    assert not (fixture / ".venv").exists(), "the environment was built inside the tree it measures"
    assert not (fixture / ".pytest_cache").exists(), (
        "the run left a pytest cache inside the tree it measures"
    )


# ---------------------------------------------------------------------------
# The seventh verdict: has a CI run on the host covered the candidate?
#
# **The host is a service this file makes up.** The tool asks the host
# about a commit, and the witness needs to answer -- so the witness runs a
# service on localhost and points the tool at it. That is the shape
# `tests/test_purge_confirmation.py` already uses for the same reason:
# the tool talks to a host over a socket, so the witness needs a real
# address to talk to, and one that can be scripted.
#
# **The four states are each made deliberately**, so that the arm for each
# is a different tree's answer rather than the same one twice.
# ---------------------------------------------------------------------------


class _ScriptedHost:
    """A service on localhost whose answers about commits the witness writes down.

    **A socket, not a stub.** The tool runs `gh api` as a subprocess
    against it, so it needs a real address, and this is one.

    **The answers are keyed by the commit's SHA**, and the body the
    service sends is the host's own JSON shape -- `total_count` and
    `check_runs` -- so the tool reads what the real API returns rather
    than something only this witness understands.
    """

    def __init__(self, answers: dict[str, tuple[int, str]]) -> None:
        self._answers = dict(answers)
        self.requests: list[str] = []
        self._lock = threading.Lock()
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def origin(self) -> str:
        """The address this service answers on."""
        address = self._server.server_address
        host = address[0].decode() if isinstance(address[0], bytes) else address[0]
        return f"http://{host}:{address[1]}"

    def stop(self) -> None:
        """Stop answering."""
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=10)

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        service = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:
                """The service says nothing; the witness reads what it was asked."""

            def do_GET(self) -> None:
                """Answer one ask of the host."""
                with service._lock:
                    service.requests.append(self.path)
                sha = _sha_in_path(self.path)
                status, body = service._answers.get(sha, (404, '{"message":"Not Found"}'))
                payload = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        return Handler


def _sha_in_path(path: str) -> str:
    """The commit the path asks about, or nothing."""
    match = re.search(r"/commits/([0-9a-fA-F]{7,40})/", path)
    return match.group(1) if match else ""


def _check_body(runs: list[tuple[str, str, str]]) -> str:
    """The host's own JSON shape for a set of check runs.

    **The shape is the real API's**, so the tool reads what the host
    really answers. Each entry is the context's name, its status and its
    conclusion.
    """
    entries = []
    for name, status, conclusion in runs:
        entries.append(
            {
                "name": name,
                "status": status,
                "conclusion": conclusion,
                "started_at": "2026-12-02T08:28:56Z",
            }
        )
    return json.dumps({"total_count": len(entries), "check_runs": entries})


def _required_contexts() -> list[str]:
    """The tree's own reading of the required status checks."""
    record = json.loads(
        (REPO_ROOT / "docs" / "ci" / "required-checks-reading.json").read_text(encoding="utf-8")
    )
    contexts = record["required_contexts"]
    assert isinstance(contexts, list) and contexts
    return [str(name) for name in contexts]


def _green_runs() -> list[tuple[str, str, str]]:
    """Every required context, successful."""
    return [(name, "completed", "success") for name in _required_contexts()]


def _host_coverage(
    source: Path,
    work: Path,
    candidate: str,
    host: _ScriptedHost,
    *extra: str,
) -> dict[str, Any]:
    """The tool's report, asked about a fake host.

    **The tool is told where the host is.** `--host-api` is the tree's
    own way of saying "ask this address instead of the real one", and it
    is there so that this witness can be run without the network.
    """
    finished = _run_tool(
        source,
        work,
        "--candidate",
        candidate,
        "--json",
        "--host-api",
        host.origin,
        "--host",
        "owner/name",
        *extra,
    )
    parsed: Any = json.loads(finished.stdout)
    assert isinstance(parsed, dict), "the tool's report is not a JSON object"
    return parsed


def _verdict(report: dict[str, Any], name: str) -> dict[str, Any]:
    """The verdict with this name."""
    verdicts: list[dict[str, Any]] = list(report.get("verdicts", []))
    for verdict in verdicts:
        if verdict.get("name") == name:
            return verdict
    raise AssertionError(f"the report carries no verdict named {name!r}")


#: The name of the seventh verdict.
COVERAGE_VERDICT: Final[str] = "a successful CI run on the host covers the candidate"


def test_a_green_host_run_passes_the_verdict(tmp_path: Path) -> None:
    """A candidate the host has a green run for is reported as green.

    **The arm is the other half of the ones below.** A mechanism that
    reported "red" over every commit would be a mechanism nobody would
    run, and a green report has to be green for a reason.

    **The same fake host, the same commit, and every required context
    successful.** So the difference between this arm and the red one is
    the host's answer and nothing else.

    **The mutation.** Making the mechanism treat a successful required
    context as a failure makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    host = _ScriptedHost({candidate: (200, _check_body(_green_runs()))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert verdict["passed"], f"a green host run was reported as a failure: {verdict}"
    coverage = report["coverage"]
    assert coverage["state"] == "green", f"the coverage is not green: {coverage}"
    assert coverage["checked"] == len(_required_contexts()), (
        f"the coverage checked the wrong number of contexts: {coverage}"
    )
    assert coverage["succeeded"] == coverage["checked"], coverage


def test_a_red_host_run_fails_the_verdict_and_names_the_contexts(
    tmp_path: Path,
) -> None:
    """A candidate the host has a red run for is reported as red, and named.

    **The names are the report's whole value.** A verdict that said only
    "red" would send the reader to the host and ask it again; a verdict
    that names the contexts that failed says which runners failed and
    which shards.

    **The mutation.** Making the mechanism drop the red contexts' names
    makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    contexts = _required_contexts()
    runs = [(name, "completed", "success") for name in contexts]
    runs[0] = (contexts[0], "completed", "failure")
    runs[3] = (contexts[3], "completed", "failure")
    host = _ScriptedHost({candidate: (200, _check_body(runs))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], f"a red host run was reported as a pass: {verdict}"
    coverage = report["coverage"]
    assert coverage["state"] == "red", f"the coverage is not red: {coverage}"
    assert list(coverage["red_contexts"]) == [contexts[0], contexts[3]], (
        f"the red contexts were not named: {coverage}"
    )
    assert contexts[0] in verdict["detail"], (
        f"the verdict does not name the context that failed: {verdict}"
    )


def test_a_commit_the_host_does_not_have_is_never_ran_not_red(
    tmp_path: Path,
) -> None:
    """A commit the host does not have is reported as *never ran*, not as red.

    **This is the state a candidate is in before it is pushed**, so the
    tool has to say it plainly: the tip has never been on the host, so no
    run has ever reported on it. **Saying "red" instead would send the
    reader to look for a broken build that was never started**, and
    saying "cannot tell" would send the reader to look for a network that
    was never asked.

    **The distinction is the host's own answer.** The host answers 422
    for a commit it does not have, and that one status code is the whole
    answer -- the same rule the purge confirmation follows, where 404 is
    the only answer that means gone.

    **The mutation.** Making the mechanism report 422 as "red", or as
    "cannot tell", makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    host = _ScriptedHost({candidate: (422, '{"message":"No commit found for SHA"}')})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], f"a commit the host never had was reported as a pass: {verdict}"
    coverage = report["coverage"]
    assert coverage["state"] == "never_ran", (
        f"a commit the host does not have was not reported as never-ran: {coverage}"
    )
    assert coverage["status_code"] == 422, coverage
    assert "no ci run has ever reported on it" in verdict["detail"].lower(), (
        f"the verdict does not say no run has ever reported on the commit: {verdict}"
    )
    assert not re.search(r"\bred\b", verdict["detail"].lower()), (
        f"the verdict calls a commit that never ran red: {verdict}"
    )


def test_a_commit_the_host_has_and_has_never_run_is_never_ran_not_red(
    tmp_path: Path,
) -> None:
    """A commit the host has, with no run on it, is *never ran* too.

    **This is the second shape of "never ran", and it is the one the
    first measurement missed.** The host answers 200 with an empty list
    of check runs for a commit it has and has never built anything on --
    and a mechanism that read that as "red" would send the reader to look
    for a broken build that was never started.

    **It was measured, not imagined.** On 2026-12-02 the local `main`
    tip was on the host and had **no** run at all, and the first version
    of this mechanism called it red. The arm makes that shape.

    **The mutation.** Making the mechanism read an empty check-run list as
    "red" makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    host = _ScriptedHost({candidate: (200, _check_body([]))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], f"a commit with no run on it was reported as a pass: {verdict}"
    coverage = report["coverage"]
    assert coverage["state"] == "never_ran", (
        f"a commit the host has never run was not reported as never-ran: {coverage}"
    )
    assert coverage["status_code"] == 200, coverage
    assert not re.search(r"\bred\b", verdict["detail"].lower()), (
        f"the verdict calls a commit that never ran red: {verdict}"
    )


def test_a_host_that_cannot_be_asked_is_cannot_tell_not_never_ran(
    tmp_path: Path,
) -> None:
    """A host that cannot be reached is *cannot tell*, and not *never ran*.

    **The two failures are told apart because they send the reader to
    different places.** "Never ran" is a fact about the commit: the host
    said it does not have that SHA. "Cannot tell" is a fact about our
    ability to ask: the host was never asked. A reader who is told
    "never ran" when the real answer is "cannot tell" goes looking for a
    commit that was never pushed when the fault was the network.

    **The mutation.** Making the mechanism report every non-200 answer as
    "never ran" makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    host = _ScriptedHost({candidate: (401, '{"message":"Bad credentials"}')})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], (
        f"a host that could not be asked was reported as a pass: {verdict}"
    )
    coverage = report["coverage"]
    assert coverage["state"] == "cannot_tell", (
        f"a host that could not be asked was not reported as cannot-tell: {coverage}"
    )
    assert "never ran" not in verdict["detail"].lower(), (
        f"a host that could not be asked was reported as never-run: {verdict}"
    )
    assert "could not be asked" in verdict["detail"].lower(), (
        f"the verdict does not say the host could not be asked: {verdict}"
    )


def test_a_required_check_that_has_not_reported_is_not_a_pass(tmp_path: Path) -> None:
    """A required context the host has not reported on is not a green.

    **A check that did not run is not a check that passed.** The host
    reports `skipped` for the contexts a scheduled run does not perform,
    and a required context that has not reported at all is a context the
    host's protection is still waiting for. **Counting either as a pass
    would call a commit green that the host itself would not accept.**

    **The mutation.** Making the mechanism treat a missing required
    context as a pass makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    contexts = _required_contexts()
    runs = [(name, "completed", "success") for name in contexts[:-1]]
    host = _ScriptedHost({candidate: (200, _check_body(runs))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], (
        f"a commit missing a required check was reported as a pass: {verdict}"
    )
    coverage = report["coverage"]
    assert coverage["state"] == "red", f"the coverage is not red: {coverage}"
    assert list(coverage["absent_contexts"]) == [contexts[-1]], coverage


def test_a_skipped_required_check_is_not_a_pass(tmp_path: Path) -> None:
    """A required context the host *skipped* is not a green.

    **The host reports `skipped` for the contexts a scheduled run does
    not perform** -- `evaluation` is scheduled-only and `lint` and the
    shards are not -- so a verdict that counted `skipped` as a pass would
    call a scheduled commit green when the host's protection would not
    accept it.

    **The mutation.** Making the mechanism count `skipped` as `success`
    makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    contexts = _required_contexts()
    runs: list[tuple[str, str, str]] = []
    for name in contexts:
        runs.append((name, "completed", "skipped" if name == contexts[0] else "success"))
    host = _ScriptedHost({candidate: (200, _check_body(runs))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], f"a skipped required check was reported as a pass: {verdict}"
    coverage = report["coverage"]
    assert coverage["state"] == "red", f"the coverage is not red: {coverage}"
    assert list(coverage["red_contexts"]) == [contexts[0]], coverage


def test_the_latest_report_of_a_context_is_the_one_that_counts(
    tmp_path: Path,
) -> None:
    """When the host reports a context twice, the later report is the one.

    **The host accumulates check runs for a commit.** A commit that was
    built twice -- a push and a pull request, or a re-run -- carries two
    reports of the same context, and the later one is the one the host's
    protection reads. So a verdict that took the *first* report would
    call a re-run red when the host calls it green.

    **The order is the host's, and the mechanism does not re-sort it.**

    **The mutation.** Making the mechanism take the first report of each
    name instead of the last makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    contexts = _required_contexts()
    runs: list[tuple[str, str, str]] = []
    for name in contexts:
        runs.append((name, "completed", "failure"))
    for name in contexts:
        runs.append((name, "completed", "success"))
    host = _ScriptedHost({candidate: (200, _check_body(runs))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    coverage = report["coverage"]
    assert coverage["state"] == "green", (
        f"the later report of each context was not the one that counted: {coverage}"
    )


def test_the_required_checks_are_read_from_the_trees_own_reading(
    tmp_path: Path,
) -> None:
    """The contexts judged are the tree's own reading, and not a copy.

    **A second list of the seventeen contexts would drift** from the
    host's protection, and a drifted list judges a commit against
    contexts the host does not wait for -- a verdict that is red for the
    wrong reason, and a verdict nobody trusts. So the list is read from
    ``docs/ci/required-checks-reading.json``, which the tree already
    holds and already watches.

    **The arm checks the reading is used, and not a copy of it.** It
    removes a context from the tree's own reading, and the mechanism must
    stop judging that context.

    **The mutation.** Making the mechanism carry its own list of contexts
    makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture, edit=True)
    candidate = ids["candidate"]
    module = _load_witness_module()

    contexts = _required_contexts()
    assert module.required_contexts(fixture) == tuple(contexts), (
        "the mechanism does not read the tree's own reading of the required checks"
    )

    # **The tree's own reading, with one context removed.** The tree is
    # the fixture, and the mechanism reads the *candidate's checkout* --
    # so the change is **committed**, because a file that is only edited
    # in the working tree is not in the checkout the mechanism reads.
    record_path = fixture / "docs" / "ci" / "required-checks-reading.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["required_contexts"] = [name for name in contexts if name != contexts[0]]
    record_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    _commit(fixture, "The fixture's reading names one context fewer")
    candidate = _git(fixture, "rev-parse", "HEAD").strip()

    runs = [(name, "completed", "success") for name in contexts]
    host = _ScriptedHost({candidate: (200, _check_body(runs))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host)
    finally:
        host.stop()

    coverage = report["coverage"]
    assert coverage["checked"] == len(contexts) - 1, (
        f"the mechanism judged a context the tree's reading no longer names: {coverage}"
    )
    assert contexts[0] not in coverage["red_contexts"], coverage


def test_the_host_is_not_asked_when_the_caller_says_not_to(tmp_path: Path) -> None:
    """The host is not asked when the caller declines the question.

    **The other five verdicts can be made without a network, and a
    caller who only wants those must not be held up by a host that is
    slow or absent.** So the question can be declined, and the verdict
    then says the host was not asked -- which fails, because a publish
    that was not measured is a publish that is not yet good.

    **The mutation.** Making the mechanism ask the host even when the
    caller declined it makes this arm red.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]
    host = _ScriptedHost({candidate: (200, _check_body(_green_runs()))})
    try:
        report = _host_coverage(fixture, tmp_path / "work", candidate, host, "--no-host-coverage")
    finally:
        host.stop()

    assert host.requests == [], (
        f"the host was asked although the caller declined the question: {host.requests}"
    )
    verdict = _verdict(report, COVERAGE_VERDICT)
    assert not verdict["passed"], (
        f"a publish that was not measured against the host was reported as a pass: {verdict}"
    )
    assert "not asked" in verdict["detail"], verdict


# ---------------------------------------------------------------------------
# The template is copied, and the copy is isolated
# ---------------------------------------------------------------------------


def test_a_fixture_arrives_by_copy_and_not_by_a_fresh_build(tmp_path: Path) -> None:
    """The read-only arms' fixture is a copy of the session's template.

    **The property.** A copy of the template and a fresh ``_build_fixture``
    are the *same repository* -- byte-identical trees, identical refs -- so
    no assertion about the fixture's shape can tell them apart. The registry
    is the accounting that can: a fixture handed out by the copy channel is
    in it, and a fixture built fresh is not.

    **The mutation.** Making ``_build_fixture`` build fresh for every caller
    (the old shape) leaves this path out of the registry, and the arm is red.
    """
    fixture = tmp_path / "fixture"
    _build_fixture(fixture)

    assert fixture in fixtures_copied_from_template(), (
        "the fixture was not handed out by the copy channel, so the template "
        "is being rebuilt per test"
    )


def test_a_write_into_one_fixtures_tree_is_invisible_to_another(tmp_path: Path) -> None:
    """A test that edits its fixture cannot reach another test's fixture.

    **The property that makes the copy safe.** The arms share one template,
    so a write that leaked would land in the next test's fixture -- and the
    two arms that edit theirs would corrupt the tree every other arm
    measures. So each fixture is a real copy: a file written, a branch
    created or a commit made in one is invisible to the template and to
    every other fixture.

    **The mutation.** Handing out the template itself instead of a copy
    (``return _template()`` with no ``copytree``) makes this arm red: the
    write lands in the template, and the second fixture -- a copy of the
    same template -- carries it.
    """
    first = tmp_path / "first"
    second = tmp_path / "second"
    _build_fixture(first)
    _build_fixture(second)

    # A file written into the first fixture's tree.
    (first / "docs" / "acceptance" / "leaked.md").write_text("leaked\n", encoding="utf-8")
    assert not (second / "docs" / "acceptance" / "leaked.md").exists(), (
        "a file written into one fixture's tree reached another fixture's tree"
    )

    # A branch created in the first fixture.
    _git(first, "branch", "leaked-branch")
    first_branches = set(
        _git(first, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()
    )
    second_branches = set(
        _git(second, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()
    )
    assert "refs/heads/leaked-branch" in first_branches, "the branch was not created"
    assert "refs/heads/leaked-branch" not in second_branches, (
        "a branch created in one fixture reached another fixture's tree"
    )

    # **A file the template already holds, rewritten.** A new file, a new
    # branch and a commit are all written by git as write-then-rename, so a
    # copy made of hard links survives every one of them: the link is the
    # same inode under two names, but the write replaces the name rather
    # than the bytes. What a hard link cannot survive is an **edit of a file
    # both paths already name** -- so that is what this arm asks for. The
    # same lesson is in `tests/test_cli_workspace_refusals.py`, whose
    # isolation witness edits its template's store for this reason.
    held = first / "README.md"
    original = held.read_text(encoding="utf-8")
    held.write_text(original + "a line the first fixture wrote\n", encoding="utf-8")
    assert (second / "README.md").read_text(encoding="utf-8") == original, (
        "an edit of a file the template already held reached another fixture's "
        "tree; the copies share bytes rather than being copies"
    )

    # A commit made in the first fixture.
    _commit(first, "A commit in the first fixture only")
    first_head = _git(first, "rev-parse", "HEAD").strip()
    second_head = _git(second, "rev-parse", "HEAD").strip()
    assert first_head != second_head, "a commit made in one fixture reached another fixture's tree"


# ---------------------------------------------------------------------------
# The measured report, built once and handed out per arm
# ---------------------------------------------------------------------------


def test_the_measured_report_is_built_once_and_handed_out_per_arm(
    tmp_path: Path,
) -> None:
    """The measurement is built once, and every arm gets a copy of it.

    **Why this arm exists.** Three arms read the *same* measurement of the
    *same* fixture -- the exposure of the four sets, the dangling
    citations, and what the publish replaces -- and each one asking the
    tool again pays about 2.8 seconds, of which the checkout builds are
    about 2.0, to read the same report. So the report is measured once
    and handed out, and this arm holds the accounting: one build, and at
    least the two hands the arms make.

    **The mutation.** Handing every arm a fresh build makes this arm red:
    the build count rises past one.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]

    first = _report_measured(fixture, tmp_path / "work", candidate)
    second = _report_measured(fixture, tmp_path / "work2", candidate)

    assert first == second, (
        "the same measurement handed out twice differs: the channel is not "
        "handing out one measurement"
    )

    assert _BASETEMP is not None, "the base temp directory was not recorded"
    key = f"{_BASETEMP}:{candidate}"
    accounting = measured_reports()[key]
    assert accounting["builds"] == 1, (
        f"the measurement was built {accounting['builds']} times; the channel "
        "measures once and hands out"
    )
    assert accounting["handouts"] >= 2, (
        f"the measurement was handed out {accounting['handouts']} times; the "
        "arms share one measurement"
    )


def test_a_mutation_of_one_arm_report_reaches_no_other_arm(
    tmp_path: Path,
) -> None:
    """What one arm writes into its report stays in that arm's report.

    **The handed-out report is a copy, not the memo.** An arm that rewrote
    its report -- a reader's notebook, a patched value, anything -- must
    not reach the memo the next arm is handed from, or the next arm
    would read the mutation as the measurement.

    **The mutation.** Handing out the memo itself makes this arm red: the
    mutation reaches the next handout.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    candidate = ids["candidate"]

    first = _report_measured(fixture, tmp_path / "work", candidate)
    first["today_exposure"]["strict_runs"] = 999

    second = _report_measured(fixture, tmp_path / "work2", candidate)
    assert second["today_exposure"]["strict_runs"] != 999, (
        "a value one arm wrote into its report reached the next arm's; "
        "the handed-out report is the memo, not a copy of it"
    )
    assert second["today_exposure"]["strict_runs"] >= 1, (
        "the second handout is not the measurement: the channel handed out a mutated report"
    )

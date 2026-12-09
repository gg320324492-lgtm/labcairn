"""Scaffolding smoke tests — LC-P1-01 T02.

These prove the *scaffolding* works: the interpreter is the pinned one, the package
imports, and the packaging configuration says what it is supposed to say. They are
not product tests; there is no product code yet.

Deliberately at the repository root rather than under ``tests/``: ``tests/`` is
owned by a later task in LC-P1-01, and this file is the proof that the test
scaffolding itself is runnable. It should be folded into ``tests/`` once that
directory has an owner.

Note the division of labour with ``tests/test_no_reference_leakage.py`` (T05): that
file asserts the **built artifact** — real wheel and sdist member lists. Nothing
here inspects a build output, precisely so the two cannot disagree about what
"packaged" means.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import tomllib
import types
from pathlib import Path
from typing import Any

import pytest
from deadline_support import bounded_git, bounded_run

import labcairn
import labcairn.core


def test_interpreter_is_the_pinned_312() -> None:
    """Guards docs/plans §4.1: the system Python is 3.10 and must never be used.

    A bare ``python -m pytest`` on this machine silently runs 3.10 and fails later,
    on PEP-695 syntax, somewhere confusing. This fails immediately and says so.
    """
    assert sys.version_info[:2] == (3, 12), f"expected Python 3.12, running {sys.version}"


def test_package_and_core_subpackage_import() -> None:
    """The LC-P1-01 amendment C-7 contract, checked in-tree.

    ``labcairn.core`` is the subpackage whose absence from the wheel was the
    reproduced setuptools failure. Importing it here proves the package tree is
    correct; T05 proves the wheel ships it.
    """
    assert labcairn.__version__ == "0.1.0"
    assert labcairn.core is not None
    assert labcairn.core.__name__ == "labcairn.core"


def test_core_resolves_inside_the_source_tree(repo_root: Path) -> None:
    """A stale copy installed elsewhere must not shadow the working tree.

    ``uv sync`` installs this project in editable mode, so ``labcairn.core.__file__``
    must sit under ``<repo_root>/src/``. If it does not, something installed a
    non-editable copy and every later test would be exercising the wrong files.
    """
    core_file = Path(labcairn.core.__file__).resolve()
    assert core_file.is_relative_to(repo_root / "src" / "labcairn"), (
        f"labcairn.core resolved to {core_file}, outside {repo_root / 'src' / 'labcairn'}"
    )


def test_build_backend_is_hatchling_with_a_recursive_package_root(repo_root: Path) -> None:
    """Config-level guard for LC-P1-01 amendment C-2.

    Reads ``pyproject.toml`` and asserts the two things that, if someone changes
    them, silently produce a wheel missing every subpackage:

    1. the backend is Hatchling, and
    2. ``[tool.hatch.build.targets.wheel] packages`` is exactly ``["src/labcairn"]``.

    A reader who takes this as a setuptools leaf-package list gets a wheel with no
    ``labcairn.core``, and the build still reports success. This is not the same
    check as T05's member-list assertion — this one fires at review time, before
    anyone builds.
    """
    pyproject: dict[str, Any] = tomllib.loads(
        (repo_root / "pyproject.toml").read_text(encoding="utf-8")
    )

    build_system = pyproject["build-system"]
    assert build_system["build-backend"] == "hatchling.build", (
        f"build backend must stay Hatchling, found {build_system['build-backend']!r}"
    )
    assert build_system["requires"] == ["hatchling"], (
        f"build-system.requires must stay ['hatchling'], found {build_system['requires']!r}"
    )

    packages = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"]
    assert packages == ["src/labcairn"], (
        f"wheel packages must stay the recursive root ['src/labcairn'], found {packages!r}"
    )

    # C-2: no MANIFEST.in. It is a setuptools mechanism; under Hatchling it would be
    # silently inert, and its presence would imply exclusions that are not happening.
    assert not (repo_root / "MANIFEST.in").exists(), (
        "MANIFEST.in must not exist under the Hatchling backend (amendment C-2)"
    )


# --------------------------------------------------------------------------- #
# the witness ledger
# --------------------------------------------------------------------------- #
#
# The tool `CLAUDE.md` asks for after every merge, and the reason it needs a
# witness of its own: it finds witnesses by matching the *shape* of a test's
# name in the source, and a shape that stopped matching would report
# "LOST -- none" over a tree that had lost one -- which is the green report,
# and the green report is the one nobody questions.

LEDGER = Path(__file__).resolve().parent.parent / "scripts" / "witness_ledger.py"

#: A test file with one top-level function and one method in a class, because
#: both shapes are what the tool has to see.
LEDGER_BEFORE = """
def test_a_witness_that_is_here() -> None:
    assert True


class TestAClass:
    def test_a_method_witness(self) -> None:
        assert True
"""

#: The same file with the top-level function gone -- a composition that kept
#: the file and lost the witness in it.
LEDGER_AFTER = """
class TestAClass:
    def test_a_method_witness(self) -> None:
        assert True
"""

#: The same file with one more witness in it and none taken away -- what an
#: ordinary change looks like, and what the tool must not report.
LEDGER_KEPT = """
def test_a_witness_that_is_here() -> None:
    assert True


class TestAClass:
    def test_a_method_witness(self) -> None:
        assert True


def test_a_new_witness() -> None:
    assert True
"""


def _git(repo: Path, *args: str) -> str:
    """A git command in ``repo``, with an identity that is not the machine's."""
    finished = bounded_git(
        [
            "git",
            "-c",
            "user.email=ledger@example.invalid",
            "-c",
            "user.name=The Ledger",
            *args,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert finished.returncode == 0, f"git {' '.join(args)} failed: {finished.stderr}"
    return finished.stdout


def _ledger_repo(tmp_path: Path, second: str) -> tuple[Path, str, str]:
    """A repository with two revisions, the second holding ``second``."""
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    _git(repo, "init")
    (repo / "tests" / "test_a_file.py").write_text(LEDGER_BEFORE, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "the witnesses are here")
    before = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "tests" / "test_a_file.py").write_text(second, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "the second revision")
    return repo, before, _git(repo, "rev-parse", "HEAD").strip()


def _run_the_ledger(repo: Path, before: str, after: str) -> subprocess.CompletedProcess[str]:
    """The tool, run over two revisions of ``repo``."""
    return bounded_run(
        [sys.executable, str(LEDGER), before, after, str(repo)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def test_the_witness_ledger_names_a_witness_a_composition_lost(tmp_path: Path) -> None:
    """A tree that lost a witness is reported as one, by name."""
    repo, before, after = _ledger_repo(tmp_path, LEDGER_AFTER)

    finished = _run_the_ledger(repo, before, after)

    assert finished.returncode == 1, (
        "the ledger exited zero over a tree that lost a witness, which is the "
        "green report nobody questions:\n" + finished.stdout
    )
    assert "LOST" in finished.stdout, finished.stdout
    assert "test_a_witness_that_is_here" in finished.stdout, (
        "the ledger did not name the witness that was lost:\n" + finished.stdout
    )


def test_the_witness_ledger_leaves_a_method_witness_alone(tmp_path: Path) -> None:
    """A witness inside a class is a witness, and its loss is named too."""
    repo, before, after = _ledger_repo(tmp_path, "def test_something_else() -> None:\n    pass\n")

    finished = _run_the_ledger(repo, before, after)

    assert finished.returncode == 1, finished.stdout
    assert "test_a_method_witness" in finished.stdout, (
        "the ledger did not name the witness inside the class that was lost:\n" + finished.stdout
    )


def test_the_witness_ledger_reports_nothing_lost_when_nothing_was(tmp_path: Path) -> None:
    """A tree that kept every witness is reported as one, and exits zero."""
    repo, before, after = _ledger_repo(tmp_path, LEDGER_KEPT)

    finished = _run_the_ledger(repo, before, after)

    assert finished.returncode == 0, finished.stdout
    assert "LOST -- none" in finished.stdout, finished.stdout
    assert "test_a_new_witness" in finished.stdout, (
        "the ledger did not name the witness that was added, so the report is "
        "not telling the whole story:\n" + finished.stdout
    )


#: The same file with the witness **renamed** -- the same witness, holding a
#: different property, so its name says so. The batch that closed the
#: dangling-source gap renamed the witness that asserted an attestation
#: succeeded over a source the ledger no longer held, into the one that
#: asserts the refusal.
LEDGER_RENAMED = """
def test_a_witness_that_is_here_under_its_new_name() -> None:
    assert True


class TestAClass:
    def test_a_method_witness(self) -> None:
        assert True
"""


def test_the_witness_ledger_says_a_rename_is_not_a_loss(tmp_path: Path) -> None:
    """A renamed witness is named as a replacement, and the report says so.

    **Why this exists.** The ledger reported the deliberate rename as a lost
    witness — a false alarm in the tool ``CLAUDE.md`` asks for after every
    merge. **A report that cries loss over a rename teaches a reader to skim
    past the one that matters**, and this is the tool that stands between a
    silent loss and a reader who would otherwise notice.

    **What it asserts, and what it does not.** The pairing is *reported*,
    with both names and the file they share, so a reader sees what the tool
    noticed and judges it. The tool does not decide a rename happened, and
    **the exit code is unchanged**: a name that stopped existing is still a
    name that stopped existing, so the tool must not go quiet because a
    plausible pairing happened to exist.
    """
    repo, before, after = _ledger_repo(tmp_path, LEDGER_RENAMED)

    finished = _run_the_ledger(repo, before, after)

    assert finished.returncode == 1, (
        "the ledger exited zero over a tree where a witness's name stopped "
        "existing, which is the green report nobody questions:\n" + finished.stdout
    )
    assert "test_a_witness_that_is_here" in finished.stdout, finished.stdout
    assert "replaced in the same file" in finished.stdout, (
        "the ledger did not say that the lost name was replaced in the same "
        "file, so the report reads as a plain loss:\n" + finished.stdout
    )
    assert "test_a_witness_that_is_here_under_its_new_name" in finished.stdout, (
        "the ledger did not name the witness that stands in the lost one's "
        "place, so a reader cannot check the pairing:\n" + finished.stdout
    )
    assert "A rename is not a loss" in finished.stdout, (
        "the ledger did not say what the pairing means:\n" + finished.stdout
    )


#: Two files that each define a witness **with the same name** — a mirrored
#: witness, which this project writes on purpose (the comment path's door
#: mirrors the revision path's seven witnesses name for name). A collector
#: keyed by name alone lets one file's entry overwrite the other's, and then a
#: loss in either file is invisible.
LEDGER_SAME_NAME = "def test_the_same_name() -> None:\n    assert True\n"


def test_a_shared_name_does_not_hide_a_lost_witness(tmp_path: Path) -> None:
    """**The name is not the identity; the file and the name together are.**

    Measured 2026-11-03, on real work: a merge added seven witnesses whose
    names already existed in a sibling file, and the ledger printed
    ``ADDED -- none`` with both totals unchanged — the additions were
    overwritten in its dictionary. The same collision hides a **loss**, which
    is the failure this tool exists for: delete the copy in one file, and the
    other file's identical name keeps ``LOST -- none`` printing over a tree
    that lost a witness.
    """
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    _git(repo, "init")
    (repo / "tests" / "test_a.py").write_text(LEDGER_SAME_NAME, encoding="utf-8")
    (repo / "tests" / "test_b.py").write_text(LEDGER_SAME_NAME, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "two files, one name")
    before = _git(repo, "rev-parse", "HEAD").strip()

    (repo / "tests" / "test_b.py").write_text("", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "one copy gone")
    after = _git(repo, "rev-parse", "HEAD").strip()

    finished = _run_the_ledger(repo, before, after)

    assert finished.returncode == 1, (
        "the ledger exited zero over a tree that lost one of two identically "
        "named witnesses:\n" + finished.stdout
    )
    assert "test_the_same_name" in finished.stdout, (
        "the ledger did not name the lost witness:\n" + finished.stdout
    )
    assert "test_b.py" in finished.stdout, (
        "the report did not say which file lost it, so a reader cannot tell "
        "the copy that went from the copy that stayed:\n" + finished.stdout
    )


# --------------------------------------------------------------------------- #
# the publish gate ledger
# --------------------------------------------------------------------------- #
#
# The incident record's section 5 says what a publish must have run, and the
# 2026-12-01 publish ran none of it. ``scripts/publish_gate_ledger.py`` is the
# check that asks, of one action's record, which of those demands it ran.
# These are its witnesses: each one fails when the property it holds is
# broken, and each one is checked by mutation rather than by reading.

LEDGER_TOOL = Path(__file__).resolve().parent.parent / "scripts" / "publish_gate_ledger.py"

#: A demand source trimmed to what the tool reads: section 5, five remedies.
#: The demands' wording is the incident record's own, so a reader can check
#: the anchor against the file it names. The fifth remedy is this stub
#: tree's own -- the tree the tool lives in does not carry it, so it is the
#: discriminator between the two.
GATE_RECORD_SRC = """\
# the incident record, trimmed

somewhere else in the record

## 5. What would have caught it

**The tree's own witnesses, run against the tree that would be published.**
Not against the candidate and not against the working tree.

**The witness ledger, run across the rewrite.**
It is the tree's own tool, and it names the witnesses that went.

**A CI run on the tip that would be pushed.**
The run has to happen before that window.

**A pick that is checked for what it carries.**
A cherry-pick that overwrites a file is a revert wearing a message.

**A rehearsal of the publish in a scratch clone, argued to the end.**
This remedy is this stub tree's own; the tree the tool lives in does not
carry it, so it is the discriminator between the two.

## 6. What the tree's own rules already said
"""

#: A publish tool trimmed to what the tool reads: judge() and the two helpers
#: whose returns are verdicts. The verdict names are the tree's own shape.
GATE_MEASURE_SRC = """\
def judge(candidate_exposure, published_exposure, alone_exposure, dangling,
          witnesses=None, coverage=None):
    verdicts = []
    verdicts.append(("the candidate's own history carries no name", True, "strict 0"))
    verdicts.append(_judge_witnesses(witnesses))
    verdicts.append(_judge_coverage(coverage))
    return verdicts


def _judge_witnesses(witnesses):
    return ("the tree's own witnesses pass on the tree that would be published",
            True, "0 red")


def _judge_coverage(coverage):
    return ("a successful CI run on the host covers the candidate", True, "17 of 17")
"""


def _gate_tree(tmp_path: Path) -> Path:
    """A tree holding a demand source and a publish tool, nothing else."""
    tree = tmp_path / "tree"
    (tree / "docs" / "acceptance").mkdir(parents=True)
    (tree / "scripts").mkdir(parents=True)
    (
        tree / "docs" / "acceptance" / "the-published-history-carried-three-defects-2026-12-01.md"
    ).write_text(GATE_RECORD_SRC, encoding="utf-8")
    (tree / "scripts" / "verify_publish.py").write_text(GATE_MEASURE_SRC, encoding="utf-8")
    return tree


def _gate_record(candidate: bool, verdicts: list[tuple[str, bool, str]]) -> Path:
    """The action's record: what verify_publish.py --json wrote.

    **The verdicts are dicts, not tuples.** ``--json`` emits ``as_dict()``, whose
    verdicts are ``{"name", "passed", "detail"}``; a record built out of tuples
    is a shape the real tool never writes, and a check that only sees the
    fixture's shape is a check that would break over the real record.

    **A verdict is a name, a boolean and a detail.** The boolean is
    ``passed``, so the list is of triples whose second item is a bool -- and
    saying so is what keeps ``mypy --strict`` quiet about it.
    """
    record: dict[str, Any] = {
        "verdicts": [
            {"name": name, "passed": passed, "detail": detail} for name, passed, detail in verdicts
        ]
    }
    if candidate:
        record["candidate"] = {"tip": "candidate", "commits": 1}
    # **The directory is the environment's, not this machine's.** A
    # hard-coded path is a path that exists on one machine and not on the
    # next: the record went to `E:/labcairn-local/tmp`, which a CI runner
    # does not have, and the arm failed there with a file-not-found
    # rather than with the property it guards. **A witness that fails for
    # a reason of the machine is not a witness.** The tree's own rule puts
    # the temporary directory outside the repository, and the environment
    # already points it there.
    path = Path(tempfile.mkdtemp(prefix="labcairn-gate-record-")) / "gate-record.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def _run_the_gate_ledger(record: Path, tree: Path) -> subprocess.CompletedProcess[str]:
    """The tool, over one action's record in one named tree."""
    return bounded_run(
        [sys.executable, str(LEDGER_TOOL), "--record", str(record), "--tree", str(tree)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def test_the_gate_ledger_reads_the_demands_from_the_named_tree(tmp_path: Path) -> None:
    """The demands come from the tree it is named about, not from the tool's own.

    **This is the 2026-12-02 defect.** A tool that measures the tree it lives
    in reports the demands of the wrong tree, and every number it prints stays
    green while it does. So the tree is passed in, and a tree without the
    demand source is a CANNOT MEASURE, not a demand list of zero.
    """
    tree = _gate_tree(tmp_path)
    record = _gate_record(True, [("a verdict", True, "")])
    finished = _run_the_gate_ledger(record, tree)

    assert finished.returncode == 1, (
        "a record that ran no demand's verdict must be reported as one:\n" + finished.stdout
    )
    assert "CANNOT MEASURE" not in finished.stdout, (
        "the named tree carries the demand source; the tool refused to measure "
        "a tree it was given:\n" + finished.stdout
    )
    assert (
        "The tree's own witnesses, run against the tree that would be published." in finished.stdout
    ), "the demand was not read out of the named tree's record:\n" + finished.stdout
    assert "A rehearsal of the publish in a scratch clone, argued to the end." in finished.stdout, (
        "the demands read were not the named tree's: a tool that measures the "
        "tree it lives in would report this stub's fifth remedy as absent:\n" + finished.stdout
    )


def test_the_gate_ledger_reports_a_demand_nothing_measures(tmp_path: Path) -> None:
    """A demand with no measuring verdict is a finding, not a covered gate.

    **The tree's own rule is that a property stated and not watched is not
    held.** A demand the publish tool has no verdict for is a rule the tree
    believes it holds and does not, and the tool must say so rather than count
    it as run.
    """
    tree = _gate_tree(tmp_path)
    record = _gate_record(True, [("a verdict", True, "")])
    finished = _run_the_gate_ledger(record, tree)

    assert "A pick that is checked for what it carries." in finished.stdout, (
        "the demand was not read:\n" + finished.stdout
    )
    assert "no verdict in scripts/verify_publish.py measures this demand" in finished.stdout, (
        "a demand nothing measures was reported as covered, which is the green "
        "report nobody questions:\n" + finished.stdout
    )


def test_the_gate_ledger_says_when_the_action_ran_a_demand(tmp_path: Path) -> None:
    """A record carrying the measuring verdict's evidence is a ran gate.

    **The discriminator is the record, not the reader.** The action's own
    record is what verify_publish.py --json wrote, and the verdict name it
    must carry is the tree's own -- read out of the tool, so a rename in the
    tool turns a ran gate into a loud uncovered one.
    """
    tree = _gate_tree(tmp_path)
    record = _gate_record(
        True,
        [
            ("the candidate's own history carries no name", True, "strict 0"),
            (
                "the tree's own witnesses pass on the tree that would be published",
                True,
                "0 red",
            ),
            ("a successful CI run on the host covers the candidate", True, "17 of 17"),
        ],
    )
    finished = _run_the_gate_ledger(record, tree)

    assert finished.returncode == 1, (
        "the pick demand is uncovered in this stub tree, so the run must be "
        "red:\n" + finished.stdout
    )
    assert (
        "[ran] The tree's own witnesses, run against the tree that would be published."
        in finished.stdout
    ), "a demand whose verdict the record carries was not reported as run:\n" + finished.stdout
    assert "the-published-history-carried-three-defects-2026-12-01.md:7" in finished.stdout, (
        "the demand was not reported with the anchor it is read from, so a "
        "reader cannot check the source:\n" + finished.stdout
    )


def test_the_gate_ledger_refuses_a_record_that_is_not_a_publish(tmp_path: Path) -> None:
    """An action that publishes nothing owes the tree no gate.

    **The boundary is in the tool, not in the reader's discipline.** A
    documentation edit produces no candidate, and a check that turns red on
    every commit that is not a publish is a check nobody reads -- the tree's
    own rule about a check that is always red.
    """
    tree = _gate_tree(tmp_path)
    record = _gate_record(False, [])
    finished = _run_the_gate_ledger(record, tree)

    assert finished.returncode == 0, (
        "an action that publishes nothing must not be reported as a failed "
        "publish:\n" + finished.stdout
    )
    assert "NOT A PUBLISH" in finished.stdout, (
        "the tool did not say why it declined to judge:\n" + finished.stdout
    )


# --------------------------------------------------------------------------- #
# the CI watcher
# --------------------------------------------------------------------------- #
#
# `CLAUDE.md` now asks a session that has pushed to start this watcher instead
# of ending its turn to wait: the app's monitor fires only on failure,
# conflict or review comment, so a run that *passes* notifies nobody and a
# session "waiting for the CI" waits for a message that is never sent. The
# rule leans on the script's contract, so the contract has a witness here --
# and the two properties are the two ways a watcher can lie: settle while the
# run is still going, or call a run green that was not.

WATCHER = Path(__file__).resolve().parent.parent / "scripts" / "watch_ci.py"


def _load_watcher() -> Any:
    """`scripts/watch_ci.py`, loaded the way the tool runs."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("watch_ci_for_test", WATCHER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _scripted_polls(
    monkeypatch: pytest.MonkeyPatch,
    module: Any,
    polls: list[list[dict[str, str]]],
) -> None:
    """Feed the watcher scripted `gh` answers, and make its clock not wait.

    **The clock is replaced, not shortened.** `--interval` would still put the
    test's wall time in the tool's hands; a clock that never sleeps means one
    scripted poll is one iteration, and the assertion is about the watcher's
    decision rather than about timing.
    """
    remaining = list(polls)

    def _next_checks(pr: int, repo: str | None) -> list[dict[str, str]]:
        del pr, repo
        return remaining.pop(0)

    monkeypatch.setattr(module, "_checks", _next_checks)
    monkeypatch.setattr(
        module, "time", types.SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda _s: None)
    )
    monkeypatch.setattr(sys, "argv", ["watch_ci.py", "255"])


def test_the_ci_watcher_settles_only_when_nothing_is_pending(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pending check keeps the watcher going; the settled line comes last.

    **What makes this red:** a watcher that settles on the first answer it
    reads. A run's first poll is usually a handful of pending checks, and a
    script that called that "settled" would report the gate as finished while
    most of it had not started.
    """
    module = _load_watcher()
    _scripted_polls(
        monkeypatch,
        module,
        [
            [{"bucket": "pending"}, {"bucket": "pass"}],
            [{"bucket": "pass"}, {"bucket": "pass"}, {"bucket": "skipping"}],
        ],
    )

    assert module.main() == 0, "a settled run with nothing failing is a green result"
    out = capsys.readouterr().out
    assert "1 pending, 1 pass" in out, "the first poll's tally is reported:\n" + out
    assert "settled: 2 pass, 0 fail, 1 skipping" in out, (
        "the settled line is the last thing the watcher says, and it says the final counts:\n" + out
    )


def test_the_ci_watcher_exits_nonzero_when_a_check_failed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failed check is the watcher's own non-zero exit, not a line to notice.

    **What makes this red:** exiting 0 over a failing run. The exit code is
    what a background watcher delivers, so a green exit over a red run is a
    gate reported as passed -- the failure this tool exists to end, told the
    other way round.
    """
    module = _load_watcher()
    _scripted_polls(
        monkeypatch,
        module,
        [[{"bucket": "pass"}, {"bucket": "fail"}, {"bucket": "cancel"}]],
    )

    assert module.main() == 1, "a settled run with a failure is a red result"
    assert "settled: 1 pass, 1 fail" in capsys.readouterr().out


def test_the_ci_watcher_counts_a_check_by_its_state_when_the_bucket_is_absent() -> None:
    """A check whose bucket is missing is counted by its state, not dropped.

    **What makes this red:** a tally that silently ignores the check. `gh`'s
    JSON shape is not this tree's to pin; a field that moves would drop a
    pending check from the count, and the watcher would settle early over a
    run that still had work in it.

    **An unknown state counts as pending, not as pass.** The two mistakes are
    not symmetric: settling early reports a gate as finished while it runs,
    which is the failure this tool exists to end; waiting one poll longer
    costs a minute. The table's default is the safe direction on purpose.
    """
    module = _load_watcher()
    tally = module._tally(
        [
            {"bucket": "pass"},
            {"state": "FAILURE"},
            {"state": "SUCCESS"},
            {"state": "PENDING"},
            {},
        ]
    )
    assert tally == {"pending": 2, "pass": 2, "fail": 1, "skipping": 0, "cancel": 0}, (
        "a check with no bucket falls back to its state, and a state the table "
        "does not know counts as pending rather than vanishing or passing"
    )

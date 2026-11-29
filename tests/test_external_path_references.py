"""The external-path ledger, watched.

**The property.** Four things, and all four are about this tree:

* every path under ``E:/labcairn-local`` that a tracked file names is in
  the ledger, so a record that starts naming a new external path is a
  path the ledger has to answer for;
* a path the ledger says is gone is **never named bare** — the paragraph
  that names it carries the wording the ledger requires, so a reader is
  never left with a path that is not there and no word that says so;
* a path that was renamed is named together with the path that replaced
  it, so a reader is never left with the old name alone;
* a path **the project's own conventions create** is not judged by the
  disk at all, so a session that follows ``CLAUDE.md`` exactly does not
  turn the tree red.

**Why the fourth one is here.** On 2026-11-29 the pilot round was
replayed on the tree as it stands, and one run came back red for a
reason nobody planned: ``MPLCONFIGDIR=E:/labcairn-local/tmp/mpl``.
That is the path ``CLAUDE.md`` tells every session to use — *"is pinned
under the temp directory"* — and pointing it there **creates the
directory**, while the ledger said the path was absent. So a session
that did exactly what the tree's own instructions say turned the tree
red. The same trap had bitten a session before.

The fix is not to record the path as present — that would make the
dated records that say it is gone false. The fix is the **presence
axis**: every entry says whether the disk is a witness for it. A
``by-disk`` path is judged by the disk; a ``by-construction`` path is
made by its own creator on every run, so **neither state is a defect**;
a ``by-choice`` path comes into being only if a session picks it; a
``not-applicable`` entry is a shape rather than an address.

**What runs where, and why this file is honest about it.** The first
three properties above need only the tree, so they run on a runner. The
fourth check — whether the packs are actually where the ledger says they
are — needs a machine that has the packs, so it is **skipped where the
root is not there**, and it says so in the skip reason rather than
passing quietly. The reading is
[`docs/ci/external-path-reading.md`](../docs/ci/external-path-reading.md);
the ledger is [`docs/ci/external-paths.json`](../docs/ci/external-paths.json);
the rule is [`docs/ci/external-path-presence.md`](../docs/ci/external-path-presence.md);
the tool that reads both is `scripts/check_external_paths.py`.

**The guard of the guard.** The checks above are machinery, and machinery
that nothing watches can be neutered while the tree stays green. So one
test here breaks the ledger on purpose and insists the checks notice.
"""

from __future__ import annotations

import copy
import importlib.util
import sys
import unittest.mock
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

#: The tool the witness reads. It lives under ``scripts/`` because it is
#: also the development machine's entry point, and the witness loads it
#: the way the tool runs it — the house pattern, the same one
#: ``test_ci_shard_coverage.py`` uses for ``scripts/outsider_path.py``.
_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_external_paths.py"

#: Where the packs live. A runner does not have this root; a development
#: machine does.
_PACK_ROOT = Path("E:/labcairn-local")

#: The paths the project's own conventions create, and the creator that
#: makes each one. **This is the trap, written down.**
#:
#: ``tmp/mpl`` is the one the pilot round fell into: it is the
#: ``MPLCONFIGDIR`` that ``CLAUDE.md`` pins under the temp directory, and
#: matplotlib makes the directory when it is imported. The others are
#: the same kind of path — the shell supervisor's log directory, the
#: shell witness's scratch default, the product's own matplotlib
#: configuration directory, the outsider path, the browser cache, and
#: the shell scripts' scratch root.
#:
#: The list is pinned rather than derived, because a derived list would
#: change with the ledger and watch nothing: the point is that **these
#: paths, and only these, are the ones the tree's own instructions
#: create**.
_CONVENTION_PATHS: dict[str, str] = {
    "E:/labcairn-local/outsider": "scripts/outsider_path.py",
    "E:/labcairn-local/shell-logs": "shell/src/service-supervisor.mjs",
    "E:/labcairn-local/shell-logs/service.log": "shell/src/service-supervisor.mjs",
    "E:/labcairn-local/shell-scratch": "shell/scripts/rehearse-loop.mjs",
    "E:/labcairn-local/shell-test-tmp": "shell/test/drain-witness.test.mjs",
    "E:/labcairn-local/tmp/labcairn-matplotlib": "conftest.py",
    "E:/labcairn-local/tmp/labcairn-ms-playwright": "tests/workbench_serve_support.py",
    "E:/labcairn-local/tmp/lc-p305-shell": "shell/scripts/lib/shell-paths.mjs",
    "E:/labcairn-local/tmp/mpl": "CLAUDE.md",
}


def _tool() -> ModuleType:
    """The checker, loaded the way the command line loads it."""
    spec = importlib.util.spec_from_file_location("check_external_paths_for_witness", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _ledger_path(repo_root: Path) -> Path:
    """The ledger, next to the repository it describes."""
    return repo_root / "docs" / "ci" / "external-paths.json"


def _load(repo_root: Path) -> tuple[Any, dict[str, Any], list[str]]:
    """The tool, the ledger, and the tracked files."""
    tool = _tool()
    ledger = tool.load_ledger(_ledger_path(repo_root))
    files = tool.tracked_files(repo_root)
    return tool, ledger, files


def test_the_ledger_is_well_formed(repo_root: Path) -> None:
    """The ledger says what it is, in the vocabulary the tool reads.

    A ledger whose shape has drifted is a ledger whose entries are read
    as defaults rather than as judgements, and the defaults are not
    what anybody decided.
    """
    tool, ledger, _files = _load(repo_root)
    problems = tool.well_formed_problems(ledger)
    assert not problems, problems


def test_every_path_a_record_names_is_in_the_ledger(repo_root: Path) -> None:
    """No tracked file names an external path the ledger does not answer for.

    This is the rule that keeps the ledger a ledger rather than a
    snapshot taken on one day. A record that names a new pack, a new
    scratch root or a new file inside a pack has to be declared, or the
    ledger stops describing what the repository says.
    """
    tool, ledger, files = _load(repo_root)
    problems = tool.coverage_problems(ledger, repo_root, files)
    assert not problems, problems


def test_a_path_that_is_gone_is_never_named_bare(repo_root: Path) -> None:
    """A record that names a path that is not there has to say so.

    A rename is not a defect; a bare pointer to the old name is. The
    wording the record carries is the ledger's, so the check is on the
    record rather than on a keyword list: the paragraph that names a
    gone path has to carry the phrase the ledger names for that path.
    """
    tool, ledger, files = _load(repo_root)
    problems = tool.announcement_problems(ledger, repo_root, files)
    assert not problems, problems


def test_a_rename_names_where_the_path_went(repo_root: Path) -> None:
    """The record that names the old address names the new one too.

    Otherwise the reader is left with the old name alone, which is the
    situation the rename was supposed to end.
    """
    tool, ledger, files = _load(repo_root)
    problems = tool.rename_problems(ledger, repo_root, files)
    assert not problems, problems


def test_the_paths_are_where_the_ledger_says(repo_root: Path) -> None:
    """The half that needs the packs, and says so when it cannot run.

    Whether ``E:/labcairn-local/...`` is on disk is a question about a
    machine. A runner has no pack root, so the check is skipped there —
    **skipped, not passed**: a runner cannot be the witness for it, and
    saying otherwise would be a witness that never ran.
    """
    tool, ledger, _files = _load(repo_root)
    if not _PACK_ROOT.exists():
        pytest.skip(
            f"{_PACK_ROOT} is not on this machine; the packs half of the "
            "external-path check cannot run here (it runs on a development "
            "machine: python scripts/check_external_paths.py)"
        )
    problems = tool.existence_problems(ledger)
    assert not problems, problems


def test_a_path_the_conventions_create_is_not_judged_by_the_disk(repo_root: Path) -> None:
    """The trap, pinned.

    A path the project's own conventions create is **present by
    construction**: a documented command makes it on every run, so it is
    there or not depending on whether the run has happened yet, and
    **neither state is a defect**. The ledger says so on the presence
    axis, and the existence check reads that axis rather than the disk.

    Without this, the tree turns red for doing what the tree's own
    instructions say — which is what happened to the pilot round's
    ``MPLCONFIGDIR=E:/labcairn-local/tmp/mpl``.

    **The expectation is not the same question, and this test does not
    conflate them.** ``expectation`` is the *record's* claim about the
    path — ``shell-logs`` is offered to a reader and is expected to be
    there; ``tmp/mpl`` is a scratch directory a dated record reports as
    gone. ``presence`` is whether the *disk* may be used as the
    evidence. So a convention path can carry either expectation, and
    what it must not carry is ``by-disk``.
    """
    tool, ledger, _files = _load(repo_root)
    entries = {str(entry.get("path", "")): entry for entry in tool.ledger_entries(ledger)}
    for path, creator in _CONVENTION_PATHS.items():
        entry = entries.get(path)
        assert entry is not None, f"{path} is not in the ledger at all"
        assert entry.get("presence") == "by-construction", (
            f"{path} is created by {creator}, so the disk must not be its "
            f"witness; the ledger says {entry.get('presence')!r}"
        )
        assert path not in tool.DISK_WITNESSES, (
            f"{path} is by construction, so the disk does not decide it"
        )


def test_a_path_the_conventions_create_does_not_turn_the_tree_red(
    repo_root: Path,
) -> None:
    """The measurement, and the test that makes it a measurement.

    The existence check's verdict on a convention path must not depend
    on the disk at all: flipping the path's expectation must change
    nothing the check says. Before the presence axis, a session that
    created ``tmp/mpl`` — which is what following ``CLAUDE.md`` does —
    turned the tree red.
    """
    tool, ledger, _files = _load(repo_root)
    entries = {str(entry.get("path", "")): entry for entry in tool.ledger_entries(ledger)}
    baseline = tool.existence_problems(ledger)
    for path in _CONVENTION_PATHS:
        entry = entries.get(path)
        assert entry is not None, f"{path} is not in the ledger at all"
        broken = copy.deepcopy(ledger)
        for other in tool.ledger_entries(broken):
            if other.get("path") == path:
                other["expectation"] = (
                    "absent" if other.get("expectation") == "present" else "present"
                )
        problems = tool.existence_problems(broken)
        assert problems == baseline, (
            f"{path} is created by the tree's own conventions, so whether it "
            f"is on disk is not a defect; the existence check said: "
            f"{[line for line in problems if line not in baseline]}"
        )


def test_the_presence_axis_is_read_not_guessed(repo_root: Path) -> None:
    """A broken presence is a broken ledger, and the check says so.

    The presence axis is what keeps a session that follows ``CLAUDE.md``
    from turning the tree red, so an entry whose presence is missing or
    wrong has to be caught by the well-formedness check rather than
    quietly defaulting to something else.

    This is the guard of the guard for the axis: the rules above are
    only worth anything if a wrong presence is noticed.
    """
    tool, ledger, _files = _load(repo_root)
    entries = tool.ledger_entries(ledger)
    target = next(
        (entry for entry in entries if entry.get("presence") == "by-construction"),
        None,
    )
    assert target is not None, (
        "the ledger holds no by-construction entry, so the axis cannot be broken"
    )

    broken = copy.deepcopy(ledger)
    for entry in tool.ledger_entries(broken):
        if entry.get("path") == target.get("path"):
            del entry["presence"]
    problems = tool.well_formed_problems(broken)
    assert problems, "an entry with no presence was not caught"

    broken = copy.deepcopy(ledger)
    for entry in tool.ledger_entries(broken):
        if entry.get("path") == target.get("path"):
            entry["presence"] = "by-disk"
    problems = tool.well_formed_problems(broken)
    assert problems, "a convention path filed as by-disk was not caught"


def test_a_machine_with_the_root_but_no_packs_skips_the_packs_half(
    repo_root: Path,
) -> None:
    """The fresh-machine half of the trap, and its fix.

    **The trap.** ``CLAUDE.md`` pins the runtime temp directory at
    ``E:/labcairn-local/tmp`` and pins ``MPLCONFIGDIR`` under it, and
    **matplotlib makes that directory on import**. So a machine that has
    never held a pack still has the **root**, with the temp directory
    under it, the moment it runs anything — measured on 2026-11-29:
    with the root absent, one ``import matplotlib`` created the root,
    the temp directory and the matplotlib directory inside it.

    The packs half used to be gated on the root's existence. On such a
    machine it therefore ran against a tree that holds nothing and
    reported every pack path missing: **200 problems, none of them the
    tree's fault**. A session on a fresh machine that did exactly what
    the tree's instructions say would have been told the tree is broken.

    **The fix.** The gate is not "the root exists"; it is "one of the
    paths a record offers a reader to is on disk", because a pack is
    that: material a reader is sent to.

    This is the witness for that gate. It runs **everywhere**, because it
    patches the disk rather than depending on it: the four runtime paths
    are made to look present and every other pack path absent, so the
    simulated fresh machine is the same on a machine that has the packs
    and on one that does not. Before the fix, this was a red on every
    machine.
    """
    tool, _ledger, _files = _load(repo_root)
    runtime = {
        "E:/labcairn-local",
        "E:/labcairn-local/tmp",
        "E:/labcairn-local/tmp/mpl",
        "E:/labcairn-local/tmp/labcairn-matplotlib",
    }
    real_exists = Path.exists

    def fresh_exists(self: Path) -> bool:
        text = str(self).replace("\\", "/")
        if text.startswith("E:/labcairn-local"):
            return text in runtime
        return real_exists(self)

    with unittest.mock.patch.object(Path, "exists", fresh_exists):
        problems, ran_existence = tool.check(repo_root, _ledger_path(repo_root), existence=True)
    assert not ran_existence, (
        "the packs half ran on a machine that had the root and no packs; "
        "the root's existence is not the answer, because the tree's own "
        "instructions create it"
    )
    assert not problems, problems


def test_the_checks_catch_a_broken_ledger(repo_root: Path) -> None:
    """The guard of the guard: the checks must fail when the ledger is wrong.

    Three mutations, one per rule, each applied to a copy of the real
    ledger so the tree is not touched:

    * an announcement removed — the bare-pointer rule must notice;
    * an entry removed — the coverage rule must notice;
    * an expectation flipped — the existence rule must notice.

    A check that cannot fail is not a check, and this one is what makes
    the other three worth running.
    """
    tool, ledger, files = _load(repo_root)
    entries = tool.ledger_entries(ledger)

    dead = [
        entry
        for entry in entries
        if entry.get("kind") == "material" and entry.get("expectation") != "present"
    ]
    assert dead, "the ledger holds no gone material path, so the rule cannot be broken"
    broken = copy.deepcopy(ledger)
    for entry in tool.ledger_entries(broken):
        if entry.get("path") == dead[0].get("path"):
            entry["announcements"] = []
    problems = tool.announcement_problems(broken, repo_root, files)
    assert problems, "a gone material path with no announcement was not caught"

    live = [entry for entry in entries if entry.get("expectation") == "present"]
    assert live, "the ledger holds no present path, so the rule cannot be broken"
    broken = copy.deepcopy(ledger)
    broken["paths"] = [
        entry for entry in broken["paths"] if entry.get("path") != live[0].get("path")
    ]
    problems = tool.coverage_problems(broken, repo_root, files)
    assert problems, "a path named by a record and missing from the ledger was not caught"

    if not _PACK_ROOT.exists():
        pytest.skip("the packs are not on this machine, so the existence rule cannot be broken")
    broken = copy.deepcopy(ledger)
    for entry in tool.ledger_entries(broken):
        if entry.get("path") == live[0].get("path"):
            entry["expectation"] = "absent"
    problems = tool.existence_problems(broken)
    assert problems, "an expectation that contradicts the disk was not caught"

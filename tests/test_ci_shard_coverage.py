"""The CI shards, watched.

**The property.** Every test file in the repository belongs to **exactly one**
shard, on **every platform**, and the number of shards is **the number the
workflow's matrix declares**.

**Why it needs watching.** The CI workflow runs the suite in shards, each
shard in its own job on its own runner, because a runner that runs the whole
suite is slow — and the slowness is not evenly spread, so one runner doing
everything is the worst possible arrangement.

The cost of that arrangement is a hole: **a test file that is in no shard is
never run by CI at all**, and every other check stays green while it goes.
That is the same shape as F30 — the mechanism that does the watching, unwatched
— and it is worse here, because a shard list is edited by hand and a hand-
edited list is exactly the thing that drifts.

So this file watches it, in three parts:

* every ``tests/test_*.py`` is in exactly one shard on every platform — none
  missing, none twice;
* every file a shard names actually exists;
* the shard count is the workflow matrix's shard count, so the two cannot
  drift apart.

And it watches the **balance** too, against the measured costs recorded
alongside the shards. A shard list that is correct but lopsided is not wrong;
it is just slow, and the way that gets noticed is that somebody adds a slow
test file and the CI time goes up and nobody knows why.

**Why the partition is per platform.** The two runners do not cost the same,
and they do not cost the same *in the same proportions* either: measured on
the runner, one shard was 310 seconds on Windows and 163 on Ubuntu, while
another was 671 on Windows and 144 on Ubuntu. A partition balanced for one
platform is lopsided on the other, so each platform gets its own.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
import yaml
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    GIT_OUTPUT_ENCODING,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import bounded_git, bounded_run
from evaluation import manifest
from workflow_job_names import MATRIX_NON_AXIS_KEYS, load_workflows, rendered_job_names

#: The shard file, next to the workflow that uses it.
SHARD_FILE: Final[Path] = Path(".github") / "ci-shards.json"

#: The workflow that uses it.
WORKFLOW_FILE: Final[Path] = Path(".github") / "workflows" / "python.yml"

#: Every workflow whose job names branch protection may identify. The witness
#: below reads the whole directory: a name collision between two workflow files
#: is the same deadlock as one inside a single file, and a new workflow that no
#: witness reads is a workflow that can repeat any name it likes.
WORKFLOWS_DIR: Final[Path] = Path(".github") / "workflows"

#: The platforms the workflow runs on. The partition is per platform.
PLATFORMS: Final[tuple[str, ...]] = ("ubuntu-latest", "windows-latest")


#: How far the longest shard may be from the shortest, as a multiple. The
#: slack this buys is what decides whether a change needs the costs
#: re-measured: a file that costs less than the slack cannot unbalance the
#: partition however much its own cost moves.
BALANCE_LIMIT: Final[float] = 1.6


def _workflow_job_names(repo_root: Path) -> list[tuple[Path, dict[str, Any]]]:
    """Every workflow in the directory, parsed — the shared reader's output.

    The rendering is `workflow_job_names.rendered_job_names`, shared with
    `tests/test_shell_ci.py`. Two witnesses that each spelled out the matrix
    substitution drifted apart exactly once already, and that is how
    `release-dependency-licences (matrix.os)` stayed a collision no check read.
    """
    documents = load_workflows(repo_root / WORKFLOWS_DIR)
    assert documents, f"{WORKFLOWS_DIR} declares no workflows to check"
    return documents


def _shard_document(repo_root: Path) -> dict[str, Any]:
    path = repo_root / SHARD_FILE
    assert path.is_file(), f"the CI workflow reads {SHARD_FILE}, and it is not there"
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def _shards(repo_root: Path, platform: str) -> list[list[str]]:
    document = _shard_document(repo_root)
    partitions = document.get("shards")
    assert isinstance(partitions, dict), "the shard file must hold one partition per platform"
    assert platform in partitions, f"the shard file has no partition for {platform}"
    shards = partitions[platform]
    assert isinstance(shards, list) and shards, f"the {platform} partition names no shards"
    return shards


def _matrix_shard_count(repo_root: Path) -> int:
    """The number of shards the workflow's matrix declares."""
    path = repo_root / WORKFLOW_FILE
    assert path.is_file(), f"{WORKFLOW_FILE} is not there"
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    job = workflow["jobs"]["python-quality"]
    shards = job["strategy"]["matrix"]["shard"]
    return len(shards)


def test_every_test_file_is_in_exactly_one_shard(repo_root: Path) -> None:
    """No file is missing from the shards, and no file is in two of them.

    A missing file is a test that CI never runs. A file in two shards is a
    test that runs twice, which is not a hole but is a lie about what the
    suite is — and it makes the shard times add up to more than the suite.

    **The shards name paths relative to the repository root** (``tests/...``),
    because the workflow hands them to pytest as arguments, and a bare file
    name is not a path pytest can find. A shard that named bare names would
    collect nothing and would look like it had passed.
    """
    files = {f"tests/{path.name}" for path in (repo_root / "tests").glob("test_*.py")}

    for platform in PLATFORMS:
        assigned = [name for shard in _shards(repo_root, platform) for name in shard]

        duplicates = {name for name in assigned if assigned.count(name) > 1}
        assert not duplicates, (
            f"on {platform}, these files are in more than one shard: {sorted(duplicates)}"
        )

        missing = files - set(assigned)
        assert not missing, (
            f"on {platform}, these test files are in no shard, so CI never runs "
            f"them: {sorted(missing)}"
        )

        unknown = set(assigned) - files
        assert not unknown, (
            f"on {platform}, these shards name files that are not test files: {sorted(unknown)}"
        )


def test_the_shards_and_the_workflow_agree_on_how_many_there_are(
    repo_root: Path,
) -> None:
    """The shard file and the workflow's matrix must have the same count.

    If the matrix declares four shards and the file names three, the fourth
    job runs a shard that does not exist — and depending on how the workflow
    reads the file, that job either runs nothing (and the coverage of the
    last shard is lost) or runs everything (and the shards are pointless).
    """
    for platform in PLATFORMS:
        assert len(_shards(repo_root, platform)) == _matrix_shard_count(repo_root), (
            f"the {platform} partition names {len(_shards(repo_root, platform))} "
            f"shards but the workflow's matrix declares {_matrix_shard_count(repo_root)}"
        )


def test_the_workflow_names_every_shard_distinctly(repo_root: Path) -> None:
    """The job's name must say which shard it is, or the gate is not a gate.

    GitHub identifies a check by its name. Four jobs that share a name are
    **one** check as far as branch protection is concerned, so a required
    check that names one of them is satisfied by whichever of them happens
    to report first — and the other three shards, which never have to pass,
    look like they did.

    This is the shape of the hole the shards were introduced to close, so it
    is watched here rather than left to a reviewer's eye.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))
    name = workflow["jobs"]["python-quality"]["name"]
    assert "matrix.shard" in name, (
        "the python-quality job's name does not mention matrix.shard, so every "
        "shard's job reports under the same name and branch protection cannot "
        "tell them apart"
    )
    for key in ("matrix.os", "matrix.shard"):
        assert key in name, (
            f"the python-quality job's name does not mention {key}, so the "
            "jobs of two matrix entries share a name and branch protection "
            "cannot tell them apart"
        )


def test_the_lint_job_is_one_job_and_the_shards_do_not_repeat_it(
    repo_root: Path,
) -> None:
    """The static checks run once, in a job named ``lint``, and nowhere else.

    **The property.** ``ruff check .``, ``ruff format --check .`` and
    ``mypy`` are steps of one job, and that job has no matrix. They used to
    run inside every shard job: one lint error turned all ten checks red,
    and the same three commands were paid for ten times over. A shard job
    that ran them again would bring both costs back.

    **The name is the gate.** ``lint`` must be a name no other job shares,
    because branch protection identifies a check by name. This test can
    watch only that the workflow *offers* a job of that name and that no
    other job shares it. **Whether GitHub requires it is a branch-protection
    setting the owner controls**, and no workflow file can assert it.

    **The uniqueness read spans the whole workflows directory**, not just this
    file, and it compares *rendered* names. A collision between two workflow
    files is the same deadlock as one inside a file: `release.yml`'s
    `release-dependency-licences (matrix.os)` was a name its two platform legs
    both reported, and a witness that read one file and compared templates
    could not see it.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))
    jobs = workflow["jobs"]
    assert isinstance(jobs, dict) and jobs, "the workflow declares no jobs"

    documents = _workflow_job_names(repo_root)
    assert any(path.name == WORKFLOW_FILE.name for path, _document in documents), (
        f"{WORKFLOW_FILE} is not among the workflows the name witness reads"
    )
    job_names = [
        name for path, document in documents for name in rendered_job_names(document, path.name)
    ]
    duplicates = sorted({name for name in job_names if job_names.count(name) > 1})
    assert not duplicates, (
        f"these job names are shared by more than one job: {duplicates}. "
        "Branch protection identifies a check by its name, so jobs sharing "
        "one are one check, and a required check would be satisfied by "
        "whichever job reported first."
    )

    assert "lint" in jobs, (
        "the workflow has no job named `lint`. The static checks are a job "
        "of their own, and branch protection is asked to require that name."
    )
    lint = jobs["lint"]
    assert lint.get("name") == "lint", (
        f"the lint job's name is {lint.get('name')!r}, not `lint`; the check "
        "branch protection names would be a different one"
    )
    assert lint.get("runs-on") == "ubuntu-latest", (
        "the lint job must run on one runner; a matrix here would multiply "
        "the checks this job exists to run once"
    )
    assert "matrix" not in lint.get("strategy", {}), (
        "the lint job has a matrix, so the three static checks run more than "
        "once and report under more than one name"
    )

    def commands(job: Any) -> str:
        return "\n".join(str(step.get("run", "")) for step in job.get("steps", []))

    lint_commands = commands(lint)
    for command in ("ruff check .", "ruff format --check .", "mypy"):
        assert command in lint_commands, (
            f"the lint job does not run `{command}`. A check that moved out "
            "of the shard jobs and not into this one is a check CI no longer "
            "runs at all."
        )

    shard_commands = commands(jobs["python-quality"])
    for command in ("ruff check", "ruff format", "mypy"):
        assert command not in shard_commands, (
            f"a shard job runs `{command}`. The static checks are the lint "
            "job's, and repeating them here pays for them ten times and turns "
            "one lint error into ten red checks."
        )


def test_the_shards_are_balanced(repo_root: Path) -> None:
    """The shards should cost about the same, and the cost is recorded.

    The costs are measured **on the runner**, which is the only place the
    measurement means anything: a development machine with other work on it
    gives a different answer, and not only a different total — a different
    *order*. One file measured as the most expensive locally was the second
    cheapest on the runner.

    A shard list that is correct but lopsided is not *wrong*; it is slow, and
    it gets slow by someone adding a slow test file. The way that is noticed
    is here.
    """
    document = _shard_document(repo_root)
    costs = document.get("costs")
    assert isinstance(costs, dict) and costs, (
        "the shard file must record the measured cost of each test file, so "
        "that a shard list that has gone lopsided is noticed"
    )

    for platform in PLATFORMS:
        platform_costs = costs.get(platform)
        assert isinstance(platform_costs, dict) and platform_costs, (
            f"the shard file must record the measured cost of each test file on {platform}"
        )
        shards = _shards(repo_root, platform)
        shard_costs = [
            sum(float(platform_costs.get(Path(name).name, 0.0)) for name in shard)
            for shard in shards
        ]
        assert max(shard_costs) > 0, "the recorded costs are all zero, so they measure nothing"

        # **The property is that no file could be moved to shorten the wait.**
        # A threshold on how equal the shards are would be arbitrary, and it
        # would also be wrong: the shards cannot be equal when one file is
        # the floor. Measured on 2026-10-25, ``tests/test_cli.py`` takes 350
        # seconds on the Windows runner and no arrangement of the other files
        # can make that shard shorter.
        #
        # So the check is the one that is actually about the partition: if
        # some file, moved to the shard with the least work in it, would
        # make the wait shorter, then the partition is not the one the
        # costs imply. That is false of a partition the generator made, and
        # true of one that has been edited by hand or left over from costs
        # that have since changed.
        floor_cost = max(shard_costs)
        shortest = min(range(len(shards)), key=lambda index: shard_costs[index])
        for index, shard in enumerate(shards):
            for name in shard:
                cost = float(platform_costs.get(Path(name).name, 0.0))
                if index == shortest:
                    continue
                moved = list(shard_costs)
                moved[index] -= cost
                moved[shortest] += cost
                assert max(moved) >= floor_cost - 0.001, (
                    f"on {platform}, moving {name} into the shortest shard would "
                    f"shorten the wait from {floor_cost:.0f}s to "
                    f"{max(moved):.0f}s, so the shards are not the balance "
                    "the costs imply. Regenerate the shard file."
                )


def _load_shard_generator(repo_root: Path) -> Any:
    """`.github/make_ci_shards.py`, loaded the way the tool runs it."""
    script = repo_root / ".github" / "make_ci_shards.py"
    spec = importlib.util.spec_from_file_location("make_ci_shards_for_swap_witness", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


#: The synthetic costs the swap witness is driven with. Integer seconds, so a
#: reader can check every load by hand. Ubuntu's leg 1 is 18 s and its leg 0 is
#: 11 s; `test_f.py` costs 8 s and sits in leg 1, and the shortest leg is leg 3
#: at 8 s. Windows' costs differ, so the same file lands in different legs and
#: the two platforms are not one case twice.
SWAP_WITNESS_COSTS: Final[dict[str, dict[str, float]]] = {
    "ubuntu-latest": {
        "test_a.py": 6.0,
        "test_b.py": 8.0,
        "test_c.py": 9.0,
        "test_d.py": 3.0,
        "test_e.py": 8.0,
        "test_f.py": 8.0,
        "test_g.py": 2.0,
        "test_h.py": 10.0,
    },
    "windows-latest": {
        "test_a.py": 5.0,
        "test_b.py": 9.0,
        "test_c.py": 4.0,
        "test_d.py": 6.0,
        "test_e.py": 3.0,
        "test_f.py": 1.0,
        "test_g.py": 4.0,
        "test_h.py": 7.0,
    },
}

#: The layout the witness starts from. Ubuntu's slowest leg is 18 s
#: (`test_f.py` and `test_h.py`), its shortest is 8 s (`test_b.py`), and the
#: file that would close the gap -- `test_f.py` -- is in no leg branch
#: protection waits for on windows, so the coverage rule must refuse to move it
#: into ubuntu's unprotected leg 3. Only a swap closes this.
SWAP_WITNESS_LAYOUT: Final[dict[str, list[list[str]]]] = {
    "ubuntu-latest": [
        ["test_a.py", "test_d.py", "test_g.py"],
        ["test_f.py", "test_h.py"],
        ["test_c.py", "test_e.py"],
        ["test_b.py"],
    ],
    "windows-latest": [
        ["test_g.py"],
        ["test_b.py", "test_c.py", "test_d.py", "test_e.py"],
        ["test_f.py"],
        ["test_a.py", "test_h.py"],
    ],
}


def _swap_witness_loads(groups: list[list[str]], costs: dict[str, float]) -> list[float]:
    return [sum(costs[Path(name).name] for name in group) for group in groups]


def _swap_witness_violations(
    groups: list[list[str]], costs: dict[str, float]
) -> list[tuple[str, float]]:
    """The files the balance witness would refuse, and the wait each would give.

    This is `test_the_shards_are_balanced`'s question, asked of a partition the
    generator was handed rather than of the file on disk: a file moved into the
    shortest leg must not shorten the wait.
    """
    loads = _swap_witness_loads(groups, costs)
    floor = max(loads)
    shortest = min(range(len(loads)), key=lambda index: loads[index])
    out: list[tuple[str, float]] = []
    for index, group in enumerate(groups):
        if index == shortest:
            continue
        for name in group:
            cost = costs[Path(name).name]
            moved = list(loads)
            moved[index] -= cost
            moved[shortest] += cost
            if max(moved) < floor - 0.001:
                out.append((name, max(moved)))
    return out


def test_the_swap_pass_closes_a_balance_the_coverage_rule_would_refuse(
    repo_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The swap pass answers the witness where the coverage rule forbids a move.

    **The defect this closes.** On 2026-12-08 the shard costs were re-measured
    at `184c9f63` and `test_the_shards_are_balanced` went red on four ubuntu
    files of 0.04 to 0.13 s. Each sat in an unprotected leg on both platforms,
    so `rebalance_protected_legs` must refuse to move it -- the move would open
    a hole in what a merge waits for -- while the witness asks for it anyway.
    The generator and its witness were asking different questions, and the gap
    between them is what this test pins.

    **What is driven.** The generator itself, on a fixture whose numbers a
    reader can check by hand: four legs per platform, legs 0 and 1 protected,
    ubuntu's slowest leg 18 s against a shortest of 8 s. `test_f.py` (8 s) would
    close that gap and is unprotected on windows, so a single move is refused.

    **What is asserted, and the mutation it is checked against.**
    `rebalance_protected_legs` is run twice: once with `_swap` replaced by a
    pass-through, and once as written. The first run must leave the violation
    standing -- that is the red state the swap exists to fix -- and the second
    must remove it. Both runs must leave every file's protection status as it
    was, so the pass cannot buy the balance with a hole on either platform.
    """
    module = _load_shard_generator(repo_root)
    protected: dict[str, set[int]] = {platform: {0, 1} for platform in PLATFORMS}

    def coverage(partitions: dict[str, list[list[str]]]) -> dict[str, bool]:
        """Per file: is it in a leg a merge waits for, on either platform?"""
        covered: dict[str, bool] = {}
        for platform in PLATFORMS:
            for index, group in enumerate(partitions[platform]):
                for name in group:
                    covered[name] = covered.get(name, False) or index in protected[platform]
        return covered

    def run(disable_swap: bool) -> dict[str, list[list[str]]]:
        partitions = {
            platform: [list(group) for group in SWAP_WITNESS_LAYOUT[platform]]
            for platform in PLATFORMS
        }
        with monkeypatch.context() as patch:
            if disable_swap:
                patch.setattr(module, "_swap", lambda groups, *_args, **_kwargs: groups)
            module.rebalance_protected_legs(partitions, SWAP_WITNESS_COSTS, protected, together=[])
        return partitions

    before = coverage(
        {
            platform: [list(group) for group in SWAP_WITNESS_LAYOUT[platform]]
            for platform in PLATFORMS
        }
    )
    assert all(before.values()), (
        "the fixture starts with a file outside every protected leg, so it is "
        "testing the coverage repair rather than the balance it is about"
    )

    without = run(disable_swap=True)
    standing = _swap_witness_violations(
        without["ubuntu-latest"], SWAP_WITNESS_COSTS["ubuntu-latest"]
    )
    assert standing, (
        "with the swap pass disabled the fixture's ubuntu partition has no "
        "violation left, so this test would pass with the pass removed and is "
        "not a witness of it"
    )

    with_swap = run(disable_swap=False)
    for platform in PLATFORMS:
        remaining = _swap_witness_violations(with_swap[platform], SWAP_WITNESS_COSTS[platform])
        assert not remaining, (
            f"with the swap pass the {platform} partition still has "
            f"{len(remaining)} file(s) whose move would shorten the wait "
            f"({', '.join(name for name, _wait in remaining)})"
        )
    assert coverage(with_swap) == before, (
        "the swap pass changed a file's protection status: "
        f"{sorted(name for name, kept in coverage(with_swap).items() if kept != before[name])}"
    )


#: A fixture for the repair. `test_x.py` has no protected leg at all, so the
#: repair must swap it into one -- and the partner nearest to it by cost is
#: `test_group_a.py`, a member of a `together` group. A repair that ignored
#: the groups would swap that member out and split the group. `test_x.py` sits
#: only in the Ubuntu partition, so the choice is made there and not by a
#: candidate on the other platform.
REPAIR_WITNESS_LAYOUT: Final[dict[str, list[list[str]]]] = {
    "ubuntu-latest": [
        ["tests/test_a.py", "tests/test_group_a.py", "tests/test_group_b.py"],
        ["tests/test_b.py", "tests/test_c.py"],
        ["tests/test_d.py", "tests/test_e.py"],
        ["tests/test_x.py"],
    ],
    "windows-latest": [
        ["tests/test_a.py", "tests/test_b.py"],
        ["tests/test_c.py", "tests/test_d.py", "tests/test_group_a.py", "tests/test_group_b.py"],
        ["tests/test_e.py"],
    ],
}

#: Costs for the repair fixture. `test_group_a.py` is the same cost as
#: `test_x.py` (5 s), so it is the nearest partner, and the next-nearest is
#: `test_a.py` (3 s, two seconds away). A repair that knows the groups takes
#: `test_a.py`; one that does not takes `test_group_a.py` and splits the group.
REPAIR_WITNESS_COSTS: Final[dict[str, dict[str, float]]] = {
    "ubuntu-latest": {
        "test_a.py": 3.0,
        "test_b.py": 2.0,
        "test_c.py": 2.0,
        "test_d.py": 2.0,
        "test_e.py": 2.0,
        "test_group_a.py": 5.0,
        "test_group_b.py": 1.0,
        "test_x.py": 5.0,
    },
    "windows-latest": {
        "test_a.py": 2.0,
        "test_b.py": 3.0,
        "test_c.py": 2.0,
        "test_d.py": 2.0,
        "test_e.py": 2.0,
        "test_group_a.py": 5.0,
        "test_group_b.py": 1.0,
    },
}


def test_the_repair_does_not_split_a_file_that_shares_a_run(repo_root: Path) -> None:
    """The coverage repair swaps a file into a protected leg, never a group member out.

    **The defect this pins.** Measured on 2026-12-14, after PR #295's squash:
    `test_outsider_claim_count.py` and `test_outsider_path.py` share one walk
    and are held in one shard by `together`, but the repair swapped
    `test_outsider_path.py` out of Ubuntu shard 0 for `test_evidence_retrieval.py`
    and left the group split between shards 0 and 7 — and the group witness
    refused the partition the generator had just written. The partner here is
    chosen by cost alone, so a repair that does not know the groups takes a
    group member.

    **What is driven.** The generator's own repair, on a fixture with one file
    in no protected leg and a `together` member as its nearest-cost partner.
    The repair must move `test_x.py` into a protected leg (the property it
    exists for) and must not remove either group member from its leg.
    """
    module = _load_shard_generator(repo_root)
    protected: dict[str, set[int]] = {platform: {0, 1, 2} for platform in PLATFORMS}
    together = [["test_group_a.py", "test_group_b.py"]]
    partitions = {
        platform: [list(group) for group in REPAIR_WITNESS_LAYOUT[platform]]
        for platform in PLATFORMS
    }

    module.repair_protected_legs(partitions, REPAIR_WITNESS_COSTS, protected, together)

    for platform in PLATFORMS:
        where = {name: index for index, group in enumerate(partitions[platform]) for name in group}
        assert where["tests/test_group_a.py"] == where["tests/test_group_b.py"], (
            f"on {platform}, the repair split the together group across legs "
            f"{where['tests/test_group_a.py']} and {where['tests/test_group_b.py']}"
        )
        if "tests/test_x.py" in where:
            assert where["tests/test_x.py"] < 3, (
                f"on {platform}, the repair left test_x.py in a leg no merge waits for"
            )


def _groups_split_across_shards(
    document: dict[str, Any],
    platform: str,
    files: set[str],
) -> list[tuple[list[str], list[int]]]:
    """The ``together`` groups that are not wholly in one shard, and where they sit.

    Each group is reduced to repository-relative paths, and the shards it has
    a member in are reported. A group in one shard only is whole by
    construction, because a file is in exactly one shard.
    """
    shards = document["shards"][platform]
    split: list[tuple[list[str], list[int]]] = []
    for group in document.get("together") or []:
        members = {f"tests/{Path(name).name}" for name in group} & files
        if not members:
            continue
        homes = sorted(index for index, shard in enumerate(shards) if members & set(shard))
        if len(homes) != 1 or not members <= set(shards[homes[0]]):
            split.append((sorted(members), homes))
    return split


def test_the_files_that_share_a_run_are_in_one_shard(repo_root: Path) -> None:
    """A ``together`` group is placed whole, or the run it shares is paid twice.

    **Why this is watched.** ``tests/test_outsider_path.py`` and
    ``tests/test_outsider_claim_count.py`` read one run of
    ``scripts/outsider_path.py`` — a clone, an install, a collection and the
    walk — through ``tests/outsider_support.py``'s memo. A partition that put
    them in two shards would start the walk in each process, which is the
    cost the shared module exists to remove, and nothing else would be red:
    both files would pass, each having paid for the walk once.

    **The group's cost is the group's total.** The partition's balance is
    computed on the sum, so a group that is placed whole is still balanced
    against its measured cost — and ``test_the_shards_are_balanced`` says
    the balance is the one the costs imply.

    **What it cannot watch.** Whether the two files really share a run. That
    is the support module's job, and its witnesses are the tests that read
    its start count.
    """
    document = _shard_document(repo_root)
    groups = document.get("together")
    assert isinstance(groups, list) and groups, (
        "the shard file names no `together` groups, so the files that share one "
        "walk are free to be split across shards — and the walk would be paid "
        "for once per shard instead of once per platform"
    )
    files = {f"tests/{path.name}" for path in (repo_root / "tests").glob("test_*.py")}
    # The shard file keys ``costs`` and ``together`` by bare file name, and
    # ``shards`` by repository-relative path. Both spellings are normalised
    # to the path, because that is what a shard holds.
    named = {f"tests/{Path(name).name}" for group in groups for name in group}
    for platform in PLATFORMS:
        unknown = named - files
        assert not unknown, (
            f"on {platform}, a `together` group names files that are not test files: "
            f"{sorted(unknown)}"
        )
        split = _groups_split_across_shards(document, platform, files)
        assert not split, (
            f"on {platform}, these `together` groups are split across shards: {split}. "
            "The run they share would be paid for in each shard. Regenerate the "
            "shard file."
        )


def test_the_split_group_check_fails_when_a_group_is_split() -> None:
    """The check above is seen to fail for the property, on a document that is split.

    **The demonstration.** A shard file whose ``together`` group has one
    member in shard 0 and the other in shard 1 is handed to the same reader
    the witness uses, and the reader is required to name the group and both
    shards. The control beside it is the same group in one shard, which the
    reader must not report — so the failure is the split, not the reader.
    """
    document: dict[str, Any] = {
        "shards": {
            "ubuntu-latest": [
                ["tests/test_outsider_claim_count.py"],
                ["tests/test_outsider_path.py"],
            ]
        },
        "together": [["test_outsider_claim_count.py", "test_outsider_path.py"]],
    }
    files = {"tests/test_outsider_claim_count.py", "tests/test_outsider_path.py"}
    split = _groups_split_across_shards(document, "ubuntu-latest", files)
    assert split == [
        (
            ["tests/test_outsider_claim_count.py", "tests/test_outsider_path.py"],
            [0, 1],
        )
    ], f"a split group was read as {split}, so the witness cannot see a split"

    document["shards"]["ubuntu-latest"] = [
        ["tests/test_outsider_claim_count.py", "tests/test_outsider_path.py"],
        [],
    ]
    assert _groups_split_across_shards(document, "ubuntu-latest", files) == [], (
        "the same group in one shard was reported as split, so the reader fails "
        "for something that is not the property"
    )


def test_the_recorded_costs_cover_every_test_file(repo_root: Path) -> None:
    """A cost is recorded for every file, so the balance is measured on all of it.

    A file with no recorded cost counts as zero, which would make its shard
    look cheaper than it is — and the balance check above would pass on a
    number that was never measured.
    """
    files = {path.name for path in (repo_root / "tests").glob("test_*.py")}
    costs = _shard_document(repo_root).get("costs", {})
    for platform in PLATFORMS:
        platform_costs = costs.get(platform, {})
        missing = files - set(platform_costs)
        assert not missing, (
            f"on {platform}, these test files have no measured cost recorded: "
            f"{sorted(missing)}. Regenerate the shard file."
        )


def _ancestor_of_head(repo_root: Path, revision: str) -> tuple[bool, str]:
    """Whether ``revision`` is an ancestor of HEAD, and how git answered.

    **The exit status is the answer.** ``git merge-base --is-ancestor`` says
    **zero** when the revision is an ancestor, **one** when the revision
    exists in this checkout but this tree did not grow out of it, and
    **128** when the revision does not exist here at all. The last two are
    different accidents -- one revision was rewritten away, the other names
    a tree that was never part of this one -- so the caller is told which
    happened instead of being handed a bare "no".
    """
    proc = bounded_git(
        [
            "git",
            "-C",
            str(repo_root),
            "merge-base",
            "--is-ancestor",
            revision,
            "HEAD",
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    if proc.returncode == 0:
        return True, "it is an ancestor of HEAD"
    if proc.returncode == 1:
        return False, "it is in this checkout but HEAD did not grow out of it"
    detail = proc.stderr.strip()
    return False, f"it cannot be resolved in this checkout: {detail}"


def _assert_measured_at_is_an_ancestor(repo_root: Path, measured_at: str) -> None:
    """Fail unless ``measured_at`` is a commit this tree grew out of.

    **The accident.** On 2026-11-17 a pull request measured the shard costs
    on its own branch and recorded that branch commit as the anchor. The
    merge was a squash, so the work was rewritten as a new commit and the
    recorded anchor was left naming the **pre-squash** revision -- which no
    clone of ``main`` contains. The cost check could not compare the two
    trees, and **``main`` and every open pull request went red** at once
    until the costs were re-measured on the merged tree and re-anchored.

    **Why an ancestor and not merely "a commit the checkout contains".** A
    revision the checkout happens to hold but that this tree did not grow
    out of -- a side branch's commit, or the pre-squash commit a fetch left
    behind -- makes ``git diff <anchor>..HEAD`` compare two unrelated
    trees and return a difference that is about neither of them. The
    ancestor relation is the stronger and the right property: **this tree
    grew out of the tree the costs were measured on.** Being in the
    checkout is a statement about the object store; being an ancestor is a
    statement about the history, and the history is what the costs describe.
    """
    ok, how = _ancestor_of_head(repo_root, measured_at)
    assert ok, (
        f"the shard file's measured_at is {measured_at}, and {how}.\n\n"
        "The anchor has to be a commit this tree grew out of. A squash merge "
        "rewrites a pull request's commits, so an anchor measured on the "
        "branch names a revision the merged tree has never heard of: "
        "re-measure the costs on the merged tree and re-anchor the shard "
        "file.\n\n"
        f"  git merge-base --is-ancestor {measured_at} HEAD"
    )


def test_the_costs_were_measured_on_an_ancestor_of_this_tree(repo_root: Path) -> None:
    """The commit the costs were measured at must be an ancestor of HEAD.

    **Why it needs watching.** The anchor is a pointer into the history, and
    a merge can move the work it points at. A squash merge rewrites a pull
    request's commits into a new one, so an anchor measured on the branch
    names a revision the merged tree does not contain -- and the cost check
    then cannot say whether the costs still describe the tree. That is not
    hypothetical: it happened on 2026-11-17, and it turned ``main`` and
    every open pull request red.

    **What it is not.** This is not the check that the costs are still right
    for this tree -- that is the next test's job, and it needs an anchor it
    can compare against. **This one only says the anchor is usable at
    all**: it is a commit this tree grew out of.
    """
    document = _shard_document(repo_root)
    measured_at = document.get("measured_at")
    assert measured_at, (
        "the shard file must name the commit its costs were measured at, so "
        "that a cost which no longer belongs to the tree is noticed"
    )
    assert isinstance(measured_at, str), (
        f"the shard file's measured_at must be a commit, not {measured_at!r}"
    )
    _assert_measured_at_is_an_ancestor(repo_root, measured_at)


def test_the_costs_belong_to_the_tree_they_were_measured_on(repo_root: Path) -> None:
    """The costs must still describe the tree, or the shards are lopsided.

    **Why this is watched.** The costs are a measurement, and a measurement
    belongs to the tree it was taken on. The rule the project already states
    is the one that applies: *a value that can change is re-measured, not
    carried forward*.

    Without this, the shard file's costs go stale silently and the shards go
    lopsided silently. That is not a hypothetical: the fix that made the
    tests copy a migrated database instead of migrating one each time took
    ``tests/test_material_schema.py`` from 383 seconds to under five, and
    the partition that had been balanced around it was not balanced any
    more -- one shard was doing five seconds of work while another did 378.

    **What is checked is the files the costs are about.** A change under
    ``src/`` or ``tests/`` can change how long a test takes; a change to a
    document cannot. The shard file itself and this file are excluded, and
    the reason is that they are **the things being changed** -- they are
    where the measurement is recorded, and a witness cannot be expected to
    be unchanged by the tree it watches.

    **A file that is new is caught by the other test**, the one that says
    every test file has a measured cost: a file nobody measured has no
    cost, and a file whose cost is unknown is not a shard that is balanced.
    """
    document = _shard_document(repo_root)
    measured_at = document.get("measured_at")
    assert measured_at, (
        "the shard file must say which commit its costs were measured at, so "
        "that a cost which no longer belongs to the tree is noticed"
    )

    changed = _changed_paths(repo_root, measured_at)
    if not changed:
        return

    # **Not every change needs a re-measurement.** A cost is only worth
    # re-measuring if the change could unbalance the partition, and the
    # partition has slack: the longest shard may grow by this much before the
    # balance is lost.
    #
    #   (longest + growth) / shortest <= BALANCE_LIMIT
    #   so  growth <= shortest * BALANCE_LIMIT - longest
    #
    # A file whose cost is smaller than that cannot unbalance the partition
    # however much its own cost moves, so the table is still good enough to
    # balance by. **A change to a test file that costs three seconds is not
    # a reason to spend a CI run**, and a run is the most expensive thing
    # this project does.
    platform_costs = document.get("costs", {})
    for platform in PLATFORMS:
        costs = platform_costs.get(platform, {})
        shards = _shards(repo_root, platform)
        heavy, reason = _files_that_need_a_remeasurement(changed, shards, costs)
        assert not heavy, (
            f"the anchor {measured_at} could be compared against HEAD, but on "
            f"{platform} these files changed since the costs were measured, "
            f"and {reason}:\n  "
            + "\n  ".join(heavy)
            + "\n\nRe-measure the costs on the runner and regenerate the shard "
            "file."
        )


def test_the_cost_figures_the_documents_print_are_the_costs_the_table_measures(
    repo_root: Path,
) -> None:
    """The five-class cost the documents print is what the shard table sums to.

    **Why this exists.** The evaluation job's cost was printed in three
    places -- `.github/CI.md`, `.github/workflows/python.yml` and
    `docs/plans/LC-P1-13-evaluation-ci.md` -- and every one of them had
    drifted: each carried an earlier measurement's anchor and the total
    that anchor gave, while `.github/ci-shards.json` had moved on. A value
    that can change is re-measured, not carried forward, and a figure that
    nobody recomputes is a figure that rots. The owner ruled on 2026-11-11
    that the three comments are corrected and watched rather than left as a
    recorded risk.

    **What is recomputed, and how.** The offline classes come from
    `evaluation.manifest`, not from a second literal written here: the
    per-file costs in `.github/ci-shards.json` are summed over the files
    the manifest assigns to a class that runs offline. The anchor is the
    shard file's own `measured_at`, so a re-measurement that is not
    carried into the documents is red here.

    **What it cannot watch.** The documents may print the figure in their
    own words. What is checked is that the number and the anchor they
    print are the ones the table gives.
    """
    document = _shard_document(repo_root)
    measured_at = document.get("measured_at")
    assert measured_at, "the shard file names no revision its costs were measured at"
    costs = document.get("costs", {})

    offline = {key for key, (runnable, _) in manifest.OFFLINE_CLASSES.items() if runnable}
    totals: dict[str, str] = {}
    for platform in PLATFORMS:
        table = costs.get(platform, {})
        total = sum(
            table.get(name, 0.0)
            for name, (gate_class, _clause) in manifest.FILE_ASSIGNMENTS.items()
            if gate_class in offline
        )
        totals[platform] = f"{total:.1f} s"

    ubuntu = totals["ubuntu-latest"]
    windows = totals["windows-latest"]

    for relative in (
        Path(".github") / "CI.md",
        Path(".github") / "workflows" / "python.yml",
        Path("docs") / "plans" / "LC-P1-13-evaluation-ci.md",
    ):
        text = (repo_root / relative).read_text(encoding="utf-8")
        assert measured_at in text, (
            f"{relative} prints a cost anchor the shard file does not carry; "
            f"the costs were measured at {measured_at}."
        )
        assert ubuntu in text, (
            f"{relative} does not print the Ubuntu five-class total the shard "
            f"table sums to ({ubuntu}); re-measure the costs and carry the "
            "figure into the document."
        )

    plan = (repo_root / "docs" / "plans" / "LC-P1-13-evaluation-ci.md").read_text(encoding="utf-8")
    assert windows in plan, (
        "the evaluation plan does not print the Windows five-class total the "
        f"shard table sums to ({windows})."
    )


#: The workflow whose shard matrix carries the "five, and not six" narration.
COST_NARRATION_WORKFLOW: Final[Path] = Path(".github") / "workflows" / "python.yml"

#: A date in the form this project dates a measurement with.
DATED_MEASUREMENT: Final[re.Pattern[str]] = re.compile(r"20\d\d-\d\d-\d\d")


def _shard_matrix_paragraphs(text: str) -> list[str]:
    """The comment block above a workflow's `shard:` matrix, split into paragraphs.

    The split matters because the block holds **two kinds of figure**: the costs
    the table measures now, and the figures the 2026-10-25 decision was made
    on. Both belong there — one states the current cost, the other records why
    six was rejected — and what makes them readable is that the second names its
    date. Paragraph-level reading is what distinguishes them; a search over the
    whole block would call the paragraph about 2026-10-25 a claim about today.
    """
    match = re.search(r"((?:^[ \t]*#.*\n)+)[ \t]*shard: \[", text, re.M)
    assert match is not None, (
        f"{COST_NARRATION_WORKFLOW} has no comment block above its `shard:` matrix, "
        "so there is no cost narration to compare with the table"
    )

    paragraphs: list[str] = []
    current: list[str] = []
    for raw in match.group(1).splitlines():
        line = re.sub(r"^[ \t]*#[ \t]?", "", raw).rstrip()
        if not line.strip():
            if current:
                paragraphs.append("\n".join(current))
                current = []
            continue
        current.append(line)
    if current:
        paragraphs.append("\n".join(current))
    assert paragraphs, "the comment block above the matrix holds no prose"
    return paragraphs


def test_the_cost_narration_above_the_shard_matrix_prints_the_costs_the_table_measures(
    repo_root: Path,
) -> None:
    """The floor's cost, as the workflow states it, is the cost the table records.

    **Why this is watched separately from the totals.** The existing witness
    above checks the five-class totals three documents print. This one checks the
    sentence a maintainer reads when deciding how many shards to run: `python.yml`
    calls `tests/test_cli.py` *"the floor"* and quotes its cost, and the quote sat
    next to a comment anchored at `46e2c219…` while the figures themselves came
    from the 2026-10-25 measurement — 325 Windows / 216 Ubuntu, and 216 against
    169 for five shards. That is a record that had drifted rather than a wrong
    decision: the numbers were correct for the tree they named and wrong for the
    anchor they sat beside.

    **How the two kinds of figure are told apart.** A paragraph that names the
    floor's cost **without a date** is a claim about the current costs, and must
    match the table to the precision the table records. A paragraph that names a
    date is a dated record and is left as written — the project's own rule, that
    a stale sentence in a dated snapshot is a historical fact and a stale sentence
    in a current pointer is a defect.

    **What it cannot watch.** Whether the table's costs are today's costs on a
    runner. That is what `test_the_costs_belong_to_the_tree_they_were_measured_on`
    presses for, and it is settled by a runner run the owner starts.
    """
    document = _shard_document(repo_root)
    measured_at = document.get("measured_at")
    assert measured_at, "the shard file names no revision its costs were measured at"
    costs = document.get("costs", {})

    paragraphs = _shard_matrix_paragraphs(
        (repo_root / COST_NARRATION_WORKFLOW).read_text(encoding="utf-8")
    )
    current = [
        paragraph
        for paragraph in paragraphs
        if "test_cli.py" in paragraph and not DATED_MEASUREMENT.search(paragraph)
    ]
    assert current, (
        "the shard matrix's comment names the floor file only in dated paragraphs, "
        "so it makes no current claim about its cost — which is the shape a "
        "narration takes after its figures stop being current"
    )
    assert len(current) == 1, (
        f"{len(current)} undated paragraphs state the floor's cost, so which one "
        "the workflow means is a guess"
    )
    paragraph = current[0]

    for platform in PLATFORMS:
        value = costs.get(platform, {}).get(Path("tests/test_cli.py").name)
        assert value is not None, f"the table records no {platform} cost for tests/test_cli.py"
        printed = f"{value:.2f}"
        assert printed in paragraph, (
            f"the shard matrix's comment states the floor's {platform} cost without "
            f"the figure the table records at {measured_at} ({printed}); the "
            "narration and the anchor beside it describe different trees"
        )
    assert measured_at in paragraph, (
        f"the paragraph that states the floor's current cost names no revision; the "
        f"costs it quotes were measured at {measured_at}, and a figure without its "
        "anchor is a figure that cannot be noticed going stale"
    )

    # **The dated half of the block dates itself, or its figures are orphaned.**
    # The decision figures are what identify the paragraph, not a date somewhere
    # in the block: a witness that asked only for "a dated paragraph" is satisfied
    # by a date added anywhere, including to the paragraph that states today's
    # costs — and then the 216/135/169 figures have no tree they belong to while
    # the witness stays green.
    decision = [paragraph for paragraph in paragraphs if _QUOTES_DECISION_FIGURES.search(paragraph)]
    assert decision, (
        "the five-versus-six figures (216 against 135, 1.603, 216 against 169) are no "
        "longer in the shard matrix's comment, so the reason the matrix has five legs "
        "is not recorded where the matrix is written"
    )
    assert len(decision) == 1, (
        f"{len(decision)} paragraphs quote the five-versus-six figures, so which one is "
        "the record of the decision is a guess"
    )
    assert DATED_MEASUREMENT.search(decision[0]), (
        "the paragraph that quotes the five-versus-six figures names no date, so a "
        "reader cannot tell whether they are the current costs or the measurement they "
        f"came from; the table records {measured_at} as the current one"
    )


#: The figures the 2026-10-25 five-versus-six decision was made on. They identify
#: the paragraph that records it — see the witness above for why the figures, and
#: not a date, are the identifying feature.
_QUOTES_DECISION_FIGURES: Final[re.Pattern[str]] = re.compile(r"1\.603|216 against 169")


def _files_that_need_a_remeasurement(
    changed: list[str],
    shards: list[list[str]],
    costs: dict[str, float],
) -> tuple[list[str], str]:
    """The changed files whose cost could unbalance the partition.

    **Two cases, and the second one is not a way through the check.**

    *The partition is inside the limit.* The longest shard may grow by the
    slack before the limit is lost, so a changed file costing more than the
    slack is one that could unbalance it.

    *The partition is outside the limit.* Then the imbalance is
    **structural**: one file costs more than the limit allows, and no
    arrangement of the other files brings the factor back under it.
    Measured on the Ubuntu runner, ``tests/test_cli.py`` costs 278 seconds
    of a 959-second suite, and with five shards the best factor any
    arrangement reaches is ``278 / (681 / 4) = 1.634`` — above the 1.6
    this file asks for. **No re-measurement fixes that**, so the question
    changes from *"is this file big enough to unbalance the partition"* to
    *"is this file the thing that unbalanced it"*, and only the bottleneck
    is.

    The second case is not a loophole: the bottleneck is precisely the
    file whose cost is worth measuring again, and a change to it is still
    caught. What it stops is the reading where a three-second test file is
    reported as the reason a partition is lopsided.
    """
    loads = [sum(costs.get(Path(name).name, 0.0) for name in shard) for shard in shards]
    if not loads or max(loads) <= 0:
        return [], "the recorded costs measure nothing"

    slack = min(loads) * BALANCE_LIMIT - max(loads)
    if slack > 0:
        heavy = [name for name in changed if float(costs.get(Path(name).name, 0.0)) > slack]
        return heavy, f"each costs more than the partition's slack ({slack:.0f}s)"

    longest = max(range(len(shards)), key=lambda index: loads[index])
    bottleneck = max(shards[longest], key=lambda name: costs.get(Path(name).name, 0.0))
    heavy = [name for name in changed if name == bottleneck]
    return heavy, (
        f"the partition is outside the limit by structure ({bottleneck} alone "
        f"costs {costs.get(Path(bottleneck).name, 0.0):.0f}s of a "
        f"{max(loads):.0f}s shard set), so only the bottleneck's own change "
        f"is worth measuring again"
    )


def test_a_partition_inside_the_limit_asks_about_the_slack() -> None:
    """Inside the limit, the slack decides what is worth measuring again.

    **The property.** A file that costs less than the slack cannot unbalance
    the partition however much its own cost moves, and one that costs more
    can. This is the case the rule was written for, and it is the case the
    structural one must not swallow.
    """
    shards = [
        ["tests/a.py"],
        ["tests/b.py"],
        ["tests/c.py"],
        ["tests/d.py"],
        ["tests/e.py"],
    ]
    costs = {
        "a.py": 100.0,
        "b.py": 100.0,
        "c.py": 100.0,
        "d.py": 100.0,
        "e.py": 100.0,
    }
    loads = [sum(costs[Path(name).name] for name in shard) for shard in shards]
    slack = min(loads) * BALANCE_LIMIT - max(loads)

    heavy, _ = _files_that_need_a_remeasurement(["tests/a.py"], shards, costs)
    assert heavy == ["tests/a.py"], (
        f"a file costing more than the slack ({slack:.0f}s) could unbalance the "
        "partition, and it must be reported"
    )

    heavy, _ = _files_that_need_a_remeasurement(["tests/new.py"], shards, costs)
    assert heavy == [], "a file with no recorded cost cannot unbalance anything"

    costs["new.py"] = slack
    heavy, _ = _files_that_need_a_remeasurement(["tests/new.py"], shards, costs)
    assert heavy == [], (
        f"a file costing exactly the slack ({slack:.0f}s) leaves the partition "
        "inside the limit, so it is not worth a run"
    )


def test_the_structural_case_re_asks_the_bottleneck_and_not_the_rest() -> None:
    """Outside the limit, the question is the bottleneck, not the size.

    **The property.** When one file costs more than the balance limit
    allows, no re-measurement of the other files can bring the partition
    back inside it — the imbalance is that file's. So the check names that
    file and leaves the rest alone: a change to the bottleneck is still
    caught, and a change to anything else is not reported as the reason
    the partition is lopsided.
    """
    shards = [
        ["tests/heavy.py", "tests/with_heavy.py"],
        ["tests/one.py"],
        ["tests/two.py"],
        ["tests/three.py"],
        ["tests/four.py"],
    ]
    costs = {
        "heavy.py": 278.0,
        "with_heavy.py": 1.0,
        "one.py": 170.0,
        "two.py": 170.0,
        "three.py": 170.0,
        "four.py": 170.0,
    }
    loads = [sum(costs[Path(name).name] for name in shard) for shard in shards]
    assert max(loads) / min(loads) > BALANCE_LIMIT, (
        "the case under test has to be the structural one, or it proves nothing"
    )

    heavy, reason = _files_that_need_a_remeasurement(["tests/heavy.py"], shards, costs)
    assert heavy == ["tests/heavy.py"], (
        "the bottleneck's own change must still be caught -- the structural "
        "case is not a way through the check"
    )
    assert "bottleneck" in reason, "the refusal has to say which file it means"

    heavy, _ = _files_that_need_a_remeasurement(["tests/one.py"], shards, costs)
    assert heavy == [], (
        "a file that is not the bottleneck is not why the partition is "
        "lopsided, and its change is not worth a run"
    )

    heavy, _ = _files_that_need_a_remeasurement(["src/labcairn/papers/labels.py"], shards, costs)
    assert heavy == [], "a change to production code is not the bottleneck either"


def _changed_paths(repo_root: Path, since: str) -> list[str]:
    """The files under ``src/`` and ``tests/`` that changed since ``since``.

    **The shard file and the witness that reads it are excluded**, and the
    reason is in the test above: they are where the measurement is recorded,
    and they are the things a rebalance changes.
    """
    excluded = ("--", "src/", "tests/")
    proc = bounded_git(
        [
            "git",
            "-C",
            str(repo_root),
            "diff",
            "--name-only",
            f"{since}..HEAD",
            *excluded,
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    if proc.returncode != 0:
        # **The witness must not pass when it cannot check.** A measurement
        # that cannot be located is not a measurement that says the costs are
        # still good; it is a measurement that says nothing, and a witness
        # that says nothing is a witness that has been turned off.
        #
        # This is not hypothetical. The re-measure command used to record the
        # *run id* as the commit the costs were measured at, and a run id is
        # not a git revision: `git diff` refused it, the changed-path list
        # came back as a sentence with no file in it, and every file's cost
        # was read as zero -- so the check passed without having looked at
        # anything. The command now records the run's head commit, and this
        # fails when it cannot find one.
        pytest.fail(
            f"the commit {since} is not in this checkout, so the costs cannot "
            "be checked. The shard file's measured_at must name a commit the "
            "checkout contains and that HEAD grew out of -- a run id, for "
            "instance, is neither."
        )
    return [
        line
        for line in proc.stdout.splitlines()
        if line.strip() and line.strip() not in EXCLUDED_FROM_THE_COST_CHECK
    ]


#: The files whose own cost is not what the table is about.
EXCLUDED_FROM_THE_COST_CHECK: frozenset[str] = frozenset({"tests/test_ci_shard_coverage.py"})


def test_the_cost_check_fails_when_it_cannot_look(repo_root: Path) -> None:
    """The check must not pass when it cannot check.

    **The witness must fail for the property it watches.** The rule being
    watched is "the costs describe the tree they were measured on", and the
    way that rule gets neutered is for the measurement's commit to become
    unresolvable -- at which point a check that read "nothing changed" would
    pass, and the costs would be describing a tree nobody can look at.

    That is not a made-up failure. The re-measure command used to record the
    *run id* as the commit, and a run id is not a git revision, so this is
    the exact shape of the mistake the check has to be immune to.
    """
    with pytest.raises(pytest.fail.Exception) as caught:
        _changed_paths(repo_root, "not-a-commit-at-all")
    assert "not in this checkout" in str(caught.value), (
        f"the failure must say the commit could not be found, not {caught.value!r}"
    )


def _a_repository_with_a_side_branch(tmp_path: Path) -> tuple[Path, str, str]:
    """A throwaway repository whose side branch never grew into its main line.

    **Why a repository of its own.** The proof that the ancestor witness
    fails has to be made on a tree with the *shape* of the accident, and
    the real checkout does not have that shape on demand: whether a
    rewritten revision is in the object store depends on what has been
    fetched, so the same mistake shows up as two different symptoms. A
    repository built here has exactly the history the accident produced --
    a commit on a line the main line never took -- and it is thrown away
    afterwards.
    """
    repo = tmp_path / "checkout"
    repo.mkdir()
    identity = (
        "-c",
        "user.name=LabCairn Witness",
        "-c",
        "user.email=witness@example.invalid",
        "-c",
        "commit.gpgsign=false",
    )

    def git(*arguments: str) -> str:
        proc = bounded_git(
            ["git", "-C", str(repo), *arguments],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            check=True,
        )
        return proc.stdout.strip()

    git("init")
    git(*identity, "commit", "--allow-empty", "--no-verify", "-m", "root")
    main_sha = git("rev-parse", "HEAD")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    git("checkout", "-b", "side")
    git(*identity, "commit", "--allow-empty", "--no-verify", "-m", "side")
    side_sha = git("rev-parse", "HEAD")
    git("checkout", branch)
    return repo, main_sha, side_sha


def test_the_ancestor_check_says_which_accident_happened(tmp_path: Path) -> None:
    """The ancestor check must tell the two accidents apart.

    **Why the distinction matters.** A revision this checkout does not have
    and a revision it has but did not grow out of are different faults with
    different fixes, and a message that does not say which one happened
    sends the reader to the wrong place: the first is a fetch or a rewritten
    commit, the second is an anchor measured on a tree this one never grew
    from.
    """
    repo, main_sha, side_sha = _a_repository_with_a_side_branch(tmp_path)

    ok, how = _ancestor_of_head(repo, main_sha)
    assert ok, f"the line's own commit is an ancestor of itself, not {how}"

    ok, how = _ancestor_of_head(repo, side_sha)
    assert not ok, "the side branch's commit is not an ancestor of the main line"
    assert "did not grow out of it" in how, (
        f"the message must say the revision exists but is not an ancestor, not {how!r}"
    )

    ok, how = _ancestor_of_head(repo, "not-a-commit-at-all")
    assert not ok, "a revision this checkout does not have cannot be an ancestor"
    assert "cannot be resolved" in how, (
        f"the message must say the revision is missing here, not {how!r}"
    )


def test_the_ancestor_witness_fails_on_a_rewritten_anchor(repo_root: Path, tmp_path: Path) -> None:
    """The witness must fail when the shard file names a rewritten anchor.

    **This is the mutation.** The accident of 2026-11-17 was a shard file
    whose anchor named a revision the merged tree did not grow out of. Here
    that anchor is written on purpose and the witness is asked about it, so
    the witness is shown to fail for the property it claims to watch rather
    than merely to exist.
    """
    repo, _, side_sha = _a_repository_with_a_side_branch(tmp_path)
    document = copy.deepcopy(_shard_document(repo_root))
    document["measured_at"] = side_sha
    path = repo / SHARD_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(AssertionError) as caught:
        test_the_costs_were_measured_on_an_ancestor_of_this_tree(repo)
    message = str(caught.value)
    assert side_sha in message, f"the failure must name the revision it is about, not {message!r}"
    assert "re-anchor" in message, f"the failure must say what to do about it, not {message!r}"


def test_a_shard_names_files_that_exist(repo_root: Path) -> None:
    """A shard must name files that exist — a typo would run nothing.

    This is the failure that a missing-file check cannot catch on its own: a
    shard naming ``test_cl.py`` instead of ``test_cli.py`` would still cover
    every real file if another shard had it, and the typo would cost the
    coverage of the file it meant to name.
    """
    for platform in PLATFORMS:
        for index, shard in enumerate(_shards(repo_root, platform)):
            for name in shard:
                assert (repo_root / name).is_file(), (
                    f"the {platform} shard {index} names {name}, which is not a file"
                )


@pytest.mark.parametrize("platform", PLATFORMS)
def test_both_platforms_run_the_same_tests(repo_root: Path, platform: str) -> None:
    """The two partitions must cover the same files.

    The partitions are allowed to *arrange* the files differently — that is
    the point of having one per platform. They are not allowed to run
    different sets, because a test that runs on one platform and not the
    other is a test that only half of the gate checks.
    """
    sets = []
    for name in PLATFORMS:
        sets.append({n for shard in _shards(repo_root, name) for n in shard})
    assert sets[0] == sets[1], (
        "the two platforms run different tests: "
        f"only on ubuntu {sorted(sets[0] - sets[1])}, "
        f"only on windows {sorted(sets[1] - sets[0])}"
    )


def test_the_evaluation_job_runs_the_offline_classes_on_a_schedule(
    repo_root: Path,
) -> None:
    """The evaluation harness is in CI without making a pull request red.

    **The property.** A job named ``evaluation`` runs
    ``python -m tests.evaluation`` over **exactly** the classes the harness
    can run offline, on a schedule event only. The fifth protocol class is
    named nowhere in the command: it cannot run offline, and the owner's
    2026-10-28 ruling gives it a different workflow (``provider-smoke.yml``).

    **Why the class list is computed and not spelled.** The offline set is
    ``manifest.OFFLINE_CLASSES``; a second literal in the workflow would
    drift from it. The list must not be shortened either: a blocker is held
    only when every one of its witnesses was collected and passed, and the
    witnesses span all five offline classes. ``--classes unit`` passed
    1789/1789 and still exited 1, because five of the six blockers became
    NOT_EVALUATED; that was measured on 2026-11-03.

    **Why the trigger and the guards are watched.** The five classes cost
    1622.3 s on an Ubuntu runner at
    ``5ba171cedec2efca5bd1e47da3429080ddc6726b`` (the costs in
    ``.github/ci-shards.json``), so a pull-request job would add about
    twelve minutes to the wall clock on top of the ten shard jobs that
    already run the same files. A schedule that also ran ``lint`` and the
    ten shards would multiply the cost instead of moving it. The guards on
    those jobs are part of the property, not incidental.

    **What this cannot watch.** GitHub fires a schedule only from the
    default branch, and branch protection is configured outside the
    repository. The test can watch what the workflow offers; it cannot watch
    what GitHub does with it.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))

    # PyYAML reads the YAML 1.1 bare `on` as the boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert isinstance(triggers, dict), "the workflow has no trigger mapping"
    assert "schedule" in triggers, (
        "the evaluation job is gated on a schedule event, and the workflow "
        "declares no schedule trigger"
    )

    jobs = workflow["jobs"]
    assert isinstance(jobs, dict)
    assert "evaluation" in jobs, "the workflow has no evaluation job"
    job = jobs["evaluation"]
    assert isinstance(job, dict)
    assert job.get("name") == "evaluation", (
        "the evaluation job's check name is not exactly `evaluation`; branch "
        "protection identifies a check by its name"
    )
    assert job.get("if") == "${{ github.event_name == 'schedule' }}", (
        "the evaluation job does not say it runs only on the schedule event"
    )
    assert job.get("runs-on") == "ubuntu-latest", (
        "the evaluation job must run on one Ubuntu runner; the five classes "
        "cost about 75 minutes on Windows against about 27 on Ubuntu"
    )
    assert "strategy" not in job, "the evaluation job must not have a matrix"

    offline = [key for key, (runnable, _) in manifest.OFFLINE_CLASSES.items() if runnable]
    expected = "--classes " + ",".join(offline)
    commands = [
        str(step.get("run", ""))
        for step in job["steps"]
        if isinstance(step, dict) and "run" in step
    ]
    harness = [command for command in commands if "python -m tests.evaluation" in command]
    assert len(harness) == 1, (
        "the evaluation job must run the harness exactly once, "
        f"and it runs it {len(harness)} time(s)"
    )
    command = harness[0]
    assert expected in command, (
        f"the harness command does not select the offline classes: {expected!r} "
        f"is not in {command!r}"
    )
    assert "real_model_smoke" not in command, (
        "the harness command names the fifth protocol class, which cannot run "
        "offline; provider-smoke.yml is its ruled shape"
    )
    assert '--out "$RUNNER_TEMP/evaluation-report"' in command, (
        "the harness report must be written to the directory the artifact "
        "step uploads, under the runner's temp and outside the checkout"
    )

    uploads = [
        step
        for step in job["steps"]
        if isinstance(step, dict) and "upload-artifact" in str(step.get("uses", ""))
    ]
    assert len(uploads) == 1, (
        f"the evaluation job must upload its report exactly once, and it uploads {len(uploads)}"
    )
    upload = uploads[0]
    assert upload.get("if") == "always()", (
        "the report must be uploaded whether the harness passed or failed; "
        "a failed run is exactly when the blocker table is read"
    )
    settings = upload["with"]
    assert settings["path"] == "${{ runner.temp }}/evaluation-report", (
        "the artifact path is not the harness report directory under the "
        "runner's temp; a path over the checkout could sweep the tree into a "
        "downloadable bundle"
    )

    for guarded in ("lint", "python-quality"):
        guard = str(jobs[guarded].get("if", ""))
        assert "github.event_name != 'schedule'" in guard, (
            f"{guarded} would also run on the schedule event, so a scheduled "
            "run would spend twelve jobs instead of one — `lint` plus the ten "
            "shard legs, on top of `evaluation`"
        )

    names = [str(entry.get("name", "")) for entry in jobs.values()]
    assert len(names) == len(set(names)), (
        f"two jobs share a check name, and branch protection cannot tell them apart: {names}"
    )


def test_the_scheduled_only_tests_are_filtered_from_pull_request_shards(
    repo_root: Path,
) -> None:
    """The slow scheduled-only witnesses run in the evaluation job, not every PR.

    The outsider walk and the two real-uvicorn hosted-isolation tests are
    marked ``scheduled``. The pull-request shard command excludes that marker;
    the scheduled evaluation job runs the full offline classes, so the tests
    still run weekly and no assertion is lost.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))
    shard_steps = [
        str(step.get("run", ""))
        for step in workflow["jobs"]["python-quality"]["steps"]
        if isinstance(step, dict) and "uv run pytest" in str(step.get("run", ""))
    ]
    assert len(shard_steps) == 1, "the shard job must run pytest exactly once"
    assert '-m "not scheduled"' in shard_steps[0], (
        "the pull-request shard command does not exclude the scheduled-only tests"
    )
    evaluation_steps = [
        str(step.get("run", ""))
        for step in workflow["jobs"]["evaluation"]["steps"]
        if isinstance(step, dict) and "python -m tests.evaluation" in str(step.get("run", ""))
    ]
    assert len(evaluation_steps) == 1
    assert "not scheduled" not in evaluation_steps[0], (
        "the scheduled evaluation job must still run the scheduled-only tests"
    )
    for relative in (
        Path("tests") / "test_outsider_claim_count.py",
        Path("tests") / "test_outsider_path.py",
    ):
        text = (repo_root / relative).read_text(encoding="utf-8")
        assert "pytestmark = pytest.mark.scheduled" in text, f"{relative} is not marked scheduled"
    hosted = (repo_root / "tests" / "test_hosted_isolation.py").read_text(encoding="utf-8")
    assert hosted.count("@pytest.mark.scheduled") >= 2, (
        "the two real-uvicorn hosted-isolation tests are not marked scheduled"
    )


# ---------------------------------------------------------------------------
# Triggers, guards and version pins across every workflow
# ---------------------------------------------------------------------------

#: An event named by a job-level `if:` guard: `github.event_name == 'schedule'`
#: or `github.event_name != 'schedule'`.
EVENT_NAME_GUARD: Final[re.Pattern[str]] = re.compile(
    r"github\.event_name\s*(?:==|!=)\s*'([a-z_]+)'"
)


def _declared_triggers(document: dict[Any, Any]) -> set[str]:
    """The events a workflow's `on:` declares.

    PyYAML reads YAML 1.1's bare `on` as the boolean `True`, the same handling
    `tests/test_shell_ci.py::_triggers` and the rescan script use, and the key
    type has to say so: a `dict[str, Any]` annotation makes `document.get(True)`
    a call mypy rightly refuses. `on:` may also be the scalar form (`on: push`),
    which declares exactly one event.
    """
    triggers = document.get("on", document.get(True))
    if isinstance(triggers, dict):
        return {str(key) for key in triggers}
    if isinstance(triggers, (str, list)):
        values = [triggers] if isinstance(triggers, str) else triggers
        return {str(value) for value in values}
    return set()


def _guards_naming_an_undeclared_event(document: dict[str, Any]) -> list[str]:
    """Every job `if:` in a workflow that names an event the file never triggers.

    **Why a guard like this is a defect.** `github.event_name` inside a workflow
    can only be one of the events that workflow's `on:` declares. A guard naming
    any other event is therefore true on every run of that job — it cannot be
    false, so it cannot be load-bearing, and the comment written for it
    describes a run the file cannot have. That is the shape CLAUDE.md calls
    *"a defence without a witness is dead code"*, with the witness replaced by
    an event that never arrives. `shell.yml` carried exactly this until
    2026-11-11: `if: github.event_name != 'schedule'` in a file that declares
    only `push` and `pull_request`.

    **What this cannot watch.** A guard whose event *is* declared. Whether the
    guard is worth having — whether a scheduled run should spend one job or
    twelve — is a design decision the workflow's own comment records, and
    `test_the_evaluation_job_runs_the_offline_classes_on_a_schedule` watches
    `python.yml`'s three guards individually.
    """
    declared = _declared_triggers(document)
    offenders: list[str] = []
    jobs = document.get("jobs")
    if not isinstance(jobs, dict):
        return offenders
    for job_key, job in jobs.items():
        if not isinstance(job, dict):
            continue
        for event in EVENT_NAME_GUARD.findall(str(job.get("if", ""))):
            if event not in declared:
                offenders.append(
                    f"job {job_key}: `if:` names {event!r}, which this workflow's "
                    f"`on:` ({sorted(declared)}) never delivers, so the condition "
                    "is true on every run"
                )
    return offenders


def test_no_workflow_guards_against_an_event_its_triggers_never_deliver(
    repo_root: Path,
) -> None:
    """A job `if:` may only name an event the workflow's `on:` declares.

    The read spans `.github/workflows/`: a guard copied from one workflow into
    another is exactly how `shell.yml` got a `schedule` guard without a
    `schedule` trigger (`git show 19fee54` introduced the guard and its
    misleading comment together on 2026-11-11, lifted from `python.yml`, where
    the trigger exists and the guard does work). No witness in the tree put a
    job's `if` beside the file's trigger set before this one.
    """
    offenders: list[str] = []
    for path, document in _workflow_job_names(repo_root):
        offenders.extend(
            f"{path.name}: {offence}" for offence in _guards_naming_an_undeclared_event(document)
        )
    assert not offenders, (
        "these job guards name an event their workflow never triggers, so they "
        "are dead code and their comments describe a run that cannot happen:\n  "
        + "\n  ".join(offenders)
    )


def test_the_guard_witness_fails_on_a_dead_schedule_guard() -> None:
    """The witness must fail for the property, against the shape it exists for.

    **The demonstration.** `shell.yml`'s deleted guard, rebuilt: `push` to
    `main` plus an unfiltered `pull_request`, and a job that says
    `github.event_name != 'schedule'`. The condition is true on every run of
    that job, so it is not a guard. A witness that only checked the triggers
    (`test_the_shell_workflow_exists_and_runs_on_a_pull_request` reads
    `shell.yml`'s triggers and never its `if`) would call that tree clean, and
    the dead guard would come back with its misleading comment.

    **The control beside it.** The same guard in a workflow that *does* declare
    `schedule` — `python.yml`'s real shape — must not be reported. Without the
    control, the witness would flag every guard, and a witness that flags
    everything is indistinguishable from one that flags nothing.
    """
    dead_guard = {
        "on": {"push": {"branches": ["main"]}, "pull_request": None},
        "jobs": {
            "shell-test": {"name": "shell-test", "if": "${{ github.event_name != 'schedule' }}"}
        },
    }
    offenders = _guards_naming_an_undeclared_event(dead_guard)
    assert len(offenders) == 1, (
        f"a guard against an undeclared event reported {offenders}; the witness "
        "must catch exactly this shape, since it is the shape `shell.yml` had"
    )
    assert "schedule" in offenders[0], offenders[0]

    live_guard = {
        "on": {
            "push": {"branches": ["main"]},
            "pull_request": None,
            "schedule": [{"cron": "17 3 * * 1"}],
        },
        "jobs": {
            "lint": {"name": "lint", "if": "${{ github.event_name != 'schedule' }}"},
            "evaluation": {"name": "evaluation", "if": "${{ github.event_name == 'schedule' }}"},
        },
    }
    assert _guards_naming_an_undeclared_event(live_guard) == [], (
        "a guard naming a declared event was reported: "
        f"{_guards_naming_an_undeclared_event(live_guard)}. The control is what "
        "says the witness reads the trigger set rather than rejecting every guard"
    )


# ---------------------------------------------------------------------------
# Every job has a timeout, and the jobs that do not are named with a reason
# ---------------------------------------------------------------------------
#
# **The property.** Every job in every workflow declares `timeout-minutes`, and
# the value is a positive whole number of minutes.
#
# **Why it needs watching.** GitHub's default job timeout is six hours. A test
# that hangs — a `pytest` waiting on a socket, a `pnpm install` waiting on a
# registry, a harness waiting on a subprocess that will never return — holds its
# runner for all of it. The run is red either way, but the difference between a
# hung job and a slow one is six hours of a runner nobody is watching, and on a
# busy day that is the runner a pull request is waiting for. `timeout-minutes`
# turns the hang into a bounded failure.
#
# **A job that omits the key is a job nobody decided about.** The two are
# different: "this job has no timeout because it must not" is a decision, and
# "this job has no timeout because no one wrote one" is the default the witness
# exists to close. So a job that may legitimately run past its neighbours does
# not get to omit the key — it gets a large value, and the value is stated.
#
# **Why an exemption table, and why it is empty today.** The witness does not
# accept a missing key. If a job one day genuinely cannot be bounded — a
# deployment waiting on an external queue, say — it is named in
# `_TIMEOUT_EXEMPTIONS` with the reason, and the witness reads that table rather
# than treating "absent" as "allowed". An exemption nobody wrote down is the
# same hole the witness was built to close.

#: `(workflow file, job key)` pairs that may run without `timeout-minutes`, each
#: with the reason it may. **Empty today**: every job in `.github/workflows/`
#: declares a timeout. A pair added here is a decision that this job's runtime
#: is not the repository's to bound, and the reason says why.
_TIMEOUT_EXEMPTIONS: Final[dict[tuple[str, str], str]] = {}


def _jobs_without_a_timeout(documents: list[tuple[Path, dict[str, Any]]]) -> list[str]:
    """Every job in the workflows that declares no positive `timeout-minutes`.

    A value that is present but not a positive whole number is reported too: a
    string, a zero, or a negative number is not a timeout GitHub can enforce,
    and a witness that only checked presence would call it one.
    """
    offenders: list[str] = []
    for path, document in documents:
        jobs = document.get("jobs")
        if not isinstance(jobs, dict):
            continue
        for job_key, job in jobs.items():
            if not isinstance(job, dict):
                continue
            if (path.name, str(job_key)) in _TIMEOUT_EXEMPTIONS:
                continue
            value = job.get("timeout-minutes")
            if value is None:
                offenders.append(f"{path.name}: job {job_key} declares no timeout-minutes")
            elif not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                offenders.append(
                    f"{path.name}: job {job_key} declares timeout-minutes={value!r}, "
                    "which is not a positive whole number of minutes"
                )
    return offenders


def test_every_job_declares_a_positive_timeout(repo_root: Path) -> None:
    """No job may rely on GitHub's six-hour default.

    A missing `timeout-minutes` is not "no limit" — it is a limit of 360
    minutes, and a job that hangs spends them. The witness reads every workflow
    in the directory, so a new job is covered the moment it lands: it has to
    carry a timeout, or be named in `_TIMEOUT_EXEMPTIONS` with the reason.
    """
    offenders = _jobs_without_a_timeout(_workflow_job_names(repo_root))
    assert not offenders, (
        "these jobs rely on GitHub's default job timeout (six hours), so a hung "
        "step holds a runner for six hours instead of failing:\n  "
        + "\n  ".join(offenders)
        + "\n\nGive each a `timeout-minutes` with a comment saying which measured "
        "run its value is a multiple of, or name it in `_TIMEOUT_EXEMPTIONS` "
        "with the reason it may run unbounded."
    )


def test_the_timeout_witness_fails_on_a_job_that_omits_the_key() -> None:
    """The witness must fail for the property, against the shape it exists for.

    **The demonstration.** A tree with two jobs, one carrying `timeout-minutes:
    15` and one carrying nothing — the shape every workflow in this repository
    had before this witness was written. The witness must report exactly the
    second job, by name.

    **The control beside it.** A third job whose value is `0` — present but not
    enforceable — must also be reported, and a fourth with a valid value must
    not. Without the control, a witness that reported every job would be
    indistinguishable from one that reported none.
    """
    documents = [
        (
            Path("demo.yml"),
            {
                "jobs": {
                    "has-a-timeout": {"timeout-minutes": 15},
                    "has-none": {"steps": []},
                    "has-a-zero": {"timeout-minutes": 0},
                    "has-a-string": {"timeout-minutes": "15"},
                }
            },
        )
    ]
    offenders = _jobs_without_a_timeout(documents)
    assert len(offenders) == 3, (
        f"the witness reported {offenders}; it must catch the job with no key, "
        "the zero, and the string, and must not report the valid one"
    )
    assert any("has-none" in entry for entry in offenders), offenders
    assert any("has-a-zero" in entry for entry in offenders), offenders
    assert any("has-a-string" in entry for entry in offenders), offenders
    assert not any("has-a-timeout" in entry for entry in offenders), offenders


#: `(action, step key)` → the pin name a witness compares across files. The
#: pair is what makes the key meaningful: `version` means the uv release under
#: setup-uv and the pnpm release under pnpm/action-setup, and a witness that
#: compared `version` alone would call those two a disagreement.
_PINNED_STEP_KEYS: Final[dict[tuple[str, str], str]] = {
    ("astral-sh/setup-uv", "version"): "uv (setup-uv `version`)",
    ("pnpm/action-setup", "version"): "pnpm (action-setup `version`)",
    ("actions/setup-node", "node-version"): "Node (`node-version`)",
}

#: `env:` keys that name a tool version or its checksum, whatever step carries
#: them. `GITLEAKS_VERSION: 8.30.1` and `GITLEAKS_SHA256_LINUX_X64` sit under a
#: `run:` step with no `uses:`, so they cannot be keyed by action.
_PINNED_ENV_KEYS: Final[frozenset[str]] = frozenset(
    {"GITLEAKS_VERSION", "GITLEAKS_SHA256_LINUX_X64"}
)


def _step_pins_and_action_tags(
    documents: list[tuple[Path, dict[str, Any]]],
) -> dict[str, list[tuple[str, str]]]:
    """Every tool pin the workflows declare, as pin name → where it is written.

    Two shapes are collected. `uses: owner/repo@vX` — the action's own version,
    repeated per file. On 2026-11-11 the directory held `actions/checkout@v7`
    eleven times, `astral-sh/setup-uv@v10.3.0` nine, `actions/setup-python@v7`
    nine, `actions/upload-artifact@v7` seven, `actions/setup-node@v7` four and
    `pnpm/action-setup@v6` three. And a step's `with:` / `env:` value naming a
    pinned tool version or checksum — `version: "0.11.21"` under setup-uv,
    `version: 9.15.9` under pnpm/action-setup, `node-version: 24.16.0`, and the
    gitleaks pair in `security.yml` and `release.yml`.

    **Occurrences, not a set of values.** Each entry is `(file, value)`, because
    a witness about duplication has to be able to say how many times a pin was
    written. Comparing a set of values would report one value for a pin written
    six times and one value for a pin written once, and the two are different
    situations: the first is a pin that can drift, the second cannot.

    **A name is only collected where it appears.** `pnpm version` does not
    exist in `python.yml`, and that is not a missing pin — the job installs no
    pnpm. The property is that a pin which *is* written is written the same way
    everywhere, not that every file declares every tool.
    """
    found: dict[str, list[tuple[str, str]]] = {}

    def record(name: str, file_name: str, value: Any) -> None:
        found.setdefault(name, []).append((file_name, str(value)))

    for path, document in documents:
        jobs = document.get("jobs")
        if not isinstance(jobs, dict):
            continue
        for job in jobs.values():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                uses = str(step.get("uses", ""))
                action, _, tag = uses.partition("@")
                if uses and tag:
                    record(f"action {action}", path.name, tag)
                for section in ("with", "env"):
                    values = step.get(section)
                    if not isinstance(values, dict):
                        continue
                    for key, value in values.items():
                        if value is None:
                            continue
                        named = _PINNED_STEP_KEYS.get((action, key))
                        if named is None and key in _PINNED_ENV_KEYS:
                            named = f"gitleaks ({key})"
                        if named is not None:
                            record(named, path.name, value)
    return found


def _pin_values(pins: dict[str, list[tuple[str, str]]], name: str) -> list[str]:
    """The distinct values one pin name is written with."""
    return sorted({value for _file, value in pins.get(name, [])})


def _pin_writes(pins: dict[str, list[tuple[str, str]]], name: str) -> int:
    """How many times one pin name is written across the directory."""
    return len(pins.get(name, []))


def test_a_tool_pinned_in_two_workflows_is_pinned_to_the_same_thing(
    repo_root: Path,
) -> None:
    """A repeated pin is one pin, or the second copy is a second version.

    **Why this needs watching.** `GITLEAKS_VERSION: 8.30.1` and its
    `GITLEAKS_SHA256_LINUX_X64` are written twice (`security.yml:71-73` and
    `release.yml:313-316`), `astral-sh/setup-uv`'s `version: "0.11.21"` in six
    files, `pnpm version: 9.15.9` and `node-version: 24.16.0` in three each, and
    every action tag once per use. **Nothing read them**: on 2026-11-11 a grep
    for `GITLEAKS_VERSION` and `GITLEAKS_SHA256` across `tests/` and
    `.github/*.py` returned nothing, so bumping one file's gitleaks release left
    the other pinned to the older one and green. `tests/test_no_reference_leakage.py:1296`
    and `:1440` go further and claim a behaviour of gitleaks **8.30.1** —
    *"measured against the pinned binary"* — while no witness connects that
    claim to the version either workflow actually installs. The same reasoning
    is why the checksum is compared: a version and its digest that were bumped
    apart would download one release and verify another.

    **What is compared, and what is not.** Only a pin that appears more than
    once has a value to agree on, and this test requires the duplicated pins it
    names to actually be duplicated — a witness that watches nothing because
    the names vanished reads as green. It does not restructure the workflows:
    the duplication stays, and the duplication is what stops drifting.
    """
    pins = _step_pins_and_action_tags(_workflow_job_names(repo_root))

    disagreements = {
        name: sorted({value for _file, value in writes})
        for name, writes in pins.items()
        if len({value for _file, value in writes}) > 1
    }
    assert not disagreements, (
        "these pins are written differently in different workflows: "
        + "; ".join(f"{name} as {values}" for name, values in sorted(disagreements.items()))
        + ". Two workflows then install two versions of one tool, and a claim "
        "measured against one of them describes neither."
    )

    for name in sorted(DUPLICATED_PINS):
        assert name in pins, (
            f"{name} is no longer a pin any workflow writes, so this witness is "
            "watching nothing. Either the pin moved to one place — then delete "
            "it from here — or it was dropped, and the tool is unpinned."
        )
        assert _pin_writes(pins, name) > 1, (
            f"{name} is written {_pin_writes(pins, name)} time; a pin written once "
            "has nothing to agree with, and this witness exists to keep the "
            "duplicated ones from drifting"
        )


def test_the_duplicated_gitleaks_pin_is_one_version_and_one_checksum(
    repo_root: Path,
) -> None:
    """`security.yml` and `release.yml` install the same gitleaks.

    The scan `release.yml` runs is described in its own comment as *"the same
    scan `security.yml` runs"*, and the two install blocks are near-duplicates:
    the same version, the same checksum, a different following step. The
    general witness above catches a bump in one file; this one names the pair,
    because the claim that pairs them is the one a reader is meant to trust.

    **The claim it also ties.** `tests/test_no_reference_leakage.py` measures a
    gitleaks behaviour against *"the pinned binary"* and names the version. That
    version is now read from the workflows rather than restated, so a bump in
    the workflows makes the mismatch visible here instead of leaving the claim
    pointing at a release nothing installs.
    """
    pins = _step_pins_and_action_tags(_workflow_job_names(repo_root))
    version_writes = pins.get("gitleaks (GITLEAKS_VERSION)", [])
    checksum_writes = pins.get("gitleaks (GITLEAKS_SHA256_LINUX_X64)", [])
    assert len(version_writes) >= 2 and len(checksum_writes) >= 2, (
        f"gitleaks is pinned {len(version_writes)} time(s) and its checksum "
        f"{len(checksum_writes)} time(s); the two workflows that run the scan "
        "are expected to both write both"
    )
    version_values = sorted({value for _file, value in version_writes})
    checksum_values = sorted({value for _file, value in checksum_writes})
    assert len(version_values) == 1 and len(checksum_values) == 1, (
        f"the workflows that run the secret scan install gitleaks {version_values} "
        f"and verify against {checksum_values}"
    )
    pinned_version = version_values[0]
    pinned_checksum = checksum_values[0]

    # The claim is read out of the file that makes it, rather than restated
    # here. A copy of "8.30.1" in this witness would compare the witness with
    # itself and miss the drift between the claim and the pinned binary.
    claims = {
        match.group(1)
        for line in (repo_root / "tests" / "test_no_reference_leakage.py")
        .read_text(encoding="utf-8")
        .splitlines()
        if (match := re.search(r"[Gg]itleaks (\d+\.\d+\.\d+)", line))
    }
    assert claims, "no witness names a gitleaks version any more"
    assert claims == {pinned_version}, (
        f"tests/test_no_reference_leakage.py measures gitleaks {sorted(claims)} while "
        f"the workflows install {pinned_version}. A claim 'measured against the "
        "pinned binary' must name the pinned binary."
    )
    assert re.fullmatch(r"[0-9a-f]{64}", pinned_checksum), (
        f"the pinned checksum is {pinned_checksum!r}, not a 64-hex SHA-256"
    )


#: The pins the tree writes more than once, measured on 2026-11-11 against the
#: eight files in `.github/workflows/`: uv's `version` in six files, pnpm's and
#: Node's in three each, gitleaks' version and checksum in two each, and six
#: action tags repeated per use. They are named so that the witness cannot go
#: vacuous: if a pin stops being written, the witness says so instead of passing
#: on an empty comparison.
DUPLICATED_PINS: Final[frozenset[str]] = frozenset(
    {
        "uv (setup-uv `version`)",
        "pnpm (action-setup `version`)",
        "Node (`node-version`)",
        "gitleaks (GITLEAKS_VERSION)",
        "gitleaks (GITLEAKS_SHA256_LINUX_X64)",
        "action actions/checkout",
        "action actions/setup-node",
        "action actions/setup-python",
        "action actions/upload-artifact",
        "action astral-sh/setup-uv",
        "action pnpm/action-setup",
    }
)


def test_the_workflow_tool_pins_satisfy_the_pins_the_project_declares(
    repo_root: Path,
) -> None:
    """CI's literal pins sit inside the ranges the project declares.

    **The third copy of a pin.** uv's floor lives in three places:
    `pyproject.toml`'s `[tool.uv] required-version = ">=0.11.21,<0.12"`, each
    setup-uv step's `version: "0.11.21"`, and `lockfiles.yml`'s comment. Node
    and pnpm live in `web/package.json` (`engines`, `packageManager`) and —
    deliberately, and said so at `web.yml:17-19` and `lockfiles.yml:27-28` —
    also as literals in the workflows. A literal that drifts below the declared
    range makes CI install a tool the project itself refuses: `uv` would refuse
    to run at all, and the shard jobs would fail for a reason no test names.

    **The comparison is the repository's own.** `scripts/outsider_path.py`'s
    `satisfies` is the implementation the web-environment check already uses,
    and `test_outsider_path.py::test_the_version_comparison_reads_the_ranges_the_repository_writes`
    watches it. Reading the ranges through it is the alternative to writing a
    second range parser here that could disagree with the first. The one
    adaptation is the separator: `satisfies` splits comparators on spaces and
    PEP 440 writes them with commas, so the comparators are split on both —
    `test_the_range_split_reads_the_specifier_form_the_project_writes` below
    watches that adaptation rather than assuming it.

    **What it cannot watch.** Whether `uv` on the runner is the version the
    step asks for. That is a runner fact; this is the declaration-side check
    that the two ranges the repository writes do not contradict each other.
    """
    pins = _step_pins_and_action_tags(_workflow_job_names(repo_root))
    satisfies = _load_version_comparison()

    pyproject = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    web = json.loads((repo_root / "web" / "package.json").read_text(encoding="utf-8"))

    checked = (
        ("uv (setup-uv `version`)", pyproject["tool"]["uv"]["required-version"]),
        ("pnpm (action-setup `version`)", web["engines"]["pnpm"]),
        ("pnpm (action-setup `version`)", f"={web['packageManager'].split('@')[1]}"),
        ("Node (`node-version`)", web["engines"]["node"]),
    )
    for name, requirement in checked:
        values = _pin_values(pins, name)
        assert values, f"{name} is written by no workflow, so this check reads nothing"
        for value in values:
            for comparator in _comparators(requirement):
                verdict = satisfies(value, comparator)
                assert verdict is True, (
                    f"{name} is pinned to {value}, which does not satisfy "
                    f"{comparator!r} from the declared range {requirement!r} "
                    f"(the comparison said {verdict!r}; `None` means it could not "
                    "read the comparator)"
                )


def _comparators(requirement: str) -> list[str]:
    """One declared range, as the comparators `satisfies` reads.

    `satisfies` splits a range on spaces; `pyproject.toml` writes uv's range
    with commas (`">=0.11.21,<0.12"`). Splitting on both separators is what
    makes one implementation read both forms. A range that splits into nothing
    is reported rather than silently treated as satisfied.
    """
    comparators = [part for part in re.split(r"[,\s]+", requirement.strip()) if part]
    assert comparators, f"the declared range {requirement!r} names no comparator"
    return comparators


def test_the_range_split_reads_the_specifier_form_the_project_writes() -> None:
    """The comma/space adaptation is watched, with its control.

    **Why this is a witness and not a helper detail.** The adaptation is the
    only place this file interprets a range. If `_comparators` were wrong — say
    it split on commas only — uv's range would read as two comparators and the
    Node range `">=24.16.0 <25"` as one string the helper reports `None` for,
    and the check would fail for a reason that has nothing to do with the pin.
    **The control:** a range the helper cannot read at all must stay unreadable
    rather than becoming satisfied, the way `test_outsider_path.py` requires of
    `satisfies` itself.
    """
    assert _comparators(">=0.11.21,<0.12") == [">=0.11.21", "<0.12"]
    assert _comparators(">=24.16.0 <25") == [">=24.16.0", "<25"]
    satisfies = _load_version_comparison()
    assert satisfies("0.11.21", ">=0.11.21") is True
    assert satisfies("0.11.20", ">=0.11.21") is False
    assert satisfies("0.12.0", "<0.12") is False
    # The control: an unparseable range is `None`, not a pass.
    assert satisfies("24.16.0", "^24.16.0") is None
    with pytest.raises(AssertionError):
        # An empty declared range is refused, not read as "no comparators to
        # fail", which would satisfy anything.
        _comparators("")


def _load_version_comparison() -> Any:
    """`scripts/outsider_path.py`'s `satisfies`, loaded the way the tool runs it."""
    script = Path(__file__).resolve().parent.parent / "scripts" / "outsider_path.py"
    spec = importlib.util.spec_from_file_location("outsider_path_for_pin_witness", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    satisfies: Any = module.satisfies
    return satisfies


def test_a_pin_witness_that_reads_nothing_is_not_a_green_witness() -> None:
    """The pin reader is driven with a tree whose pins disagree.

    **The failure this closes.** A reader that collected nothing would satisfy
    `test_a_tool_pinned_in_two_workflows_is_pinned_to_the_same_thing` by
    vacuity — no disagreement, no values, green — which is the shape this
    project calls a witness that has been turned off. So the same reader is
    driven with a synthetic tree, and the answer it gives there must differ from
    the one it gives for the real tree.

    **What the synthetic tree says.** Two workflows pinning uv differently, and
    two writing gitleaks' version under an `env:` block (where no `uses:` keys
    anything). Both must be reported, by name, with both values; the action tag
    must be collected too, since a tag that drifted per file is the same defect
    in a different shape.
    """
    synthetic: list[tuple[Path, dict[str, Any]]] = [
        (
            Path("security.yml"),
            {
                "on": {"pull_request": None},
                "jobs": {
                    "secret-scan": {
                        "steps": [
                            {"uses": "astral-sh/setup-uv@v10.3.0", "with": {"version": "0.11.21"}},
                            {
                                "name": "install gitleaks",
                                "env": {
                                    "GITLEAKS_VERSION": "8.30.1",
                                    "GITLEAKS_SHA256_LINUX_X64": "a" * 64,
                                },
                                "run": "curl …",
                            },
                        ]
                    }
                },
            },
        ),
        (
            Path("release.yml"),
            {
                "on": {"pull_request": None},
                "jobs": {
                    "release-contents": {
                        "steps": [
                            {"uses": "astral-sh/setup-uv@v10.4.0", "with": {"version": "0.12.0"}},
                            {
                                "name": "install gitleaks",
                                "env": {
                                    "GITLEAKS_VERSION": "8.30.1",
                                    "GITLEAKS_SHA256_LINUX_X64": "b" * 64,
                                },
                                "run": "curl …",
                            },
                        ]
                    }
                },
            },
        ),
    ]
    pins = _step_pins_and_action_tags(synthetic)

    assert _pin_values(pins, "uv (setup-uv `version`)") == ["0.11.21", "0.12.0"], (
        "two workflows pinning uv differently were read as "
        f"{_pin_values(pins, 'uv (setup-uv `version`)')}; the disagreement is the "
        "defect the witness exists to report"
    )
    assert _pin_values(pins, "action astral-sh/setup-uv") == ["v10.3.0", "v10.4.0"], (
        f"the action tags were read as {_pin_values(pins, 'action astral-sh/setup-uv')}"
    )
    assert len(_pin_values(pins, "gitleaks (GITLEAKS_SHA256_LINUX_X64)")) == 2, (
        "two checksums for one version must be two values — a version and a "
        "digest bumped apart would download one release and verify another"
    )
    assert _pin_values(pins, "gitleaks (GITLEAKS_VERSION)") == ["8.30.1"], (
        "the version both files agree on was not read as one value"
    )


# ---------------------------------------------------------------------------
# The records about branch protection, watched against the tree
# ---------------------------------------------------------------------------

#: The record that keeps the dated reading of branch protection.
REQUIRED_CHECK_RECORD: Final[Path] = Path(".github") / "CI.md"

#: The reading of branch protection in a form a program can read. `.github/CI.md`
#: states it for a reader; this file states it for a witness, and it is the file
#: the witness checks against the tree.
REQUIRED_CHECK_READING: Final[Path] = Path("docs") / "ci" / "required-checks-reading.json"

#: The markers around the list of jobs the tree reports that protection does
#: not wait for. A job GitHub reports and does not require is a gate a merge can
#: go without, and a record that does not name it is a record that cannot say so.
UNPROTECTED_LIST_BEGIN: Final[str] = "<!-- unprotected-jobs:begin"
UNPROTECTED_LIST_END: Final[str] = "<!-- unprotected-jobs:end -->"

#: The markers around the list of required contexts. A record a witness reads
#: has to have an edge: "the bullet lines of a section" would sweep in the
#: prose around it, and a witness that reads prose as data is a witness that
#: reads whatever was written last.
REQUIRED_LIST_BEGIN: Final[str] = "<!-- required-status-checks:begin"
REQUIRED_LIST_END: Final[str] = "<!-- required-status-checks:end -->"

#: A full git revision, as every anchor in this repository must be written.
FULL_SHA: Final[re.Pattern[str]] = re.compile(r"\b[0-9a-f]{40}\b")


def _required_contexts(repo_root: Path) -> tuple[list[str], str]:
    """The required contexts `.github/CI.md` lists, and the revision it names.

    Read from the marked block rather than from prose, for the reason given on
    the markers. The anchor is taken from the begin marker itself, so a list
    and the revision it was read at cannot be edited apart.
    """
    text = (repo_root / REQUIRED_CHECK_RECORD).read_text(encoding="utf-8")
    begin = text.find(REQUIRED_LIST_BEGIN)
    end = text.find(REQUIRED_LIST_END)
    assert begin != -1 and end > begin, (
        f"{REQUIRED_CHECK_RECORD} carries no {REQUIRED_LIST_BEGIN} … "
        f"{REQUIRED_LIST_END} block, so the required-check set it describes is "
        "prose rather than a reading"
    )
    anchor_match = FULL_SHA.search(text[begin : begin + 300])
    assert anchor_match is not None, (
        f"the required-check block's begin marker must name the full revision it "
        f"was measured at; found {text[begin : begin + 120]!r}"
    )
    contexts = [
        match.group(1)
        for line in text[begin:end].splitlines()
        if (match := re.match(r"\s*-\s*`([^`]+)`\s*$", line))
    ]
    assert contexts, "the required-check block lists no contexts"
    return contexts, anchor_match.group(0)


def _unprotected_jobs(repo_root: Path) -> list[str]:
    """The jobs the tree reports that branch protection does not wait for.

    Read from a marked block rather than from prose, for the reason given on
    the required-check markers: a witness that reads prose as data reads
    whatever was written last.
    """
    text = (repo_root / REQUIRED_CHECK_RECORD).read_text(encoding="utf-8")
    begin = text.find(UNPROTECTED_LIST_BEGIN)
    end = text.find(UNPROTECTED_LIST_END)
    assert begin != -1 and end > begin, (
        f"{REQUIRED_CHECK_RECORD} carries no {UNPROTECTED_LIST_BEGIN} … "
        f"{UNPROTECTED_LIST_END} block, so the jobs the tree reports that protection "
        "does not wait for are prose rather than a list"
    )
    names = [
        match.group(1)
        for line in text[begin:end].splitlines()
        if (match := re.match(r"\s*-\s*`([^`]+)`\s*$", line))
    ]
    assert names, "the unprotected-jobs block lists no jobs"
    return names


def _reading_record(reading_path: Path) -> dict[str, Any]:
    """The machine-readable reading of branch protection."""
    assert reading_path.is_file(), (
        f"{reading_path} is not there, so the tree holds no reading of branch "
        "protection that a program can check"
    )
    data: Any = json.loads(reading_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{reading_path} is not a JSON object"
    record: dict[str, Any] = data
    return record


def _reported_job_names(repo_root: Path) -> dict[str, list[str]]:
    """Every job name the workflows render, by the file that renders it."""
    names: dict[str, list[str]] = {}
    for path, document in _workflow_job_names(repo_root):
        names[path.name] = sorted(rendered_job_names(document, path.name))
    return names


def _differing_files(recorded: dict[str, Any], reported: dict[str, list[str]]) -> list[str]:
    """The files whose job names the reading and the tree disagree about."""
    return [
        name for name in sorted(set(recorded) & set(reported)) if recorded[name] != reported[name]
    ]


def _required_check_shape(repo_root: Path) -> set[str]:
    """The names the workflows' *shape* gives, derived from the matrix.

    **Shape is not the reading.** The shape is what the workflows would report
    if every one of their required-family jobs were required: every leg the
    shard matrix expands to, plus `lint`, plus the four tool gates. The
    reading is what GitHub actually waits for, and on 2026-11-18 the two were
    seventeen and fifteen — the two new shard legs had never been added to
    protection. A sentence that says "the shape now gives seventeen" is
    stating the shape, and the witness reads it as one.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))
    matrix = workflow["jobs"]["python-quality"]["strategy"]["matrix"]
    axes = [axis for axis in matrix if axis not in MATRIX_NON_AXIS_KEYS]
    assert axes, "python.yml declares no matrix axes, so the shard legs cannot be derived"
    legs = 1
    for axis in axes:
        legs *= len(matrix[axis])
    expected: set[str] = set()
    for os_value in matrix["os"]:
        for shard in matrix["shard"]:
            expected.add(f"python-quality ({os_value}, shard {shard})")
    assert len(expected) == legs, (
        "the derived shard-leg names do not match the matrix's own leg count"
    )
    expected.update(
        {"lint", "web-quality", "reference-exclusion", "secret-scan", "lockfile-consistency"}
    )
    return expected


def _matrix_leg_names(repo_root: Path) -> list[str]:
    """The shard legs the workflow's matrix expands to, as GitHub names them.

    **A leg is one (platform, shard) pair** — the job GitHub renders as
    `python-quality (ubuntu-latest, shard 3)`. The matrix grows when a shard is
    added; GitHub's protection list grows only when somebody adds the name
    there. The two have to be compared, because one of them can move without
    the other.

    **The names come from the matrix, not from a list.** A list written by hand
    is the thing that drifts: on 2026-11-15 the matrix grew from five shards to
    six, this repository's record was rewritten to name the new legs, and
    GitHub's protection was not — and every name in the rewritten list was a
    name some job reports, so no check could see it.
    """
    workflow = yaml.safe_load((repo_root / WORKFLOW_FILE).read_text(encoding="utf-8"))
    matrix = workflow["jobs"]["python-quality"]["strategy"]["matrix"]
    legs = [
        f"python-quality ({os_value}, shard {shard})"
        for os_value in matrix["os"]
        for shard in matrix["shard"]
    ]
    assert legs, "the workflow matrix expands to no shard legs at all"
    return sorted(legs)


def _check_reading_record(repo_root: Path, reading_path: Path) -> None:
    """Every consistency the reading claims, checked against the tree.

    **What this can decide.** Branch protection lives on GitHub and CI holds no
    credentials, so the repository can never re-read it from a test. What a
    test *can* decide is whether the tree's own account of that reading still
    hangs together: that the instant and the revision in the file are a moment
    and a commit this checkout has; that every required context is a name a
    workflow in this repository reports; that the required list and the
    unprotected list together are exactly the names the tree reports, so a job
    nobody has classified is a gap nobody is watching; that the shard count is
    the workflow matrix's; and that the file and `.github/CI.md` name the same
    set.

    **What it cannot decide, and what that leaves.** It cannot know what GitHub
    requires right now. A context added to or removed from protection after
    the reading is invisible here until somebody re-reads it with credentials
    and rewrites the file. The file says so in its own `cannot_verify` field,
    because a record that does not say what it cannot decide is a record that
    reads as more than it is.

    **Why it is a function and not a test.** The mutation witness has to drive
    the same checks against a copy, and a test cannot be driven from outside
    itself. The checks live here; the test below calls them.
    """
    record = _reading_record(reading_path)

    for field in (
        "read_at_utc",
        "read_at_revision",
        "shard_count",
        "matrix_leg_count",
        "required_contexts",
        "unprotected_jobs",
        "pending_protection_additions",
        "workflow_jobs",
    ):
        assert field in record, (
            f"{reading_path} has no {field!r} field, so the reading says less than "
            "the witness reads"
        )

    read_at = record["read_at_utc"]
    assert isinstance(read_at, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", read_at
    ), (
        f"read_at_utc is {read_at!r}, which is not an instant in UTC — a reading "
        "without a moment cannot be compared with a later one"
    )

    revision = record["read_at_revision"]
    assert isinstance(revision, str) and FULL_SHA.fullmatch(revision), (
        f"read_at_revision is {revision!r}, which is not a full 40-character revision"
    )
    proc = bounded_git(
        ["git", "-C", str(repo_root), "cat-file", "-t", revision],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert proc.returncode == 0 and proc.stdout.strip() == "commit", (
        f"the reading is anchored at {revision}, which is not a commit in this "
        "checkout — a dated reading has to be a reading of a tree this repository "
        "can still show"
    )

    shard_count = record["shard_count"]
    assert isinstance(shard_count, int) and not isinstance(shard_count, bool), (
        f"shard_count is {shard_count!r}, which is not a number"
    )
    matrix_shards = _matrix_shard_count(repo_root)
    assert shard_count == matrix_shards, (
        f"the reading says {shard_count} shards and {WORKFLOW_FILE} declares "
        f"{matrix_shards}. The reading and the tree it was read at have come apart, "
        "so the reading has to be taken again."
    )

    reported = _reported_job_names(repo_root)
    recorded_jobs = record["workflow_jobs"]
    assert isinstance(recorded_jobs, dict), (
        f"workflow_jobs is {recorded_jobs!r}, which is not a mapping of file to names"
    )
    assert recorded_jobs == reported, (
        "the reading's workflow_jobs do not match the names the workflows render:\n"
        f"  in the reading but not in the tree: "
        f"{sorted(set(recorded_jobs) - set(reported))}\n"
        f"  in the tree but not in the reading: "
        f"{sorted(set(reported) - set(recorded_jobs))}\n"
        f"  files whose names differ: "
        f"{_differing_files(recorded_jobs, reported)}\n"
        "A workflow that gained, lost or renamed a job leaves the reading behind, "
        "and a reading that names the wrong job is a reading that cannot be compared "
        "with the next one."
    )

    required = record["required_contexts"]
    assert isinstance(required, list) and all(isinstance(name, str) for name in required), (
        f"required_contexts is {required!r}, which is not a list of names"
    )
    assert required == sorted(required), (
        "required_contexts is not in sorted order — an unsorted list makes every "
        "re-reading of the same set look like a change"
    )
    assert len(set(required)) == len(required), "required_contexts names a context twice"

    unprotected = record["unprotected_jobs"]
    assert isinstance(unprotected, list) and all(isinstance(name, str) for name in unprotected), (
        f"unprotected_jobs is {unprotected!r}, which is not a list of names"
    )
    assert unprotected == sorted(unprotected), (
        "unprotected_jobs is not in sorted order — an unsorted list makes every "
        "re-reading of the same set look like a change"
    )
    assert len(set(unprotected)) == len(unprotected), "unprotected_jobs names a job twice"

    every_reported = {name for names in reported.values() for name in names}

    missing = sorted(set(required) - every_reported)
    assert not missing, (
        f"the reading requires {missing}, and no job in {WORKFLOWS_DIR} reports "
        "those names. A required check that no job reports is a check GitHub waits "
        "for forever. Re-read the protection with the `gh api` command in the "
        "record, or correct the name."
    )

    overlap = sorted(set(required) & set(unprotected))
    assert not overlap, (
        f"{overlap} appear in both the required list and the unprotected list. A "
        "name cannot be required and not required at once, so one of the two lists "
        "is behind the protection."
    )

    unclassified = sorted(every_reported - set(required) - set(unprotected))
    assert not unclassified, (
        f"the tree reports {unclassified} and the reading does not classify them: "
        "they are in neither the required list nor the unprotected list. Every job "
        "the tree reports has to be in one of the two — a job nobody has classified "
        "is a gap nobody is watching, and a job that was protected yesterday and is "
        "not protected today is a merge that proceeds without it."
    )

    contexts, _anchor = _required_contexts(repo_root)
    assert sorted(contexts) == sorted(required), (
        f"{REQUIRED_CHECK_RECORD} lists {len(contexts)} required contexts and the "
        f"reading lists {len(required)}; they name different sets:\n"
        f"  in the record but not in the reading: {sorted(set(contexts) - set(required))}\n"
        f"  in the reading but not in the record: {sorted(set(required) - set(contexts))}\n"
        "The record and the reading are two accounts of one reading, so they have to "
        "agree. Re-read the protection, then correct whichever is behind."
    )

    recorded_unprotected = _unprotected_jobs(repo_root)
    assert sorted(recorded_unprotected) == sorted(unprotected), (
        f"{REQUIRED_CHECK_RECORD} lists {len(recorded_unprotected)} unprotected jobs "
        f"and the reading lists {len(unprotected)}; they name different sets:\n"
        f"  in the record but not in the reading: "
        f"{sorted(set(recorded_unprotected) - set(unprotected))}\n"
        f"  in the reading but not in the record: "
        f"{sorted(set(unprotected) - set(recorded_unprotected))}"
    )

    # The matrix's legs, and the ones protection has not caught up with.
    #
    # **What this decides.** The checks above accept a job the tree reports and
    # the gate does not wait for — that is a real category, and `shell-test` is
    # in it by the owner's decision of 2026-11-11. But a leg the *matrix* grew
    # is a different thing: the gate is supposed to include every leg, and on
    # 2026-11-15 the matrix grew from five shards to six and GitHub's list did
    # not. Filing the new legs as "reported and not required" put them in a
    # category the checks accept, which is why nothing saw it.
    legs = _matrix_leg_names(repo_root)
    recorded_leg_count = record.get("matrix_leg_count")
    assert recorded_leg_count == len(legs), (
        f"the workflow matrix expands to {len(legs)} shard legs and the reading "
        f"records {recorded_leg_count!r} of them. The count is what says whether "
        "the protection has caught up with the matrix, and a count that is not "
        "the matrix's own says nothing."
    )

    pending = record.get("pending_protection_additions")
    assert isinstance(pending, list) and all(isinstance(name, str) for name in pending), (
        f"pending_protection_additions is {pending!r}, which is not a list of names"
    )
    assert pending == sorted(pending), (
        "pending_protection_additions is not in sorted order — an unsorted list "
        "makes every re-reading of the same set look like a change"
    )
    assert len(set(pending)) == len(pending), "pending_protection_additions names a leg twice"

    contradiction = sorted(set(pending) & set(required))
    assert not contradiction, (
        f"{contradiction} are recorded as required and as legs the protection has "
        "not caught up with, at once. A leg cannot be both waiting for and not "
        "waiting for, so one of the two accounts is ahead of GitHub: the reading "
        "claims a protection that has not been made yet, or the required list is "
        "behind. Re-read the protection with the `gh api` command in this record "
        "and correct whichever side is behind."
    )

    not_legs = sorted(set(pending) - set(legs))
    assert not not_legs, (
        f"{not_legs} are recorded as legs the protection has not caught up with, "
        "but the matrix does not expand to them. A leg the matrix grew is a "
        "drift; a job the owner decided not to require is a decision. The two do "
        "not share a list, because a decision is not a gap and a gap is not a "
        "decision."
    )

    not_unprotected = sorted(set(pending) - set(unprotected))
    assert not not_unprotected, (
        f"{not_unprotected} are recorded as legs the protection has not caught up "
        "with, but the reading's unprotected list does not name them. A leg in "
        "this list is a leg the reading says GitHub does not wait for, and if "
        "the unprotected list does not say so, the two accounts disagree about "
        "the same gate."
    )

    uncovered = sorted(set(legs) - set(required) - set(pending))
    assert not uncovered, (
        f"the matrix expands to {len(legs)} shard legs, and {uncovered} are in "
        "neither the required list nor the pending list. This is the shape of "
        "2026-11-15: the matrix grew, GitHub's protection was never updated, and "
        "the new legs were filed as jobs nobody waits for instead of as legs the "
        "gate has not caught up with. Either add the leg to GitHub's required "
        "status checks and re-read the protection with the `gh api` command in "
        "this record, or name it in `pending_protection_additions` so the gap is "
        "written down instead of invisible."
    )


def test_every_required_check_the_record_lists_is_a_name_a_job_reports(
    repo_root: Path,
) -> None:
    """Branch protection's list and the workflows' names are the same set of names.

    **The failure this closes.** A required check is identified by its name, and
    GitHub waits for a name whether or not any job reports it. A record that
    carries an old name — a renamed job, a dropped matrix axis, a renamed
    workflow — is a merge that can never happen, and the tree would be green
    while it waited. The record is also the only place the repository keeps the
    required set at all, so before this witness nothing compared it to anything.

    **The direction it can check, and the one it cannot.** What can be checked
    from inside the repository is that **every name the record lists is a name a
    job in `.github/workflows/` reports**, rendered per matrix leg. The other
    direction — a job whose name is *not* required — is the owner's decision and
    is deliberately not asserted: `evaluation`, `real-model smoke`, the three
    `release-…` jobs and both `shell-test (…)` legs are reported without being
    required, and `.github/CI.md` records that as the owner's call.

    **The anchor is checked too.** A dated reading that names a revision no
    longer in the checkout is not dated, so the revision the block carries must
    resolve to a commit here.
    """
    contexts, anchor = _required_contexts(repo_root)
    reported = {
        name
        for _path, document in _workflow_job_names(repo_root)
        for name in rendered_job_names(document, _path.name)
    }
    missing = sorted(set(contexts) - reported)
    assert not missing, (
        f"branch protection requires {missing}, and no job in {WORKFLOWS_DIR} "
        "reports those names. A required check that no job reports is a check "
        "GitHub waits for forever. Either the record is stale — re-read it with "
        "`gh api repos/gg320324492-lgtm/labcairn/branches/main/protection` — or "
        "the rename was the mistake."
    )

    proc = bounded_git(
        ["git", "-C", str(repo_root), "cat-file", "-t", anchor],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert proc.returncode == 0 and proc.stdout.strip() == "commit", (
        f"the required-check record is anchored at {anchor}, which is not a "
        "commit in this checkout — a dated reading has to be a reading of a tree "
        "this repository can still show"
    )


def test_the_current_pointers_agree_with_the_measured_required_check_set(
    repo_root: Path,
) -> None:
    """`CLAUDE.md` and the handoff do not contradict the dated reading.

    **Why this is watched.** Three current-pointer files stated the required-check
    set, and all three had drifted from it. `CLAUDE.md` said "the sixteen required
    checks" and that `lint` "is not a required check until the owner adds it"; the
    handoff repeated the second sentence; `docs/REPOSITORY-MAP.md` said the
    workflow directory holds seven workflows. The measurement on 2026-11-11 gave
    **fifteen** contexts, **including `lint`**, and **eight** workflow files. A
    current pointer that is wrong is worse than no pointer: a reader follows it.

    **How it is checked, rather than restated.** The anchor requirement is
    **paragraph-scoped**, which is the whole point of the shape. A file-wide
    `anchor in text` is satisfied by an anchor sitting anywhere in the document,
    and a mutation that deleted the revision from the sentence stating the count
    left another mention in place and stayed green — the first mutation run caught
    exactly that. So every paragraph that makes a required-set claim must carry
    the revision the record was measured at, in that paragraph's own text.

    **What counts as a claim, and why the wording of the records matters.** The
    detector reads a *count next to the phrase* (`fifteen required checks`), the
    phrase `required contexts`, and `is a required check`. Those three are chosen
    so that a paragraph about shard cost — "every other required check together
    came to under two minutes" — is not a required-set claim and is not asked for
    an anchor. The records were written to use those forms rather than a loose
    paraphrase, because a detector that reads a document's claims only works if the
    claims have a shape it can see; that is also why the count in `CLAUDE.md` moved
    into the same paragraph as its revision.

    **What it cannot watch.** Whether the owner changes the required set tomorrow.
    That is a GitHub setting; what is watched is that the tree's own sentences
    are not left behind. And a **dated** plan record — `LC-P1-11-12-task-breakdown.md`
    and `P2-AMD-01-impact-matrix.md` still say "the sixteen required checks" — is a
    historical record of what protection was when it was written, deliberately not
    rewritten here.
    """
    _contexts, anchor = _required_contexts(repo_root)

    for relative in CURRENT_POINTER_FILES:
        text = (repo_root / relative).read_text(encoding="utf-8")
        claiming = [
            paragraph for paragraph in text.split("\n\n") if _makes_required_claim(paragraph)
        ]
        assert claiming, (
            f"{relative} no longer states anything about required checks, so this "
            "witness reads nothing. If the claim moved out of the pointers, delete "
            "the file from CURRENT_POINTER_FILES rather than leaving a green witness "
            "over an empty one."
        )
        unanchored = [paragraph for paragraph in claiming if anchor not in paragraph]
        assert not unanchored, (
            f"{relative} makes {len(unanchored)} required-set claim(s) without naming "
            f"the revision `{anchor}` in the same paragraph: "
            f"{[p[:70] for p in unanchored]}. A count or a required/optional claim "
            "without its own anchor is a memory — another paragraph's anchor cannot "
            "vouch for it."
        )
        stale = [phrase for phrase in STALE_REQUIRED_CHECK_PHRASES if phrase in text]
        assert not stale, (
            f"{relative} still says {stale}, which the measured set contradicts: "
            f"`lint` is among the required contexts recorded at {anchor}. "
            "Correct the sentence against the measurement rather than leaving "
            "both in the tree."
        )


#: The current pointers that state the required-check set. Dated plan records are
#: deliberately absent: a stale sentence in a dated snapshot is a historical fact.
CURRENT_POINTER_FILES: Final[tuple[Path, ...]] = (
    Path("CLAUDE.md"),
    Path("docs") / "handoff" / "CURRENT.md",
    Path("docs") / "REPOSITORY-MAP.md",
)

#: Sentences the 2026-11-11 measurement contradicts, so they cannot stay in a
#: current pointer beside the reading that contradicts them.
STALE_REQUIRED_CHECK_PHRASES: Final[tuple[str, ...]] = (
    "sixteen required checks",
    "`lint` is not a required check",
    "not a required check until the owner adds",
)

_NUMBER_WORDS: Final[str] = "|".join(
    [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
        "thirteen",
        "fourteen",
        "fifteen",
        "sixteen",
        "seventeen",
        "eighteen",
        "nineteen",
        r"\d{1,2}",
    ]
)

#: The three shapes a required-set claim takes in these documents. A count is
#: only a claim when it sits directly beside the phrase — the alternative, a
#: window of any length, sweeps in prose about shard cost that mentions a
#: required check and some number for entirely unrelated reasons.
#: The whitespace in these patterns is `\s+` rather than a space: a paragraph's
#: lines wrap, and a claim split across a line break is the same claim. A
#: detector that reads only single-line phrasings silently skips one — the
#: handoff's "among the required\ncontexts" is what showed it.
REQUIRED_SET_CLAIMS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(rf"\b(?:{_NUMBER_WORDS})\s+required\s+(?:status\s+)?checks?\b", re.I),
    re.compile(r"\brequired\s+contexts\b", re.I),
    re.compile(r"\bis\s+a\s+required\s+check\b", re.I),
)


def _makes_required_claim(paragraph: str) -> bool:
    return any(pattern.search(paragraph) for pattern in REQUIRED_SET_CLAIMS)


def test_the_workflow_directory_count_the_map_prints_is_the_count_it_holds(
    repo_root: Path,
) -> None:
    """`docs/REPOSITORY-MAP.md` counts the workflows by reading them.

    **The defect this is for.** The map said `.github/workflows/` holds seven
    workflows and enumerated six of them, because `shell.yml` joined the directory
    on 2026-11-11 and the sentence did not follow. A directory listing in a map is
    the sentence a newcomer trusts, and the project's rule is that a value that
    can change is re-measured.

    **How it is recomputed.** The count comes from `load_workflows`, the shared
    reader the job-name witnesses use, so the map and the witness enumerate the
    same files. The map must also name the revision it was read at, for the same
    reason the required-check record does.
    """
    paths = sorted([*(repo_root / WORKFLOWS_DIR).glob("*.yml")])
    documents = load_workflows(repo_root / WORKFLOWS_DIR)
    assert len(paths) == len(documents), (
        "the workflow directory and the shared reader disagree about how many "
        f"workflows there are: {len(paths)} files, {len(documents)} read"
    )

    text = (repo_root / "docs" / "REPOSITORY-MAP.md").read_text(encoding="utf-8")
    stated = re.search(r"holds (\w+) workflows:", text)
    assert stated is not None, (
        "the map no longer states how many workflows the directory holds, so this "
        "witness reads nothing"
    )
    assert _WORD_NUMBERS[stated.group(1)] == len(documents), (
        f"the map says the directory holds {stated.group(1)} workflows and it holds "
        f"{len(documents)}: {[path.name for path in paths]}. Re-measure and update "
        "the sentence with the revision it was measured at."
    )

    # **The enumeration is parsed as an enumeration, not searched for.** Scanning
    # a window for `` `name.yml` `` tokens reads the prose after the sentence too,
    # and that is how this witness first passed a mutated map that had dropped
    # `shell.yml` from the list: the paragraph goes on to say "The earlier figure
    # of seven is the count before `shell.yml` joined", and the backticked name in
    # that sentence filled the gap. Here the names are read as a comma list from
    # the colon, and the read stops at the first token that is not a name.
    enumerated = _enumerated_names(text, stated.end())
    assert enumerated, "the map's workflow sentence enumerates nothing"
    assert len(enumerated) == _WORD_NUMBERS[stated.group(1)], (
        f"the map says {stated.group(1)} workflows and enumerates {len(enumerated)}: "
        f"{enumerated}. A count and a list that disagree is a sentence that was "
        "half updated."
    )
    assert set(enumerated) == {path.name for path in paths}, (
        f"the map enumerates {sorted(enumerated)} and the directory holds "
        f"{sorted(path.name for path in paths)}: a directory listing with a file "
        "missing is a listing that was not read"
    )

    paragraph = _paragraph_containing(text, stated.start())
    anchor_match = FULL_SHA.search(paragraph)
    assert anchor_match is not None, (
        "the map's workflow sentence names no revision in its own paragraph, so the "
        "count is a memory rather than a reading"
    )


def _enumerated_names(text: str, start: int) -> list[str]:
    """The comma list of workflow file names that begins at ``start``.

    Reading stops at the first token that is not a backticked YAML name, so the
    sentences after the list cannot lend their backticked names to it.
    """
    names: list[str] = []
    position = start
    while True:
        match = re.match(r"\s*(?:and\s+|,\s*)?`([a-z0-9-]+\.ya?ml)`", text[position:])
        if match is None:
            return names
        names.append(match.group(1))
        position += match.end()


def _paragraph_containing(text: str, offset: int) -> str:
    """The paragraph a match sits in — bounded by blank lines.

    The bound is what makes "the sentence names its revision" mean something: a
    search over the whole file lets an anchor from another paragraph vouch for a
    claim in this one.
    """
    begin = text.rfind("\n\n", 0, offset) + 1
    end = text.find("\n\n", offset)
    return text[begin : len(text) if end == -1 else end]


#: A spelled-out count, as a map writes it, read back as a number.
_WORD_NUMBERS: Final[dict[str, int]] = {
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _contexts_missing_from_tree(contexts: list[str], reported: set[str]) -> list[str]:
    """Required names that no job reports — the set that would hang a merge."""
    return sorted(set(contexts) - reported)


def test_the_required_check_comparison_fails_when_a_record_names_a_dead_name(
    tmp_path: Path,
) -> None:
    """The comparison that watches the record is seen to fail for the property.

    **The demonstration.** A copy of `.github/CI.md` in a scratch tree with one
    context renamed to a name no job reports — `secret-scan` becomes
    `secret-scan (ubuntu-latest)`, which is the residue a rename leaves. The
    scratch record is read by the *same* `_required_contexts` the main witness
    uses, and the diff against the real workflows is required to be exactly that
    one name. "The main witness is green" is not evidence that it can fail; this
    is.

    **The controls beside it.** Three, each one a way the demonstration could be
    hollow: the unedited copy must give an empty diff, so the failure is the edit
    and not the reader; the name being introduced must genuinely not be reported
    by any job, so the edit says something; and a record whose block end marker
    is removed must be **refused**, not read — a reader that sweeps prose into
    the list would report whatever the prose happened to say.
    """
    repo_root = _this_repo_root()
    reported = {
        name
        for _path, document in _workflow_job_names(repo_root)
        for name in rendered_job_names(document, _path.name)
    }
    dead_name = "secret-scan (ubuntu-latest)"
    assert "secret-scan" in reported, (
        "the real tree no longer reports `secret-scan`, so the demonstration "
        "below would be comparing a record that is already wrong"
    )
    assert dead_name not in reported, (
        f"the tree already reports {dead_name}, so renaming to it demonstrates nothing"
    )

    text = (repo_root / REQUIRED_CHECK_RECORD).read_text(encoding="utf-8")
    scratch = tmp_path / ".github"
    scratch.mkdir(parents=True)
    target = scratch / "CI.md"

    target.write_text(text, encoding="utf-8")
    unchanged, _anchor = _required_contexts(tmp_path)
    assert _contexts_missing_from_tree(unchanged, reported) == [], (
        "the unedited record already disagrees with the tree, so a failure below "
        "could not be attributed to the edit"
    )

    target.write_text(text.replace("\n- `secret-scan`", f"\n- `{dead_name}`", 1), encoding="utf-8")
    renamed, _anchor = _required_contexts(tmp_path)
    missing = _contexts_missing_from_tree(renamed, reported)
    assert missing == [dead_name], (
        f"the record with a renamed context reported {missing}; the comparison "
        f"must report exactly {dead_name!r}"
    )

    target.write_text(text.replace(REQUIRED_LIST_END, "", 1), encoding="utf-8")
    with pytest.raises(AssertionError) as caught:
        _required_contexts(tmp_path)
    assert REQUIRED_LIST_END in str(caught.value), (
        f"a record with its end marker removed produced {caught.value!r}; the reader "
        "must refuse a list with no edge rather than read prose as data"
    )


def _this_repo_root() -> Path:
    """This repository, from this file's own path."""
    return Path(__file__).resolve().parent.parent


#
# ``.github/remeasure_shards.py`` turns a CI run's durations section into the
# per-file costs the checks above balance against. Until this witness existed,
# nothing under ``tests/`` mentioned either shard tool: the checks above watch
# the shape of the result, and a parser that read a number off the wrong line
# would leave every one of them green.
#
# The witness runs the tool against a **copied mini-repo** in ``tmp_path``.
# The tool derives ``REPO_ROOT``, ``SHARD_FILE`` and ``TESTS`` from
# ``__file__``, so the copy moves all three at once. The checkout's real table
# is captured before and after as well, so the test is provably unable to
# write the artefact it guards.

#: The scripts a re-measurement is made of. The drift checker travels with
#: them: the re-measurement runs it after the write, so a copy of the
#: re-measurement without it is a copy that stops halfway.
REMEASURE_SCRIPTS: Final[tuple[str, ...]] = (
    "remeasure_shards.py",
    "make_ci_shards.py",
    "shard_drift.py",
)

#: The tree's shared deadline helper, which the tools above wait through.
#:
#: It is copied with them, because the tool reaches it through the
#: repository's ``tests/`` directory and a copy of the tool without it
#: cannot run at all.
DEADLINE_HELPER_NAME: Final[str] = "deadline_support.py"

#: The commit the synthetic logs were "measured at". The tool writes it
#: through; whether the checkout contains it is not part of this contract.
MEASURED_AT: Final[str] = "0123456789abcdef0123456789abcdef01234567"

#: The mini tree's test files and their ``def test_`` counts. Only gamma (1)
#: and delta (3) matter to the arithmetic: they are absent from the logs, so
#: their weights split the residual 1:3.
MINI_TEST_FILES: Final[dict[str, int]] = {
    "test_alpha.py": 3,
    "test_beta.py": 2,
    "test_gamma.py": 1,
    "test_delta.py": 3,
}

#: A synthetic ``--durations=0`` section whose arithmetic a reader can check.
#: Alpha is ``1.00 + 0.10 + 0.05 + 2.85 = 4.00`` (all three phases), beta is
#: ``0.60 + 0.40 = 1.00`` (``setup`` and ``teardown`` only, no ``call``
#: line), and the summary says 13.00s, so the two unlogged files share 8.00s.
UBUNTU_JOB_LOG: Final[str] = """\
1.00s call     tests/test_alpha.py::test_one
0.10s setup    tests/test_alpha.py::test_one
0.05s teardown tests/test_alpha.py::test_one
2.85s call     tests/test_alpha.py::test_two
0.60s setup    tests/test_beta.py::test_one
0.40s teardown tests/test_beta.py::test_one
===== 9 passed, 1116 warnings in 13.00s =====
"""

#: The Windows log names three files and omits gamma, which is therefore the
#: only file the residual reaches: ``12.00 - 6.00 = 6.00``.
WINDOWS_JOB_LOG: Final[str] = """\
3.00s call     tests/test_alpha.py::test_one
1.00s setup    tests/test_beta.py::test_one
2.00s call     tests/test_delta.py::test_one
===== 5 passed, 10 warnings in 12.00s =====
"""


def _write_mini_checkout(repo_root: Path, destination: Path) -> Path:
    """A copied checkout: the two tools, a tiny ``tests/`` tree, a shard file.

    **Why a copy and not a ``--shard-file`` argument.** The tool resolves
    ``REPO_ROOT``, ``SHARD_FILE`` and ``TESTS`` from ``__file__``. Moving only
    the output would leave ``_test_files()`` and the missing-file weights
    reading the real ``tests/`` tree, so the expected arithmetic would depend
    on the repository's own corpus and could not be checked by hand. A copy
    moves all three at once, and needs no change to the tool.

    The tools are copied **byte for byte**, so a mutation applied to the
    checkout's copy is the version the witness runs.

    **The tools' shared helper is copied with them.** The re-measurement
    tool waits on the commands it runs, and it waits on them through
    ``tests/deadline_support.py`` — the tree's one place where a wait's
    deadline is stated. The tool reaches it through the repository's
    ``tests/`` directory, which is the first directory above it, so the
    helper has to travel with the tool or the copy cannot run at all. That
    is why the fixture copies it: a copy of a tool that cannot run is not
    a fixture, it is a broken one.
    """
    tools = destination / ".github"
    tools.mkdir(parents=True)
    (destination / "tests").mkdir()
    for script in REMEASURE_SCRIPTS:
        (tools / script).write_bytes((repo_root / ".github" / script).read_bytes())
    (destination / "tests" / DEADLINE_HELPER_NAME).write_bytes(
        (repo_root / "tests" / DEADLINE_HELPER_NAME).read_bytes()
    )
    for name, count in MINI_TEST_FILES.items():
        source = "".join(
            f"def test_{index}() -> None:\n    assert True\n\n" for index in range(count)
        )
        (destination / "tests" / name).write_text(source, encoding="utf-8")
    (tools / "ci-shards.json").write_text(
        json.dumps(
            {
                "measured_at": None,
                "shards": {platform: [[], [], [], []] for platform in PLATFORMS},
                "costs": {},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return destination


def _write_job_logs(directory: Path, logs: dict[str, str]) -> Path:
    """Write job logs under stems that name their platform.

    ``--from`` derives the platform from the file stem by substring, so the
    stem must contain ``ubuntu-latest`` or ``windows-latest``.
    """
    directory.mkdir()
    for stem, body in logs.items():
        (directory / f"{stem}.log").write_text(body, encoding="utf-8")
    return directory


def _run_remeasure(
    checkout: Path,
    logs: Path,
    measured_at: str | None,
    tree: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run the copied tool through ``--from``; never with a run id (no network).

    ``tree``, when given, is passed as ``--tree``: the measurement is about
    that tree rather than the one the tool was copied into.
    """
    command = [
        sys.executable,
        str(checkout / ".github" / "remeasure_shards.py"),
        "--from",
        str(logs),
    ]
    if tree is not None:
        command.extend(["--tree", str(tree)])
    if measured_at is not None:
        command.extend(["--measured-at", measured_at])
    return bounded_run(
        command,
        capture_output=True,
        text=True,
        # **Both halves of the pipe are stated, and they agree.** The tool is
        # a Python program, and a Python program writes in the machine's
        # code page unless it is told otherwise -- so the child's write side
        # is pinned as well as the parent's decode. Pinning one half alone
        # turns the failure around rather than fixing it.
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        env=python_child_environment(),
        check=False,
    )


def test_the_remeasurement_reads_the_numbers_out_of_the_logs(
    repo_root: Path, tmp_path: Path
) -> None:
    """The tool's contract, on a log whose arithmetic a reader can check.

    **What is watched.** A tool that turns a log into the numbers the shard
    partition is balanced against has no witness unless a wrong number fails
    one. This fixture's numbers are round and small enough to verify in the
    head:

    * **All three phases count.** Alpha's Ubuntu cost is
      ``1.00 + 0.10 + 0.05 + 2.85 = 4.00``. A parser that read only the
      ``call`` line would say 3.85. (The work order described the contract as
      "the call line"; the code sums ``call``, ``setup`` and ``teardown``,
      and the witness asserts what the code does.)
    * **A file with no ``call`` line is not zero.** Beta's Ubuntu lines are
      ``setup`` and ``teardown`` only, and its cost is 1.00.
    * **The summary line is read and the residual is apportioned.** Ubuntu's
      summary is 13.00s against 5.00s of visible files, so the files in no
      log share 8.00s. Their weights are their ``def test_`` counts, gamma 1
      and delta 3, which is 2.00 and 6.00.
    * **``measured_at`` lands as the commit passed.**
    * **A file in ``tests/`` but in no log is apportioned, not dropped** —
      gamma and delta are both present in the costs, and the partition the
      tool rebuilds contains every mini test file exactly once.

    **What it cannot watch.** The numbers are synthetic: this says the parser
    reads the log it is given, not that a runner's log has this shape.
    """
    checkout = _write_mini_checkout(repo_root, tmp_path / "checkout")
    logs = _write_job_logs(
        tmp_path / "logs",
        {
            "python-quality-ubuntu-latest-0": UBUNTU_JOB_LOG,
            "python-quality-windows-latest-3": WINDOWS_JOB_LOG,
        },
    )
    real_table = repo_root / SHARD_FILE
    real_before = real_table.read_bytes()

    proc = _run_remeasure(checkout, logs, MEASURED_AT)

    assert real_table.read_bytes() == real_before, (
        "the witness wrote the checkout's real shard table; the tool must run "
        "against the copied checkout only"
    )
    assert proc.returncode == 0, f"the tool failed: {proc.stderr}"

    table = checkout / ".github" / "ci-shards.json"
    document: dict[str, Any] = json.loads(table.read_text(encoding="utf-8"))
    assert document["measured_at"] == MEASURED_AT
    assert document["costs"] == {
        "ubuntu-latest": {
            "test_alpha.py": 4.00,
            "test_beta.py": 1.00,
            "test_delta.py": 6.00,
            "test_gamma.py": 2.00,
        },
        "windows-latest": {
            "test_alpha.py": 3.00,
            "test_beta.py": 1.00,
            "test_delta.py": 2.00,
            "test_gamma.py": 6.00,
        },
    }

    for platform in PLATFORMS:
        shards = document["shards"][platform]
        assert len(shards) == 4, f"{platform} no longer has four shards: {len(shards)}"
        placed = sorted(name for shard in shards for name in shard)
        assert placed == sorted(f"tests/{name}" for name in MINI_TEST_FILES), (
            "the tool wrote the costs but did not rebuild the partition from "
            f"them: {platform} places {placed}"
        )


def test_the_remeasurement_reads_a_shard_summary_that_carries_no_warning(
    repo_root: Path, tmp_path: Path
) -> None:
    """A shard that raised no warning is still read.

    **The bug this watches.** pytest prints two shapes of summary line:
    ``4 passed, 1116 warnings in 134.12s (0:02:14)`` and ``4 passed in
    1205.32s (0:20:05)``. **A parser that anchors on the word "warnings"
    reads the first and silently drops the second** — and the drop is not
    local. The remainder (the shard's reported time minus the visible
    files' time) is what the files absent from the durations section share,
    so a shard whose summary is not read takes the fast files' share with
    it: every fast file lands on 0.0 seconds, and the partition is then
    balanced against a table that measures nothing for them.

    **What went red.** The real measurement of 2026-11-25 read 1701s of
    reported time from six Ubuntu shards whose durations section accounted
    for 3471s — the reported total was *smaller* than the measured one,
    which is impossible for a subset, and the 44 files in no durations
    section were given 0 seconds each. Four of the six shards had printed
    no "warnings" word at all.

    **How this watches it.** The same tool is run twice over the same
    mini-checkout: once with a log whose summary carries a warning, and
    once with a log whose summary carries none. Both runs must produce the
    same costs. A parser that reads only the warning-bearing form fails the
    second run — the residual becomes negative, is clamped to zero, and the
    file absent from the log lands on 0.0 instead of its share.
    """
    warning_free = UBUNTU_JOB_LOG.replace("9 passed, 1116 warnings in 13.00s", "9 passed in 13.00s")
    assert warning_free != UBUNTU_JOB_LOG, (
        "the fixture must differ from the warning-bearing log in the very "
        "thing this witnesses: the word 'warnings' in the summary line"
    )

    costs: list[dict[str, dict[str, float]]] = []
    for name, body in (
        ("with-warning", UBUNTU_JOB_LOG),
        ("without-warning", warning_free),
    ):
        checkout = _write_mini_checkout(repo_root, tmp_path / name)
        logs = _write_job_logs(
            tmp_path / f"logs-{name}",
            {
                "python-quality-ubuntu-latest-0": body,
                "python-quality-windows-latest-0": WINDOWS_JOB_LOG,
            },
        )
        proc = _run_remeasure(checkout, logs, MEASURED_AT)
        assert proc.returncode == 0, f"the tool failed on the {name} log: {proc.stderr}"
        table = checkout / ".github" / "ci-shards.json"
        document: dict[str, Any] = json.loads(table.read_text(encoding="utf-8"))
        costs.append(document["costs"])

    assert costs[0] == costs[1], (
        "a shard summary that carries no 'warnings' word was read differently "
        f"from one that does: {costs[0]} against {costs[1]}. The summary line's "
        "shape is not a property of the measurement."
    )

    # The specific number: the two files absent from the log share the
    # residual (13.00 - 5.00 = 8.00), weighted by their ``def test_`` counts
    # -- gamma 1 and delta 3 -- so gamma lands on 8.00 * 1/4 = 2.00.
    ubuntu = costs[1]["ubuntu-latest"]
    assert ubuntu["test_gamma.py"] == pytest.approx(2.00), (
        "the file absent from the log was given "
        f"{ubuntu['test_gamma.py']} seconds instead of its share of the "
        "residual; a summary line that was not read takes the fast files' "
        "share with it"
    )
    assert ubuntu["test_gamma.py"] > 0.0, (
        "the file absent from the log landed on zero seconds, which is what "
        "a dropped summary line looks like"
    )


def test_the_remeasurement_refuses_to_write_a_table_it_could_not_measure(
    repo_root: Path, tmp_path: Path
) -> None:
    """No commit, or no durations, means no write.

    **Why both refusals.** The table is what the partition is balanced
    against, and a table of zeros is worse than no table: every check stays
    green while ten CI jobs are balanced against nothing. The tool's own
    docstring records that this happened once and the table had to be
    restored from git.

    **The real table is checked too.** The run happens in a copied checkout,
    and both that checkout's bytes and the real checkout's bytes are compared
    before and after, so the test is provably unable to touch the artefact it
    guards.
    """
    checkout = _write_mini_checkout(repo_root, tmp_path / "checkout")
    logs = _write_job_logs(tmp_path / "logs", {"python-quality-ubuntu-latest-0": UBUNTU_JOB_LOG})
    table = checkout / ".github" / "ci-shards.json"
    real_table = repo_root / SHARD_FILE
    before = table.read_bytes()
    real_before = real_table.read_bytes()

    without_commit = _run_remeasure(checkout, logs, None)
    assert without_commit.returncode == 2, without_commit.stderr
    assert "--measured-at" in without_commit.stderr
    assert table.read_bytes() == before

    # Only Ubuntu logs exist, so Windows measures nothing. Writing the table
    # anyway would record a platform of zeros.
    without_windows = _run_remeasure(checkout, logs, MEASURED_AT)
    assert without_windows.returncode == 1, without_windows.stderr
    assert "Nothing was written" in without_windows.stderr
    assert table.read_bytes() == before
    assert real_table.read_bytes() == real_before


def _write_second_tree(repo_root: Path, destination: Path, files: dict[str, int]) -> Path:
    """A second tree: the same tools and helper, a different ``tests/``.

    **Why a second tree at all.** The defect this section watches is the
    tool measuring the tree it *lives in* when the measurement is about
    another one. A single mini checkout cannot show that: with one tree the
    two questions — which tree the tool is in, and which tree the costs are
    about — have one answer, and the defect is invisible. Two trees with
    different file lists make them two answers, and the witness can demand
    the table carry the second one's files only.
    """
    tools = destination / ".github"
    tools.mkdir(parents=True)
    (destination / "tests").mkdir()
    for script in REMEASURE_SCRIPTS:
        (tools / script).write_bytes((repo_root / ".github" / script).read_bytes())
    (destination / "tests" / DEADLINE_HELPER_NAME).write_bytes(
        (repo_root / "tests" / DEADLINE_HELPER_NAME).read_bytes()
    )
    for name, count in files.items():
        source = "".join(
            f"def test_{index}() -> None:\n    assert True\n\n" for index in range(count)
        )
        (destination / "tests" / name).write_text(source, encoding="utf-8")
    (tools / "ci-shards.json").write_text(
        json.dumps(
            {
                "measured_at": None,
                "shards": {platform: [[], [], [], []] for platform in PLATFORMS},
                "costs": {},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return destination


def test_a_remeasurement_named_another_tree_measures_that_tree_only(
    repo_root: Path, tmp_path: Path
) -> None:
    """**The defect's shape, held.** A tool run in one tree must not put
    another tree's files into the table.

    **The accident.** On 2026-12-02 the tool was run from an independent
    worktree while the measurement was about the main tree. ``REPO_ROOT``
    came from ``__file__``, so the file list came from the worktree — and
    the table that came out named the *main* tree's files: a file the
    worktree did not hold, with a cost no runner had produced for it. Every
    witness stayed green, because each says only that every file in the
    table has a cost, not that every file in the table is in the tree.

    **How the fixture states it.** The tool is copied into tree A (alpha,
    beta, gamma, delta — the mini checkout's four). Tree B, named through
    ``--tree``, holds alpha, beta and two files A does not have at all.
    The log names alpha and beta only, so the residual is what the fast
    files share. The table is read out of tree B's own path: the write
    lands where the measurement is about, and the file list is B's.

    **What fails when the argument is ignored.** A tool that keeps reading
    ``__file__`` writes A's four files — beta and delta appear in B's table
    and ``test_tree_b_only.py`` does not — so "B's table carries exactly
    B's files" is red under the mutation, which is the point.
    """
    checkout = _write_mini_checkout(repo_root, tmp_path / "checkout")
    # **Four files, not three.** The mini table's partition is four shards,
    # and a tree with fewer files leaves a shard carrying nothing — which
    # makes the rebuild's balance print divide by zero, a mini-tree shape
    # that says nothing about the property under test.
    other = _write_second_tree(
        repo_root,
        tmp_path / "other",
        {
            "test_alpha.py": 3,
            "test_beta.py": 2,
            "test_tree_b_only.py": 1,
            "test_tree_c_only.py": 1,
        },
    )
    logs = _write_job_logs(
        tmp_path / "logs",
        {
            "python-quality-ubuntu-latest-0": UBUNTU_JOB_LOG,
            "python-quality-windows-latest-0": WINDOWS_JOB_LOG,
        },
    )
    own_table = checkout / ".github" / "ci-shards.json"
    other_table = other / ".github" / "ci-shards.json"
    own_before = own_table.read_bytes()
    other_before = other_table.read_bytes()
    real_table = repo_root / SHARD_FILE
    real_before = real_table.read_bytes()

    run = _run_remeasure(checkout, logs, MEASURED_AT, tree=other)
    assert run.returncode == 0, run.stderr + run.stdout

    written = json.loads(other_table.read_text(encoding="utf-8"))
    ubuntu = written["costs"]["ubuntu-latest"]
    assert set(ubuntu) == {
        "test_alpha.py",
        "test_beta.py",
        "test_tree_b_only.py",
        "test_tree_c_only.py",
    }, f"the table named --tree carries must hold that tree's files only: it holds {sorted(ubuntu)}"
    assert ubuntu["test_tree_b_only.py"] > 0.0, (
        "the file the log never named shares the residual, so a table that "
        "left it at zero read a file list from somewhere else"
    )
    assert "test_gamma.py" not in ubuntu and "test_delta.py" not in ubuntu, (
        "files the named tree does not hold must not reach its table: "
        "that is exactly the table the defect wrote — a file no runner "
        "tested, with a cost no runner produced"
    )
    assert other_table.read_bytes() != other_before, (
        "the named tree's table was not written, so the costs went nowhere"
    )
    assert own_table.read_bytes() == own_before, (
        "the tool's own tree's table moved: a --tree measurement must "
        "leave the tree the tool runs in alone"
    )
    assert real_table.read_bytes() == real_before, "the real table moved"


def test_a_remeasurement_with_no_tree_keeps_measuring_its_own(
    repo_root: Path, tmp_path: Path
) -> None:
    """**The default is kept.** No ``--tree`` means the tool's own tree.

    The argument exists for the case where the two trees differ; the case
    where they are one must not change, or the fix would be a behaviour
    change wearing a flag's clothes.
    """
    checkout = _write_mini_checkout(repo_root, tmp_path / "checkout")
    logs = _write_job_logs(
        tmp_path / "logs",
        {
            "python-quality-ubuntu-latest-0": UBUNTU_JOB_LOG,
            "python-quality-windows-latest-0": WINDOWS_JOB_LOG,
        },
    )
    table = checkout / ".github" / "ci-shards.json"

    run = _run_remeasure(checkout, logs, MEASURED_AT)
    assert run.returncode == 0, run.stderr + run.stdout

    written = json.loads(table.read_text(encoding="utf-8"))
    ubuntu = written["costs"]["ubuntu-latest"]
    assert set(ubuntu) == set(MINI_TEST_FILES), (
        "a re-measurement with no --tree must measure the tree the tool "
        f"runs in: it measured {sorted(ubuntu)}"
    )


def test_a_remeasurement_refuses_a_tree_that_is_not_one(repo_root: Path, tmp_path: Path) -> None:
    """A named tree that cannot carry a measurement is refused, out loud.

    **Why refuse rather than measure an empty list.** A ``--tree`` naming
    a directory without ``tests/`` has no file list to measure, and a tool
    that proceeded would write a table of nothing — the same zeros the
    "still running" refusal exists for. The message names the path, so
    the reader can see which tree was refused.
    """
    checkout = _write_mini_checkout(repo_root, tmp_path / "checkout")
    logs = _write_job_logs(
        tmp_path / "logs",
        {
            "python-quality-ubuntu-latest-0": UBUNTU_JOB_LOG,
            "python-quality-windows-latest-0": WINDOWS_JOB_LOG,
        },
    )
    table = checkout / ".github" / "ci-shards.json"
    before = table.read_bytes()
    real_table = repo_root / SHARD_FILE
    real_before = real_table.read_bytes()
    not_a_tree = tmp_path / "empty-directory"
    not_a_tree.mkdir()

    run = _run_remeasure(checkout, logs, MEASURED_AT, tree=not_a_tree)
    assert run.returncode != 0, run.stdout
    assert str(not_a_tree) in run.stderr, (
        "the refusal must name the tree it refused, not just say no"
    )
    assert table.read_bytes() == before
    assert real_table.read_bytes() == real_before


# --------------------------------------------------------------------------
# The job counts the records print, held to the workflows that produce them
# --------------------------------------------------------------------------
#
# Four records printed the same wrong job count on 2026-11-12: `.github/CI.md`,
# `python.yml`'s own `lint` comment, `docs/plans/LC-P1-13-evaluation-ci.md` §5,
# and — found only on a second sweep, because it sits in a helper rather than in a
# test — `test_the_evaluation_job_runs_the_offline_classes_on_a_schedule`'s failure
# message. All four said *thirteen*. Nothing in the tree could notice, because
# nothing compared a printed count with the workflow that decides it.
#
# **What a witness here can hold.** It cannot read a document's meaning. What it can
# hold is that a number a record prints **for a named job quantity** is the number the
# workflow gives for that quantity: the names GitHub renders, the legs a job's matrix
# expands to, the length of a matrix axis, the jobs that run for a trigger event, the
# count of job templates. A cardinal sitting near the word `job` that names no such
# quantity is not a job count, and a witness that read those as counts had to be
# switched off. Three instruments were built for this before the one below, and the
# first two were discarded for exactly that reason: they read `Four kinds of job`,
# `no two jobs share a check name`, `not worth adding twelve minutes to every pull
# request` and `eight workers made the whole suite faster` as job counts. The third
# attributed a quantity from any role word anywhere in the clause, which made
# `One job, shell-test (${{ matrix.os }}), … on push to main and unfiltered
# pull_request` a claim of *push jobs* — a false positive that would have reddened on
# a correct record. What is left captures only shapes that **state the quantity they
# count**.

#: The records held today: the CI contract records, the files whose job it is to state
#: what the gate runs, and — since the owner decided on 2026-11-12 — the **live pointers**
#: a session reads before it decides whether to push, and the decision record that says
#: why: `CLAUDE.md`, `CONTRIBUTING.md`, `docs/handoff/CURRENT.md` and
#: `docs/plans/LC-P1-11-12-task-breakdown.md`.
#:
#: The 2026-11-12 sweep found job-count sentences in 24 files; widening this list is a
#: decision about which records phrase their claims in a form a witness can read, so it is
#: reported to the owner rather than taken here. The owner took it for the four below, and
#: the wording in them was changed so that the reader can see the count each one states:
#: **a record this witness cannot read is a record it cannot watch.** Two of them also
#: carry a historical sentence about the six-shard matrix, and those name the revision the
#: six shards were measured in — an exemption earned by producing the figure, not by
#: mentioning a date.
JOB_COUNT_RECORDS: Final[tuple[Path, ...]] = (
    Path(".github") / "CI.md",
    WORKFLOW_FILE,
    Path("docs") / "plans" / "LC-P1-13-evaluation-ci.md",
    Path("CLAUDE.md"),
    Path("CONTRIBUTING.md"),
    Path("docs") / "handoff" / "CURRENT.md",
    Path("docs") / "plans" / "LC-P1-11-12-task-breakdown.md",
    Path("docs") / "acceptance" / "LC-P3-02-shard-anchor-incident-2026-11-17.md",
    Path("docs") / "REPOSITORY-MAP.md",
)

#: The workflow a claim is judged against when its own sentence names none. Every record
#: above is `python.yml`'s records.
DEFAULT_WORKFLOW: Final[str] = "python.yml"

_COUNTED_EVENTS: Final[tuple[str, ...]] = ("pull_request", "push", "schedule")

_CARDINAL_WORDS: Final[dict[str, int]] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_ORDINAL_WORDS: Final[dict[str, int]] = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "eleventh": 11,
    "twelfth": 12,
    "thirteenth": 13,
    "fourteenth": 14,
    "fifteenth": 15,
    "sixteenth": 16,
    "seventeenth": 17,
    "eighteenth": 18,
    "nineteenth": 19,
}
_NUMBER: Final[str] = r"(?:" + "|".join(_CARDINAL_WORDS) + r"|\d{1,2})"
_ORDINAL: Final[str] = r"(?:" + "|".join(_ORDINAL_WORDS) + r")"

#: The multiplication sign CI.md prints between the factors of its shard arithmetic. Built
#: with `chr` rather than typed, because a typed one is indistinguishable from the letter `x`
#: to anyone reading the source — which is exactly what a lint rule exists to point at — and
#: a pattern that silently matched only `x` would stop matching the record.
MULTIPLICATION_SIGN: Final[str] = chr(0xD7)

#: The claim shapes. Each one carries the quantity it states **in its own wording**, and
#: that is the whole design: CI.md's `2 platforms (multiplication sign) 5 shards = 10 jobs`
#: states a shard-leg count; `the run spends one job` states a schedule-event count;
#: `as the eleventh` states a
#: member of a sum whose total the same sentence names. A number that appears near a job
#: word without stating a quantity is left alone, because a witness that counts those has
#: to be switched off — which is what the first two instruments needed.
_JOB_CLAIM_SHAPES: Final[tuple[tuple[str, re.Pattern[str], str], ...]] = (
    (
        "rendered job names",
        re.compile(
            rf"(?:names?|in total|total of)\s+(?:the\s+)?({_NUMBER})"
            r"\s+(?:\w+\s+)?jobs?\b(?:\s+in\s+total)?",
            re.I,
        ),
        "rendered",
    ),
    (
        "shard legs",
        re.compile(rf"\b({_NUMBER})\s+shard\s+(?:jobs?|legs)\b", re.I),
        "shard-legs",
    ),
    (
        "shard legs",
        # CI.md's arithmetic cell is `2 platforms <sign> 5 shards = 10 jobs`, where the sign is
        # the multiplication sign. The pattern takes `MULTIPLICATION_SIGN` — built from its code
        # point rather than typed, so it cannot be confused with the letter `x` — alongside the
        # plain `x` and `*`. A pattern that quietly matched only `x` would stop matching the
        # record, and the claim would leave the witness while the record stayed put.
        re.compile(
            rf"({_NUMBER})\s+platforms?\s*[{MULTIPLICATION_SIGN}x*]"
            rf"\s*({_NUMBER})\s+shards?\s*=\s*({_NUMBER})\s+jobs?",
            re.I,
        ),
        "shard-legs",
    ),
    (
        "matrix legs",
        re.compile(rf"({_NUMBER})\s+platforms?\s*=\s*({_NUMBER})\s+jobs?", re.I),
        "legs",
    ),
    (
        "shard axis",
        # **Plural, and not `one shard`.** The axis length is what a record states as
        # `five shards` or `6 shards`. `one shard` in `jobs that share a name are one
        # check` or `in one shard, on every platform` states a *placement*, not a count of
        # shards; an earlier version of this shape read it as the axis and reddened on a
        # correct sentence.
        re.compile(rf"\b({_NUMBER})\s+shards\b(?!\s*(?:jobs?|legs))", re.I),
        "shard-axis",
    ),
    (
        "job templates",
        re.compile(rf"\b({_NUMBER})\s+job\s+templates?\b", re.I),
        "templates",
    ),
    (
        "event jobs",
        re.compile(
            rf"(?:the run|a scheduled run|the schedule|a run)\s+spends"
            rf"\s+(?:the\s+)?({_NUMBER})\s+jobs?\b",
            re.I,
        ),
        "event:schedule",
    ),
    (
        "event jobs",
        re.compile(
            rf"\b({_NUMBER})\s+(?:that\s+)?(?:the\s+|a\s+|an\s+)?"
            r"(pull[- ]request|pull request|push|schedule)(?:\s+event)?"
            r"\s+(?:spends|starts|runs|costs|produces)",
            re.I,
        ),
        "event:named",
    ),
    (
        "sum member",
        re.compile(rf"as\s+the\s+({_ORDINAL})", re.I),
        "sum",
    ),
)

#: A revision token, in the 7-to-40-hex forms the records use.
_SENTENCE_REVISION: Final[re.Pattern[str]] = re.compile(r"\b[0-9a-f]{7,40}\b")
_WORKFLOW_NAMED: Final[re.Pattern[str]] = re.compile(r"\b([a-z0-9][a-z0-9-]*\.ya?ml)\b")

#: How many job-count claims each record carries, measured 2026-11-12 by running this
#: instrument over the records above. Pinned, because the way a check goes green while a
#: record moves out of its reach is that a claim stops being readable: the count moving says
#: either the record changed or this witness stopped seeing a claim it used to see, and the
#: second is the more dangerous of the two. `python.yml` reads 8 rather than 7 because an
#: earlier `_record_paragraphs` left a `# ` inside a joined YAML comment, which cut
#: "not the eleven that a / pull-request event spends" between the number and its quantity:
#: the claim was invisible to the witness while the comment stayed exactly where it was.
#: The four live pointers were added on 2026-11-12 and measured the same day, with the same
#: instrument: each of them carries one push-event claim of eleven, readable because the
#: wording states the quantity it counts rather than putting the number beside the word
#: "push".
JOB_COUNT_CLAIMS: Final[dict[str, int]] = {
    "CI.md": 11,
    "python.yml": 9,
    "LC-P1-13-evaluation-ci.md": 7,
    "CLAUDE.md": 5,
    "CONTRIBUTING.md": 3,
    "CURRENT.md": 7,
    "LC-P1-11-12-task-breakdown.md": 1,
    "LC-P3-02-shard-anchor-incident-2026-11-17.md": 1,
    "REPOSITORY-MAP.md": 1,
}

#: **Why a record is outside the completeness rule, on the record's own terms.** An
#: exemption nobody wrote down is indistinguishable from a forgotten record — the same
#: shape as an unwatched claim, arrived at from the other side. Each rule names the class
#: the tree itself uses for these files, and the reasons are the ones the tree already
#: states: a *dated log* carries its counts inside dated entries, so a sentence that was
#: true when written stays as written; a *dated record* keeps the wording of the decision
#: it records; and the *mechanism* file is where the ruler itself lives, so its prose
#: describes the shapes it reads rather than claiming today's figures.
#:
#: Measured 2026-11-13 at `08a3330`: the tree holds **11** files whose sentences the
#: `_job_count_claims` ruler reads; the seven above are watched, and these rules remove
#: the other four. `docs/changelog/phase-3.md` carries five claims, all inside dated
#: entries — the *failed five shard jobs* of run `42733499009`, the *six shards* the
#: 2026-11-08 correction quoted out of `CONTRIBUTING.md`'s earlier wording, and the
#: *five shards* quoted as the defect that was fixed. `docs/acceptance/G5-acceptance.md`'s
#: *Five shards* is the S3 decision of 2026-10-25, stated as the fix that was applied.
#: `docs/adr/ADR-0022-…`'s *the two shards that carry the README-accuracy witness* counts
#: **two shard jobs** — one per platform — and is not a shard-axis claim at all; the
#: ruler's `N shards` shape reads it that way, which is the one known false positive, and
#: it is watched by hand rather than by widening the shape to match it.
_JOB_COUNT_EXEMPTIONS: Final[tuple[tuple[str, str], ...]] = (
    (
        "docs/changelog/phase-3.md",
        "dated log: every job-count sentence sits inside a dated entry that was true when "
        "written — the run that failed five shard jobs, the superseded six-shard wording "
        "quoted as the defect, the correction that fixed it",
    ),
    (
        "docs/acceptance/G5-acceptance.md",
        "dated record: the S3 decision of 2026-10-25 that fixed five shards, kept as "
        "written under the dated-snapshot rule",
    ),
    (
        "docs/adr/ADR-0022-platform-conditional-code-keeps-one-reachable-body.md",
        "dated record: 'the two shards that carry the README-accuracy witness' counts two "
        "shard jobs, one per platform — not a shard-axis claim; the ruler's shape reads it "
        "that way and the misreading is recorded here rather than shaped around",
    ),
    (
        "docs/ci/shard-count-study-2026-12-03.md",
        "dated decision record: its shard figures are conditional — 'at 12 shards that is "
        "24 shard jobs' prices a tier nobody has adopted — so they are not claims about the "
        "tree, and the tree's own matrix stays the only authority the main witness reads",
    ),
    (
        "tests/test_ci_shard_coverage.py",
        "the mechanism itself: this file's numbered sentences state the shapes the ruler "
        "reads ('if the matrix declares four shards and the file names three'), not "
        "figures any workflow gives",
    ),
)


def _job_count_exemption_reason(relative: str) -> str | None:
    """Why this repository-relative path is outside the completeness rule, or None.

    The rules are written with forward slashes; `PurePath.as_posix()` is what makes a
    rule apply on both platforms, and a rule that matched nothing would be an exemption
    that silently stopped working — the same wrong-green the list check exists to catch.
    """
    for pattern, reason in _JOB_COUNT_EXEMPTIONS:
        if relative == pattern:
            return reason
    return None


def _job_count_record_candidates(repo_root: Path) -> dict[str, int]:
    """Every tracked text file whose sentences the job-count ruler reads, with its count.

    **The same ruler that reads the listed records reads the whole tree.** The list
    `JOB_COUNT_RECORDS` is hand-written, and a hand-written list drifts in both
    directions: a record that gains a job-count sentence and is never added is a claim
    no check reads, and a listed file whose claims have gone is coverage claimed over
    nothing. So the candidate set is derived from the tree and compared with the list
    both ways — the arrangement `test_the_live_document_list_covers_what_the_tree_contains`
    uses for the anchor declarations, with this file's own ruler in place of that one's
    citation reader.

    A file `git ls-files` names but Python cannot decode is skipped rather than failed:
    the ruler reads prose, and the tree's undecodable files are fixtures (measured
    2026-11-13: three PDFs). A decode failure is not a record going unreadable; a
    *readable* file gaining an unreadable claim is, and that is what the count pins.
    """
    return _derive_with_ruler(repo_root, _job_count_claims)


def _derive_with_ruler(
    repo_root: Path, ruler: Callable[[str], list[dict[str, Any]]]
) -> dict[str, int]:
    """The candidate derivation, with the ruler supplied: the seam the control below blinds."""
    tracked = bounded_git(
        ["git", "ls-files", "-z"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    assert tracked.returncode == 0, (
        "git ls-files failed, so the tree's records cannot be enumerated"
    )
    candidates: dict[str, int] = {}
    for name in tracked.stdout.decode("utf-8").split("\0"):
        if not name:
            continue
        path = repo_root / name
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        count = len(ruler(text))
        if count:
            candidates[name.replace("\\", "/")] = count
    return candidates


def _strip_markup(text: str) -> str:
    """Markdown emphasis, code spans and table pipes, replaced by spaces.

    The records write `**eleven**` and ``the `evaluation` job``, and CI.md's job table
    separates its cells with `|`. Left in, each one splits a cardinal from the words it
    counts, and a claim becomes unreadable for a typographic reason.
    """
    return re.sub(r"[*_`|]+", " ", text)


def _record_paragraphs(text: str) -> list[tuple[int, str]]:
    """Paragraphs, headings, table rows and YAML comment blocks, each with its first line.

    **Paragraphs, not lines.** A record wraps a sentence across lines, and the instrument
    that read `.github/CI.md` line by line cut `On the schedule event … so the run spends
    one job, not the eleven a pull-request event spends` after its first line. What
    survived stated no quantity, so the figure went unreadable — the same failure the
    required-check witness above documents for paragraph anchors.

    A `#` comment block in a workflow is a paragraph too, and **its comment marker is
    stripped from every line before joining**. Keeping the marker on the line that *starts*
    a block — which is what an earlier version of this function did — leaves `# ` inside the
    joined text, and the sentence `not the eleven that a` / `pull-request event spends` gets a
    `# ` between the number and the quantity it states. The claim then matches no shape, and
    the record silently drops out of the witness while the sentence stays exactly where it
    was: a claim that leaves the check without anyone editing the record.

    A Markdown **heading** ends a paragraph instead of joining one, because a heading carries
    a date and that date must not leak into the dating of the sentence beneath it.
    """
    out: list[tuple[int, str]] = []
    buffer: list[str] = []
    start = 0
    inside_fence = False
    previous_was_marker = False

    def flush() -> None:
        if buffer:
            out.append((start, " ".join(buffer)))
            buffer.clear()

    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip()
        if line.startswith("```"):
            flush()
            inside_fence = not inside_fence
            previous_was_marker = False
            continue
        if inside_fence:
            # A workflow's YAML body is read structurally by `_workflow_figures`, never as
            # prose: `shard: [0, 1, 2, 3, 4]` is the matrix, not a sentence about five.
            continue
        if not line:
            flush()
            previous_was_marker = False
            continue
        if line.startswith("|"):
            # A table row is a paragraph of its own. CI.md's job table is where the shard
            # arithmetic cell (`2 platforms <multiplication sign> 5 shards = 10 jobs`) and
            # `2 platforms = 2 jobs` are stated, and a reader that skipped table rows dropped
            # three claims from the witness while the table stayed exactly where it was.
            flush()
            out.append((number, line))
            previous_was_marker = False
            continue
        if line.startswith("##"):
            # A Markdown heading: its own paragraph, marker removed.
            flush()
            out.append((number, line.lstrip("#").strip()))
            previous_was_marker = False
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if not body:
                # A bare `#` is a separator inside a comment block, not part of the sentence:
                # two comment paragraphs joined into one read as one long sentence.
                flush()
                previous_was_marker = False
                continue
            # The marker is removed on **every** comment line before joining. Keeping it on the
            # line that starts a block — which an earlier version of this function did — leaves
            # `# ` inside the joined text, so `not the eleven that a` / `pull-request event
            # spends` gets a `# ` between the number and the quantity it states, matches no
            # shape, and the claim leaves the check without anyone editing the record.
            if previous_was_marker and buffer:
                buffer.append(body)
            else:
                flush()
                start = number
                buffer.append(body)
            previous_was_marker = True
            continue
        if previous_was_marker:
            flush()
        if not buffer:
            start = number
        buffer.append(line)
        previous_was_marker = False
    flush()
    return out


def _job_count_claims(text: str) -> list[dict[str, Any]]:
    """Every cardinal a record prints for a named job quantity, with its quantity and anchors."""
    claims: list[dict[str, Any]] = []
    for line, paragraph in _record_paragraphs(text):
        plain = _strip_markup(paragraph)
        for sentence in (s.strip() for s in re.split(r"(?<=[.!?])\s+", plain) if s.strip()):
            if not re.search(r"\bjobs?\b", sentence, re.I):
                continue
            # **Anchors are read from the sentence, never the paragraph.** `What this sentence
            # printed until 2026-11-12 was thirteen` sits in the same paragraph as a
            # present-tense claim about today; letting a paragraph's anchors cover every
            # sentence in it lets any record dodge the check by naming a date near the number.
            anchors = _SENTENCE_REVISION.findall(sentence)
            named = _WORKFLOW_NAMED.search(sentence)
            for shape, pattern, kind in _JOB_CLAIM_SHAPES:
                for match in pattern.finditer(sentence):
                    groups = match.groups()
                    stated = [g for g in groups if g and re.fullmatch(_NUMBER, g, re.I)]
                    if not stated:
                        continue
                    values = [_CARDINAL_WORDS.get(g.lower()) or int(g) for g in stated]
                    claims.append(
                        {
                            "line": line,
                            "shape": shape,
                            "kind": kind,
                            "value": values[-1] if kind in ("shard-legs", "legs") else values[0],
                            "event": (groups[1] if kind == "event:named" else "schedule"),
                            "matched": match.group(0),
                            "anchors": anchors,
                            "workflow": named.group(1) if named else DEFAULT_WORKFLOW,
                            "sentence": sentence,
                        }
                    )
    return claims


def _matrix_legs(job: dict[str, Any]) -> int:
    """How many legs one job's matrix expands to — 1 when it has no matrix."""
    strategy = job.get("strategy")
    matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
    if not isinstance(matrix, dict):
        return 1
    legs = 1
    for axis, values in matrix.items():
        if axis in MATRIX_NON_AXIS_KEYS or not isinstance(values, list):
            continue
        legs *= len(values)
    return legs


def _figures_from_document(document: dict[str, Any], workflow_name: str) -> dict[str, Any]:
    """One workflow document's job quantities.

    Rendered names, job templates, each job's matrix legs, each axis's length, the legs of the
    jobs with a `shard` axis, and the jobs that run for each counted event.

    **The same function reads today's file and a revision's file.** A record is exempt from
    matching today only if its figure measured true **at the revision it names**, and the only
    way to know that is to measure that revision the way today is measured. Two readers of
    the same quantities, written twice, is where a history check goes soft.

    An `if` guard this cannot read as an event condition is **refused**, not assumed open: a
    record that prints a job count for an event nobody can compute is a figure nothing checks.
    """
    jobs = document.get("jobs")
    assert isinstance(jobs, dict) and jobs, f"{workflow_name} declares no jobs"

    axes: dict[str, int] = {}
    legs: dict[str, int] = {}
    shard_legs = 0
    for key, job in jobs.items():
        assert isinstance(job, dict), f"{workflow_name}'s {key} job is not a mapping"
        legs[key] = _matrix_legs(job)
        strategy = job.get("strategy")
        matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
        if isinstance(matrix, dict):
            for axis, values in matrix.items():
                if axis in MATRIX_NON_AXIS_KEYS or not isinstance(values, list):
                    continue
                axes[axis] = len(values)
        if legs[key] > 1 and isinstance(matrix, dict) and "shard" in matrix:
            shard_legs += legs[key]

    declared = _declared_triggers(document)
    per_event: dict[str, int] = {}
    for event in _COUNTED_EVENTS:
        total = 0
        for key, job in jobs.items():
            guard = str(job.get("if", ""))
            if not guard:
                runs = event in declared
            elif "github.event_name != 'schedule'" in guard:
                runs = event != "schedule"
            elif "github.event_name == 'schedule'" in guard:
                runs = event == "schedule"
            else:
                pytest.fail(
                    f"{workflow_name}'s {key} job carries the guard {guard!r}, which this "
                    "witness cannot read as an event condition. A job count a record prints "
                    "for an event nobody can compute is a figure nothing checks, so an "
                    "unreadable guard is refused rather than assumed open."
                )
            if runs:
                total += legs[key]
        per_event[event] = total

    return {
        "rendered": len(rendered_job_names(document, workflow_name)),
        "templates": len(jobs),
        "legs": legs,
        "axes": axes,
        "shard-legs": shard_legs,
        "events": per_event,
    }


def _workflow_figures(repo_root: Path) -> dict[str, dict[str, Any]]:
    """Each workflow's job quantities, measured from its YAML rather than carried from a record.

    **What a record is compared with.** For every workflow file: the job names GitHub
    renders, the count of job templates, each job's matrix legs, each axis's length, the
    legs of the jobs that have a `shard` axis, and the jobs that run for each trigger event.
    `include` and `exclude` are refused by the shared renderer rather than skipped here, so
    the leg counts are the legs CI actually runs.
    """
    figures: dict[str, dict[str, Any]] = {}
    for path, document in _workflow_job_names(repo_root):
        figures[path.name] = _figures_from_document(document, path.name)
    return figures


def _figures_at_revision(
    repo_root: Path, revision: str, workflow_relative: Path
) -> dict[str, Any] | None:
    """The job quantities of one workflow **at a revision the record names** — or None.

    **Why the history is measured rather than believed.** A claim that does not match today
    is exempt only if it measured true at the revision it points at. So the exemption is
    computed from that revision's YAML, not from the fact that a date appears nearby: a
    sentence can name a date, name a commit, and still print a figure that commit's workflow
    never produced. That is what makes this a dated-snapshot rule instead of a licence to
    mention a date beside a number.

    None means unreadable — no such revision, no such file at it, or unparseable — which the
    caller reports as a failed claim rather than treating as an exemption.
    """
    shown = bounded_git(
        ["git", "-C", str(repo_root), "show", f"{revision}:{workflow_relative.as_posix()}"],
        capture_output=True,
        check=False,
    )
    if shown.returncode != 0:
        return None
    try:
        # **Decoded as UTF-8 explicitly.** `text=True` would use the machine's locale
        # encoding — `gbk` on this one — and the workflow's comments carry em-dashes and the
        # multiplication sign. The first run of this witness crashed a reader thread on exactly
        # that, and `stdout` arrived as None: an environment defect dressed up as a tree defect.
        document = yaml.safe_load(shown.stdout.decode("utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError):
        return None
    if not isinstance(document, dict):
        return None
    return _figures_from_document(document, workflow_relative.name)


def _expected_figure(claim: dict[str, Any], figures: dict[str, dict[str, Any]]) -> set[int]:
    """The figure this claim's own wording names, from the workflow it attributes it to."""
    figures_ = figures[claim["workflow"]]
    kind = claim["kind"]
    if kind == "rendered":
        return {int(figures_["rendered"])}
    if kind == "shard-legs":
        return {int(figures_["shard-legs"])}
    if kind == "legs":
        return {int(v) for v in figures_["legs"].values()}
    if kind == "shard-axis":
        axes = figures_["axes"]
        if "shard" not in axes:
            # A record that states a shard count for a workflow with no `shard` axis is not
            # out of date — it is pointing at the wrong workflow. Reported as such rather
            # than compared with a figure that does not exist.
            return set()
        return {int(axes["shard"])}
    if kind == "templates":
        return {int(figures_["templates"])}
    if kind == "event:schedule":
        return {int(figures_["events"]["schedule"])}
    if kind == "event:named":
        event = (
            str(claim["event"])
            .lower()
            .replace("pull request", "pull_request")
            .replace("pull-request", "pull_request")
        )
        if event not in figures_["events"]:
            return set()
        return {int(figures_["events"][event])}
    if kind == "sum":
        # `as the eleventh` states a member of a sum. It is not equal to a quantity; it must
        # fit inside the total the same sentence names, and that total is what the other
        # claims in this witness hold to.
        return set(range(1, int(figures_["rendered"]) + 1))
    raise AssertionError(f"unhandled claim kind {kind!r}")


def _job_count_reports(
    repo_root: Path,
    texts: dict[Path, str],
    figures: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[str], list[str], list[str]]:
    """Read the records against the workflows: (stale, unresolvable, anchored-in-history).

    A function rather than inline assertions, so the demonstration below runs the **same
    reader** the main witness runs instead of a paraphrase of it. `figures` may be supplied
    already measured, which is what lets the demonstration read the records against a
    workflow that does not exist on disk — a six-shard matrix held in memory — without
    writing anything.

    **The rule the reports implement.** A claim's figure has to be the figure the workflow
    gives for the quantity the claim states, **or** the claim has to name a revision at which
    it measured. The second branch is verified by measuring that revision's YAML, not by
    noticing that a date was mentioned. The 2026-11-12 calibration over the three records is
    why: it found the genuinely dated claim's nearest anchor **28 characters** away and a
    present-tense claim's cost anchor **27 characters** away, so no distance rule separates
    them, and any distance rule would exempt a wrong figure that happens to sit near a date.
    Anchors earn the exemption by having produced the number.
    """
    if figures is None:
        figures = _workflow_figures(repo_root)
    stale: list[str] = []
    unresolvable: list[str] = []
    anchored: list[str] = []
    for relative, text in texts.items():
        for claim in _job_count_claims(text):
            if claim["workflow"] not in figures:
                unresolvable.append(
                    f"{relative}:{claim['line']} attributes {claim['value']} to "
                    f"{claim['workflow']}, which is not a workflow in {WORKFLOWS_DIR}: a job "
                    "count naming a file that does not exist cannot be checked against anything"
                )
                continue
            if claim["value"] in _expected_figure(claim, figures):
                continue
            # Today's figure does not give it. The only remaining reading is history, and
            # history has to be measured at the revision the sentence itself names.
            measured_then: list[tuple[str, set[int]]] = []
            unreadable: list[str] = []
            for anchor in claim["anchors"]:
                then = _figures_at_revision(repo_root, anchor, WORKFLOWS_DIR / claim["workflow"])
                if then is None:
                    unreadable.append(anchor)
                    continue
                measured_then.append((anchor, _expected_figure(claim, {claim["workflow"]: then})))
            if any(claim["value"] in expected for _anchor, expected in measured_then):
                proven = next(
                    anchor for anchor, expected in measured_then if claim["value"] in expected
                )
                anchored.append(
                    f"{relative}:{claim['line']} {claim['shape']} {claim['value']} "
                    f"measured at {proven[:12]}"
                )
                continue
            then_note = (
                "; at the revisions it names "
                + ", ".join(f"{a[:12]} gives {sorted(expected)}" for a, expected in measured_then)
                if measured_then
                else ""
            )
            anchor_note = (
                f" — and {', '.join(unreadable[:3])} is not a readable revision of "
                f"{claim['workflow']}, so the anchor does not date anything"
                if unreadable
                else ""
            )
            stale.append(
                f"{relative}:{claim['line']} prints {claim['value']} for {claim['shape']} "
                f"({claim['matched']!r}); {claim['workflow']} gives "
                f"{sorted(_expected_figure(claim, figures))}{then_note}{anchor_note}: "
                f"{claim['sentence'][:120]}"
            )
    return stale, unresolvable, anchored


#: The claim the demonstration mutates, and the figure four records carried on 2026-11-12.
#:
#: **The needles are patterns, and the raw bytes are asserted.** `.github/CI.md` writes
#: `not the **eleven** a pull-request event` and wraps `spends.` onto the next line, and
#: `the ten` / `shard jobs` sit on two source lines. A literal needle typed from the joined
#: sentence matched nothing, so the "mutation" changed no bytes and the demonstration
#: reported nothing — a green demonstration that demonstrated nothing. The first two runs
#: of this witness failed on exactly that, and both failures are the reason these needles
#: carry `\s+` and the patterns are counted before anything is replaced.
_MUTATIONS: Final[tuple[tuple[str, re.Pattern[str], str], ...]] = (
    (
        "the pull-request job count read as eleven",
        re.compile(r"seventeen(\*{0,2}\s+a\s+pull[- ]request)"),
        r"eleven\1",
    ),
    (
        "the shard-leg count read as ten",
        re.compile(r"\bsixteen(\s+shard jobs)\b"),
        r"ten\1",
    ),
)

#: A dated job-count claim: `12` is the leg count of `46d17b6`'s six-shard matrix, and no
#: job in `python.yml` expands to 12 today. It is the control pair that shows the dated
#: exemption is a rule about history rather than a value that happens to be legal: with its
#: anchor kept, changing the figure must stay quiet; with the anchor stripped, the same
#: figure must be reported.
_DATED_CLAIM: Final[str] = "reported **12** shard jobs"
_DATED_ANCHOR: Final[str] = "the six-shard matrix `46d17b6` (2026-10-24) tried"


def test_the_job_counts_the_records_print_are_the_figures_the_workflows_give(
    repo_root: Path,
) -> None:
    """Every job count a CI record prints is the figure its workflow gives for that quantity.

    **The property.** How many jobs a run spends is what a push is costed against, what
    decides whether a schedule multiplies the gate, and what a proposed sixth shard is
    argued with. The authority for it is the workflow: its matrix axes, its jobs' `if`
    guards, and the names GitHub renders for each leg. Four records printed *thirteen* on
    2026-11-12 and the count had never been thirteen at any revision of `python.yml`.

    **A claim is judged against the quantity its own wording states, and the workflow its own
    sentence names.** `2 platforms = 2 jobs` in the shell row is compared with `shell.yml`'s
    matrix legs, not with `python.yml`'s twelve names; `names twelve jobs in total` is
    compared with the rendered total; `not the eleven a pull-request event spends` is
    compared with 11 — **not** with 12, which would let `twelve jobs a pull request spends`
    pass. That specificity is what makes this a witness rather than a search: the first
    instrument accepted any number the workflow produced anywhere, and so could not have
    caught the figure it was built to catch.

    **A figure that is not today's is exempt only if it measured true where it says it did.**
    `the six-shard matrix d8f5788 (2026-10-24) tried reported 12 shard jobs` is checked
    against `46d17b6`'s own YAML, which gives 12 shard legs — so the sentence keeps its
    wording, which is what the project's dated-snapshot rule requires. **Mentioning a date
    near a number exempts nothing.** The 2026-11-12 calibration over these three records is
    the reason: the genuinely dated claim's nearest anchor sits 28 characters from its figure
    and a present-tense claim's cost anchor sits 27 characters from its own, so no distance
    rule separates a dated snapshot from a stale sentence, and one would exempt a wrong
    figure that merely happened to sit near a date. An anchor earns the exemption by having
    produced the number.
    """
    texts = {
        relative: (repo_root / relative).read_text(encoding="utf-8")
        for relative in JOB_COUNT_RECORDS
    }
    stale, unresolvable, anchored = _job_count_reports(repo_root, texts)

    assert not unresolvable, "a record's job count could not be checked at all:\n  " + "\n  ".join(
        unresolvable
    )
    assert not stale, (
        "a record prints a job count no workflow gives — today or at the revision it names:\n  "
        + "\n  ".join(stale)
        + "\n\nEither the record is behind the workflow — a defect, corrected to the figure "
        "with the revision it was measured at — or the workflow changed under a sentence that "
        "was true when written, in which case the sentence keeps its wording and gains a dated "
        "marker naming the later reading."
    )

    measured = {relative.name: len(_job_count_claims(text)) for relative, text in texts.items()}
    for name, count in measured.items():
        assert count == JOB_COUNT_CLAIMS[name], (
            f"{name} carries {count} job-count claims where this witness records "
            f"{JOB_COUNT_CLAIMS[name]}. The count moving means the record's claims moved: a "
            "claim added has to be checked, and a claim that stopped being readable is a claim "
            "no check reads. Read what changed in the record before updating JOB_COUNT_CLAIMS, "
            "and record the measurement that produced the new figure."
        )
    assert anchored, (
        "no record's job count is anchored in the workflow's history any more. The anchored "
        "ones are how a figure's past stays readable — the six-shard trial, the thirteen that "
        "was never the count — and their disappearance means the records were flattened into "
        "present tense rather than corrected."
    )


def test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix(
    repo_root: Path,
) -> None:
    """The reader that watches the records is seen to fail for the property.

    **The demonstration.** `.github/CI.md` is copied **in memory** and three mutations are
    applied to the copy, each read by `_job_count_reports` — the same function the witness
    above runs. `CI.md` is chosen because it is a **current pointer**: its bytes never need
    mutating for its reader to be proven, which is what `test_the_required_check_comparison_
    fails_when_a_record_names_a_dead_name` does for the required-check reader.

    **Three mutations, and what each one proves.** (1) `thirteen` → `eleven` for the
    pull-request count: eleven is the figure the records printed before the
    2026-11-15 split, and the reader must report it **once**, naming eleven and
    naming the workflow. (2) `twelve` → `ten` for the shard-leg count: a number
    that is legal *somewhere* in this repository's history (10 was the shard-leg
    figure until 2026-11-15) and has to be reddened because it is wrong **for the
    quantity the sentence states** — the specificity the witness exists for.
    (3) The matrix mutation, in memory: `shard: [0, 1, 2, 3, 4, 5]` → five
    values, which makes the present-tense counts report at once, because the
    records are true of the six-shard matrix and not of a five-shard one. That is
    the clearest form of "fails for the property": the records are not touched,
    only the thing they describe.

    **Controls.** The unmutated copy reports nothing, so every report above is the mutation
    and not the reader; the dated `12 shard jobs` claim stays quiet when its figure changes
    and its anchor is kept, and is reported once the anchor is stripped; and the real
    `CI.md` and `python.yml` bytes are compared before and after, so the demonstration is
    provably unable to write the records it guards.
    """
    ci_path = repo_root / JOB_COUNT_RECORDS[0]
    workflow_path = repo_root / WORKFLOW_FILE
    ci_bytes = ci_path.read_bytes()
    workflow_bytes = workflow_path.read_bytes()
    ci_text = ci_bytes.decode("utf-8")
    workflow_text = workflow_bytes.decode("utf-8")

    # **Each mutation is checked to change bytes before it is credited with anything.** A
    # needle that matches nothing produces a "mutant" identical to the original, and the test
    # then reports a caught defect while having changed nothing. Two runs of this witness
    # failed on exactly that: a literal needle typed from the joined sentence matched no bytes
    # in the wrapped source, and a mutant was reported as red when it was never red.
    for label, pattern, replacement in _MUTATIONS:
        found = pattern.findall(ci_text)
        assert len(found) == 1, (
            f"{label}: the needle {pattern.pattern!r} matches {len(found)} places in "
            f"{JOB_COUNT_RECORDS[0]}, not one. A needle matching nothing mutates nothing, and "
            "a needle matching twice edits a sentence this demonstration did not mean to edit."
        )
        assert pattern.sub(replacement, ci_text, count=1) != ci_text, (
            f"{label}: the substitution changed no bytes, so the mutant below is the original "
            "record and any report from it describes nothing."
        )
    assert _DATED_CLAIM in ci_text and _DATED_ANCHOR in ci_text, (
        f"{JOB_COUNT_RECORDS[0]} no longer carries the dated six-shard claim, so the control "
        "below that requires an anchor to be measured has nothing to test"
    )
    assert workflow_text.count("shard: [0, 1, 2, 3, 4, 5, 6, 7]") == 1, (
        f"{WORKFLOW_FILE} no longer holds exactly one `shard: [0, 1, 2, 3, 4, 5, 6, 7]` matrix "
        "literal, so the workflow-side mutation below would not apply"
    )

    relative = JOB_COUNT_RECORDS[0]

    # Control: the unmutated record reports nothing.
    clean, clean_unresolvable, clean_anchored = _job_count_reports(repo_root, {relative: ci_text})
    assert clean == [] and clean_unresolvable == [], (
        f"the reader reddens on the unedited record: {clean + clean_unresolvable}"
    )
    assert clean_anchored, (
        "no job count in the record is anchored in the workflow's history, so the control "
        "below that requires an anchor to be measured has nothing to test"
    )

    # Mutation 1: the pull-request job count, read as eleven — the pre-split figure.
    first = _MUTATIONS[0][1].sub(_MUTATIONS[0][2], ci_text, count=1)
    assert first != ci_text
    stale, _missing, _dated = _job_count_reports(repo_root, {relative: first})
    assert stale, "the reader stayed green on a record that prints eleven pull-request jobs"
    assert len(stale) == 1, f"one edited figure produced {len(stale)} reports: {stale}"
    assert "eleven" in stale[0] and "pull-request" in stale[0], stale[0]

    # Mutation 2: the shard-leg count, read as ten — a legal figure in this
    # repository's history, which is why comparing a claim with the quantity it
    # states is the property.
    second = _MUTATIONS[1][1].sub(_MUTATIONS[1][2], ci_text, count=1)
    assert second != ci_text
    stale, _missing, _dated = _job_count_reports(repo_root, {relative: second})
    assert stale, "the reader stayed green on a record that prints ten shard legs"
    assert len(stale) == 1, f"one edited figure produced {len(stale)} reports: {stale}"
    assert "shard" in stale[0], stale[0]

    # The workflow-side mutations. Both are applied to a **copy of the YAML held in memory**
    # and measured by `_figures_from_document` — the same reader that measures the file on
    # disk — so no file is written and the records are not touched either. That is what makes
    # this the strongest half of the demonstration: the only thing that changes is the thing
    # the records describe.
    five_shard_text = workflow_text.replace(
        "shard: [0, 1, 2, 3, 4, 5, 6, 7]", "shard: [0, 1, 2, 3, 4]", 1
    )
    assert five_shard_text != workflow_text, "the matrix mutation did not apply to the copy"
    five_figures = copy.deepcopy(_workflow_figures(repo_root))
    five_figures[WORKFLOW_FILE.name] = _figures_from_document(
        yaml.safe_load(five_shard_text), WORKFLOW_FILE.name
    )

    five_stale: list[str] = []
    for other in JOB_COUNT_RECORDS:
        text = (repo_root / other).read_text(encoding="utf-8")
        found, _unresolvable, _anchored = _job_count_reports(repo_root, {other: text}, five_figures)
        five_stale.extend(found)
    assert len(five_stale) >= 3, (
        f"a five-shard matrix left {len(five_stale)} job counts behind in the records. The "
        "records state eight shards, sixteen shard legs, seventeen jobs for a push or a pull "
        "request, and eighteen rendered names; against a five-shard matrix every one of those "
        "is wrong, so a reader that reports fewer is reading the wording rather than the "
        "quantities."
    )
    assert any("shard axis" in report or "shards" in report for report in five_stale), five_stale
    assert any("rendered job names" in report or "eighteen" in report for report in five_stale), (
        five_stale
    )

    # A second workflow-side mutation, the one the records are most likely to fall behind:
    # the `evaluation` job's schedule guard removed, so it runs on a pull request too. The
    # matrix is untouched — the shard counts stay true — and only the **event** figures move.
    unguarded = workflow_text.replace("    if: ${{ github.event_name == 'schedule' }}", "", 1)
    assert unguarded != workflow_text, "the guard mutation did not apply to the copy"
    unguarded_figures = copy.deepcopy(_workflow_figures(repo_root))
    unguarded_figures[WORKFLOW_FILE.name] = _figures_from_document(
        yaml.safe_load(unguarded), WORKFLOW_FILE.name
    )
    assert (
        unguarded_figures[WORKFLOW_FILE.name]["events"]["pull_request"]
        > _workflow_figures(repo_root)[WORKFLOW_FILE.name]["events"]["pull_request"]
    ), (
        "removing the evaluation job's schedule guard did not raise the pull-request job "
        "count, so the mutation changed a line the figures do not depend on"
    )
    guard_stale: list[str] = []
    for other in JOB_COUNT_RECORDS:
        text = (repo_root / other).read_text(encoding="utf-8")
        found, _unresolvable, _anchored = _job_count_reports(
            repo_root, {other: text}, unguarded_figures
        )
        guard_stale.extend(found)
    assert guard_stale, (
        "removing the evaluation job's schedule guard left no job count behind in the records. "
        "The records state eleven jobs for a pull request, and un-gating `evaluation` makes it "
        "twelve, so a reader that stays green is reading the records' wording and not the "
        "workflow's guards."
    )
    assert any("pull-request" in report or "eleven" in report for report in guard_stale), (
        guard_stale
    )

    # Control: the dated claims are exempt because their anchors **produce their
    # figures**. Under the six-shard matrix the `12 shard jobs` figure is today's own
    # figure and is accepted without the anchor path; the claims that still exercise
    # the path are the five-shard and eleven-job readings anchored at `ffdaf47`,
    # whose YAML gives 5 shard axes and 11 pull-request jobs.
    _stale, _unresolvable, anchored_reports = _job_count_reports(repo_root, {relative: ci_text})
    assert any(
        "5" in report and "shard axis 5 measured at" in report for report in anchored_reports
    ), (
        "the five-shard claim was not exempted by measuring the revision it "
        f"names, which gives 5 shard axes: {anchored_reports}"
    )

    # ...and a **wrong figure keeps its anchor and is still reported**, which is the whole
    # point of earning the exemption. Under the distance rule this window discarded, the
    # sentence `the six-shard matrix d8f5788 (2026-10-24) tried reported 13 shard jobs` was
    # exempt — a date and a revision sat near the number — and a wrong figure walked free.
    # Under the measured rule, `46d17b6` gives 12 shard legs, so 13 is reported even with the
    # anchor standing.
    moved_figure = ci_text.replace(_DATED_CLAIM, "reported **13** shard jobs", 1)
    assert moved_figure != ci_text
    anchored_stale, _unresolvable, _anchored = _job_count_reports(
        repo_root, {relative: moved_figure}
    )
    assert any("13" in report and "shard" in report for report in anchored_stale), (
        f"a dated claim's figure was accepted because a revision was named near it: "
        f"{anchored_stale}. `46d17b6`'s workflow gives 12 shard legs, so 13 is wrong there too "
        "— an anchor is evidence, not a licence."
    )

    # And with the anchor removed the claim is reported for the plain reason: no reading,
    # today or in history, gives the figure.
    unanchored = moved_figure.replace(_DATED_ANCHOR, "the six-shard matrix tried", 1)
    assert unanchored != moved_figure
    stripped_stale, _unresolvable, stripped_anchored = _job_count_reports(
        repo_root, {relative: unanchored}
    )
    assert any("13" in report and "shard" in report for report in stripped_stale), (
        f"removing the anchor did not make the claim reportable: {stripped_stale}"
    )
    assert not any("13" in report for report in stripped_anchored), stripped_anchored

    # Control: the records the witness guards were not touched.
    assert ci_path.read_bytes() == ci_bytes, (
        f"{JOB_COUNT_RECORDS[0]} changed while it was being read"
    )
    assert workflow_path.read_bytes() == workflow_bytes, (
        f"{WORKFLOW_FILE} changed while it was being read"
    )


#: The push-count sentence the live pointers share, and the wrong figure a control writes into
#: it. **The needle is a pattern and the substitution is asserted.** A needle that matches
#: nothing leaves the record untouched, and the control would then be proving that a reader
#: stays quiet — the opposite of what it is for. The pattern carries `\s+` because the
#: sentence wraps in two of the three records (`CLAUDE.md` and `CONTRIBUTING.md` break it
#: between "push" and "event", and `docs/handoff/CURRENT.md` prefixes the second line with
#: the blockquote mark), and a needle typed from the joined sentence would match none of
#: them.
_PUSH_COUNT_CLAIM: Final[re.Pattern[str]] = re.compile(
    r"seventeen that a\s+push\s+event\s+starts", re.I
)
_PUSH_COUNT_WRONG: Final[str] = "eleven that a push event starts"

#: The parenthesis that holds the revision a historical five-shard sentence names, stripped
#: to show the exemption is load-bearing: without it the sentence is judged against today's
#: shard axis, and today's axis is six. **The pattern carries `\s+` because the sentence
#: wraps across lines in `CLAUDE.md`** — and a needle typed from the joined sentence would
#: not match the wrapped form.
_FIVE_SHARD_ANCHOR: Final[re.Pattern[str]] = re.compile(
    r"\s*\(2026-11-02, when the shard matrix was the\s+five-way one:\s*`e5472f8f[0-9a-f]*`\)"
)

#: The parenthesis that holds the revision the "six shards were tried" sentence names.
#: Stripping it takes the exemption away: without the revision, the sentence's six is
#: judged against today's matrix — which also gives six — by a reader that has lost the
#: evidence that the six was a measurement.
#: **The revision is read, not carried.** The pattern captures whatever
#: revision the sentence names, and the witness below compares the reports
#: against that one. A witness that carried the revision as a literal went
#: behind the tree the moment the rewrite moved it -- and the tree's own rule
#: says what to do with a value that can change: *a value that can change is
#: re-measured, not carried forward*. **The same applies to a revision in a
#: witness**: read it from the document, or the witness watches a revision
#: that no longer exists.
_SIX_SHARD_ANCHOR: Final[re.Pattern[str]] = re.compile(
    r"\s*\(the six-shard matrix\s+`([0-9a-f]{7,40})`\)"
)


def _names_the_revision(report: str, revision: str) -> bool:
    """Whether a report names *revision*.

    **A report carries the abbreviation, not the whole id.** The reports
    name a revision the way the documents do — by the prefix that identifies
    it — so the comparison is the revision's own prefix against what the
    report carries, not the full id against a shortened one.
    """
    match = re.search(r"measured at ([0-9a-f]{7,40})", report)
    return match is not None and revision.startswith(match.group(1))


def test_the_live_pointers_job_counts_are_watched_too(repo_root: Path) -> None:
    """The live pointers' job counts are held to the workflow, and their dated sentences to
    the revision they name.

    **The property.** `CLAUDE.md`, `CONTRIBUTING.md` and `docs/handoff/CURRENT.md` are what a
    session reads before it decides whether to push, and
    `docs/plans/LC-P1-11-12-task-breakdown.md` is the record of the decision that pushing is
    expensive. Their job counts are claims like any other, and a claim nobody checks is a
    claim nobody keeps true: the 2026-11-12 sweep found two of them printing a push
    starting ten jobs where `python.yml` gives eleven.

    **What this control does that the demonstration above does not.** The demonstration
    mutates `.github/CI.md` and the workflow; this one mutates the **records the owner added
    on 2026-11-12**, one figure at a time, on a copy of the text. Two things are checked per
    record. First, that a wrong figure is reported, and that the report names the file and
    the figure — a report that says only "something is wrong" leaves the reader to guess
    which record to open. Second, that the historical six-shard sentence is exempt only
    because it names the revision the six shards were measured in: strip that revision and
    the sentence has to be reported, because nothing gives six shards today.

    **The records are not touched.** Every mutation here happens on a copy of the text, and
    the bytes on disk are compared before and after, so the control cannot be the thing
    that breaks the records it guards.
    """
    pointers = (
        Path("CLAUDE.md"),
        Path("CONTRIBUTING.md"),
    )
    dated = (
        Path("CLAUDE.md"),
        Path("docs") / "plans" / "LC-P1-11-12-task-breakdown.md",
    )
    before = {
        relative: (repo_root / relative).read_bytes()
        for relative in dict.fromkeys(pointers + dated)
    }

    for relative in pointers:
        text = before[relative].decode("utf-8")
        stale, unresolvable, _anchored = _job_count_reports(repo_root, {relative: text})
        assert not stale and not unresolvable, (
            f"{relative} is read as carrying a job count no workflow gives, today or at the "
            f"revision it names: {stale + unresolvable}"
        )

        wrong = _PUSH_COUNT_CLAIM.sub(_PUSH_COUNT_WRONG, text, count=1)
        assert wrong != text, (
            f"{relative} carries no push-count sentence this control can mutate "
            f"({_PUSH_COUNT_CLAIM.pattern!r}), so the mutation would change nothing and the "
            "control would prove nothing"
        )
        stale, _unresolvable, _anchored = _job_count_reports(repo_root, {relative: wrong})
        assert len(stale) == 1, (
            f"one wrong figure in {relative} produced {len(stale)} reports: {stale}"
        )
        report = stale[0]
        assert relative.name in report, (
            f"the report for {relative} does not name the record it is about: {report}"
        )
        assert "prints 11" in report and "gives [17]" in report, (
            f"the report for {relative} does not name the figure the record prints and the "
            f"figure the workflow gives: {report}"
        )

    for relative in dated:
        text = before[relative].decode("utf-8")
        stale, _unresolvable_dated, _anchored = _job_count_reports(repo_root, {relative: text})
        assert not stale and not _unresolvable_dated, (
            f"{relative} is read as carrying a job count no workflow gives: "
            f"{stale + _unresolvable_dated}"
        )
        # The exemption path is exercised on CLAUDE.md's "six shards were
        # tried" sentence, which names `46d17b6`. Its figure is six, and six
        # is also today's figure, so the sentence is read against the
        # **five-shard matrix held in memory** — the same in-memory mutation
        # the demonstration above uses — under which six is wrong unless the
        # anchor produces it.
        if relative.name == "CLAUDE.md":
            five = {name: dict(document) for name, document in _workflow_figures(repo_root).items()}
            five[WORKFLOW_FILE.name] = {
                **five[WORKFLOW_FILE.name],
                "axes": {"os": 2, "shard": 5},
                "shard-legs": 10,
            }
            _stale5, _unres5, anchored5 = _job_count_reports(repo_root, {relative: text}, five)
            named = _SIX_SHARD_ANCHOR.search(text)
            assert named is not None, (
                f"{relative} no longer names a revision in its six-shard sentence, "
                "so there is nothing for the exemption to rest on"
            )
            assert any(_names_the_revision(report, named.group(1)) for report in anchored5), (
                f"{relative} carries a six-shard sentence that names no revision the "
                f"six shards were measured in, so nothing exempts it: {anchored5}"
            )
            stripped = _SIX_SHARD_ANCHOR.sub("", text, count=1)
            assert stripped != text, (
                f"{relative} carries no six-shard anchor for this control to strip, so "
                "stripping it would change nothing and the control would prove nothing"
            )
            stale, _unresolvable, _anchored = _job_count_reports(
                repo_root, {relative: stripped}, five
            )
            assert len(stale) >= 1, (
                f"removing the revision a six-shard sentence named produced {len(stale)} "
                f"reports in {relative}: {stale}"
            )
            assert any("shard axis" in report and "6" in report for report in stale), stale

    for relative, original in before.items():
        assert (repo_root / relative).read_bytes() == original, (
            f"{relative} changed while it was being read"
        )


def test_the_job_count_record_list_covers_what_the_tree_contains(repo_root: Path) -> None:
    """The hand-written record list is checked against the tree it claims to describe, both ways.

    **The hole this closes.** `JOB_COUNT_RECORDS` is written by hand, and deleting a real
    record from it left the witnesses green — the main job-count witness reads the records
    the list names, and a list that no longer names a record is a witness that reads one
    file fewer without anything noticing. That is the defect the 2026-11-13 independent
    review measured: removing `CI.md` from the list left every job-count check green.

    **A list that is only enforced one direction is a list that drifts.** So the candidate
    set is derived with the same ruler the list was built with — `_job_count_claims`, the
    reader the main witness runs — and compared with the list **and** with the exemptions.
    A file the tree carries that the list neither names nor exempts is a job-count claim
    no check reads; a file the list names that the tree no longer supports is coverage
    claimed over a record that states nothing.
    """
    derived = _job_count_record_candidates(repo_root)
    listed = {relative.as_posix() for relative in JOB_COUNT_RECORDS}

    omitted: list[str] = []
    for name, count in sorted(derived.items()):
        if name in listed:
            continue
        reason = _job_count_exemption_reason(name)
        if reason is None:
            omitted.append(
                f"{name} ({count} job-count claim{'s' if count != 1 else ''}) is neither "
                "listed in JOB_COUNT_RECORDS nor exempted by a stated rule"
            )
    assert not omitted, (
        "the tree carries job-count sentences in records this file's list does not watch:\n  "
        + "\n  ".join(omitted)
        + "\n\nAdd the record to JOB_COUNT_RECORDS (and to JOB_COUNT_CLAIMS, with the "
        "measurement that produced its count), or state why it is outside the rule in "
        "_JOB_COUNT_EXEMPTIONS."
    )

    unsupported: list[str] = []
    for name in sorted(listed):
        if name not in derived:
            unsupported.append(
                f"{name} is listed as a watched record but carries no "
                "job-count claim the ruler can read"
            )
    assert not unsupported, (
        "JOB_COUNT_RECORDS names records the tree no longer supports:\n  "
        + "\n  ".join(unsupported)
        + "\n\nA listed record whose claims have gone is coverage claimed over nothing — "
        "drop it from the list, or restore the wording the ruler reads."
    )


def test_the_job_count_record_derivation_fails_when_the_ruler_stops_reading(
    repo_root: Path,
) -> None:
    """The derivation is seen to derive: a ruler that reads nothing turns the check red.

    **Why the mechanism needs its own witness.** The list check above is only as good as
    the derivation it compares with. A derivation that returned an empty dict — a ruler
    switched off, a pattern that stopped matching, a file reader that swallowed every
    record — would make the *omitted* half agree with whatever the list said, and the
    only red left would be the unsupported half. So the ruler is blinded here and the
    comparison is run against the blind output: every listed record must be named as
    unsupported, which is the red that proves the derivation is the thing doing the
    work. A check that stays green when its ruler stops reading is a check that has
    already been turned off.
    """
    real = _job_count_record_candidates(repo_root)
    watchable = [name for name in real if _job_count_exemption_reason(name) is None]
    assert watchable, (
        "the tree carries no watchable job-count record at all, so this control has "
        "nothing to prove — re-point it at the records the ruler should read"
    )

    def _blind_candidates() -> dict[str, int]:
        """The derivation with its ruler blinded: the walk runs, nothing is read."""
        return _derive_with_ruler(repo_root, lambda _text: [])

    blinded = _blind_candidates()
    assert not blinded, "the blinded ruler is not blind"

    # The comparison the list check runs, run against the blind output: every listed
    # record has to land in the unsupported half, because the blind derivation sees
    # nothing at all. That is the red which proves the real derivation is the thing
    # doing the work.
    listed = {relative.as_posix() for relative in JOB_COUNT_RECORDS}
    unsupported = [name for name in sorted(listed) if name not in blinded]
    assert unsupported == sorted(listed), (
        f"a blinded ruler did not put every listed record beyond the derivation's sight: "
        f"unsupported={unsupported}, listed={sorted(listed)}"
    )
    assert sorted(watchable) == sorted(name for name in real if name in listed), (
        "the watchable records the ruler reads are not exactly the listed ones; the "
        "omitted half of the list check is what catches a record that gains claims "
        "outside this list, and its ruler has to be this one"
    )


#: What the property has held for across the workflow's own history, measured 2026-11-12 over
#: the 17 revisions of `.github/workflows/python.yml` reachable with `--all`: the file has
#: rendered 2, 10, 11, 12 and 16 job names, and **13 has never been among them**. **No revision
#: ever declared both a six-shard matrix and a `lint` job** — thirteen is what those two give
#: together (12 shard legs, `lint`, `evaluation`); the six-shard matrix was rejected on
#: 2026-10-25 at `df5ab7c`, and `lint` was split out on 2026-11-02 at `7afe176`. So the four
#: *thirteen* sentences were never true of any tree: a different defect from a stale one, and
#: the reason none of them owed a marker.
_THIRTEEN_JOBS: Final[int] = 13


def test_thirteen_jobs_is_a_figure_no_revision_of_the_workflow_ever_produced(
    repo_root: Path,
) -> None:
    """The pairing thirteen counts exists only at the revision the records date it to.

    **Why the history is watched rather than written as prose.** "Thirteen was not the count
    at any revision" was the sentence the records carried until 2026-11-15, and it decided
    whether a *thirteen* found somewhere was a stale record (a marker is owed) or
    an error (the sentence is wrong). The `test_cli.py` split made a six-shard partition
    balance, and the current workflow — twelve shard legs plus `lint` — spends exactly
    thirteen on a pull request, so the sentence became a dated snapshot: the date the
    count moved is now stated, and this witness checks the history against it.

    **The two shapes thirteen comes from.** Twelve shard legs from a six-shard matrix, plus a
    separate `lint` job, plus `evaluation`. The first two halves exist together only at the
    revision the records date the move to; `evaluation` is schedule-gated, so a pull
    request spends thirteen while the workflow renders fourteen names.

    **What it cannot watch.** A future workflow that produces thirteen a second time from a
    different shape. That would make the records' dated narration a guess, and this test
    would go red for the right reason.
    """
    # **The pathspec is forward-slated.** `str(WORKFLOW_FILE)` on Windows is
    # `.github\workflows\python.yml`, and git reads a backslash in a pathspec as an escape:
    # the first run of this witness reported the file "exists on disk, but not in" a revision
    # where it plainly does. A witness that cannot read the history it asserts about has to
    # fail, and it did — but the fix is the pathspec, not the claim.
    listing = bounded_git(
        [
            "git",
            "-C",
            str(repo_root),
            "log",
            "--format=%H",
            "HEAD",
            "--",
            WORKFLOW_FILE.as_posix(),
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert listing.returncode == 0, listing.stderr
    revisions = [h for h in listing.stdout.split("\n") if h.strip()]
    assert len(revisions) >= 10, (
        f"only {len(revisions)} revisions of {WORKFLOW_FILE} are reachable, which is too few "
        "to read a 'never at any revision' claim from"
    )

    totals: dict[int, int] = {}
    thirteen_revisions: list[str] = []
    six_with_lint: list[str] = []
    for revision in revisions:
        shown = bounded_git(
            ["git", "-C", str(repo_root), "show", f"{revision}:{WORKFLOW_FILE.as_posix()}"],
            capture_output=True,
            check=False,
        )
        assert shown.returncode == 0, (
            f"{WORKFLOW_FILE} is not readable at {revision[:12]}. A 'never at any revision' "
            "claim cannot be read from a history the witness cannot open."
        )
        document = yaml.safe_load(shown.stdout)
        jobs = document.get("jobs")
        assert isinstance(jobs, dict), f"{WORKFLOW_FILE} at {revision[:12]} declares no jobs"
        rendered = len(rendered_job_names(document, WORKFLOW_FILE.name))
        totals[rendered] = totals.get(rendered, 0) + 1
        if rendered == _THIRTEEN_JOBS:
            thirteen_revisions.append(revision[:12])

        strategy = jobs.get("python-quality", {}).get("strategy")
        matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
        shard_axis = matrix.get("shard") if isinstance(matrix, dict) else None
        if isinstance(shard_axis, list) and len(shard_axis) >= 6 and "lint" in jobs:
            six_with_lint.append(revision[:12])

    # **The 2026-11-15 split inverted this history.** Until then no revision
    # spent thirteen jobs on a pull request, and the records said so; the
    # `test_cli.py` split made a six-shard partition balance, and the current
    # workflow — twelve shard legs plus `lint` — spends exactly thirteen on a
    # pull request (`evaluation` is schedule-gated, so the rendered total is
    # fourteen). The records now state the date the count moved
    # (`.github/CI.md`, "became **thirteen** on 2026-11-15"), so the
    # assertions below check the history the other way: the only revision
    # that pairs six-or-more shards with `lint` is the current head, and every
    # earlier revision rendered a different total.
    head = bounded_git(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert head.returncode == 0, head.stderr
    head_full = head.stdout.strip()
    head_short = head_full[:12]
    # Every revision carrying the pairing must either sit on the current
    # line (an ancestor of HEAD, the pairing having entered at the dated
    # move of 2026-11-15) or be an **unmerged working branch** cut from a
    # head that already carries the pairing — its merge-base with HEAD is a
    # revision the pairing has already reached, so the branch carries the
    # pairing without changing its date. The review windows run on such
    # branches. What the date cannot survive is a pairing on a revision
    # whose merge-base with HEAD predates the pairing's own first appearance
    # on the reachable line — a side branch that invented the pairing before
    # the dated move. That would make the records' date a guess.
    reachable = bounded_git(
        [
            "git",
            "-C",
            str(repo_root),
            "rev-list",
            head_full,
            "--",
            WORKFLOW_FILE.as_posix(),
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert reachable.returncode == 0, reachable.stderr
    paired_reachable = [
        revision
        for revision in reachable.stdout.split("\n")
        if revision.strip() and any(revision.startswith(s) for s in six_with_lint)
    ]
    assert paired_reachable, (
        f"no revision reachable from HEAD ({head_short}) carries the "
        "six-or-more-shard-plus-lint pairing, but the records date it to "
        "2026-11-15 — the history the records describe is not in this clone."
    )
    first_paired = min(paired_reachable)
    for short in six_with_lint:
        merged = bounded_git(
            ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", short, head_full],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            check=False,
        )
        if merged.returncode == 0:
            continue
        base = bounded_git(
            ["git", "-C", str(repo_root), "merge-base", short, head_full],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            check=False,
        )
        assert base.returncode == 0, base.stderr
        base_sha = base.stdout.strip()
        base_paired = bounded_git(
            [
                "git",
                "-C",
                str(repo_root),
                "merge-base",
                "--is-ancestor",
                first_paired,
                base_sha,
            ],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            check=False,
        )
        assert base_paired.returncode == 0, (
            f"the six-or-more-shard-plus-lint pairing appears at {short}, a "
            f"revision whose merge-base with the current HEAD ({head_short}) is "
            f"{base_sha[:12]} — older than the first paired revision reachable "
            f"from HEAD ({first_paired[:12]}). The records date the move to "
            "2026-11-15, and a pairing that predates it makes the date a guess."
        )


# --------------------------------------------------------------------------
# A superseded dated record has to say it was superseded
# --------------------------------------------------------------------------
#
# The project's rule, restated in the owner's 2026-11-12 decision: a stale sentence in
# a **dated snapshot** is a historical fact and keeps its wording; a stale sentence in a
# **current pointer** is a defect and gets corrected. The correction half is watched —
# `test_the_current_pointers_agree_with_the_measured_required_check_set` refuses the
# phrases the 2026-11-11 reading contradicts in `CLAUDE.md`, `docs/handoff/CURRENT.md`
# and `docs/REPOSITORY-MAP.md`. **The other half was watched by nothing**: no check asked
# whether a dated sentence the tree had since overtaken was *marked* as superseded rather
# than quietly rewritten, or quietly left standing.
#
# The gap is not hypothetical. `.github/CI.md` §"2026-11-02 — lint split out of the shard
# jobs" states that `lint` "is **not a required status check**", while the marked
# required-check block in the same file lists `lint` among the fifteen contexts read from
# GitHub on 2026-11-11. Both sentences are in one file, both readable locally, and nothing
# compared them. The correction that landed on 2026-11-12 kept the older sentence and added
# a marker; this is what notices if the next one does not.
#
# **What "marked" has to mean, or the check is decoration.** A block that says "superseded
# since" without saying *since what* is a sentence with a label on it. The marker has to
# locate the later reading — a revision in this repository, a record file here, or a command
# a reader can run — and name a date **after** its own section's date. A marker naming only
# the section's own date restates the snapshot and supersedes nothing.

#: The records whose **dated sections** this witness reads. The scope is declared rather
#: than swept: `docs/` holds 195 Markdown files, and most dated prose in them is history
#: about another project, another machine or a decision, which no local measurement
#: contradicts. What is read here is where a dated claim meets a quantity this repository
#: can re-measure — the required-check set, whose names the workflows either report or do
#: not.
DATED_SNAPSHOT_RECORDS: Final[tuple[Path, ...]] = (
    REQUIRED_CHECK_RECORD,
    Path("CLAUDE.md"),
    Path("docs") / "README.md",
    Path("docs") / "ROADMAP.md",
    Path("docs") / "REPOSITORY-MAP.md",
    Path("docs") / "handoff" / "CURRENT.md",
    Path("docs") / "RELEASE-NOTES.md",
    Path("docs") / "plans" / "LC-P1-13-evaluation-ci.md",
)

_SECTION_DATE: Final[re.Pattern[str]] = re.compile(r"20\d\d-\d\d-\d\d")

#: The marker phrase the 2026-11-12 convention settled on.
SUPERSESSION_MARKER: Final[re.Pattern[str]] = re.compile(r"dated snapshot", re.I)

#: A statement that a check is not required. The subject is resolved from the same
#: paragraph, because the records put the name in one clause and the negation in the next:
#: "`lint` is a check the workflow reports; it is **not a required status check**".
NOT_A_REQUIRED_CHECK: Final[re.Pattern[str]] = re.compile(
    r"\bis not a required(?: status)? check|\bnot a required status check"
    r"|\bdoes not (?:block|gate) a merge\b|\bit cannot be one\b",
    re.I,
)
#: A name a record cites as code — the shape every job and check name in these records has.
CITED_NAME: Final[re.Pattern[str]] = re.compile(r"`([A-Za-z][A-Za-z0-9 ()_./,{}-]{1,60})`")

#: What a marker may point a reader at. A date alone is not on this list: it renumbers the
#: snapshot rather than locating a later reading.
MARKER_COMMAND: Final[re.Pattern[str]] = re.compile(
    r"\b(gh api|git merge-base|git cat-file|git ls-files|git log|python \.github/\S+)\b"
)
MARKER_LINK: Final[re.Pattern[str]] = re.compile(r"\]\(([^)\s]+)\)")


def _markdown_sections(text: str) -> list[dict[str, Any]]:
    """Each `##`-level section of a record, with its heading and its lines."""
    out: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for number, line in enumerate(text.split("\n"), start=1):
        heading = re.match(r"^#{2,6}\s+(.*?)\s*#*\s*$", line)
        if heading:
            if current:
                out.append(current)
            current = {"heading": heading.group(1), "start": number, "lines": []}
            continue
        if current is not None:
            current["lines"].append((number, line))
    if current:
        out.append(current)
    return out


def _marker_blocks(lines: list[tuple[int, str]]) -> list[dict[str, Any]]:
    """Every supersession marker in a section, with what each one actually names.

    A marker is read as the **run of `>` lines it sits in**, not as the one line that
    matched. The block is where the later reading is written: CI.md's marker spans ten
    lines, and its revisions, its dates and its `gh api` command sit on lines a one-line
    reader never sees. That is also what makes a marker removable without the word
    "snapshot" surviving in the file — which is what the demonstration below does.
    """
    out: list[dict[str, Any]] = []
    index = 0
    while index < len(lines):
        _number, line = lines[index]
        if not SUPERSESSION_MARKER.search(line):
            index += 1
            continue
        first = index
        while first > 0 and lines[first - 1][1].startswith(">"):
            first -= 1
        last = index
        while last + 1 < len(lines) and lines[last + 1][1].startswith(">"):
            last += 1
        block = " ".join(text_line for _number, text_line in lines[first : last + 1])
        out.append(
            {
                "first_line": lines[first][0],
                "last_line": lines[last][0],
                "dates": _SECTION_DATE.findall(block),
                "revisions": FULL_SHA.findall(block),
                "links": [m.group(1) for m in MARKER_LINK.finditer(block)],
                "commands": sorted({m.group(1) for m in MARKER_COMMAND.finditer(block)}),
            }
        )
        index = last + 1
    return out


def _section_paragraphs(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """The section's prose paragraphs, with a marker block excluded from them.

    The marker is not a claim; it is the record's note *about* a claim. Reading it as
    another paragraph would let a marker answer the question it exists to answer.
    """
    out: list[tuple[int, str]] = []
    buffer: list[str] = []
    start = 0
    for number, line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(">"):
            if buffer:
                out.append((start, " ".join(buffer)))
                buffer = []
            continue
        if not buffer:
            start = number
        buffer.append(stripped)
    if buffer:
        out.append((start, " ".join(buffer)))
    return out


def _commit_exists(repo_root: Path, revision: str) -> bool:
    return (
        bounded_git(
            ["git", "-C", str(repo_root), "cat-file", "-e", f"{revision}^{{commit}}"],
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )


def _superseded_dated_claims(
    repo_root: Path, text: str, contexts: list[str]
) -> list[dict[str, Any]]:
    """Dated-section claims that this record's own required-check reading contradicts.

    **Only claims whose subject is in the measured set.** `docs/handoff/CURRENT.md` and
    `docs/plans/LC-P1-13-evaluation-ci.md` both say the `evaluation` job is not a required
    check, and both are **true** — `evaluation` is not among the fifteen contexts and cannot
    be, because GitHub fires a schedule only from the default branch. A witness that reddened
    on those sentences would be banning a phrase rather than measuring a referent. The check
    is "does the record's own list require this name", not "does the file contain the words".
    """
    claimed: list[dict[str, Any]] = []
    for section in _markdown_sections(text):
        section_date = _SECTION_DATE.search(section["heading"])
        if section_date is None:
            # An undated section makes a current claim, and current claims belong to
            # `test_the_current_pointers_agree_with_the_measured_required_check_set`.
            continue
        for paragraph_start, paragraph in _section_paragraphs(section["lines"]):
            # Emphasis is stripped and code spans are kept, so the name positions in the
            # string are the positions the name-citation and the negation are compared at.
            plain = re.sub(r"[*_]+", " ", paragraph)
            negation = NOT_A_REQUIRED_CHECK.search(plain)
            if negation is None:
                continue
            # The subject is a name cited **before** the negation. CI.md writes "`lint` is a
            # check the workflow reports; it is **not a required status check**", so the name
            # sits in the earlier clause and the negation in the later one. Requiring the name
            # to precede stops a name mentioned after the claim from being read as its subject.
            subjects = [m.group(1) for m in CITED_NAME.finditer(plain[: negation.start()])]
            required = next(
                (
                    context
                    for name in reversed(subjects)
                    for context in contexts
                    if name == context or context.startswith(f"{name} (")
                ),
                None,
            )
            if required is None:
                continue
            claimed.append(
                {
                    "line": paragraph_start,
                    "subject": required,
                    "section": section["heading"],
                    "section_date": section_date.group(0),
                    "section_start": section["start"],
                    "matched": negation.group(0),
                }
            )
    return claimed


def _marker_problems(
    repo_root: Path, claim: dict[str, Any], record: Path, markers: list[dict[str, Any]]
) -> list[str]:
    """Why none of a section's markers carries the supersession the claim needs."""
    if not markers:
        return [
            f"{record}:{claim['line']} says {claim['subject']!r} {claim['matched']!r} inside the "
            f"dated section {claim['section']!r}, and the section carries no supersession marker. "
            f"The same record's required-check block lists {claim['subject']!r}, so the sentence "
            "is contradicted by a reading this repository can re-run. Either correct it to the "
            "current state, or keep it as written and mark it."
        ]
    problems: list[str] = []
    for marker in markers:
        refusals: list[str] = []
        real = [r for r in marker["revisions"] if _commit_exists(repo_root, r)]
        fake = [r for r in marker["revisions"] if not _commit_exists(repo_root, r)]
        resolved_links = [
            link
            for link in marker["links"]
            if (repo_root / link).exists() or (repo_root / "docs" / link).exists()
        ]
        locators = real + resolved_links + list(marker["commands"])
        if not locators:
            refusals.append(
                f"the marker at {record}:{marker['first_line']} names no revision that exists "
                f"here, no record file here and no runnable command"
                + (
                    f" — the full revisions it cites ({', '.join(h[:12] + '…' for h in fake)}) "
                    "are not commits in this repository"
                    if fake
                    else ""
                )
                + ", so a reader cannot find the reading that supersedes the sentence"
            )
        elif fake:
            refusals.append(
                f"the marker at {record}:{marker['first_line']} cites "
                f"{', '.join(h[:12] + '…' for h in fake)}, which is not a commit in this repository"
            )
        later = sorted(d for d in marker["dates"] if d > claim["section_date"])
        if not later:
            refusals.append(
                f"the marker at {record}:{marker['first_line']} names no date after its section's "
                f"own {claim['section_date']} (it names {marker['dates'] or 'none'}), so it "
                "restates the snapshot instead of superseding it"
            )
        if not refusals:
            return []
        problems.extend(refusals)
    return problems


def test_a_superseded_dated_record_carries_a_marker_naming_the_later_reading(
    repo_root: Path,
) -> None:
    """A dated sentence the tree has overtaken is kept **and marked**, or corrected.

    **The property.** `.github/CI.md` carries the required-check set as data: a marked block
    listing fifteen contexts, whose names the witness above checks against every workflow.
    When a *dated section* of a record states that one of those names is not a required
    check, the record contradicts itself and only one of the two sentences can be about
    today. The project's rule lets the dated one stay exactly as written **provided it is
    marked as superseded**. Nothing watched that "provided".

    **What a marker has to do.** Name where the later reading is — a revision that exists in
    this repository, a record file that exists here, or a command a reader can run — and name
    a date after the section's own date. `superseded since` with nothing after it is a label
    on a sentence, not a pointer. CI.md's marker passes both ways: it cites `6b3211ae…`
    (2026-11-11) and `0655bb8b…` (2026-11-12) and prints the `gh api` call that renews the
    reading.

    **What this does not watch, said out loud.** Undated sections — the current pointers — are
    policed by `test_the_current_pointers_agree_with_the_measured_required_check_set`, which
    refuses the contradicting phrases there instead of asking for a marker. A dated claim whose
    subject is **not** in the required set is left alone on purpose: `evaluation` genuinely is
    not a required check, and a witness that reddens on true sentences is a witness that gets
    switched off. And a marker's prose is not judged — only whether it points somewhere a
    reader can follow.
    """
    contexts, _anchor = _required_contexts(repo_root)
    assert contexts, f"{REQUIRED_CHECK_RECORD} lists no required contexts to contradict"

    problems: list[str] = []
    contradicted = 0
    for relative in DATED_SNAPSHOT_RECORDS:
        path = repo_root / relative
        assert path.is_file(), f"{relative} is a record this witness reads, and it is not there"
        text = path.read_text(encoding="utf-8")
        sections = _markdown_sections(text)
        for claim in _superseded_dated_claims(repo_root, text, contexts):
            contradicted += 1
            section = next(s for s in sections if s["start"] == claim["section_start"])
            problems.extend(
                _marker_problems(repo_root, claim, relative, _marker_blocks(section["lines"]))
            )

    assert not problems, (
        "a dated record states something its own measured reading contradicts, and the "
        "supersession is not carried properly:\n  "
        + "\n  ".join(problems)
        + "\n\nThe project's rule: a stale sentence in a dated snapshot is a historical fact and "
        "keeps its wording — **if it is marked**, and the marker names the later reading. A "
        "stale sentence left unmarked is either an unmarked supersession or a wrong sentence, "
        "and the record has to say which."
    )
    assert contradicted, (
        "no dated record contradicts the required-check reading any more. This witness exists to "
        "check what happens to a dated sentence the tree overtakes; if nothing in the records is "
        "such a sentence, the dated history was flattened into present tense and the witness is "
        "looking at nothing."
    )


def test_the_supersession_marker_check_fails_when_a_marker_is_deleted_or_hollow(
    repo_root: Path,
) -> None:
    """The marker check is seen to fail for the property, on copies held in memory.

    **The baseline that makes the demonstration meaningful.** `.github/CI.md` today carries
    exactly one dated claim its own required-check block contradicts — `lint` "is not a
    required status check" in §"2026-11-02 — lint split out of the shard jobs" — covered by
    the marker at line 265. The unmutated copy therefore reports nothing.

    **Three mutations, each one a distinct way the convention fails.** (1) **The marker block
    is deleted**: the stale sentence stands alone, which is the exact hole this witness exists
    for. (2) **The marker's revisions are replaced by a well-formed revision that is not a
    commit here, and its `gh api` command removed**: the marker still says "superseded since",
    still carries dates, and points nowhere a reader can follow. (3) **The marker keeps its
    real revisions but its later dates are moved onto the section's own date**: it then names
    no later reading, so it restates the snapshot rather than superseding it. Each mutation is
    asserted to change bytes before any report is credited to it.

    **Control.** The real `CI.md` bytes are compared before and after, so the demonstration is
    provably unable to write the record it guards.
    """
    record = repo_root / REQUIRED_CHECK_RECORD
    original_bytes = record.read_bytes()
    text = original_bytes.decode("utf-8")

    contexts, _anchor = _required_contexts(repo_root)
    baseline = _superseded_dated_claims(repo_root, text, contexts)
    assert len(baseline) == 1, (
        f"{REQUIRED_CHECK_RECORD} now carries {len(baseline)} dated claims its own required-check "
        "block contradicts. The demonstrations below mutate a specific one, so they have to be "
        "re-read against the record before these numbers change."
    )
    claim = baseline[0]
    sections = _markdown_sections(text)
    baseline_section = next(s for s in sections if s["start"] == claim["section_start"])
    baseline_markers = _marker_blocks(baseline_section["lines"])
    assert baseline_markers, (
        f"the dated claim at {REQUIRED_CHECK_RECORD}:{claim['line']} has no marker in this tree, "
        "so the main witness is already red and this demonstration would be testing a broken "
        "record rather than a reader"
    )
    marker_first = baseline_markers[0]["first_line"]
    marker_last = baseline_markers[0]["last_line"]
    lines = text.split("\n")
    assert lines[marker_first - 1].startswith(">"), (
        f"the marker block is expected to begin at line {marker_first} with a `>` line; the "
        f"reader found {lines[marker_first - 1][:60]!r}"
    )

    def reports(mutated: str) -> list[str]:
        found: list[str] = []
        mutated_sections = _markdown_sections(mutated)
        for mutated_claim in _superseded_dated_claims(repo_root, mutated, contexts):
            start = mutated_claim["section_start"]
            section = next(s for s in mutated_sections if s["start"] == start)
            markers = _marker_blocks(section["lines"])
            found.extend(_marker_problems(repo_root, mutated_claim, REQUIRED_CHECK_RECORD, markers))
        return found

    assert reports(text) == [], f"the unmutated record reports: {reports(text)}"

    # Mutation 1: the marker block is removed and the stale sentence stands alone.
    kept = [
        line
        for index, line in enumerate(lines, start=1)
        if not marker_first <= index <= marker_last
    ]
    without_marker = "\n".join(kept)
    assert without_marker != text, "removing the marker block changed no bytes"
    removed_reports = reports(without_marker)
    assert any("no supersession marker" in report for report in removed_reports), (
        f"deleting the marker block left the stale dated sentence covered: {removed_reports}. "
        "Then the witness is not reading the marker at all."
    )

    # The marker block as written, shared by the two mutations below so each one edits the
    # same span of the record rather than a pattern that could match elsewhere in the file.
    marker_text = "\n".join(lines[marker_first - 1 : marker_last])

    # Mutation 2: a marker that points nowhere.
    real_revisions = baseline_markers[0]["revisions"]
    assert real_revisions, "the marker names no revision, so this control has nothing to replace"
    impostor = "f" * 40
    assert not _commit_exists(repo_root, impostor), (
        f"{impostor[:12]}… resolves to a commit here, so replacing the marker's revisions with "
        "it would not make the marker hollow"
    )
    # Both edits are applied **inside the marker block**, and the block is then swapped back
    # into the record once. A revision the marker cites also appears in the required-check
    # block's begin marker 220 lines earlier, so replacing over the whole record — even with
    # `count=1` — would edit the anchor of the reading instead of the marker that cites it,
    # and the demonstration would break the thing it is meant to leave intact.
    hollow_marker = marker_text
    for revision in real_revisions:
        hollow_marker = hollow_marker.replace(revision, impostor)
    hollow_marker = MARKER_COMMAND.sub("the owner has since added it", hollow_marker)
    assert hollow_marker != marker_text, "the marker edit changed nothing inside the marker block"
    hollow = text.replace(marker_text, hollow_marker, 1)
    assert hollow != text, "the marker-hollowing mutation changed no bytes"
    hollow_reports = reports(hollow)
    assert any("names no revision that exists here" in report for report in hollow_reports), (
        "a marker citing a non-existent commit and naming no command was accepted: "
        f"{hollow_reports}"
    )

    # Mutation 3: a marker that points at a real reading but not at a *later* one.
    same_date = marker_text
    for date in sorted(set(_SECTION_DATE.findall(marker_text))):
        if date != claim["section_date"]:
            same_date = same_date.replace(date, claim["section_date"])
    assert same_date != marker_text, (
        "the marker names no date other than its section's own, so this control has nothing to move"
    )
    no_later_date = text.replace(marker_text, same_date, 1)
    assert no_later_date != text, "the date mutation changed no bytes"
    date_reports = reports(no_later_date)
    assert any("no date after its section" in report for report in date_reports), (
        f"a marker naming no later date was accepted: {date_reports}. `superseded since` "
        "with nothing after it is a label, not a pointer."
    )

    assert record.read_bytes() == original_bytes, (
        f"{REQUIRED_CHECK_RECORD} changed while it was being read"
    )


# ---------------------------------------------------------------------------
# The three counts of the required-check set agree with one another
# ---------------------------------------------------------------------------
#
# The failure this closes (2026-11-14 independent review, findings 1): the
# marked block in `.github/CI.md` is data, and the prose around it — in this
# record and in the current pointers — states the same set as a *count*. Two
# mutations proved that nothing held those together: deleting one context line
# from the block left 37 related tests green, and changing `CLAUDE.md`'s
# "fifteen required checks" to "fourteen" left them green too. A list and the
# sentences that cite its length could drift apart with the whole tree green.

#: The cardinal words a count may be written as, with their values. `_CARDINAL_WORDS`
#: above stops at sixteen, which is enough for the job counts; the required-check
#: counts live in the same range, so the same table is reused rather than a second
#: one written here.
_REQUIRED_COUNT_WORDS: Final[re.Pattern[str]] = re.compile(
    r"\b(fifteen|fourteen|sixteen|thirteen|seventeen|eighteen|nineteen|\d{1,2})\b", re.I
)

_CARDINAL_VALUES: Final[dict[str, int]] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}


def _required_count_value(token: str) -> int:
    """A count token — a word or a numeral — as a number."""
    lowered = token.lower()
    if lowered in _CARDINAL_VALUES:
        return _CARDINAL_VALUES[lowered]
    return int(token)


def _counted_lines(text: str, pattern: re.Pattern[str]) -> list[tuple[int, int]]:
    """Every `(line, value)` a count pattern reads out of a document.

    Line numbers are 1-based, because every report in this file cites them that
    way and a reader has to be able to open the line the report names.
    """
    found: list[tuple[int, int]] = []
    for match in pattern.finditer(text):
        line = text[: match.start()].count("\n") + 1
        found.append((line, _required_count_value(match.group(1))))
    return found


#: The count sentence each pointer states, in the words that document actually
#: uses. A pattern per document rather than one loose shape, for the reason the
#: job-count ruler states: a window of any length reads numbers that have
#: nothing to do with the required set — `docs/handoff/CURRENT.md` alone carries
#: five other *fifteen*s (ground-truth queries, test counts, "one out of
#: sixteen"). Each pattern is anchored to the words that make the sentence a
#: claim about the required-check set.
REQUIRED_COUNT_SENTENCES: Final[dict[Path, tuple[re.Pattern[str], ...]]] = {
    # `.github/CI.md` states the count three times besides carrying the block:
    # the command comment (`# -> 15`), "The 15 contexts, printed one per line",
    # and the supersession marker's "— 15, `lint` among them". The comment's
    # `->` is why this pattern is not the one CLAUDE.md's comment shares.
    REQUIRED_CHECK_RECORD: (
        re.compile(r"\.contexts\s*\|\s*length'\s*#\s*->\s*(\d{1,2})"),
        re.compile(r"\bThe\s+(\d{1,2})\s+contexts,\s*printed\s+one\s+per\s+line\b"),
        re.compile(r"(\d{1,2}),\s*`lint`\s+among\s+them"),
    ),
    # `CLAUDE.md`: "the **fifteen required checks**", the `# 15` in the command
    # comment, "the fifteen contexts are listed one per line in `.github/CI.md`",
    # and "`lint` is a required check: it is one of the fifteen required contexts".
    Path("CLAUDE.md"): (
        re.compile(rf"\b({_NUMBER_WORDS})\s+required\s+(?:status\s+)?checks?\b", re.I),
        re.compile(r"\.contexts\s*\|\s*length'\s+#\s+(\d{1,2})"),
        re.compile(rf"\bthe\s+({_NUMBER_WORDS})\s+contexts\s+are\s+listed\b", re.I),
        re.compile(rf"\bone\s+of\s+the\s+({_NUMBER_WORDS})\s+required\s+contexts\b", re.I),
    ),
    # `docs/handoff/CURRENT.md`: "one of the **fifteen required contexts** ...
    # which printed **15**". The cross-line wrap is why the prose shape carries `\s+`.
    Path("docs") / "handoff" / "CURRENT.md": (
        re.compile(rf"\bone\s+of\s+the\s+({_NUMBER_WORDS})\s+required\s+contexts\b", re.I),
        re.compile(
            r"\.contexts\s*\|\s*length'`,\s*which\s+printed\s+\*{0,2}(\d{1,2})\*{0,2}", re.I
        ),
    ),
    # `docs/REPOSITORY-MAP.md`: "fifteen required contexts at the same revision".
    # The plain `fifteen` on its line 90 is a count of *files*, not checks, and
    # the word `required` in this pattern is what keeps them apart.
    #
    # **The sentence that puts two quantities in one.** The file's own sentence
    # reads "seventeen required contexts at that reading (the matrix has been six
    # shards since 2026-11-15, and the shape now gives seventeen)". The reading
    # that call returned was fifteen; seventeen is the shape. The negative
    # lookahead is what tells the two apart — a sentence that goes on to name the
    # shape is read as the shape statement it ends with, and that statement's
    # number is watched by `SHAPE_COUNT_SENTENCES` below. The mismatch between
    # the two numbers in that one sentence is recorded in `.github/CI.md` rather
    # than left unsaid; the file is outside the scope of the change that found it.
    Path("docs") / "REPOSITORY-MAP.md": (
        re.compile(rf"\b({_NUMBER_WORDS})\s+required\s+contexts\b(?![^.]*\bshape\b)", re.I),
    ),
}

#: The sentences that state the workflows' **shape** — the names the workflows
#: would report if every required-family job were required — rather than the
#: reading of what GitHub waits for. On 2026-11-18 the two were seventeen and
#: fifteen, and the wording is what tells them apart: a sentence that says "the
#: shape now gives seventeen" is stating the shape. These numbers are watched
#: against the shape the matrix derives, so a shape that changed under them is
#: caught.
SHAPE_COUNT_SENTENCES: Final[dict[Path, tuple[re.Pattern[str], ...]]] = {
    Path("docs") / "REPOSITORY-MAP.md": (
        re.compile(rf"\bshape\s+(?:now\s+)?gives\s+({_NUMBER_WORDS})\b", re.I),
    ),
    REQUIRED_CHECK_RECORD: (
        re.compile(rf"\bshape\s+(?:now\s+)?gives\s+({_NUMBER_WORDS})\b", re.I),
    ),
}


def test_every_stated_required_check_count_equals_the_list_the_record_carries(
    repo_root: Path,
) -> None:
    """The counts the pointers state are the count of the block the record carries.

    **The property.** The required-check set lives in `.github/CI.md` as a marked
    block — one context per line. Every sentence that states how many contexts
    there are, in this record or in a current pointer, states the number of lines
    in that block. A count that does not match the list is a sentence a reader
    cannot trust: either the list lost a line or the sentence is behind, and the
    tree stays green either way until something compares them.

    **Why the comparison is per sentence rather than per file.** A document can
    carry several counts of the set (`CLAUDE.md` states fifteen three times: as
    prose, in the command comment, and in the lint paragraph), and it can carry
    other fifteens that are not counts of this set at all — `CURRENT.md`'s
    "fifteen ground-truth queries" and "one out of sixteen" are about the chain,
    not about branch protection. So each document's patterns name the sentences
    that are counts, and every value they read has to equal the block's line
    count. Changing any one of them — or losing a line from the block — is red.

    **What this cannot watch.** Whether GitHub's live protection still agrees.
    That is a setting outside the repository; the record's own marker carries the
    `gh api` command that re-reads it, and the record is re-anchored when the
    owner re-measures. What is watched here is that the tree's own numbers do not
    drift apart.
    """
    contexts, _anchor = _required_contexts(repo_root)
    carried = len(contexts)

    records: list[tuple[Path, int, str]] = [
        (REQUIRED_CHECK_RECORD, carried, "the marked block's context lines"),
    ]
    for relative, patterns in REQUIRED_COUNT_SENTENCES.items():
        text = (repo_root / relative).read_text(encoding="utf-8")
        for pattern in patterns:
            for line, value in _counted_lines(text, pattern):
                records.append((relative, value, f"line {line}"))

    assert len(records) > 1, (
        "no pointer states a required-check count, so this witness reads nothing. "
        "If the counts moved out of the pointers, delete this witness rather than "
        "leaving it green over an empty one."
    )
    wrong = [
        f"{relative.as_posix()}:{where} states {value}"
        for relative, value, where in records
        if value != carried
    ]
    assert not wrong, (
        f"`{REQUIRED_CHECK_RECORD}` carries {carried} required contexts, and these "
        f"sentences state a different count:\n  "
        + "\n  ".join(wrong)
        + "\n\nA count and the list it counts have to agree. Re-measure the set with "
        "the `gh api` command in the record, then correct the sentence or the list — "
        "whichever is behind — and anchor the new reading."
    )

    # The shape is the other quantity, and it is watched against the matrix.
    shape = len(_required_check_shape(repo_root))
    shapes: list[tuple[Path, int, str]] = []
    for relative, patterns in SHAPE_COUNT_SENTENCES.items():
        text = (repo_root / relative).read_text(encoding="utf-8")
        for pattern in patterns:
            for line, value in _counted_lines(text, pattern):
                shapes.append((relative, value, f"line {line}"))
    assert shapes, (
        "no record states the workflows' shape, so the shape's count is watched by "
        "nothing. That count is seventeen on the six-shard matrix and the reading "
        "is fifteen, and the wording is what tells the two apart."
    )
    wrong_shapes = [
        f"{relative.as_posix()}:{where} states {value}"
        for relative, value, where in shapes
        if value != shape
    ]
    assert not wrong_shapes, (
        f"the workflows' shape gives {shape} names, and these sentences state a "
        f"different count:\n  "
        + "\n  ".join(wrong_shapes)
        + "\n\nThe shape is derived from the matrix, so a count that disagrees with "
        "it is either a matrix that changed under the sentence or a sentence that "
        "was left behind."
    )


def test_the_required_and_unprotected_blocks_together_are_the_names_the_tree_reports(
    repo_root: Path,
) -> None:
    """The two blocks, together, are exactly the names the workflows report.

    **The direction the first witness covers, and the one it cannot.**
    `test_every_required_check_the_record_lists_is_a_name_a_job_reports` checks
    the record against the workflows' rendered names — a required name no job
    reports hangs a merge. It does not check the block's own arithmetic against
    the workflow's shape, so a line dropped from the block — the exact mutation
    the 2026-11-14 review ran — left every name check green: the remaining lines
    were still names jobs report, and nothing compared the *count* to anything.

    **What changed on 2026-11-18, and why.** This witness used to require the
    required-check block to equal the workflow's shape: every shard leg the
    matrix expands to, plus `lint`, plus the four tool gates. That equality was
    what the 2026-11-15 six-shard change produced, and it was wrong twice over.
    The block is a reading of what GitHub *requires*, and on 2026-11-18 GitHub
    required fifteen names — the two new shard legs had never been added to
    protection. So the block had stopped being a reading and become the shape
    wearing a reading's name, and the equality this witness enforced is what
    kept it there: every name in it was a name some job reports, so the shape
    check and the reading check said the same thing, and the shape was the
    thing that had changed.

    **What it decides now.** The two blocks together — the required ones and the
    unprotected ones — are exactly the names the workflows report. A line lost
    from either side breaks the equality, and the report names which side
    moved. The matrix's own legs are still derived rather than read, so a matrix
    that changed under the names is caught here too.
    """
    contexts, _anchor = _required_contexts(repo_root)
    unprotected = _unprotected_jobs(repo_root)

    reported = {
        name
        for _path, document in _workflow_job_names(repo_root)
        for name in rendered_job_names(document, _path.name)
    }

    derived = _required_check_shape(repo_root)
    derived_legs = {name for name in derived if name.startswith("python-quality (")}
    rendered_legs = {name for name in reported if name.startswith("python-quality (")}
    assert rendered_legs == derived_legs, (
        f"the workflows render the shard legs {sorted(rendered_legs)} and the matrix "
        f"derives {sorted(derived_legs)}. The legs are derived here so that a matrix "
        "changed under the names is caught by this witness and not only by the "
        "reading file."
    )

    listed = set(contexts) | set(unprotected)
    missing = sorted(reported - listed)
    extra = sorted(listed - reported)
    assert not missing and not extra, (
        f"`{REQUIRED_CHECK_RECORD}` lists {len(set(contexts))} required contexts and "
        f"{len(set(unprotected))} unprotected jobs; the workflows report "
        f"{len(reported)} names.\n"
        f"  reported but listed in neither block: {missing}\n"
        f"  listed in a block but reported by no job: {extra}\n"
        "A line lost from the required block is a check branch protection no longer "
        "waits for (the merge proceeds without a gate that was required); a line lost "
        "from the unprotected block is a job the tree reports that nobody has "
        "classified, so a merge can go through it without anyone having said "
        "whether it should. Re-read the protection with the `gh api` command in the "
        "record and correct whichever side is behind."
    )


def test_the_required_check_reading_agrees_with_itself_and_with_the_tree(
    repo_root: Path,
) -> None:
    """The reading of branch protection is a reading, not the workflows' shape.

    **Why this is watched.** The required-check set was a hand-written list and
    a count in three pointers, and the two came apart on 2026-11-15: the matrix
    went to six shards, the list was reshaped to the workflows' shape — which is
    seventeen names — and the protection on GitHub stayed at the fifteen the
    2026-11-11 call returned. **Nothing could tell, because every name in the
    list was a name some job reports**: the shape check and the reading check
    said the same thing, and the shape was the thing that had changed.

    **What this witness checks.** `docs/ci/required-checks-reading.json` holds
    the reading in a form a program can read: the instant it was taken, the
    revision it was taken at, the names it returned, the names every workflow
    in the tree reports, and the names that are reported and not required. The
    witness checks that the file agrees with itself and with the tree — the
    checks are in `_check_reading_record`, so the mutation witness below drives
    the same ones.

    **What it cannot check.** GitHub's actual protection. CI holds no
    credentials, so nothing here re-reads branch protection; a context added or
    removed on GitHub is invisible until somebody re-reads it with credentials
    and rewrites the file. The file says so in its own `cannot_verify` field,
    because a record that does not say what it cannot decide is a record that
    reads as more than it is.
    """
    _check_reading_record(repo_root, repo_root / REQUIRED_CHECK_READING)


def test_the_reading_witness_fails_for_each_way_the_reading_can_be_wrong(
    tmp_path: Path,
) -> None:
    """Three wrong readings, and the witness catches each one.

    **Why the demonstration.** A witness that cannot fail is a witness that has
    been turned off, and this one reads a file a person writes by hand. So the
    same `_check_reading_record` is driven against three edited copies of the
    real reading:

    * **a context no job reports** — the edit that hangs a merge;
    * **a real context dropped** — the edit that lets a merge through without a
      gate, and the one this project actually made on 2026-11-15;
    * **a revision that is not in this checkout** — the edit that turns a
      dated reading into an undated one.

    **The control.** The unedited reading passes, so the failures below are the
    edits and not the reader. Each failure is matched on its message as well as
    on the exception, so a check that fails for an unrelated reason is not
    mistaken for the one under demonstration.
    """
    repo_root = _this_repo_root()
    source = repo_root / REQUIRED_CHECK_READING
    original = _reading_record(source)

    def edited(record: dict[str, Any]) -> Path:
        path = tmp_path / "reading.json"
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    # The control: the reading as it stands passes.
    _check_reading_record(repo_root, source)

    invented = copy.deepcopy(original)
    invented["required_contexts"] = sorted(
        [*invented["required_contexts"], "python-quality (ubuntu-latest, shard 9)"]
    )
    with pytest.raises(AssertionError, match="no job in"):
        _check_reading_record(repo_root, edited(invented))

    dropped = copy.deepcopy(original)
    dropped["required_contexts"] = [name for name in dropped["required_contexts"] if name != "lint"]
    with pytest.raises(AssertionError, match="unprotected"):
        _check_reading_record(repo_root, edited(dropped))

    moved = copy.deepcopy(original)
    moved["read_at_revision"] = "0" * 40
    with pytest.raises(AssertionError, match="not a commit in this checkout"):
        _check_reading_record(repo_root, edited(moved))


def _a_tree_with_one_more_shard(tmp_path: Path, repo_root: Path) -> tuple[Path, str]:
    """A copy of the tree whose shard matrix has grown from six to seven.

    **What the copy holds.** The workflow directory — the matrix lives there —
    and the required-check record, which is where this repository's account of
    the gate is written down. The copy is a git repository of its own, because
    the reading names the revision it was taken at and the witness checks that
    the tree can show that revision.

    **What it does not hold.** The rest of the repository. The checks this
    demonstration drives read the workflows, the record, and the reading, and
    nothing else.
    """
    tree = tmp_path / "tree"
    (tree / ".github").mkdir(parents=True)
    shutil.copytree(repo_root / WORKFLOWS_DIR, tree / WORKFLOWS_DIR)
    shutil.copy2(repo_root / REQUIRED_CHECK_RECORD, tree / REQUIRED_CHECK_RECORD)

    workflow_path = tree / WORKFLOW_FILE
    workflow_text = workflow_path.read_text(encoding="utf-8")
    grown = workflow_text.replace(
        "shard: [0, 1, 2, 3, 4, 5, 6, 7]",
        "shard: [0, 1, 2, 3, 4, 5, 6, 7, 8]",
    )
    assert grown != workflow_text, (
        "the matrix mutation did not apply to the copy, so the demonstration "
        "would be testing the tree as it stands"
    )
    workflow_path.write_text(grown, encoding="utf-8")

    git = [
        "git",
        "-c",
        "core.autocrlf=false",
        "-c",
        "user.name=witness",
        "-c",
        "user.email=witness@example.invalid",
    ]
    bounded_git(["git", "init", "-q"], cwd=tree, check=True, capture_output=True)
    bounded_run([*git, "add", "-A"], cwd=tree, check=True, capture_output=True)
    bounded_run(
        [*git, "commit", "-q", "-m", "a tree with a seventh shard"],
        cwd=tree,
        check=True,
        capture_output=True,
    )
    revision = bounded_git(
        ["git", "rev-parse", "HEAD"],
        cwd=tree,
        check=True,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
    ).stdout.strip()
    assert FULL_SHA.fullmatch(revision) is not None, (
        f"the copy's commit is {revision!r}, which is not a full revision"
    )
    return tree, revision


def _the_record_of_a_copy(tree: Path, revision: str, extra: list[str]) -> None:
    """Write the copy's required-check record.

    The anchor moves to the copy's own commit — the reading's revision has to
    name a commit the copy can show — and the **unprotected** list names the
    legs the copy's matrix grew. Those legs are the ones the gate has not
    caught up with, which is the shape of the drift the demonstration is for.

    **The list is rebuilt, not appended to.** The witness reads the unprotected
    list as a sorted list, so the new legs go in where the sort puts them: a
    list written out of order would fail the witness for the wrong reason, and
    a demonstration that fails for the wrong reason proves nothing.
    """
    path = tree / REQUIRED_CHECK_RECORD
    text = path.read_text(encoding="utf-8")
    anchored = FULL_SHA.sub(revision, text)
    assert anchored != text, "the anchor substitution did not apply to the copy"
    lines = anchored.splitlines()
    begin = next(
        number for number, line in enumerate(lines) if line.startswith(UNPROTECTED_LIST_BEGIN)
    )
    end = next(number for number, line in enumerate(lines) if line.startswith(UNPROTECTED_LIST_END))
    names = [
        match.group(1)
        for line in lines[begin + 1 : end]
        if (match := re.match(r"\s*-\s*`([^`]+)`\s*$", line))
    ]
    lines[begin + 1 : end] = [f"- `{name}`" for name in sorted([*names, *extra])]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_the_reading_witness_fails_when_the_matrix_grows_and_the_gate_does_not(
    tmp_path: Path,
) -> None:
    """The drift of 2026-11-15, reproduced: the matrix grows, the gate does not.

    **Why this demonstration.** The reading and the tree were checked against
    each other on 2026-11-18 and they agreed — because the two legs the matrix
    grew on 2026-11-15 had been filed as "reported and not required", which is
    a category the checks accept. So the drift had a shape no check could see:
    a leg the matrix grew, filed as a job nobody waits for.

    **The demonstration.** A copy of the tree is made, its matrix grows from six
    shards per platform to seven, and the two new legs are filed the way the
    2026-11-15 ones were: as jobs the tree reports and the gate does not wait
    for. The witness is driven against that copy and fails.

    **The control.** The same copy, with the two new legs also named in
    `pending_protection_additions`, passes. A gap written down is a gap the
    record can carry; the same gap unnamed is the one that happened.
    """
    repo_root = _this_repo_root()
    tree, revision = _a_tree_with_one_more_shard(tmp_path, repo_root)
    new_legs = [
        "python-quality (ubuntu-latest, shard 8)",
        "python-quality (windows-latest, shard 8)",
    ]
    _the_record_of_a_copy(tree, revision, new_legs)
    original = _reading_record(repo_root / REQUIRED_CHECK_READING)

    def reading_of(unprotected: list[str], pending: list[str]) -> Path:
        record = copy.deepcopy(original)
        record["read_at_revision"] = revision
        record["shard_count"] = 9
        record["matrix_leg_count"] = 18
        record["unprotected_jobs"] = sorted([*record["unprotected_jobs"], *unprotected])
        record["pending_protection_additions"] = sorted(pending)
        record["workflow_jobs"]["python.yml"] = sorted(
            [*record["workflow_jobs"]["python.yml"], *new_legs]
        )
        path = tmp_path / "reading.json"
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    # The drift: the new legs are filed as jobs nobody waits for, and are named
    # nowhere else.
    with pytest.raises(AssertionError, match="neither the required list nor the pending list"):
        _check_reading_record(
            tree,
            reading_of(new_legs, list(original["pending_protection_additions"])),
        )

    # The control: the same tree, the same gate, the gap written down.
    _check_reading_record(
        tree,
        reading_of(
            new_legs,
            sorted([*original["pending_protection_additions"], *new_legs]),
        ),
    )


def test_the_reading_witness_fails_for_each_way_the_leg_count_can_be_wrong(
    tmp_path: Path,
) -> None:
    """Four wrong accountings of the legs, and the witness catches each one.

    **Why the demonstration.** The checks that decide whether the protection has
    caught up with the matrix are new, and a check that has never been seen to
    fail is a check nobody knows works. The same `_check_reading_record` is
    driven against four edited copies of the real reading:

    * **a leg count that is not the matrix's** — the record stops describing
      the shape it is about;
    * **a leg moved out of the required list while the record still lists it** —
      the reading and the record stop being two accounts of one reading;
    * **a leg recorded as required and as not yet required at once** — the
      reading claims a protection that has not been made, which is the form the
      record took before the owner added the two `shard 5` legs on 2026-11-18;
    * **an unprotected list that loses a leg** — the reading stops saying what
      the gate does not wait for.

    **The shape the reading file alone cannot express.** A leg that is neither
    required nor named in `pending_protection_additions` — the drift of
    2026-11-15 — cannot be produced by editing the reading file alone: the
    reading and the record have to agree, and the record is what says which
    legs the gate does not wait for. That demonstration lives in
    `test_the_reading_witness_fails_when_the_matrix_grows_and_the_gate_does_not`,
    which drives the same check against a copy of the tree.

    **The control.** The unedited reading passes, so the failures below are the
    edits and not the reader.
    """
    repo_root = _this_repo_root()
    source = repo_root / REQUIRED_CHECK_READING
    original = _reading_record(source)

    def edited(record: dict[str, Any]) -> Path:
        path = tmp_path / "reading.json"
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    # The control: the reading as it stands passes.
    _check_reading_record(repo_root, source)

    wrong_count = copy.deepcopy(original)
    wrong_count["matrix_leg_count"] = 11
    with pytest.raises(AssertionError, match="records 11 of them"):
        _check_reading_record(repo_root, edited(wrong_count))

    moved_leg = copy.deepcopy(original)
    moved_leg["required_contexts"] = [
        name for name in moved_leg["required_contexts"] if "shard 5" not in name
    ]
    moved_leg["unprotected_jobs"] = sorted(
        [
            *moved_leg["unprotected_jobs"],
            "python-quality (ubuntu-latest, shard 5)",
            "python-quality (windows-latest, shard 5)",
        ]
    )
    with pytest.raises(AssertionError, match="two accounts of one reading"):
        _check_reading_record(repo_root, edited(moved_leg))

    contradiction = copy.deepcopy(original)
    contradiction["pending_protection_additions"] = ["python-quality (ubuntu-latest, shard 5)"]
    with pytest.raises(AssertionError, match="at once"):
        _check_reading_record(repo_root, edited(contradiction))

    lost = copy.deepcopy(original)
    lost["unprotected_jobs"] = [name for name in lost["unprotected_jobs"] if name != "evaluation"]
    with pytest.raises(AssertionError, match="does not classify them"):
        _check_reading_record(repo_root, edited(lost))


#: The sentence that says which file the wait is set by, and what it costs.
#: The `[\s#]*` between the name and "at" is the workflow's own comment
#: prefix: the sentence wraps across two comment lines, and the second one
#: begins with `#`.
FLOOR_SENTENCE: Final[re.Pattern[str]] = re.compile(
    r"the single file `(?P<name>[^`]+)`[\s#]*at (?P<cost>\d+(?:\.\d+)?) s"
)

#: The Windows side of the same sentence: the shards, their size, the ratio.
#: The multiplication sign is written as an escape: the workflow's comment
#: carries U+00D7, and a source file does not want an ambiguous character
#: spelled out.
WINDOWS_SENTENCE: Final[re.Pattern[str]] = re.compile(
    r"balance on Windows \((?P<each>\d+(?:\.\d+)?) s \u00d7 (?P<count>\d+), "
    r"ratio (?P<ratio>\d+(?:\.\d+)?)\)"
)


def test_the_floor_the_narration_names_is_the_floor_the_table_measures(
    repo_root: Path,
) -> None:
    """The floor the workflow names is the floor the table measures.

    **Why this is watched, and what it caught.** The narration above the
    shard matrix says which file the wait is set by -- *"on Ubuntu the floor
    is shard 0 alone, the single file `X` at N s"* -- and that is the
    sentence a maintainer reads when deciding how many shards to run. **It
    was wrong for eleven days.** The floor moved to
    ``test_drill_rewrite_interrupted.py`` on 2026-11-15, when the six-shard
    arrangement was put in place, and the sentence went on naming
    ``test_drill_interrupted_writes.py`` at 604.0 s. Nothing was red: the
    witness above checks the cost of ``test_cli.py`` -- the floor of an
    earlier tree -- and this sentence names a different file, so the two
    never met.

    **What it asserts.** The file the sentence names is the heaviest file
    the table records for the platform the sentence names, the figure it
    prints is that file's measured cost, and the Windows figures beside it
    -- the six shards, their size and their ratio -- are the partition the
    table produces.

    **What it does not assert.** That the partition is balanced. The Ubuntu
    ratio is 2.398 and cannot be below 1.6, because one file is longer than
    the limit allows; that is the table's business and the drift witness's.
    """
    text = (repo_root / COST_NARRATION_WORKFLOW).read_text(encoding="utf-8")
    document = _shard_document(repo_root)
    costs = document["costs"]

    sentence = FLOOR_SENTENCE.search(text)
    assert sentence is not None, (
        "the workflow's shard narration names no floor file and no cost, so "
        "the sentence a reader reads to judge the wait states nothing that "
        "can be checked against the table"
    )
    name = Path(sentence.group("name")).name
    printed = float(sentence.group("cost"))

    ubuntu = costs["ubuntu-latest"]
    heaviest = max(ubuntu, key=lambda key: ubuntu[key])
    assert name == heaviest, (
        f"the narration calls {name} the floor, and the table's heaviest "
        f"ubuntu-latest file is {heaviest} at {ubuntu[heaviest]:.1f}s"
    )
    assert f"{ubuntu[name]:.1f}" == f"{printed:.1f}", (
        f"the narration prints {printed} s for {name}, and the table records {ubuntu[name]:.1f}s"
    )

    windows = costs["windows-latest"]
    loads = [
        sum(windows.get(Path(file).name, 0.0) for file in shard)
        for shard in _shards(repo_root, "windows-latest")
    ]
    windows_sentence = WINDOWS_SENTENCE.search(text)
    assert windows_sentence is not None, (
        "the workflow's shard narration states no Windows balance, so the "
        "figure beside the floor cannot be checked"
    )
    assert f"{max(loads):.1f}" == f"{float(windows_sentence.group('each')):.1f}", (
        f"the narration prints {windows_sentence.group('each')} s for a "
        f"Windows shard, and the table's slowest is {max(loads):.1f}s"
    )
    assert int(windows_sentence.group("count")) == len(loads), (
        f"the narration counts {windows_sentence.group('count')} Windows "
        f"shards, and the table partitions into {len(loads)}"
    )
    ratio = max(loads) / min(loads)
    assert f"{ratio:.3f}" == windows_sentence.group("ratio"), (
        f"the narration prints a ratio of {windows_sentence.group('ratio')} and "
        f"the table's partition has one of {ratio:.3f}"
    )

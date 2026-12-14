"""Rebuild the CI shard file.

**What this is for.** The CI workflow runs the suite in shards, each shard in
its own job on its own runner, because one runner doing everything is the
worst possible arrangement for a suite whose cost is spread unevenly. The
shards are balanced against **measured** per-file costs, and this script does
the balancing.

**One partition per platform.** The two runners do not cost the same, and
they do not cost the same *in the same proportions* either: measured on the
runner, one file took 383 seconds on Windows and 45 on Ubuntu, and another
took 153 on Ubuntu and 288 on Windows. A partition balanced for one platform
is lopsided on the other, so each platform gets its own. The two partitions
run **the same tests** — only the arrangement differs.

**When to run it.** When a test file is added, or when
``tests/test_ci_shard_coverage.py`` goes red. That test is the watch: it
fails if a test file is in no shard, in two shards, if the shard count
disagrees with the workflow's matrix, if a cost is missing, or if the shards
have drifted out of balance. **It fails first; this script is the fix.**

**The costs come from a measurement, not from an estimate.** The measured
costs are recorded in the shard file itself, so this script can re-balance
without re-measuring, and so the balance check has something measured to
check against. A file that has never been measured has no cost yet; the
script refuses to guess one, and says what to run to get it.

**How the costs were measured.** On the runner, not on a development
machine: a machine with other work on it gives a different answer, and not
only a different total — a different *order*. The CI job runs pytest with
``--durations=0``, and the per-file seconds are read out of the durations
section of the log. (``-vv`` is what shows the durations of tests that finish
in under five milliseconds, which is most of a fast file's tests.)

**A partition also has to be somewhere a merge waits for.** Branch protection
names the legs it waits for, and a leg it does not name is a leg a merge can
go without. So a test file that sits **only** in an unnamed leg is a test file
no required check runs — the same hole as a file in no shard at all, wearing a
different hat. The reading of the protection taken on 2026-11-18 before the
owner added the two ``shard 5`` legs found those legs unnamed, and nine test
files sat only in them.

So the partition this script writes keeps **every** test file in at least one
leg branch protection waits for, on at least one platform. The unprotected
leg is filled by swapping: a file is taken out of it and put into a protected
leg, and a file of nearly the same measured cost takes its place, so the
balance the measurement implies survives the move (the pairs differ by a
fraction of a second, and the legs keep their loads to within that).

**Which legs are protected is read, not assumed.** The set of protected legs
is a setting on GitHub, and the repository keeps a **dated reading** of it in
``docs/ci/required-checks-reading.json``; this script reads that. The owner
added the two ``shard 5`` legs to branch protection on 2026-11-18, so the
reading changed, the constraint has nothing left to repair, and the partition
is the plain balance. **The next matrix growth puts the shape back**: a leg
the matrix grows and the gate has not caught up with is a leg the reading has
to name, or the witness says so. Nothing here reads GitHub, so the reading is
the only place that can be out of date — and ``tests/test_ci_shard_coverage.py``
watches that the reading and the tree agree.

**Usage:**

    python .github/make_ci_shards.py [--shards N] [--platform NAME]
    python .github/make_ci_shards.py --check

``--platform`` rebuilds one platform's partition and leaves the other alone;
without it, both are rebuilt. The costs are reused, not re-measured, so the
numbers stay the measured ones.

**Files that must share a process are kept together.** The shard file may
carry a ``together`` list: each entry is a group of test files that have to
be collected by one pytest process, because they share a run that is
expensive and should be paid for once. ``tests/test_outsider_path.py`` and
``tests/test_outsider_claim_count.py`` are one such group — they read one
walk of ``scripts/outsider_path.py``, which is a clone, an install and a
collection — and a partition that split them would run the walk twice. The
groups are placed as units, so the balance is computed on the group's total
cost, and ``tests/test_ci_shard_coverage.py`` fails if a group is split.

``--check`` asks the question the other way round: it reads the partition on
disk and reports the files that are outside every protected leg, without
writing anything. It is what the ``lint`` job runs, so the property is
watched on every pull request instead of being a fact that was true once.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

REPO_ROOT = Path(__file__).resolve().parent.parent
SHARD_FILE = REPO_ROOT / ".github" / "ci-shards.json"
TESTS = REPO_ROOT / "tests"

#: The platforms the workflow runs on.
PLATFORMS = ("ubuntu-latest", "windows-latest")

#: The dated reading of branch protection: the legs a merge waits for.
READING_FILE = REPO_ROOT / "docs" / "ci" / "required-checks-reading.json"

#: A shard leg's name, the way branch protection identifies it.
LEG_NAME: Final[re.Pattern[str]] = re.compile(
    r"^python-quality \((?P<platform>[^,]+), shard (?P<shard>\d+)\)$"
)


def test_files() -> list[str]:
    """Every test file, by name."""
    return sorted(path.name for path in TESTS.glob("test_*.py"))


def load() -> dict[str, Any]:
    if not SHARD_FILE.is_file():
        return {"shards": {}, "costs": {}}
    document: dict[str, Any] = json.loads(SHARD_FILE.read_text(encoding="utf-8"))
    return document


def shard_count(document: dict[str, Any]) -> int:
    """How many shards the file already has, whatever shape it is in."""
    shards = document.get("shards", {})
    if isinstance(shards, dict):
        for value in shards.values():
            if isinstance(value, list) and value:
                return len(value)
        return 0
    if isinstance(shards, list) and shards:
        return len(shards)
    return 0


def protected_shards() -> dict[str, set[int]] | None:
    """The shard indices branch protection waits for, per platform.

    **Read from the dated reading**, not from a constant written here: the
    set of protected legs is a setting that changes, and the reading is the
    file that records it. A constant in this script would go stale the way the
    matrix's leg count did.

    **None when there is no reading to read.** A checkout that carries only
    the two shard tools — the remeasurement witness builds one, so that the
    arithmetic it checks does not depend on this repository's corpus — has no
    reading in it, and a tool that cannot read it balances the partition and
    says so. It does not guess which legs are protected.

    **It refuses a reading that is there and broken.** A reading that names no
    shard leg for a platform would say that no leg of that platform is one a
    merge waits for, and the repair would then have nowhere to put a file;
    that is a broken reading, not a partition to build.
    """
    if not READING_FILE.is_file():
        return None
    reading = json.loads(READING_FILE.read_text(encoding="utf-8"))
    contexts = reading.get("required_contexts")
    if not isinstance(contexts, list):
        return None
    protected: dict[str, set[int]] = {platform: set() for platform in PLATFORMS}
    for context in contexts:
        match = LEG_NAME.match(str(context))
        if match is None:
            continue
        platform = match.group("platform")
        if platform in protected:
            protected[platform].add(int(match.group("shard")))
    empty = sorted(platform for platform, shards in protected.items() if not shards)
    if empty:
        print(
            f"the reading names no shard leg for {', '.join(empty)}, so no leg "
            "of that platform is one a merge waits for. That is a broken "
            "reading, not a partition to build.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return protected


def together_groups(document: dict[str, Any]) -> list[list[str]]:
    """The file groups the shard file says must share one process.

    Each entry is a list of test file names (bare names, the way ``costs``
    keys them). A group is placed as one unit; a group naming a file the
    tree does not hold is ignored, so a group that outlived its files does
    not keep a phantom in the partition.
    """
    raw = document.get("together")
    if not isinstance(raw, list):
        return []
    present = set(test_files())
    groups: list[list[str]] = []
    for entry in raw:
        if not isinstance(entry, list):
            continue
        members = [str(name) for name in entry if str(name) in present]
        if len(members) > 1:
            groups.append(members)
    return groups


def balance(
    files: list[str],
    costs: dict[str, float],
    shards: int,
    together: list[list[str]] | None = None,
) -> list[list[str]]:
    """The shards, balanced by cost.

    Longest-processing-time first: the most expensive file goes to the
    cheapest shard, and so on. That is the standard greedy bound, and it
    lands within a few percent of optimal for the cost spread this suite
    has.

    **A group from ``together`` is one unit.** Its cost is the sum of its
    members' measured costs, and it lands in one shard whole: splitting it
    would put its files in two processes, which is the cost the group
    exists to avoid.
    """
    units: list[list[str]] = [list(group) for group in (together or [])]
    grouped = {name for unit in units for name in unit}
    units.extend([name] for name in files if name not in grouped)

    def unit_cost(unit: list[str]) -> float:
        return sum(costs.get(Path(name).name, 0.0) for name in unit)

    groups: list[list[str]] = [[] for _ in range(shards)]
    loads = [0.0] * shards
    for unit in sorted(units, key=lambda item: (-unit_cost(item), item[0])):
        index = loads.index(min(loads))
        groups[index].extend(unit)
        loads[index] += unit_cost(unit)
    return _improve(groups, loads, unit_cost, together or [])


def _improve(
    groups: list[list[str]],
    loads: list[float],
    unit_cost: Callable[[list[str]], float],
    together: list[list[str]],
    may_move: Callable[[str, int], bool] | None = None,
) -> list[list[str]]:
    """Move single files while doing so lowers the slowest shard.

    **Why the greedy pass is not enough.** Longest-processing-time first
    bounds the result within a few percent of optimal, but "a few percent"
    is exactly what the balance witness refuses: it asserts that no single
    file could be moved into the shortest shard to shorten the wait. On the
    2026-12-07 costs the greedy pass put eight Ubuntu shards at 170.1 to
    173.9 s, and moving one 5.2 s file out of the 173.9 s shard would have
    brought the slowest down to 171.6 s -- so the generator produced a
    partition its own witness rejects.

    **What this does, and what it does not.** It takes the slowest shard
    and tries each of its single-file units in the shortest shard; if that
    lowers the slowest, it keeps the move and repeats. A ``together`` unit
    never moves on its own, because splitting it is the cost the group
    exists to avoid. It stops when no single move helps, which is the
    property the witness states -- not a claim that the result is optimal,
    because a two-file swap is still possible and the witness does not ask
    for one.

    **``may_move`` is the constraint the caller adds.** When the partition
    has to keep every file in a leg a merge waits for, the move that would
    rebalance it can be the one that opens a hole. The predicate is asked
    about the destination leg and can refuse; the pass then leaves that
    file where it is and tries the next one.
    """
    # **Two spellings, because the caller's units wear two.** ``balance``
    # works in bare file names; the repair and rebalance passes work in
    # ``tests/<name>`` paths, because that is what the workflow hands pytest.
    # A set built from one spelling silently fails to recognise the other,
    # and a ``together`` member then moves alone — the exact cost the group
    # exists to prevent.
    grouped = {
        candidate
        for unit in together
        for name in unit
        for candidate in (name, name if name.startswith("tests/") else f"tests/{name}")
    }
    while True:
        slowest = max(range(len(groups)), key=lambda index: loads[index])
        shortest = min(range(len(groups)), key=lambda index: loads[index])
        if slowest == shortest:
            return groups
        best: tuple[int, float] | None = None
        for position, name in enumerate(groups[slowest]):
            if name in grouped:
                continue
            if may_move is not None and not may_move(name, shortest):
                continue
            moved = unit_cost([name])
            new_slowest = loads[slowest] - moved
            new_shortest = loads[shortest] + moved
            new_wait = max(new_slowest, new_shortest)
            if new_wait < loads[slowest] and (best is None or new_wait < best[1]):
                best = (position, new_wait)
        if best is None:
            return groups
        position, new_wait = best
        name = groups[slowest].pop(position)
        groups[shortest].append(name)
        moved = unit_cost([name])
        loads[slowest] -= moved
        loads[shortest] += moved


def _swap(
    groups: list[list[str]],
    loads: list[float],
    unit_cost: Callable[[list[str]], float],
    together: list[list[str]],
    may_move: Callable[[str, int], bool] | None = None,
) -> list[list[str]]:
    """Exchange two single files between shards while that lowers the wait.

    **Why the single-move pass is not enough.** ``_improve`` stops when no
    *one* file can be moved out of the slowest shard to shorten the wait.
    That is not the property the balance witness states. The witness asks
    whether any file could be moved into the shortest shard to shorten the
    wait, and a partition where the slowest shard is ahead by less than
    every file it holds can still be refused: measured on 2026-12-08, the
    re-measured Ubuntu costs left one leg at 204.86 s against a shortest of
    204.72 s, and four files of 0.04-0.13 s in that leg would each have
    shortened the wait had they been allowed to move.

    **Why they were not allowed.** ``rebalance_protected_legs`` permits a
    file into an unprotected leg only when the file is protected on the
    *other* platform. Those four are unprotected on both, so the move would
    open a hole in what a merge waits for, and the generator must refuse
    it. The witness does not know about that constraint -- it reads the
    shard file, not the protection reading -- so the partition has to be
    brought to a shape where the question does not arise.

    **What a swap does that a move cannot.** Exchanging a heavier file in
    the slowest shard for a lighter one in another shard lowers the slowest
    *and* leaves both legs covered: neither file's protection status
    changes, because both land in legs of the same kind. On the 2026-12-08
    costs one exchange took eight Ubuntu legs from 204.72-204.86 s to
    **eight at 204.79 s**, with the witness satisfied and no file outside a
    protected leg.

    **The predicate is asked about both directions.** A file may enter a
    leg only when ``may_move`` allows it, so the pass cannot trade the
    balance for a hole either way round. A ``together`` unit never moves on
    its own, for the same reason ``_improve`` refuses it.
    """
    # **Two spellings, because the caller's units wear two.** ``balance``
    # works in bare file names; the repair and rebalance passes work in
    # ``tests/<name>`` paths, because that is what the workflow hands pytest.
    # A set built from one spelling silently fails to recognise the other,
    # and a ``together`` member then moves alone — the exact cost the group
    # exists to prevent.
    grouped = {
        candidate
        for unit in together
        for name in unit
        for candidate in (name, name if name.startswith("tests/") else f"tests/{name}")
    }
    while True:
        slowest = max(range(len(groups)), key=lambda index: loads[index])
        shortest = min(range(len(groups)), key=lambda index: loads[index])
        if slowest == shortest:
            return groups
        best: tuple[float, int, int, int] | None = None
        for other in range(len(groups)):
            if other == slowest:
                continue
            # Every leg but the two being changed keeps its load, so the
            # wait a swap would leave is bounded by that fixed peak too.
            unchanged = max(
                (loads[index] for index in range(len(groups)) if index not in (slowest, other)),
                default=0.0,
            )
            for out_at, outgoing in enumerate(groups[slowest]):
                if outgoing in grouped:
                    continue
                if may_move is not None and not may_move(outgoing, other):
                    continue
                out_cost = unit_cost([outgoing])
                for in_at, incoming in enumerate(groups[other]):
                    if incoming in grouped:
                        continue
                    if may_move is not None and not may_move(incoming, slowest):
                        continue
                    in_cost = unit_cost([incoming])
                    if in_cost >= out_cost:
                        # The exchange must lighten the slowest shard; an
                        # equal-cost swap moves work without shortening it.
                        continue
                    wait = max(
                        loads[slowest] - out_cost + in_cost,
                        loads[other] - in_cost + out_cost,
                        unchanged,
                    )
                    if wait < loads[slowest] - 1e-9 and (best is None or wait < best[0]):
                        best = (wait, other, out_at, in_at)
        if best is None:
            return groups
        _, other, out_at, in_at = best
        outgoing = groups[slowest][out_at]
        incoming = groups[other][in_at]
        out_cost = unit_cost([outgoing])
        in_cost = unit_cost([incoming])
        groups[slowest][out_at] = incoming
        groups[other][in_at] = outgoing
        loads[slowest] += in_cost - out_cost
        loads[other] += out_cost - in_cost


def _loads(groups: list[list[str]], costs: dict[str, float]) -> list[float]:
    """What each group costs, by the measured costs."""
    return [sum(costs.get(Path(name).name, 0.0) for name in group) for group in groups]


def _locations(partitions: dict[str, list[list[str]]]) -> dict[str, dict[str, int]]:
    """Where each file is, per platform: the index of the leg holding it."""
    locations: dict[str, dict[str, int]] = {}
    for platform, groups in partitions.items():
        for index, group in enumerate(groups):
            for name in group:
                locations.setdefault(name, {})[platform] = index
    return locations


def files_outside_every_protected_leg(
    partitions: dict[str, list[list[str]]],
    protected: dict[str, set[int]],
) -> list[str]:
    """The files no leg a merge waits for runs.

    A file is outside every protected leg when **every** leg it is in is one
    branch protection does not name. One protected leg is enough: the file is
    then run by a check a merge waits for, on that platform.
    """
    outside = []
    for name, where in sorted(_locations(partitions).items()):
        if all(index not in protected.get(platform, set()) for platform, index in where.items()):
            outside.append(name)
    return outside


def repair_protected_legs(
    partitions: dict[str, list[list[str]]],
    costs: dict[str, dict[str, float]],
    protected: dict[str, set[int]],
    together: list[list[str]] | None = None,
) -> list[tuple[str, str, int, str]]:
    """Move every file outside every protected leg into one, by swapping.

    **The move is a swap, and that is the point.** A file is taken out of the
    unprotected leg and put into a protected one, and a file of nearly the
    same measured cost takes its place in the unprotected leg. The two legs
    therefore keep the load they had, to within the difference between the
    two files' measured costs — for most pairs a fraction of a second — and
    the partition stays as balanced as the measurement made it. A plain move
    would have shifted every second of the file's cost into another leg, and
    the legs were within a hundredth of a second of each other to begin with.

    **The partner has to be protected on the other platform too**, or the
    swap would move the hole rather than fill it: the partner leaves a
    protected leg for an unprotected one, and only a partner that is still
    protected on the other platform stays covered.

    **A partner from a ``together`` group is not a candidate**, and neither
    is a file that is itself one. Swapping a group member out of its leg puts
    it where the rest of its group is not, and the group's shared process
    would then be paid for in two shards — the cost the group exists to
    avoid. Measured on 2026-12-14: the repair took `test_outsider_path.py`
    out of Ubuntu shard 0 and split it from `test_outsider_claim_count.py`
    in shard 7, and the group witness refused the partition this script had
    just written.

    **The pair is chosen to keep the balance.** Among the partners whose
    measured cost is closest to the file's, the one whose leg would end up
    lightest is taken, so the repair spreads over the legs rather than piling
    onto one.
    """
    # The shard lists hold repository-relative paths and the group holds bare
    # file names, so both spellings are normalised: a set that never matches
    # would let the repair split a group and say nothing.
    grouped = {f"tests/{Path(name).name}" for group in (together or []) for name in group}
    swaps: list[tuple[str, str, int, str]] = []
    for name in files_outside_every_protected_leg(partitions, protected):
        if name in grouped:
            continue
        where = _locations(partitions)[name]
        best: tuple[tuple[float, float, str, int], str, int, str] | None = None
        for platform in PLATFORMS:
            if platform not in where or platform not in protected:
                continue
            platform_costs = costs.get(platform, {})
            cost = platform_costs.get(Path(name).name, 0.0)
            platform_loads = _loads(partitions[platform], platform_costs)
            for index in sorted(protected[platform]):
                for partner in partitions[platform][index]:
                    if partner == name or partner in grouped:
                        continue
                    partner_where = _locations(partitions)[partner]
                    # After the swap the partner sits in this platform's
                    # unprotected leg, so it needs a protected leg on some
                    # *other* platform — otherwise the swap would move the
                    # hole rather than fill it.
                    if not any(
                        other_index in protected.get(other, set())
                        for other, other_index in partner_where.items()
                        if other != platform
                    ):
                        continue
                    partner_cost = platform_costs.get(Path(partner).name, 0.0)
                    key = (
                        round(abs(partner_cost - cost), 6),
                        round(platform_loads[index] + cost - partner_cost, 6),
                        platform,
                        index,
                    )
                    if best is None or key < best[0]:
                        best = (key, platform, index, partner)
        if best is None:
            print(
                f"no protected leg can take {name}: every file of a comparable "
                "measured cost is itself outside every protected leg. The "
                "partition cannot be repaired without leaving a hole somewhere "
                "else.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        _key, platform, index, partner = best
        tail = where[platform]
        partitions[platform][tail].remove(name)
        partitions[platform][index].remove(partner)
        partitions[platform][index].append(name)
        partitions[platform][tail].append(partner)
        swaps.append((name, platform, index, partner))
    return swaps


def rebalance_protected_legs(
    partitions: dict[str, list[list[str]]],
    costs: dict[str, dict[str, float]],
    protected: dict[str, set[int]],
    together: list[list[str]],
) -> None:
    """Rebalance each platform without opening a hole.

    **Why this runs after the repair.** The repair keeps the loads it found,
    but only to within the difference between the swapped pair's costs, and
    the pairs are chosen by cost closeness, not by what the legs need. On the
    2026-12-07 costs it left an Ubuntu leg at 173.9 s while the shortest was
    166.4 s, and the balance witness refused the partition the repair had
    just produced. The repair fills the holes; this pass then does for the
    repaired partition what ``_improve`` did for the greedy one.

    **A move is allowed only when the file stays covered.** Moving a file
    into this platform's unprotected leg is allowed when the file is in a
    protected leg on the *other* platform -- the same rule the repair applies
    to its partners. So the pass cannot trade the balance for a hole.
    """
    for platform in PLATFORMS:
        platform_costs = costs.get(platform, {})

        def unit_cost(unit: list[str], platform_costs: dict[str, float] = platform_costs) -> float:
            return sum(platform_costs.get(Path(name).name, 0.0) for name in unit)

        # **Where each file is does not change the answer.** A move or a swap
        # is allowed only when both files stay in legs of the same protection
        # kind, so a file's protection status is fixed for the whole pass and
        # the predicate can be answered once per (file, leg).
        locations = _locations(partitions)
        allowed: dict[tuple[str, int], bool] = {}

        def may_move(
            name: str,
            destination: int,
            platform: str = platform,
            protected: dict[str, set[int]] = protected,
            locations: dict[str, dict[str, int]] = locations,
            allowed: dict[tuple[str, int], bool] = allowed,
        ) -> bool:
            key = (name, destination)
            if key in allowed:
                return allowed[key]
            if destination in protected.get(platform, set()):
                allowed[key] = True
                return True
            where = locations[name]
            answer = any(
                index in protected.get(other, set())
                for other, index in where.items()
                if other != platform
            )
            allowed[key] = answer
            return answer

        groups = partitions[platform]
        loads = _loads(groups, platform_costs)
        _improve(groups, loads, unit_cost, together, may_move)
        # **A move the coverage rule forbids may still be needed.** The
        # witness asks whether any file could shorten the wait, and it does
        # not read the protection reading, so it asks for moves the coverage
        # rule must refuse. A swap changes no file's protection status and
        # answers the witness where a move cannot -- see ``_swap``.
        _swap(groups, loads, unit_cost, together, may_move)


def _check(partitions: dict[str, list[list[str]]], protected: dict[str, set[int]]) -> int:
    """Report the files outside every protected leg, and say so in the exit code."""
    outside = files_outside_every_protected_leg(partitions, protected)
    for platform in PLATFORMS:
        shards = sorted(protected.get(platform, set()))
        print(
            f"{platform}: the reading names "
            f"{', '.join(str(index) for index in shards)} as protected legs"
        )
    files = len(_locations(partitions))
    if not files:
        print(
            "the partition is empty, so the question cannot be answered: a check "
            "that finds no files finds nothing outside a protected leg.",
            file=sys.stderr,
        )
        return 1
    if outside:
        print(
            f"\n{len(outside)} test file(s) are in no leg branch protection "
            "waits for, so no required check runs them:\n  " + "\n  ".join(outside),
            file=sys.stderr,
        )
        return 1
    print(f"\nevery one of the {files} test files is in a leg branch protection waits for")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shards", type=int, default=None, help="how many shards")
    parser.add_argument(
        "--platform",
        choices=PLATFORMS,
        default=None,
        help="rebuild one platform's partition and leave the other alone",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "check the partition on disk and write nothing: report the test "
            "files that are in no leg branch protection waits for"
        ),
    )
    args = parser.parse_args()

    document = load()
    all_costs = document.get("costs", {})
    files = test_files()
    protected = protected_shards()

    partitions = document.get("shards", {})
    if not isinstance(partitions, dict):
        partitions = {}

    if args.check:
        if protected is None:
            print(
                f"{READING_FILE.relative_to(REPO_ROOT)} is not in this tree, so "
                "the legs branch protection waits for cannot be read, and the "
                "question this mode asks cannot be answered.",
                file=sys.stderr,
            )
            return 1
        return _check(partitions, protected)

    missing = [
        name
        for name in files
        if any(name not in all_costs.get(platform, {}) for platform in PLATFORMS)
    ]
    if missing:
        print(
            "these files have never been measured, and this script will not "
            "guess a cost for them:\n  " + "\n  ".join(missing) + "\n\nMeasure them on the "
            "runner: read the per-file seconds out of the durations section of "
            "a CI log (the pytest step runs with --durations=0), and add them to the "
            '"costs" in ' + str(SHARD_FILE.relative_to(REPO_ROOT)) + ".",
            file=sys.stderr,
        )
        return 1

    shards = args.shards or shard_count(document) or 4
    together = together_groups(document)
    for platform in PLATFORMS:
        if args.platform is not None and args.platform != platform:
            continue
        costs = all_costs.get(platform, {})
        # The shards name paths relative to the repository root, not bare file
        # names, because the workflow hands them to pytest as arguments and a
        # bare name is not a path pytest can find.
        groups = [
            [f"tests/{name}" for name in group] for group in balance(files, costs, shards, together)
        ]
        partitions[platform] = groups

    if protected is None:
        print(
            "no reading of branch protection in this tree, so the partition is "
            "balanced only: no leg is known to be one a merge waits for."
        )
        swaps: list[tuple[str, str, int, str]] = []
    else:
        swaps = repair_protected_legs(partitions, all_costs, protected, together)
        rebalance_protected_legs(partitions, all_costs, protected, together)
    for name, platform, index, partner in swaps:
        print(
            f"{platform}: {name} swapped into shard {index}, "
            f"{partner} taking its place in the unprotected leg"
        )

    for platform in PLATFORMS:
        costs = all_costs.get(platform, {})
        loads = _loads(partitions[platform], costs)
        print(f"{platform}: {len(partitions[platform])} shards")
        for index, group_load in enumerate(loads):
            print(f"  shard {index}: {group_load:8.1f}s")
        print(f"  balance factor: {max(loads) / min(loads):.3f}")

    SHARD_FILE.write_text(
        json.dumps(
            {
                # The commit the costs were measured at. It is carried through
                # unchanged: a rebalance does not re-measure, and a measurement
                # is the only thing that may change it.
                "measured_at": document.get("measured_at"),
                "shards": partitions,
                "costs": {
                    platform: {name: round(all_costs[platform][name], 2) for name in files}
                    for platform in PLATFORMS
                    if platform in all_costs
                },
                # The previous round, carried through unchanged for the same
                # reason: a rebalance is not a re-measurement, so the round
                # the drift check compares this one against is not this
                # script's to touch. A script that dropped it would leave the
                # next re-measurement with nothing to say.
                "previous": document.get("previous"),
                # The groups that must share a process. Carried through: they
                # are a property of the tests, not of the partition, and a
                # rebalance that dropped them would split a run that is paid
                # for once.
                "together": together,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"written {SHARD_FILE.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Say when a re-measurement moved because the runner moved, not the tree.

**What this is for.** ``.github/ci-shards.json`` holds the per-file costs the
shard partition is balanced against, and ``remeasure_shards.py`` refreshes it
from a CI run's log. The project's rule is *a value that can change is
re-measured, not carried forward* — and the re-measurement step was done, and
**nobody asked what the new numbers say next to the old ones**. A re-measurement
that moved 22% because the Windows runner of that week was slow would be
carried into the documents as though the tree had grown 22% slower, and the
next reader would inherit a fact about a machine as though it were a fact
about the code.

**The observation that made this module.** On 2026-11-30 the suite was measured
twice, one round apart, on the same tree (the tree between them added one test
file, 18.93 s on Ubuntu and 32.78 s on Windows):

======================  ==============  ==============  ============
                        first round     second round    difference
======================  ==============  ==============  ============
ubuntu-latest total     2529.3 s        2542.0 s        **+12.7 s (+0.5%)**
windows-latest total    8288.9 s        10127.0 s       **+1838.1 s (+22.2%)**
======================  ==============  ==============  ============

Every Windows shard gained about the same ~306 s; the Ubuntu shards did not
move. The tree's own share of the Windows jump is bounded by what it changed:
three test files that cost 119.8 s in the first round, plus the new file —
about 153 s, **8% of the jump**. The other 92% sits on files the tree never
touched, moving the same way together: the median ratio of the 200 common files
costing a second or more was 1.094. **That is the shape of a runner, not of a
tree**, and on 2026-11-28 the same Windows total had been recorded at about
1687 s — so the second round was not a tree that got slower, it was a runner
that was slow that week.

**What the check compares.** This round's costs against the previous round's,
per platform:

* the total, and the percentage it moved;
* the **breadth**: the median ratio of the common files that cost a second or
  more in the previous round. A runner moves many files the same way; a tree
  moves the few files it changed, whatever that costs them;
* the **tree-attributable** seconds: the files this round added, plus what the
  files the tree changed moved. The rest of the delta is not attributable to
  the tree at all.

**When it speaks.** A platform's totals moved more than
:data:`TOTAL_DRIFT_LIMIT` **and** the movement is broad — the median ratio is
off 1.0 by more than :data:`BREADTH_LIMIT`. Either condition alone is not the
runner's signature: a single heavy file doubling moves the total without
moving the median, and a broad but small movement is noise the quiet platform
shows every day (its median ratio measured 0.973 on a day its total moved
0.5%). When both hold, the fact is said rather than left for the next reader
to misread.

**The limits, and why those values.** ``TOTAL_DRIFT_LIMIT`` is 10% because the
two regimes do not overlap and the gap between them is wide. The largest
tree-attributable move this suite has produced is adding one test file to the
Windows total: +0.4%; three changed files together: +1.4%; and the heaviest
file is 6% of the platform total, so no single file can reach 10% by growing.
The smallest runner-caused shift on record is the 22% above. Any value inside
5%-15% separates those two observations; 10% is the middle of a gap, not a
figure fitted to an outcome. ``BREADTH_LIMIT`` is 5% because the quiet
platform's own scatter, measured the same day on the same tree, put its median
ratio at 0.973 — ±3% is what noise looks like — and the runner shift's median
was 1.094. 5% sits above the measured noise and below the observed shift.

**What it is not.** It does not decide that a runner *was* slow. It says the
movement has the runner's shape and has to be said out loud before the numbers
are carried forward; the measurement decides what is true, this module decides
what gets noticed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

#: The platforms the workflow runs on. The partition is per platform, so the
#: drift is asked per platform as well.
PLATFORMS = ("ubuntu-latest", "windows-latest")

#: A platform's totals must move more than this, **and** the movement must be
#: broad, before the drift is said. See the module docstring for why 10%: the
#: tree's largest attributable moves measured below it and the runner's
#: smallest measured far above it, and the gap is the reason the value can be
#: stated without being fitted to an outcome.
TOTAL_DRIFT_LIMIT: float = 0.10

#: How far the median per-file ratio of the common files may sit from 1.0
#: while the movement still counts as broad. The quiet platform's own scatter
#: measured 2.7% on a day its total moved 0.5%; the runner shift measured 9.4%.
BREADTH_LIMIT: float = 0.05

#: Files cheaper than this in the previous round are left out of the breadth
#: median. They are the apportioned residual — the seconds a shard reported
#: that the durations section could not attribute — and their ratios are
#: noise: one of them doubling moves its own cost and nothing else.
MIN_FILE_COST: float = 1.0


class DriftFact:
    """One platform's drift, said or not.

    ``said`` is the verdict; the fields are the facts a reader needs to judge
    it — the totals, the breadth, and the part of the delta the tree can
    account for.
    """

    __slots__ = (
        "current_total",
        "delta",
        "files_considered",
        "median_file_ratio",
        "platform",
        "previous_total",
        "ratio",
        "said",
        "tree_attributable",
    )

    def __init__(
        self,
        platform: str,
        previous_total: float,
        current_total: float,
        delta: float,
        ratio: float,
        median_file_ratio: float,
        files_considered: int,
        tree_attributable: float,
        said: bool,
    ) -> None:
        self.platform = platform
        self.previous_total = previous_total
        self.current_total = current_total
        self.delta = delta
        self.ratio = ratio
        self.median_file_ratio = median_file_ratio
        self.files_considered = files_considered
        self.tree_attributable = tree_attributable
        self.said = said

    def sentence(self) -> str:
        """The fact, in the words the record should carry it in.

        **Both directions, because a runner that got fast is the same fact
        as one that got slow.** The share is stated as a magnitude either
        way, so a reader does not have to work out what a negative percentage
        of a negative delta means.
        """
        share = (
            f"the tree accounts for about "
            f"{abs(self.tree_attributable / self.delta * 100):.0f}% of it"
            if self.delta
            else "the tree accounts for none of it"
        )
        return (
            f"{self.platform}: the totals moved {self.delta:+.1f}s "
            f"({self.ratio * 100 - 100:+.1f}%) between the round measured at the "
            f"previous table's commit and this one, and the movement is broad — "
            f"the median ratio of {self.files_considered} common files is "
            f"{self.median_file_ratio:.3f}. {share}, and what is left sits on "
            "files the tree never touched, moving the same way together. That "
            "is the shape of the runner, not of the tree. Say so before these "
            "numbers are carried forward."
        )


def _median(values: Sequence[float]) -> float:
    ordered = sorted(values)
    count = len(ordered)
    if not count:
        return 1.0
    middle = count // 2
    if count % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def compare(
    previous: Mapping[str, Mapping[str, float]],
    current: Mapping[str, Mapping[str, float]],
    platforms: Sequence[str],
    changed_files: Sequence[str] = (),
) -> list[DriftFact]:
    """Compare this round's costs against the previous round's, per platform.

    ``previous`` and ``current`` are the two tables' ``costs`` halves: platform
    name to file name to seconds. A platform absent from either table is
    skipped — a first-ever measurement has nothing to be compared against,
    and a platform that appeared this round is a fact of its own.

    ``changed_files`` is the set of files the tree touched between the two
    rounds — the only files the tree can account for movement in. **A caller
    that cannot name it gets the conservative answer**: every common file
    counts as changed, so the tree-attributable share comes out as an upper
    bound rather than a precise one. A bound is the honest answer where a
    precise one would be a guess.

    **A file the previous round knew and this round does not is dropped, not
    zeroed.** Its seconds left the suite; carrying its old cost forward would
    put the previous round's number into this round's arithmetic.
    """
    facts: list[DriftFact] = []
    for platform in platforms:
        before = previous.get(platform, {})
        after = current.get(platform, {})
        if not before or not after:
            continue
        previous_total = sum(before.values())
        current_total = sum(after.values())
        delta = current_total - previous_total
        ratio = current_total / previous_total if previous_total else 1.0

        common = [name for name, cost in before.items() if name in after and cost >= MIN_FILE_COST]
        median_file_ratio = _median([after[name] / before[name] for name in common])

        # The tree's share: what this round added, plus what the files it
        # changed moved. Files the tree never touched are excluded, so the
        # rest of the delta is exactly the part no tree change can account
        # for.
        tree_attributable = sum(after[name] for name in after if name not in before)
        tree_attributable += sum(
            after[name] - before[name]
            for name in before
            if name in after and before[name] > 0.0 and (not changed_files or name in changed_files)
        )
        said = abs(ratio - 1.0) > TOTAL_DRIFT_LIMIT and abs(median_file_ratio - 1.0) > BREADTH_LIMIT
        facts.append(
            DriftFact(
                platform=platform,
                previous_total=previous_total,
                current_total=current_total,
                delta=delta,
                ratio=ratio,
                median_file_ratio=median_file_ratio,
                files_considered=len(common),
                tree_attributable=tree_attributable,
                said=said,
            )
        )
    return facts


def report(facts: Sequence[DriftFact]) -> list[str]:
    """The facts that must be said, one sentence each.

    **A fact that is not said is the failure this module exists for.** The
    caller prints these beside the numbers it is about to write, so the
    person who refreshed the table reads the runner's shape before the table
    becomes the tree's.
    """
    return [fact.sentence() for fact in facts if fact.said]


def load_pair(
    document: Mapping[str, Any],
) -> tuple[Mapping[str, Mapping[str, float]], Mapping[str, Mapping[str, float]]]:
    """A table document's current and previous cost halves.

    ``previous`` is the half ``remeasure_shards.py`` keeps from the round it
    is about to overwrite; a table that has none is a first measurement, and
    its previous half is empty.
    """
    current = document.get("costs", {})
    previous = document.get("previous", {}).get("costs", {})
    return previous, current

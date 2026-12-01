# The shard costs' drift on 2026-11-30: the runner moved, not the tree

**What happened.** The shard costs were re-measured twice on one day, one round
apart. The tree between the two rounds added one test file
(`tests/test_history_exposure.py`, 18.93 s on Ubuntu and 32.78 s on Windows) and
changed three test files and the evaluation manifest. That is the whole of what
the tree did — and the two platforms answered it completely differently:

| platform | first round | second round | difference |
|---|---:|---:|---:|
| ubuntu-latest | 2529.3 s | 2542.0 s | **+12.7 s (+0.5%)** |
| windows-latest | 8288.9 s | 10127.0 s | **+1838.1 s (+22.2%)** |

**Why this is the runner's fact and not the tree's.** Three measurements, each
of which the tree cannot explain:

* **Every Windows shard gained about the same.** The six shards went from
  1381.5 s each to 1687.8 s each — about +306 s per shard, none of them
  spared. The Ubuntu shards did not move.
* **The tree's share of the Windows jump is about 4%.** The files the tree
  changed cost 119.8 s in the first round, plus the new file's 32.78 s —
  roughly 153 s against a 1838.1 s jump. The other ~1785 s sits on files the
  tree never touched.
* **Those untouched files moved the same way together.** The median ratio of
  the 200 common files costing a second or more was 1.094. A tree that changes
  three files moves those three; a runner that got slow moves everything.

And the second round lands where a runner's number should: its 1687.8 s per
shard is the figure the 2026-11-28 record already carried (the slowest Windows
shard at 1687 s). The first round's 1381.5 s was the outlier — a fast runner,
not a fast tree. **The second round was not a tree that got slower; it was a
runner that was slow that week.**

**What this record is for.** The project's rule is *a value that can change is
re-measured, not carried forward* — and the re-measurement was done. Nobody
asked what the new numbers said next to the old ones, so this fact about a
machine was carried into the batch's records as though the tree had grown 22%
slower. A reader of those records would have inherited it for as long as
nobody asked.

**What now watches it.** `.github/shard_drift.py` compares this round's costs
against the previous round's, kept in the table's `previous` half, and says a
platform's drift when the totals moved more than 10% **and** the movement is
broad (the median ratio of the common files off 1.0 by more than 5%). The
re-measurement runs it after the write, so the fact is said at the moment the
numbers are refreshed rather than at the moment somebody reads them. Its
witness is `tests/test_shard_cost_drift.py`, which mutates the thresholds past
each of the two measured observations and requires the verdict to follow.

**Why 10% and 5%.** The two regimes do not overlap. The tree's largest
attributable move ever measured here is adding one file to the Windows total:
+0.4%; three changed files together: +1.4%; and the heaviest file is 6% of the
platform total, so no single file can reach 10% by growing. The runner's
smallest measured shift is the 22% above. 10% is the middle of that gap, not a
figure fitted to an outcome. 5% for breadth because the quiet platform's own
scatter, measured the same day on the same tree, put its median ratio at 0.973
— ±3% is what noise looks like — and the runner shift measured 1.094.

**What is not verified here.** That the runner *was* slow, in the sense of
GitHub infrastructure having a bad week: this record shows the movement has the
runner's shape, which is what has to be said before the numbers are carried
forward. The runner's own health is not in the repository.

**Where the numbers are anchored.** The two rounds are the two tables git
history holds, measured at `c1cac060` (first) and `ad9040da` (second); this
record was written from them, not from a retyping.

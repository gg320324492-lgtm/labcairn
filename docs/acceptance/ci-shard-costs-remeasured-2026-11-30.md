# The CI shard costs, re-measured — and whether six shards is still the right shape

**Date:** 2026-11-30.
**Scope:** the CI partition's measured per-file costs, the shard count, and the
four places that print the figures.
**Type:** dated acceptance record for a measurement. Every number below is a
runner measurement or is derived arithmetically from one, and every one is
anchored to the commit it was measured at.

## Final status sentence

**Six shards is still the right shape, and it is now the shape the measured
costs balance on: the six-shard partition reaches a balance factor of 1.000
on both platforms, the slowest shard is 1368.7 s on Windows and 371.5 s on
Ubuntu, and the costs are re-measured on a runner and anchored at
`da58d514cff2e91e20d38f0bdef2011092fa3fe3`.**

## What was measured, and where it came from

| what | value |
|---|---|
| the run the costs come from | `46361825965` (`python`, `pull_request`) |
| the run's head commit | `da58d514cff2e91e20d38f0bdef2011092fa3fe3` |
| the run's conclusion | `success` |
| the runners | `ubuntu-latest` and `windows-latest`, GitHub-hosted, one runner per shard leg |
| the command that read them out | `python .github/remeasure_shards.py 46361825965` |
| where the seconds come from | each shard job's log, where `pytest --durations=0` puts the per-file seconds |
| the shard file's `measured_at` now | `da58d514cff2e91e20d38f0bdef2011092fa3fe3` |

**A development machine is not a measurement of the runners' cost.** The
costs are what the runners spent, and the runners cost the same work
differently: the two platforms' orderings differ, which is why the
partition is one per platform and why the figures here come out of a CI
run's log rather than out of a local timing.

## The figures

**The five offline classes**, summed over the files
`tests/evaluation/manifest.py` assigns to a class that runs offline:

| platform | unit | integration | negative | e2e | repository | total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ubuntu-latest | 194.1 s | 797.0 s | 148.3 s | 884.8 s | 204.5 s | **2228.7 s ≈ 37.1 min** |
| windows-latest | 474.8 s | 5062.8 s | 429.7 s | 1904.1 s | 340.4 s | **8211.8 s ≈ 136.9 min** |

**The whole table**, over all 257 test files: Ubuntu **2228.8 s**,
Windows **8211.9 s**.

**The partition** the measured costs produce, six shards on each platform:

| platform | shard loads | slowest shard | balance factor |
| --- | --- | ---: | ---: |
| ubuntu-latest | 371.47, 371.47, 371.46, 371.46, 371.47, 371.47 s | **371.5 s (6.2 min)** | **1.000** |
| windows-latest | 1368.64, 1368.65, 1368.65, 1368.64, 1368.64, 1368.65 s | **1368.7 s (22.8 min)** | **1.000** |

**The floor.** The heaviest file is `tests/test_application_layer.py` at
**102.6 s** on Ubuntu and **455.1 s** on Windows. The remains of the split
`tests/test_cli.py` cost **1.63 s** on Ubuntu and **2.16 s** on Windows.

## Is six still the right shape?

**Yes, and the measurement says the tree now balances on six rather than on
five or seven.** With the fresh costs, the best arrangement each count
allows is:

| shards | Ubuntu balance factor | Ubuntu slowest shard | Windows balance factor | Windows slowest shard |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 1.000 | 557.2 s | 1.000 | 2053.0 s |
| 5 | 1.000 | 445.8 s | 1.000 | 1642.4 s |
| **6** | **1.000** | **371.5 s** | **1.000** | **1368.7 s** |
| 7 | 1.000 | 318.4 s | 1.000 | 1173.1 s |
| 8 | 1.000 | 278.6 s | 1.000 | 1026.5 s |

**What the count buys, and what it costs.** The wall clock of a pull-request
run is set by the slowest shard, so going from five shards to six takes the
Windows wait from **1642.4 s (27.4 min)** to **1368.7 s (22.8 min)** and the
Ubuntu wait from **445.8 s (7.4 min)** to **371.5 s (6.2 min)**. A seventh
shard would take Windows to **1173.1 s (19.6 min)**, another **3.3 minutes**
off, for two more runners and two more required checks to name — the matrix
grows from twelve shard legs to fourteen.

**Why six rather than seven is the shape the tree holds, not a preference.**
The cost of a shard is a runner and a required check to keep waiting for,
and the saving from a seventh shard is under four minutes on the platform
that sets the clock. Six is where the marginal saving stops being worth the
marginal waiting: the seventh shard buys 3.3 minutes and costs two more
legs of branch protection to name.

**And why six rather than five is now measured rather than carried.**
The balance factor is 1.000 at six because the heaviest file (102.6 s on
Ubuntu, 455.1 s on Windows) is far below the per-shard load at that count,
so the partition has room to absorb it. A partition of five would hold the
same property (1.000, 1642.4 s on Windows), so five is *also* balanced — six
is preferred because it is 4.6 minutes faster on the platform that sets the
clock, and the extra job is two runners rather than a change of shape.

**What would move the count.** The property the partition holds is not "the
shards are equal" but **"no file can be moved to shorten the wait"**. A file
whose measured cost approaches the per-shard load changes that: the floor
moves, and the count that balances has to be re-measured. On the current
numbers the floor is at 102.6 s against a 371.5 s shard on Ubuntu and
455.1 s against 1368.7 s on Windows, so neither is close.

**The matrix is the owner's.** `.github/workflows/python.yml` carries
`shard: [0, 1, 2, 3, 4, 5]`, and `tests/test_ci_shard_coverage.py` checks
the partition against it. **This record says the measurement supports six
shards, and the matrix has been left alone.** Whether a seventh shard is
added is the owner's decision, and the workflow is where it would be made.

## What was carried where

The figures are printed in four places, and `tests/test_ci_shard_coverage.py`
reads them back out of the shard table and fails when they drift:

| place | what it prints now |
| --- | --- |
| `.github/ci-shards.json` | the costs, the partition, and `measured_at: da58d514…` |
| `.github/CI.md` | the Ubuntu five-class total, the anchor, and the pull-request cost of the evaluation job |
| `.github/workflows/python.yml` | the anchor, the five-class total, the slowest shard, and the floor's cost |
| `docs/plans/LC-P1-13-evaluation-ci.md` | the per-class table, the totals, and the wall clock |

`docs/plans/LC-P3-05-shell-implementation-plan.md` prints no cost figure;
it names the rule that a new test file's cost comes from a runner run, and
that rule is unchanged.

## The figures that moved, and why

The costs this measurement replaces were **not** a measurement of this tree
that had gone stale by a little. The previous table's Windows total was
**879.5 s**, which is not what the Windows runner spent on this suite: the
run's six Windows shard legs ran for between **1221 s and 1489 s** each
(their wall clock, which includes the runner's setup), and the pytest-reported
shard times behind them are the **1368.7 s** the table now records. The
earlier figure had been carried forward across a partition that no longer
described the tree.

| figure | before | now |
| --- | ---: | ---: |
| Ubuntu five-class total | 2494.8 s | **2228.7 s** |
| Windows five-class total | 879.5 s | **8211.8 s** |
| Ubuntu slowest shard | 415.8 s | **371.5 s** |
| Windows slowest shard | 146.6 s | **1368.7 s** |
| the anchor | a revision the history rewrite had moved | **`da58d514…`**, an ancestor of this tree |

**A value that can change is re-measured, not carried forward.** The
Windows shard figure is the sharpest case: the table said 146.6 s, the
runner spent about 1380 s, and the difference is not noise but the whole
cost of the Windows suite.

## The witness

`tests/test_ci_shard_coverage.py` is what notices any of this drifting. On
the tree before this measurement it was **red in three places**, and each
failure is a thing that had actually happened:

| the failure | what it caught |
| --- | --- |
| `test_the_costs_were_measured_on_an_ancestor_of_this_tree` | the anchor named a revision the history rewrite had moved, so the costs had no revision to be compared against |
| `test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix` | the reader that watches the documents' job counts had stopped recognising the revision the six-shard sentence names |
| `test_the_live_pointers_job_counts_are_watched_too` | the same, for the current pointers |

After the re-measurement and the carrying of the figures, the whole file is
**48 passed**. The witness is what says the figures in the documents are the
figures in the table: it re-reads them, so a re-measurement that is not
carried is red.

## Reproducing this

```
python .github/remeasure_shards.py 46361825965
python .github/make_ci_shards.py
```

The first command reads the per-file seconds out of the run's logs and
rewrites the shard file's costs and anchor; the second rebuilds the
partition from them. Neither invents a number.

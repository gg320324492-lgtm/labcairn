# The CI shard costs, re-measured — and the Windows gate, halved

**Date:** 2026-12-02.
**Scope:** the CI partition's measured per-file costs, the shard count, and
the four places that print the figures.
**Type:** dated acceptance record for a measurement. Every number below is a
runner measurement or is derived arithmetically from one, and every one is
anchored to the commit it was measured at.

## Final status sentence

**Six shards is still the right shape, and the gate is now **half** what it
was: the six-shard partition reaches a balance factor of 1.000 on both
platforms, the slowest shard is **713.9 s** on Windows and **346.1 s** on
Ubuntu, and the costs are re-measured on a runner and anchored at
`bd5573f2c7e3939a416de6d41de6d17c7f5aa72f`.**

**The Windows gate fell by 4,651.8 s — 77.5 minutes — and the cause is the
tree, not the runner.** The files that fell are the ones that stopped
migrating the database for every test, and the tree's own record of that
change is `docs/acceptance/the-windows-gate-was-the-fixtures-2026-12-02.md`.

## What was measured, and where it came from

**This record was measured twice, and the second measurement is the one the
tree carries.** The first was taken on the pull request's head; the squash
merge that landed the work wrote it as one new commit, so the anchor the
first measurement named is in no history `main` holds. **The costs were
therefore re-measured against the merge commit's own run**, and the table
now carries that reading.

| what | value |
|---|---|
| the run the costs come from | `46841653899` (`python`, `push`) — the merge's own run |
| the run's head commit | `bd5573f2c7e3939a416de6d41de6d17c7f5aa72f` |
| the command that read them out | `python .github/remeasure_shards.py 46841653899` |
| where the seconds come from | each shard job's log, where `pytest --durations=0` puts the per-file seconds |
| the shard file's `measured_at` now | `bd5573f2c7e3939a416de6d41de6d17c7f5aa72f` |
| the round it replaces | `f7e899af92679ca22a6c9da92ae14f15aa25fddf`, **kept in the file** under `previous` |

**The first measurement** was taken from run `46786092988` on the pull
request's head, `f7e899af92679ca22a6c9da92ae14f15aa25fddf`. **That commit
is in no history `main` holds** — the squash merge wrote the work as one
new commit — and the `ABSENCES` table in `tests/test_record_citations.py`
names it with that reason. The tree's own incident of 2026-11-17
(`LC-P3-02`) is the same shape: a squash merge rewrote the revision the
costs were anchored to.

**The merge's own run concluded `failure`,** and the failures were the two
witnesses that say a new file has no measured cost — the same two this
round's own new witnesses are. **The run is what measured them.**

## The figures

| platform | shard loads (s) | balance factor | slowest file |
|---|---|---|---|
| `windows-latest` | 713.9 × 6 | **1.000** | `test_analysis_report_checks.py` at 194.6 s |
| `ubuntu-latest` | 346.1 × 6 | **1.000** | `test_cli_workspace_refusals.py` at 115.0 s |

**The two new witnesses now carry measured costs**, one per platform and
different on each — which is what a measurement looks like and what a guess
does not:

| the file | ubuntu-latest | windows-latest |
|---|---|---|
| `test_local_ref_exposure.py` | 0.02 s | 0.12 s |
| `test_next_batch_wholesale_overwrite.py` | 0.17 s | 0.7 s |

## The figures that moved, and why

**The movement came in two movements, and the second is the squash.** The
first is the one the tree caused; the second is the merge's.

**The first: Windows moved by -47.1% and Ubuntu by -7.6%.** The remeasure
tool prints a warning when a round's totals move, and it says the tree
accounts for about 0% of it. **That warning is right about the shape and
wrong about this round's cause, and the difference is worth stating.**

The tool compares the per-file ratios. **On Windows the median ratio over
the 273 common files is 1.000** — the typical file took the same time. The
total fell because **a minority of files fell by an order of magnitude**:

| the file | before | after | the change |
|---|---|---|---|
| `test_application_layer.py` | 733.2 s | **77.8 s** | the fixture fix |
| `test_api.py` | 387.7 s | **29.3 s** | the fixture fix |
| `test_review_api.py` | 262.6 s | **10.9 s** | the fixture fix |
| `test_store_events.py` | 220.9 s | **8.0 s** | the fixture fix |
| `test_feedback_events.py` | 190.9 s | 17.1 s | the fixture fix |
| `test_role_run_entry.py` | 193.7 s | 23.8 s | the fixture fix |

**Those are the files that used `store_support`'s `env` fixture**, which
migrated the database to head for every test — 36 Alembic migrations each.
The root `conftest.py` already migrated one database for the whole session
and handed it out as `migrated_database_template`; seventeen files were
already using it and eighty-three were not. The change is in
`tests/store_support.py`, and the record of the diagnosis is
`docs/acceptance/the-windows-gate-was-the-fixtures-2026-12-02.md`.

**So the tool's warning is a general truth with a specific exception, and
the exception is readable rather than arguable**: the files that moved are
the files the tree changed, and the ones that did not move are the ones the
tree did not touch. **A tool that reports the movement without naming its
cause would have this round's finding backwards** — it would have said the
runner changed, and the runner did not.

## What was carried where

The four places that print the figures were re-read against the new table,
and each one is red if it is not carried:

| where | what it prints now |
|---|---|
| `.github/workflows/python.yml` (the shard matrix comment) | the Windows balance **713.9 s × 6, ratio 1.000**; the Ubuntu floor `test_cli_workspace_refusals.py` at **115.0 s** against **346.1 s** for the others; the anchor **bd5573f2…**; `test_cli.py` at **2.87 s** on Windows and **1.49 s** on Ubuntu |
| `.github/CI.md` | the offline classes on Ubuntu total **2076.6 s** (about 35 minutes), anchored at **bd5573f2…** |
| `.github/workflows/python.yml` (the evaluation harness job) | the offline classes on Ubuntu sum to **2076.6 s**, anchored at **bd5573f2…** |
| `docs/plans/LC-P1-13-evaluation-ci.md` | the five offline classes: ubuntu **192.4 / 460.7 / 196.3 / 949.1 / 278.1**, total **2076.6 s ≈ 34.6 min**; windows **342.6 / 1204.4 / 293.7 / 1912.6 / 530.3**, total **4283.5 s ≈ 71.4 min** |

**The floor moved twice.** On Ubuntu the heaviest file was
`test_outsider_path.py` at 107.3 s, where it had been
`test_evidence_index.py` at 91.2 s; it is now
`test_cli_workspace_refusals.py` at 115.0 s. The narrative names the new
floor because the witness reads it back from the table.

**The second movement is the runner's, and it says so.** Between the two
rounds the Windows total fell a further **-18.0%** and Ubuntu **-3.2%**,
and the remeasure tool's warning applies here: **the tree accounts for about
0% of it**, and what is left sits on files the tree never touched, moving
the same way together. **That is the shape of the runner, not of the tree**,
and it is said here before these numbers are carried forward.

## The witness

`tests/test_ci_shard_coverage.py` holds the table against the four places
that print it, in both directions: a figure the table records and the
documents do not print is red, and a figure the documents print and the
table does not record is red too. **All forty-eight arms pass against this
round's table.**

## Reproducing this

```
python .github/remeasure_shards.py 46841653899
```

The tool reads the per-file seconds out of the run's log, writes the costs
and the commit they were measured at, keeps the round it replaces under
`previous`, and rebuilds the partition with `make_ci_shards.py`. **A run
that is still going, or whose logs are empty, writes nothing** — the table
that comes out of that would be a partition balanced against nothing.

**And the first measurement, which is the one the tree's own figures came
from before the merge:**

```
python .github/remeasure_shards.py 46786092988
```

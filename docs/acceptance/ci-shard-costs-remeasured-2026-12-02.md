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
platforms, the slowest shard is **870.4 s** on Windows and **357.6 s** on
Ubuntu, and the costs are re-measured on a runner and anchored at
`f7e899af92679ca22a6c9da92ae14f15aa25fddf`.**

**The Windows gate fell by 4,651.8 s — 77.5 minutes — and the cause is the
tree, not the runner.** The files that fell are the ones that stopped
migrating the database for every test, and the tree's own record of that
change is `docs/acceptance/the-windows-gate-was-the-fixtures-2026-12-02.md`.

## What was measured, and where it came from

| what | value |
|---|---|
| the run the costs come from | `46786092988` (`python`, `pull_request`) |
| the run's head commit | `f7e899af92679ca22a6c9da92ae14f15aa25fddf` |
| the command that read them out | `python .github/remeasure_shards.py 46786092988` |
| where the seconds come from | each shard job's log, where `pytest --durations=0` puts the per-file seconds |
| the shard file's `measured_at` now | `f7e899af92679ca22a6c9da92ae14f15aa25fddf` |
| the round it replaces | `803825c83addc078e293247bd2829b5f33a6977e`, **kept in the file** under `previous` |

**The run's conclusion is `failure`, and the failures are the two witnesses
that say a new file has no measured cost.** Those two files are this
round's own two new witnesses, and the run is what measured them.

## The figures

| platform | shard loads (s) | balance factor | slowest file |
|---|---|---|---|
| `windows-latest` | 870.4 × 6 | **1.000** | `test_analysis_service.py` at 370.4 s |
| `ubuntu-latest` | 357.6 × 6 | **1.000** | `test_outsider_path.py` at 107.3 s |

**The two new witnesses now carry measured costs**, one per platform and
different on each — which is what a measurement looks like and what a guess
does not:

| the file | ubuntu-latest | windows-latest |
|---|---|---|
| `test_local_ref_exposure.py` | 0.01 s | 0.12 s |
| `test_next_batch_wholesale_overwrite.py` | 0.21 s | 1.0 s |

## The figures that moved, and why

**Windows moved by -47.1% and Ubuntu by -7.6%.** The remeasure tool
prints a warning when a round's totals move, and it says the tree accounts
for about 0% of it. **That warning is right about the shape and wrong about
this round's cause, and the difference is worth stating.**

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
| `.github/workflows/python.yml` (the shard matrix comment) | the Windows balance **870.4 s × 6, ratio 1.000**; the Ubuntu floor `test_outsider_path.py` at **107.3 s** against **357.6 s** for the others; the anchor **f7e899af…**; `test_cli.py` at **2.45 s** on Windows and **1.42 s** on Ubuntu |
| `.github/CI.md` | the offline classes on Ubuntu total **2145.8 s** (about 36 minutes), anchored at **f7e899af…** |
| `.github/workflows/python.yml` (the evaluation harness job) | the offline classes on Ubuntu sum to **2145.8 s**, anchored at **f7e899af…** |
| `docs/plans/LC-P1-13-evaluation-ci.md` | the five offline classes: ubuntu **210.8 / 459.1 / 159.6 / 1007.7 / 308.6**, total **2145.8 s ≈ 35.8 min**; windows **609.0 / 1474.6 / 347.7 / 2228.3 / 562.7**, total **5222.2 s ≈ 87.0 min** |

**The floor moved.** On Ubuntu the heaviest file is now
`test_outsider_path.py` at 107.3 s, where it was `test_evidence_index.py`
at 91.2 s; the narrative names the new floor because the witness reads it
back from the table.

## The witness

`tests/test_ci_shard_coverage.py` holds the table against the four places
that print it, in both directions: a figure the table records and the
documents do not print is red, and a figure the documents print and the
table does not record is red too. **All forty-eight arms pass against this
round's table.**

## Reproducing this

```
python .github/remeasure_shards.py 46786092988
```

The tool reads the per-file seconds out of the run's log, writes the costs
and the commit they were measured at, keeps the round it replaces under
`previous`, and rebuilds the partition with `make_ci_shards.py`. **A run
that is still going, or whose logs are empty, writes nothing** — the table
that comes out of that would be a partition balanced against nothing.

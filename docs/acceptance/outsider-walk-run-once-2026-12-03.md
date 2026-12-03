# One walk, two witnesses — the outsider's run is paid for once

**Date:** 2026-12-03.
**Scope:** `tests/outsider_support.py` (new), `tests/test_outsider_path.py`,
`tests/test_outsider_claim_count.py`, `.github/make_ci_shards.py`,
`.github/ci-shards.json`, `.github/workflows/python.yml`, and two witnesses
in `tests/test_ci_shard_coverage.py`.
**Type:** dated record of a change and of what was measured locally. The
runner figures below are **not** in this record; the shard costs have not
been re-measured, and the record says so.

## What changed, and why

**The two files watched one run of `scripts/outsider_path.py` and each paid
for it.** `tests/test_outsider_path.py` held the walk's every claim against
the report; `tests/test_outsider_claim_count.py` held the records' printed
count against the same report. Each file started its own
`--mode witness` run: a clone, an install, a collection and the walk.

**The costs, from `.github/ci-shards.json` at `e5c7ab08`:**

| file | Ubuntu | Windows |
|---|---|---|
| `tests/test_outsider_path.py` | 71.16 s | 194.48 s |
| `tests/test_outsider_claim_count.py` | 116.29 s | 179.18 s |
| **both** | **187.45 s** | **373.66 s** |

The two files sat in different shards (Ubuntu 3 and 0; Windows 2 and 4), so
even a shared fixture would not have shared a process. Both halves of the
fix were needed:

1. **`tests/outsider_support.py`** (new; no `test_` prefix, so it is not a
   shard member) holds the run: `OutsiderRun`, `read_report`,
   `walk_environment`, the session fixture `outsider_run`, and a module-level
   memo (`run_once` / `starts`). A fixture imported into two modules is two
   fixture definitions as far as pytest is concerned — measured on this
   tree's pytest on 2026-12-03, the second import re-ran a session-scoped
   fixture — so the **memo**, not the scope, is what makes the second reader
   read the first run's report.
2. **The shard file now carries a `together` list.** Each entry is a group
   of files that must be collected by one pytest process. The two outsider
   files are one group, and `.github/make_ci_shards.py` places a group as a
   unit, so the balance is computed on the group's total measured cost.

**The assertions did not move.** `test_outsider_path.py` still asserts the
walk's every claim, the clean clone, the clone's own code, the README's
commands and the report's reduction. `test_outsider_claim_count.py` still
derives the count from the report and holds the records to it. Neither file
lost a witness; each gained one that names the shared run:

* `tests/test_outsider_path.py::test_the_walk_was_started_once_for_this_process`
  — `starts(SHARED_RUN) == 1` for the process.
* `tests/test_ci_shard_coverage.py::test_the_files_that_share_a_run_are_in_one_shard`
  — a `together` group is wholly inside one shard, and
  `test_the_split_group_check_fails_when_a_group_is_split` drives the same
  reader with a split document and requires it to name the group and both
  shards.

**The environment is now the strict one for both files.** `walk_environment`
removes `PYTHONPATH` and pins `PYTHONIOENCODING`/`PYTHONUTF8`; the path
file previously used a plain `dict(os.environ)` with `COLUMNS=200`. The
count file's mutation run had measured that an inherited `PYTHONPATH` makes
the clone load the developer's `src`; the shared run now carries that
protection for both readers.

## What was measured locally, and what was not

Measured on this machine (Windows 11, the worktree's own `uv sync`
virtualenv), each run with its own `--basetemp` outside the repository:

| the run | the result |
|---|---|
| the two files together, `--durations=0` | **28 passed** in 126.75 s, and again 28 passed in 157.47 s; the walk appears once in the durations as the setup of the first test that asks for it |
| `tests/test_outsider_path.py` **alone** | **18 passed** in 142.86 s — one walk |
| `tests/test_outsider_claim_count.py` **alone** | **10 passed** in 140.51 s — one walk |
| `tests/test_ci_shard_coverage.py`, `tests/test_shard_cost_drift.py`, `tests/test_type_check_scope.py` | **60 passed** in 25.97 s |
| `tests/test_status_consistency.py`, `tests/test_next_batch_wholesale_overwrite.py`, `tests/test_evaluation_harness.py` | **829 passed** in 40.24 s |
| `tests/test_next_batch_runner_only_failures.py`, `tests/test_next_batch_anchor_staleness.py` | **13 passed** in 0.51 s |
| `ruff check .`, `ruff format --check` (638 files), `mypy --strict` (641 files) | clean |
| `python .github/make_ci_shards.py --check` | every one of the 276 test files is in a leg branch protection waits for |

**The local shape, and what it is not.** The three local runs above are
142.86 s + 140.51 s separately against 126.75 s together — the walk is
roughly 125–140 s of each file's time, so together they pay it once. That
is the property, and it is visible in the durations. **The numbers are a
development machine's**, so they say the arrangement shares the run, not
how many seconds a shard saves.

**The local saving is not the runner's saving.** A development machine's
seconds are not the runner's — the project's own rule, and the reason the
shard costs come from `--durations=0` in a CI log. **So this record states
no saved-seconds figure**, and the acceptance figure is the one a runner
produces.

**The shard costs have not been re-measured.** The change touches
`tests/`, so `test_the_costs_belong_to_the_tree_they_were_measured_on` is
the witness to watch. It fails only when a changed file costs more than the
partition's slack; at the recorded costs the slack is **226.7 s** on Ubuntu
and **481.0 s** on Windows, and the largest changed file
(`test_outsider_claim_count.py`) is 116.29 s / 179.18 s — below both. The
partition on disk is the one `make_ci_shards.py` builds from the recorded
costs with the `together` group, and the balance witness passes on it
locally. **The costs themselves are still the runner's measurement at
`e5c7ab08`**, and they will need a re-measurement on the first run after
this lands, because the pair's combined cost is now lower than the table
says.

## How to re-measure when a run is available

```
python .github/remeasure_shards.py <run-id>
```

The per-file seconds come out of each shard job's log, where
`pytest --durations=0` puts them. After the write, `make_ci_shards.py`
rebuilds the partition with the `together` group still in the file, and the
four places that print the figures are re-read by
`tests/test_ci_shard_coverage.py`.

**What to expect in the table.** The shard that holds the pair will report
one walk instead of two, so `test_outsider_path.py` and
`test_outsider_claim_count.py` will each read lower — the walk's seconds
land once, not twice. The partition may then move files between shards;
that is the rebalance working, not a defect.

## What this record does not claim

* It does not claim the walk runs once per *platform* until a runner says
  so. Locally, one process collects both files and starts the walk once.
* It does not claim any saved seconds on CI. That number is the runner's.
* It does not change `scripts/outsider_path.py`, and it does not weaken any
  assertion: the skip for a machine without pnpm/corepack/npm is unchanged
  and still applies to both files through the shared run.

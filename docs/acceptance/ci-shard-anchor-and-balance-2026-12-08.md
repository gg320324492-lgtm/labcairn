# The shard file's anchor, and the balance its own witness refuses

**Date:** 2026-12-08.
**Tree:** `184c9f63` (`main`), measured with the fix uncommitted; the fix
landed as `88162158`. Windows 11 Pro, the checkout's `.venv` (Python 3.12.13).
**Status:** measured, local evidence only. **Both defects are fixed, committed
and watched**; the shard table carries the runner's numbers rather than a
carried-forward set. No pull request and no CI run were started by this
session.
**Pointer (2026-12-08, after this record was written):** the work was
committed as `88162158` and pushed to `g2-3-record-and-shard-swap`. The push
started no run — `python.yml`'s `push` trigger names `main` only, and no pull
request was opened. The paragraphs below are the state as measured, and they
are not rewritten.

**Why this record exists.** It was found while checking a record for G2-3,
not while working on CI. The two defects below were **already red on `main`
at `184c9f63`**, and neither was caused by that record.

## 1. The anchor named a commit `main` did not grow out of

`.github/ci-shards.json` carried `measured_at:
2ec3e01cd7ecb34d7890ee37adcd57a8faf5d2b7`, which is the pre-squash head of
the branch that became PR #252. The merge squashed it into `184c9f63`, so
the anchor was a revision this tree contains but did not grow out of:

```
git merge-base --is-ancestor 2ec3e01cd7ecb34d7890ee37adcd57a8faf5d2b7 HEAD   # exit 1
```

**It was already failing on the runner.** CI run `48012979254` (workflow
`python`, head `184c9f63b7198fb87aa7d6f0a008886d7f28074f`) is red on
`python-quality (windows-latest, shard 2)` and
`python-quality (ubuntu-latest, shard 0)`, both with:

> the shard file's measured_at is `2ec3e01c…`, and it is in this checkout
> but HEAD did not grow out of it

This is the same accident `tests/test_ci_shard_coverage.py` documents for
2026-11-17: **an anchor measured on a branch, carried through a squash.**

## 2. Re-measuring fixed the anchor and opened a balance refusal

`python .github/remeasure_shards.py 48012979254` read the per-file seconds
out of that run's logs and rewrote the table, measured at
`184c9f63b7198fb87aa7d6f0a008886d7f28074f`. It read:

| platform | shards' reported total | visible files | fast files |
|---|---:|---:|---|
| ubuntu-latest | 1,638 s | 1,570 s | 52 sharing 69 s |
| windows-latest | 2,370 s | 2,308 s | 39 sharing 62 s |

The new partition balances at **1.0001 (ubuntu, 204.80 s against 204.78 s)
and 1.0000 (windows, 296.30 s against 296.29 s)**, and the generator refuses
to guess nothing: `make_ci_shards.py --check` reports all 277 test files
inside a leg branch protection waits for.

**And `tests/test_ci_shard_coverage.py::test_the_shards_are_balanced`
went red on the new table**, on ubuntu, with four files:

| file | ubuntu cost | moving it into the shortest shard would take the wait from |
|---|---:|---|
| `tests/test_drill_locked_files.py` | 0.13 s | 204.86 s to 204.85 s |
| `tests/test_provider_adapter.py` | 0.05 s | 204.86 s to 204.81 s |
| `tests/test_real_provider_smoke.py` | 0.08 s | 204.86 s to 204.80 s |
| `tests/test_refusal_witnesses.py` | 0.04 s | 204.86 s to 204.82 s |

**The two were asking different questions, and the gap was the defect.**
The witness asks "could any single file be moved into the shortest shard to
shorten the wait". The generator refused those four moves on purpose:
`rebalance_protected_legs` allows a file into an unprotected leg **only if
the file is in a protected leg on the other platform**, so the move cannot
open a hole in what a merge waits for. All four files sit in unprotected
legs on both platforms, so the generator would not move them and the witness
still asked. On the 2026-12-07 costs the two happened to agree; on these
costs they did not.

**A swap settled it, and no single move did.** A two-file exchange between
the slowest and the shortest leg -- the more expensive file out, a cheaper
one in, both covered on the other platform -- brought the eight ubuntu legs
from `204.80, 204.78, 204.78, 204.79, 204.80, 204.86, 204.79, 204.72` to
`204.80, 204.78, 204.78, 204.79, 204.80, 204.79, 204.79, 204.79`, a range of
**204.78 to 204.80 s** with **zero** witness violations. Windows was already
balanced at 296.29 to 296.30 s and the pass left it alone.

## 3. What was done

**`.github/make_ci_shards.py` gained a swap pass.** `_swap` sits after
`_improve` and runs inside `rebalance_protected_legs`. It takes the slowest
and the shortest leg, tries each pair of single files between them, and keeps
the exchange that lowers the wait -- only when both files stay in legs of the
same protection kind, so the pass cannot buy the balance with a hole. It
stops when no exchange helps, which is the shape the witness asks for.

**The measurement that chose it, not a preference.** The two candidate fixes
were different in kind: teach the witness the coverage constraint, or teach
the generator a swap. The second was taken because the partition it writes
must satisfy the witness it is checked by -- a witness that has to be told
about a constraint the generator already knows is a witness that will drift
from it again.

**The swap pass has its own witness.**
`tests/test_ci_shard_coverage.py::test_the_swap_pass_closes_a_balance_the_coverage_rule_would_refuse`
drives `rebalance_protected_legs` on a four-leg fixture whose arithmetic a
reader can check by hand: ubuntu's slowest leg is 18 s against a shortest of
8 s, and the file that would close the gap (`test_f.py`, 8 s) is unprotected
on windows, so the coverage rule must refuse a single move. The test runs the
pass twice -- once with `_swap` replaced by a pass-through, once as written --
and requires the first run to leave the violation standing and the second to
remove it, with every file's protection status unchanged. **Mutation-checked**:
with the `_swap(...)` call removed from `rebalance_protected_legs`, the
witness fails (`with the swap pass the ubuntu-latest partition still has 1
file(s) whose move would shorten the wait (test_f.py)`), and the other 55
tests in the file stay green.

**The three documents that print the costs were carried to the new anchor**
in the same batch, because the re-measurement made them stale:
`.github/CI.md` (offline five-class total 1461.5 s → **1638.2 s**),
`.github/workflows/python.yml` (the eight-leg run id and commit, the floor
sentence, `test_cli.py`'s per-platform cost, the evaluation sum), and
`docs/plans/LC-P1-13-evaluation-ci.md` (the per-class table, the totals and
the wall-clock sentence). `test_the_cost_figures_the_documents_print_are_the
_costs_the_table_measures`, `test_the_cost_narration_above_the_shard_matrix
_prints_the_costs_the_table_measures` and `test_the_floor_the_narration_names
_is_the_floor_the_table_measures` are the three witnesses that notice a
figure left behind, and all three are green.

## 4. What is measured, and what is not

| check | result |
|---|---|
| `python .github/make_ci_shards.py --check` | exit 0, 277 of 277 files in a protected leg |
| `tests/test_ci_shard_coverage.py` | 56 passed |
| `tests/test_shard_cost_drift.py` | 3 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 644 files already formatted |

**Not measured here.** Whether the runner still agrees with these costs: the
table is the runner's own 2026-12-08 measurement (`48012979254`), and the
next run on a changed tree is what re-measures it. No run was started by this
session.

## 5. How to check this record

```
git merge-base --is-ancestor 184c9f63b7198fb87aa7d6f0a008886d7f28074f HEAD   # exit 0
python .github/make_ci_shards.py --check
python -m pytest tests/test_ci_shard_coverage.py
```

The red state this fixed is reproducible from git history: check out
`184c9f63`, run `python .github/remeasure_shards.py 48012979254`, and the
balance witness fails on the four files in §2 until the swap pass is in
place.

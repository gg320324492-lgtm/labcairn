# test_smoke_path.py re-verified: still cost-optimal, no change

**Date:** 2026-12-04.
**Scope:** a re-measurement of `tests/test_smoke_path.py` after the CI cost table's
numbers for this file were shown to carry runner noise. The earlier window
(`claude/wonderful-wright-cda68b`, base `4f8cdebc`) measured the file locally at
127.61s and concluded that its four module-scoped subprocess fixtures are already
the optimal shape. This record re-runs that measurement on the current tree and
answers whether the conclusion still holds.
**Type:** dated acceptance record for a measurement. Every number below is a local
measurement labelled as such, anchored to the commit it was measured at.

## Final status sentence

**The file has not changed since the earlier measurement and the conclusion
survives it: the four fixtures keep one clean run shared by 16 tests, the three
fault runs each serve exactly one test with a different fault, and the two
`tmp_workspace` tests do irreducibly different work. Local total 114.70s against
the earlier 127.61s — the same shape, different numbers, which is the noise the
cost table warned about.**

## What was checked before measuring

`git diff --stat 4f8cdebc HEAD -- tests/test_smoke_path.py` is empty: the file is
byte-identical to the tree the earlier measurement ran on. Nothing was re-derived
from a stale reading; the re-measurement is of the same file.

## Measurement (LOCAL Windows 11, shared venv + PYTHONPATH to this worktree's src)

Command:
```
PYTHONPATH=<worktree>/src E:/LabCairn/.venv/Scripts/python.exe -m pytest \
  tests/test_smoke_path.py --durations=0 -q \
  --basetemp=E:/labcairn-local/tmp/smoke-recheck -p no:cacheprovider
```
Result: **21 passed in 114.70s (0:01:54)**.

| run | attributed test | phase | seconds |
|---|---|---|---|
| `demonstration` (clean) | `test_the_exit_demonstration_runs_and_every_check_holds` | setup | 19.76 |
| `altered_bytes_run` | `test_the_demonstration_fails_when_the_service_serves_the_wrong_bytes` | setup | 17.27 |
| `altered_task_state_run` | `test_the_demonstration_fails_when_the_two_surfaces_really_disagree` | setup | 20.92 |
| `planted_claim_run` | `test_a_claim_that_does_not_hold_makes_the_run_fail` | setup | 6.56 |
| `tmp_workspace` #1 (call) | `test_the_demonstration_means_the_same_thing_at_any_hour` | call | 38.66 |
| `tmp_workspace` #2 (call) | `test_the_cli_and_the_api_agree_about_the_task` | call | 9.68 |

- Four demo subprocesses = **64.51s (56%)**.
- Two `tmp_workspace` tests = **48.34s (42%)**.
- Everything else < 0.5s. Sum 117.85s ≈ total 114.70s (the remainder is
  interpreter startup and collection).

## Consumer counts (AST-parsed, not grepped)

Counted by parsing the file's `test_*` signatures for fixture arguments:

- `demonstration` = **16 consumers** — one clean run shared by 16 tests. Already
  the "pay once, many readers" shape; cannot be reduced further.
- `planted_claim_run` / `altered_bytes_run` / `altered_task_state_run` = **1
  consumer each**. Each plants a *different* fault (false claim / wrong bytes /
  wrong task title) and the test asserts that *specific* run's non-zero exit. They
  cannot share with each other, and none is constructed-but-unused.
- The two `tmp_workspace` tests consume no module fixture; each builds its own
  workspace (`labcairn init` + its own work).

16 + 1 + 1 + 1 + 2 = 21 tests. The counts are unchanged from the earlier
measurement, which had them at the same values.

## Comparison with the earlier local measurement (127.61s, same file)

| quantity | earlier | now | delta |
|---|---|---|---|
| total | 127.61s | 114.70s | −12.9s (−10%) |
| `demonstration` | 24.56s | 19.76s | −4.80s |
| `altered_bytes_run` | 26.42s | 17.27s | −9.15s |
| `altered_task_state_run` | 18.28s | 20.92s | +2.64s |
| `planted_claim_run` | 5.70s | 6.56s | +0.86s |
| `tmp_workspace` #1 | 42.60s | 38.66s | −3.94s |
| `tmp_workspace` #2 | 7.43s | 9.68s | +2.25s |

**The totals differ because the machine differed, not because the file did.**
The four demo subprocesses moved in *both* directions run-by-run
(`altered_task_state_run` and `planted_claim_run` got slower while the other two
got faster) — the same signature the earlier window found in the runner table,
where unchanged files drifted 10–20% in one direction. A −10% total on an
identical file is that noise at local scale: it is not a saving, and reporting it
as one would be the error the cost table exists to prevent. The *shape* — which
fixture serves how many tests, and which cost is irreducible — is identical, and
the shape is what the decision depends on.

The two `tmp_workspace` tests are still 38.66s and 9.68s (earlier 42.60s and
7.43s). #1 runs the demonstration **twice inside one test** with the clock pinned
to two hours 18h apart — that is the witness's whole point (a window fixed to
the demo's own moment would pass at one hour and fail at the other), so its cost
is the property, not overhead. #2 creates a task and compares the CLI against the
API field-by-field. Sharing one workspace between them would couple two unrelated
assertions and save one `init` (~2.4s) — not worth the coupling, and it would not
survive the mutation witness the standing rule demands.

## Conclusion

**No change made, and none warranted.** The four module fixtures already share
one run across all readers; the three fault runs are irreducibly distinct; the two
`tmp_workspace` tests are irreducibly different. The only lever left on this file
is the shard count (the owner's call, priced in
`docs/ci/shard-count-study-2026-12-03.md`), not the per-file work. No test code,
product code, or assertion was touched, so no shard re-measurement is due.

## Checks run

- `pytest tests/test_smoke_path.py --durations=0 -q`: **21 passed**.
- `ruff check .`, `ruff format --check .`, `mypy --strict`: green (nothing but
  this record changed in the tree).

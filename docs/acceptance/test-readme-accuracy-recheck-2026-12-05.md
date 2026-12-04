# tests/test_readme_accuracy.py re-verified: still cost-optimal, no change

**Date:** 2026-12-05.
**Scope:** a re-measurement of `tests/test_readme_accuracy.py` (31 tests) after the CI
cost table's numbers for this file were shown to carry runner noise. The earlier
window (`distracted-proskuriakova-d68903`, 2026-12-04) measured the file locally and
concluded that no change was warranted: 90% of the cost sits in one test
(`test_readme_commands_run`), the 18 `--help` calls are already distinct commands,
and the platform ratio comes from a shared fixed provisioning cost. This record
re-runs that measurement on the current tree and answers whether the conclusion
still holds.
**Type:** dated acceptance record for a measurement. Every number below is a local
measurement labelled as such, anchored to the commit it was measured at.

## Final status sentence

**The file has not changed since the earlier measurement and the conclusion
survives it: `test_readme_commands_run` still carries the large majority of the
cost, every documented command still has exactly one consumer, and there is still
no duplicate work to remove. Local cold 104.63s, warm 49.11s — the same shape as
the earlier 155.24s cold / 70.85s warm, different numbers, which is the noise the
cost table warned about. No test code was changed.**

## What was checked before measuring

`git log -1 -- tests/test_readme_accuracy.py` names `f912fe50` (2026-11-30,
"Re-point the citations") as the last commit touching the file — before the
2026-12-04 measurement. The file is byte-identical to the tree the earlier
measurement ran on; nothing was re-derived from a stale reading.

## Measurement (LOCAL Windows 11, shared venv + PYTHONPATH to this worktree's src)

Command:
```
PYTHONPATH=<worktree>/src E:/LabCairn/.venv/Scripts/python.exe -m pytest \
  tests/test_readme_accuracy.py --durations=0 -q \
  --basetemp=<outside the repo>
```

Cold run (fresh `--basetemp`, the worktree has no `.venv` of its own):
**31 passed in 104.63s (0:01:44)**.

| test | cold | warm (re-run) |
|---|---|---|
| `test_readme_commands_run` | **90.08s** | **26.49s** |
| `test_the_readme_documents_only_commands_that_exist` | 14.16s | 22.45s |
| the other 29 tests | <0.05s | <0.05s |

Warm re-run (same `--basetemp`, uv caches hot): **31 passed in 49.11s**.

Per-command timings of `VERIFIED_COMMANDS` (warm, this machine):
`uv run pytest --collect-only` 23.91s, `uv run mypy` 2.06s,
`uv run labcairn --help` 0.73s, `uv sync` 0.05s, the two `ruff` rows 0.12s each.
The four `pnpm` rows were skipped on this tree (`web/node_modules` absent), so
they contribute nothing here; on a tree with them installed they add the pnpm
workload measured earlier at ~30s.

## Consumer counts (checked, not assumed)

- `VERIFIED_COMMANDS` holds **11 rows**; each row is executed by exactly one
  consumer, `test_readme_commands_run`. `test_the_readme_documents_only_commands_
  that_exist` does not consume them — it re-derives the command set from
  `pyproject.toml` and the README, which is a different assertion.
- The `--help` walk in `test_the_readme_documents_only_commands_that_exist` runs
  **18 subprocess calls**, driven by the README's invocations of the console
  script. Enumerated with the test's own extractor: `labcairn`, `init`, `doctor`,
  `task create`, `task run`, `task resume`, `task status`, `sources inspect`,
  `sources ingest`, `artifacts list`, `serve`, `task report`, `task figure`,
  `task approval-request`, `task approval-grant`, `task claim`,
  `sources addresses`, `task reconcile` — **18 distinct, 0 duplicates**. Dedup by
  command would therefore remove nothing; dedup by test would remove the whole
  walk, which is the assertion the test exists for.

## Platform ratio

The cost table at `cc3791af35664055ad21b31acf95fa4cd6202711` reads
**84.53s (windows-latest) / 49.94s (ubuntu-latest) = 1.69**. That reading carries
runner noise and is not a constant. The local warm total (49.11s) lands almost
exactly on the Ubuntu reading, which is consistent with the earlier window's
explanation: the cold-provisioning delta between the platforms is a shared fixed
cost, and the remaining work — pytest collection and the pnpm/mypy toolchain
loads — is not Windows-specific overhead. The ratio moved from the earlier
window's reading to 1.69; the explanation has not, and the local numbers support
it. No action is warranted from either number alone.

## Why nothing changed

1. **No duplicate work.** The 11 rows have one consumer each; the 18 `--help`
   calls are distinct commands. There is no second run of anything to share.
2. **The expensive part is the assertion.** `test_readme_commands_run` exists to
   prove the documented commands still run; caching or mocking what it executes
   would delete the property it watches. The standing rule is not violated
   because nothing is being prepared twice.
3. **The shapes are already optimal.** The file pays each preparation once and
   the per-test work is irreducibly different (the README walk vs. the
   VERIFIED_COMMANDS execution are different assertions over different sources).

## Verification of this record

`ruff check .`, `ruff format --check .` and `mypy --strict` were run on this tree
after the record was written; the file test added no code, so the checks are
about the tree staying green. The test file itself was re-run to green
(31 passed) as recorded above.

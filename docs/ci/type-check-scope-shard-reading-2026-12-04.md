# The type checker's scope, read once per platform instead of twice

**Date:** 2026-12-04
**File changed:** `tests/test_type_check_scope.py` (one test narrowed, no assertion
removed)
**Costs this moves:** the Ubuntu shard holding the file loses **36.6 s**;
the Windows shard keeps its 63.8 s.

## What was measured

`pytest tests/test_type_check_scope.py --durations=0 -q` on this machine
(Windows), 2026-12-04:

| test | call time | what it watches |
| --- | --- | --- |
| `test_the_type_checker_is_clean_over_its_scope` | **57.80 s** | the checker's reading over the configured scope |
| `test_every_python_file_is_inside_the_type_checkers_scope` | 0.15 s | the scope names every shipped `.py` file |
| `test_the_scope_covers_every_directory_that_ships_python` | 0.05 s | the scope names every top-level directory that ships Python |
| `test_the_scope_names_only_paths_that_exist` | < 0.005 s | every scope entry names something that is there |

The file's recorded costs (`.github/ci-shards.json`, anchor `19057bb5`) were
36.61 s on Ubuntu and 63.77 s on Windows, and this table says where each of
those seconds sat: essentially all of it in the one e2e test. The other three
are the scope's own witnesses and cost nothing.

## Why the two runs were not the same run

`lint` (one job, no matrix, `ubuntu-latest`) runs `uv run mypy` — the same
command, the same tree, the same `[tool.mypy] files` scope. The shard test ran
`sys.executable -m mypy --strict` in a shard job, once per platform. On POSIX
that is a second copy of the `lint` reading; on Windows it is the **only**
reading CI takes, because `lint` does not run there.

The tree already records why a Linux reading and a Windows reading differ:
`src/labcairn/editing/evidence.py` routes `sys.platform` through a function
"so no checker narrows it away", because "a checker running on Linux
constant-folds `sys.platform` and judges the Windows half of this module
unreachable".

**Measured, not asserted.** Deleting the `unused-ignore` arm of the two-arm
`type: ignore` on `import winreg` (`src/labcairn/editing/evidence.py:214`):

- the e2e test went red in **2.38 s** — `Unused "type: ignore" comment
  [unused-ignore]` — on this machine;
- the `lint` job's Linux reading stays green over the same deletion:
  typeshed's `winreg.pyi` is gated behind `if sys.platform == "win32"`, so on
  Linux the `import-unreachable` arm is the one that fires and the ignore is
  still used.

A reading that differs between the platforms is a reading the Linux-only job
cannot witness. That is the whole argument, and it is why the Windows run was
kept and the POSIX run removed rather than the other way round.

## The hand-over, stated plainly

- **Before:** on both platforms, the shard's e2e test ran the checker; on
  POSIX its reading duplicated `lint`'s, on Windows it was the only reading.
- **After:** on POSIX, `lint` — a required check — runs this exact command
  over this exact scope, and the reading it produces is the reading the test
  would have produced. On Windows, this test stays: nothing else in CI runs
  the checker there.
- **Not a coverage gap:** the property "the checker is clean over its
  configured scope" is still watched on both platforms — by `lint` on POSIX,
  by this test on Windows. The three millisecond witnesses are untouched:
  they watch the *scope* (a property of `pyproject.toml`, not of the
  platform), which no platform split can change.
- **The skip is a standing category, not a silent one.** The reason names
  `"meaningless on POSIX"`, which is one of `tests/evaluation/aggregate.py`'s
  `_PLATFORM_REASON` phrases: on the schedule path, where `lint` does not run
  at all and the `evaluation` job is what executes this file (it is filed
  there under `e2e`), the harness classifies the skip as
  `PLATFORM_CONDITIONAL` and names it in the row instead of failing the
  sixth blocker over it. A reason that named no standing category would have
  failed the blocker — failing closed, by that module's own rule.

## What this does not buy

The Windows shard is the slowest one either way, so the wall clock of the
required checks moves by less than 36.6 s; what is saved is total work on the
Ubuntu runner and one duplicate reading per PR. Per the project's rule, a
total-work saving is not reported as a wall-clock saving.

## The shard costs are pending a re-measurement

The change is under `tests/`, so `.github/ci-shards.json`'s costs for this
file are stale: on Ubuntu the file now costs the three millisecond witnesses
plus a skip, not 36.61 s. `tests/test_ci_shard_coverage.py` still passes —
both platforms' partitions have more than 1.6× slack over their longest shard,
so a file this size cannot unbalance them — but the recorded number is a
number that no longer describes the tree.

`python .github/remeasure_shards.py <run-id>` is the fix, and it needs a run
id: the per-file seconds come out of a runner's log, and a development
machine gives a different answer, not only a different total but a different
order. **No run id was available to this window, so the cost is recorded here
as pending, not guessed.**

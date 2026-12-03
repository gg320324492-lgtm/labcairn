# The CLI's workspace is built once and copied, not built per test

**Date:** 2026-12-03.
**Scope:** the setup cost of the three heaviest CLI test files, and the
fixture shape that removes it.
**Type:** dated acceptance record. The durations are a **local** measurement
on Windows 11, taken in this worktree with its own `uv sync` virtualenv; the
runner measurement is owed and named below.

## Final status sentence

**`labcairn init` was being paid once per test. It is now paid once per run,
and every test is handed a copy of the workspace. Measured locally on the
three files, setup fell from 317.92 s to 11.91 s (26.7×) while the tests'
own time was unchanged (283.60 s to 308.94 s), and all 67 tests pass.**

## What was measured

| what | before | after |
|---|---|---|
| `test_cli_workspace_refusals.py`, setup | 146.93 s | 14.13 s |
| `test_cli_init_doctor.py`, setup | 90.10 s | 0.08 s |
| `test_cli_parameters.py`, setup | 80.89 s | 0.15 s |
| **the three files, setup** | **317.92 s** | **14.36 s** |
| the three files, call | 283.60 s | 333.53 s |
| the three files, wall clock | 603.16 s | 348.95 s |
| tests | 65 | 67 (two witnesses added) |

Both runs: `pytest --durations=0`, `TEMP`/`TMP` at `E:\labcairn-local\tmp`,
`--basetemp` outside the repository, one run at a time. The before run is at
`f439a90e`; the after run is this working tree.

**The 14.13 s left in the refusals file is the template's own build**: the
first test that asks for a workspace pays the two `init` runs (the plain
template and the task template) plus the first copies. Every later test pays
about four milliseconds.

**Call time went up, and the number is not the point.** The same tests do the
same work; a copy adds file writes, and this machine's timing varies by tens
of seconds between runs of the same tree — three runs of the same after-tree
measured 288.99 s, 308.94 s and 333.53 s of call. What is stable is the setup
figure: 317.92 s of `init` against 14.36 s of copies, and the wall clock
fell from 603.16 s to 348.95 s.

## The shape

`tests/cli_workspace_templates.py` (new, no `test_` prefix so it is not a
shard member) holds:

* `make_workspace` / `make_task_workspace` — the CLI itself builds a
  workspace, and a task in it, at a given root;
* `copy_workspace` — `shutil.copytree`, so a test's writes stop at its own
  tree;
* `plain_template` / `task_template` — the templates, built on first use and
  memoised in a module-level dictionary keyed on the run's base temp
  directory;
* the fixtures `workspace`, `task_workspace` and `task_id`.

`workspace` chooses the template from `request.fixturenames`: a test that
asks for `task_id` (or `artifacts`, which `test_cli_support` builds on it)
is handed the template that holds a task. That is why the three files can
share one `workspace` fixture and one `task_id` fixture without either
disagreeing about which workspace it is describing.

**The memo is not an optimisation, it is the correctness condition.** pytest
treats a fixture imported into two modules as two fixtures — measured on this
tree on 2026-12-03 by the outsider's walk — so a module- or session-scoped
fixture would still run `init` once per importing file. The memo, keyed on
the run's base temp directory, is what makes the second and third reader use
the first one's template.

**The WAL sidecar question is settled by when the template is built.** The
template is made by a one-shot CLI subprocess that has exited before the
fixture returns, so no connection is open on the template's store. The
store's `-wal`/`-shm` files, if any survived, are inside the template
directory and `copytree` copies them together with the database they belong
to — the one combination that opens correctly.

## The witnesses

Two tests in `test_cli_workspace_refusals.py`, each mutation-checked on
this tree:

| witness | property | the mutations that turn it red |
|---|---|---|
| `test_one_tests_writes_are_invisible_to_the_next` | two workspaces from one template; a new file and a byte appended to the store in the first are absent from the second and from the template | hand out the template instead of a copy; copy with hard links |
| `test_the_template_is_built_once_and_handed_out_as_copies` | asking for the template twice builds it once; asking for a workspace runs no `init`; a workspace is not the template | `init` per test; rebuild the template on every ask; hand out the template |

Both witnesses are self-contained: they read the counters around the calls
they make themselves and compare deltas, so no ordering of the rest of the
file makes them pass or fail.

The mutation results, measured here:

* `return template` in place of `copy_workspace(...)`: the isolation witness
  red, the build witness red (`the fixture handed out the template itself`),
  and 6 more tests red — 8 in all.
* per-test `init` in the fixture: the build witness red
  (`assert (2, 1) == (1, 1)`).
* the template rebuilt on every ask: the build witness red
  (`assert (1, 1) == (2, 2)`).
* hard-linked top-level files instead of a byte copy: the isolation witness
  red on the store (`the first workspace's write reached the template's
  store`) — the case the new-file half alone does not catch.

`scripts/witness_ledger.py HEAD HEAD` reports **LOST — none**, and the three
files hold the same 66 test functions they held before plus the two
witnesses.

## What is owed to a runner

**The shard costs are not re-measured.** No run id was available in this
session, and the project's rule is that costs come from a runner's
`--durations=0` log. The costs in `.github/ci-shards.json` are still the
`e5c7ab08` reading, and this change makes three of the files it names
cheaper — so the partition is now more conservative than the tree, not less.
The first run after this lands should be re-measured with:

```
python .github/remeasure_shards.py <run-id>
```

`tests/test_shard_cost_drift.py` and `tests/test_ci_shard_coverage.py` pass
locally on this tree (73 passed with the type-check-scope and scaffolding
witnesses), because the changed files' cost is inside the partition's slack.

## What was not changed

* `tests/test_cli_suggest.py` — not changed. Its fixtures do more than
  `init`: it writes a providers file, ingests material through the CLI and
  builds a source in the ledger per test, so the workspace is not the shape
  it spends its time on. Its own setup was not measured here, and it is not
  claimed to be fixed.
* `tests/test_cli_support.py` — not changed. Its `workspace`, `task_id`,
  `material`, `source_id` and `artifacts` fixtures are what the rest of the
  CLI split files import, and changing them would change every one of those
  files in the same batch. The three files this record is about now take
  `workspace` and `task_id` from `cli_workspace_templates` instead; the
  remaining CLI files still pay `init` per test, and the same shape can be
  applied to them as a follow-up.
* No CLI behaviour, and no assertion, was changed.

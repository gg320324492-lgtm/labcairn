# The Windows gate was the fixtures, not the tests — measured, and fixed

**Date:** 2026-12-02.
**Scope:** why the slowest Windows shard took as long as it did, and what
changes because of the answer.
**Type:** dated acceptance record for a measurement. Every number below is a
runner measurement, a measurement derived arithmetically from one, or a
local measurement labelled as such — and each is anchored to the commit it was
measured at.

## Final status sentence

**The 733 seconds were not the tests: they were the fixture, and the fixture
was migrating the schema thirty-six times over for every one of them. On the
CI's Windows runner the fixtures' setup was 77.8% of the whole platform's
work (7423 s of 9544 s), while the same test bodies ran at the same speed on
both platforms (53.8 s against 49.4 s on a common set of 168 tests). The tree
already held the fix — a session-scoped migrated template in the root
`conftest.py`, used by 17 files — and the 83 files that reach the store
fixtures never adopted it. Adopting it in `tests/store_support.py` took the
nine heaviest of those files from 684.24 s to 145.50 s locally (4.70×), with
the setup 21.3× faster, the test bodies unchanged, and all 443 witnesses still
passing.**

## The question this record answers

The task was to find out why the slowest Windows test files were slow, and
whether they could be split. The measurement says the split is the wrong
answer, and the record says so with the numbers rather than with an opinion.

## What was measured, and where it came from

| what | value |
|---|---|
| the run the durations come from | `46669725460` (`python-quality`, `pull_request`) |
| the run's head commit | `a29f5f22f901c634379550550c40fe046de2a71f` |
| the commit the shard file's costs were measured at **when this record was written** | `803825c83addc078e293247bd2829b5f33a6977e` (an ancestor of the run's head; the shard file's anchor has since moved — see the note below) |
| where the per-test seconds come from | each shard job's log, where `pytest --durations=0` puts them |
| the logs read | all twelve shard legs — six `windows-latest`, six `ubuntu-latest` |

**The two commits are not the same commit, and the record says so.** The shard
file's costs were measured at `803825c8`; the logs read here are from a later
run whose head is `a29f5f22`. The costs recomputed from these logs agree with
the recorded ones on the shape (`test_application_layer.py` recomputes to
708.0 s here against 733.2 s recorded) but not to the second, which is what
the next section measures.

## First finding: the shards are balanced, so splitting a file does not shorten the gate

The recorded partition is **perfectly balanced** on both platforms:

| platform | shard loads (s) | balance factor |
|---|---|---|
| `windows-latest` | 1645.9 × 6 | 1.000 |
| `ubuntu-latest` | 387.4 × 6 | 1.000 |

The gate is the slowest leg, and the slowest leg is the *total divided by the
number of legs*, not the slowest file. The 733.2 seconds of
`test_application_layer.py` are already spread across six legs by the
partitioner. Running the authoritative partitioner
(`.github/make_ci_shards.py`'s own `balance()`) over the measured costs with
that file split in two, and then in four, changes nothing:

| partition | total (s) | slowest leg (s) | balance |
|---|---|---|---|
| as measured | 9875.3 | 1645.9 | 1.000 |
| `test_application_layer.py` split in two | 9875.3 | 1645.9 | 1.000 |
| `test_application_layer.py` split in four | 9875.3 | 1645.9 | 1.000 |

**Splitting a file is not a way to shorten this gate.** The 2026-11-15 split of
`tests/test_cli.py` was a different situation: a file so expensive that no
partition could balance *around* it, which made the sixth shard a cost rather
than a saving. Here the partition already balances exactly, so the file that
made 733 seconds is already spread across six runners. What is left is to make
the work smaller, not to spread it more thinly.

## Second finding: 77.8% of the Windows time is setup, and the setup is one thing

The `--durations=0` output carries a phase per test. Summed over the six
Windows legs and the six Ubuntu legs of the run above:

| platform | setup (s) | call (s) | teardown (s) | total (s) | setup's share |
|---|---|---|---|---|---|
| `windows-latest` | 7423 | 2064 | 57 | 9544 | **77.8%** |
| `ubuntu-latest` | 1383 | 1263 | 2 | 2649 | **52.2%** |

**The platforms differ in their setup, not in their tests.** On the 168 test
identifiers that appear in both a Windows leg and an Ubuntu leg:

| phase | Windows | Ubuntu | ratio |
|---|---|---|---|
| setup | 806.0 s | 66.4 s | **12.1×** |
| call | 53.8 s | 49.4 s | 1.09× |

The test bodies run at the same speed on both platforms. **Everything that
makes Windows slow is the fixture.** The per-test setup times form a narrow
band rather than a spread — of 318 setup entries in the Windows leg, 238 fall
between 4 and 8 seconds and the median is 5.67 s, against 0.35 s on Ubuntu —
which is the signature of a **fixed per-test cost**, not of a few slow tests.

## Third finding: the fixed cost is thirty-six Alembic migrations

`tests/store_support.py`'s `env` fixture builds a store by calling
`upgrade_to_head(path)`, and `upgrade_to_head` runs Alembic's
`command.upgrade(..., "head")` over **36 migration scripts** (`migrations/versions/`
holds 36 files). Every test that asks for the `env` fixture therefore rebuilds
the whole schema, from scratch, one step at a time.

Measured on this machine (Windows, development machine — a local figure, and
labelled as one):

| operation | cost |
|---|---|
| `command.upgrade(head)` on a fresh file database | 1477 ms (mean of 8) |
| the same, against an in-memory database (no file I/O) | 310 ms |
| Alembic's script scan alone (reads and parses the 36 script files) | 34 ms |
| **copying an already-migrated database and opening it** | **2 ms** |

So the migration is dominated by file I/O — SQLite's per-transaction writes
against a fresh file — and a copy of the same schema costs about **1/700th**
of it.

**The tree already knew this.** The root `conftest.py` carries a
session-scoped `migrated_database_template` and a `migrated_database_from()`
helper, whose docstring says the same thing in the same words: *"Migrating the
database takes about two seconds on a development machine and rather more on a
CI runner. Copying one that is already at head takes half a millisecond —
and the copy is byte-identical to the migration's result, so nothing a test
sees changes."* It records the measurement that led to it: on the CI's Windows
runner on **2026-10-24**, *"the fixtures' setup was 71% of the whole suite's
work — 1582 seconds of setup against 640 seconds of the tests themselves — and
one file, `tests/test_material_schema.py`, spent 374 of its 383 seconds
migrating the same schema 373 times."*

**Seventeen files adopted it. The eighty-three files that reach the store
fixtures did not.** Measured over the recorded Windows costs:

| group | files | Windows cost | share of the platform |
|---|---|---|---|
| files that copy the session template | 17 | 211.2 s | 2% |
| files that migrate per test through `store_support` | 83 | **5768.3 s** | **58%** |

The six slowest Windows files all sit in the second group:
`test_application_layer.py` (733.2 s), `test_api.py` (387.7 s),
`test_review_api.py` (262.6 s), `test_store_events.py` (220.9 s),
`test_analysis_report_checks.py` (200.8 s) and `test_role_run_entry.py`
(193.7 s). **This is the same finding as 2026-10-24, unfixed in the place the
fix was never carried to.**

## What changed

`tests/store_support.py`'s `env` and `migrated_db` fixtures now **copy the
session's migrated template** rather than migrating again. The `env` fixture
takes the session-scoped `migrated_database_template` and hands it to a local
`_copy_database()` helper.

**The helper is local to `tests/store_support.py` rather than the root
`conftest.py`'s `migrated_database_from()`.** The root helper would have done,
but importing it at module level broke the two drill files' child processes —
see *"The change went red twice"* below. The root `conftest.py` still owns the
template; the copy is done where it can be imported safely.

**A test that is about the migration still migrates.**
`tests/test_store_migrations.py` calls `upgrade_to_head` itself, and so do the
files that need a store at a revision *other* than head
(`tests/test_pilot_workspace_migration_rehearsal.py`), the files that watch a
downgrade (`tests/test_evidence_schema.py`), and the two drill files that run
in a child process (`tests/test_drill_interrupted_writes.py`,
`tests/test_drill_rewrite_interrupted.py`). None of them was changed. The rule
is the one the root `conftest.py` already states: *a test that is about the
migration must still migrate.*

### The copy is the same schema, measured

A copy is only a safe substitute if it is the same store. Measured on
2026-12-02 against a fresh migration, on every structural axis:

| axis | fresh migration vs template | template vs copy |
|---|---|---|
| tables | equal | equal |
| indexes | equal | equal |
| triggers | equal | equal |
| views | equal | equal |
| columns (name, type, nullability, default) | equal | equal |
| foreign keys | equal | equal |
| `alembic_version` | equal | equal |
| journal mode | equal (`wal`) | equal (`wal`) |

**One difference is real and is worth naming.** The five tables whose DDL
*text* differs between two runs do so because Alembic emits the constraints of
one table in a different order from run to run — **two fresh migrations
disagree with each other in exactly the same way**, so the difference is
Alembic's ordering, not the copy's doing. The schema is the same; only the
order of the constraint clauses inside the DDL text differs.

**A copy carries no application rows.** A freshly-migrated template holds one
row in `alembic_version` and the FTS shadow tables' own bookkeeping rows, and
nothing else across its 70 tables — so a test that starts from the copy starts
from an empty store, as it did before.

**The WAL mode survives the copy**, which matters because
`tests/test_store_concurrency.py::test_wal_survives_the_engine_that_set_it`
reads `PRAGMA journal_mode` through a raw connection after disposing the
engine: the copy is `wal` before any engine opens it, and `wal` afterwards.

## The witness property is preserved, and that was checked

**The mutation check.** A witness that cannot go red proves nothing, so the
store's ordering was broken and the witness watched:

* **Mutation applied:** `list_tasks` in `src/labcairn/db/repository.py`
  ordered by `task_id` alone, dropping the `created_at` ordering.
* **Result:** `tests/test_store_queries.py::test_tasks_come_back_in_creation_order`
  goes **red** with the copy-based fixture in place, and the failure names the
  ordering property (`At index 0 diff: UUID(...) != UUID(...)`).
* **The mutation was reverted**; `src/labcairn/db/repository.py` is unchanged.

**A mutation that nothing covers proves nothing either**, so one was tried and
discarded: breaking `owner_id` in `create_task` left
`test_application_layer.py` and `test_store_queries.py` green. That is a gap
in those files' coverage, not a fact about this change, and it is recorded here
because a mutation check that only tries covered properties proves less than it
looks.

### The change went red twice, and that is worth recording

**First red: a fixture that only one file uses.** The first version of the fix
declared the session fixture on `env` but not on `migrated_db`, so
`migrated_db` reached for a name it had never been given.
`tests/test_store_concurrency.py::test_wal_survives_the_engine_that_set_it`
**errored** with `NameError: name 'migrated_database_template' is not
defined` — while the other eleven files in the run were green.

**Second red: a child process that could not import the helper.** The fix
imported the copy helper from the root `conftest.py`
(`from conftest import migrated_database_from`), and the two drill files —
`tests/test_drill_rewrite_interrupted.py` and
`tests/test_drill_interrupted_writes.py` — **spawn a child interpreter** that
puts only `tests/` on its `sys.path` and imports `store_support`. The root
`conftest.py` is not on that path, so the child died with
`ModuleNotFoundError: No module named 'conftest'` and **seven drill tests
went red** while everything else was green.

**The helper was moved into `tests/store_support.py` for that reason**, and
the reason is written down in the helper's own docstring so nobody moves it
back: *the drill children are the reason the helper lives here.* **A module
that a child process imports may not depend, at import time, on a module the
child's path does not carry** — and this tree had no witness saying so until
the drill files met it.

Both reds were the tree's own rule paying out. A witness that goes red for the
wrong reason is still a witness that went red, and both of these went red
because the change was wrong rather than because the machine was.

## The measured effect

Locally, on this machine, `tests/test_application_layer.py` alone:

| | before | after |
|---|---|---|
| wall clock | 219.00 s | **68.55 s** |
| setup | 157.0 s | **1.1 s** |
| call (the tests themselves) | 59.1 s | 57.7 s |
| result | 110 passed | **110 passed** |

**A wider sample, measured the same way.** The nine heaviest files that reach
the fixed fixture were run twice on this machine, once before the change and
once after, with the same file list and the same options:

| | before | after | ratio |
|---|---|---|---|
| setup | 552.1 s | **26.0 s** | 21.3× |
| call (the tests themselves) | 103.7 s | 108.4 s | **1.0×** |
| teardown | 4.5 s | 2.9 s | 1.5× |
| **total** | **684.24 s** | **145.50 s** | **4.70×** |
| median per-test setup | 1.29 s | **0.050 s** | 25.8× |
| result | 443 passed, 1 skipped | **443 passed, 1 skipped** | — |

Per file:

| file | before | after | ratio |
|---|---|---|---|
| `test_store_events.py` | 71.1 s | 0.7 s | 97.4× |
| `test_outbound_consent_bridge.py` | 16.4 s | 0.5 s | 35.5× |
| `test_roles_run.py` | 40.8 s | 3.1 s | 12.9× |
| `test_feedback_events.py` | 84.4 s | 9.7 s | 8.7× |
| `test_api.py` | 136.7 s | 17.3 s | 7.9× |
| `test_service_model_wiring.py` | 13.3 s | 2.1 s | 6.3× |
| `test_review_api.py` | 35.5 s | 5.8 s | 6.1× |
| `test_application_layer.py` | 196.4 s | 59.0 s | 3.3× |
| `test_role_run_entry.py` | 65.8 s | 38.9 s | 1.7× |

**The shape is the point: the setup fell by 21× and the call time did not move
at all.** The tests are the same tests; the fixture got cheaper. A change that
had made the *tests* faster would have needed an explanation, because the
tests are what the suite is for.

**The last file is the interesting one.** `test_role_run_entry.py` fell only
1.7×, and it is the one file in the sample that still calls `upgrade_to_head`
itself (twice) rather than only reaching the fixed fixture — which is the
rule working: a file that wants a database built in front of it still gets
one.

**The local number is not the runner's number.** This machine's whole-file
figure for `test_application_layer.py` was 219 s where the runner recorded
733 s. That gap is the same lesson the shard costs carry: *a development
machine gives a different answer — not only a different total, a different
order.* **The shard costs must be re-measured on a runner before
`.github/ci-shards.json` is touched.**

**What the runner's numbers will probably look like is a projection, and it is
labelled as one.** If the setup on the 83 reached files falls by the same
factor the local measurement shows, the Windows total would go from 9875.3 s
to roughly 5750 s and each leg from 1645.9 s to roughly 960 s — a gate about
**1.7× shorter**. **That is an extrapolation from a development machine's
ratio, not a measurement of the runner's**, and the runner's numbers are the
ones that count.


## Second finding, not fixed here: the recorded partition is not balanced in practice

The model says the partition balances at 1.000. The actual leg wall clocks of
the same run say otherwise:

| platform | leg wall clocks (s) | spread | model's balance |
|---|---|---|---|
| `windows-latest` | 2152, 1953, 1458, 1061, 1613, 1646 | **2.03×** | 1.000 |
| `ubuntu-latest` | 438, 324, 574, 472, 573, 482 | 1.77× | 1.000 |

And the recorded partition, scored against the costs recomputed from these
same logs, comes out at a balance factor of **1.880** on Windows and 1.540 on
Ubuntu — while a fresh partition built from those costs balances at 1.000.

**Why: per-file cost is not reproducible to the second.** Two independent runs
of the same tests on the same runners were compared file by file:

| file | run 1 | run 2 | ratio |
|---|---|---|---|
| `test_application_layer.py` | 708.0 s | 573.3 s | 1.23 |
| `test_cli_parameters.py` | 161.7 s | 204.4 s | 1.26 |
| `test_store_queries.py` | 144.5 s | 87.5 s | 1.65 |
| `test_guidance_distillation.py` | 103.7 s | 70.0 s | 1.48 |
| `test_application_refusal_words.py` | 101.6 s | 63.7 s | 1.59 |

The correlation across the 80 files both runs measured is **r = 0.978**, so the
*ordering* the partitioner relies on is stable and the model is sound. But the
*magnitudes* move by 25–65% between runs, and a partition balanced on one
run's magnitudes is lopsided on the next one's. **A balance factor of 1.000
in the shard file is a statement about the run it was measured in, not a
promise about the next one.**

This is a separate matter from the fix above, and it is recorded rather than
fixed: fixing it means either measuring more often, or balancing against a
robust statistic (a median over several runs) rather than a single run's
seconds. **That is the owner's call, and it is a bigger change than this
record's.**

## What is not claimed

* **The runner's new cost is not known.** Every number above for the "after"
  state is a local measurement, and the shard costs must come from a runner.
* **The whole suite has not been run locally.** The affected store-heavy files
  were run — **745 passed, 1 skipped, 0 failed** across twenty-one files
  (the store and query suites, the application layer, the two drill files, the
  migration-watching files, the shard-coverage witness, and the nine heaviest
  files) — and the full suite is expensive and the tree's rule is that it is
  measured on a runner.
* **No shard partition was invented.** `.github/make_ci_shards.py` remains the
  authority; this record changed no file under `.github/`.
* **The shard-coverage witness is green on this change**, and that is not a
  claim that the costs are still right: `tests/store_support.py` is a helper
  with no measured cost of its own, so the witness's slack rule does not ask
  for a re-measurement. **The costs of the 83 files it feeds have all moved,
  and the runner is what will say by how much.**

## The next step, and the command for it

**The shard costs must be re-measured on a runner before
`.github/ci-shards.json` changes.** The costs in that file were measured at
`803825c8`, and the files those costs are about have changed since — the fix
is *in* the 83 files whose costs the table carries — so the tree's own witness
(`tests/test_ci_shard_coverage.py`) is expected to notice. That is the
project's rule working, not an obstacle.

**A note on what the witness will and will not say.** As it stands on this
change, `tests/test_ci_shard_coverage.py` is **green**, and reading why
matters: the witness's slack rule asks for a re-measurement when a *changed
file* costs more than the partition's slack, and `tests/store_support.py` is a
helper with **no measured cost of its own** — so it does not trip the rule.
**The costs of the 83 files it feeds have all moved anyway, and the witness
cannot see that from the helper's own row.** The re-measurement is required by
the tree's rule, not by a red witness; a green witness here is the slack rule
doing its job, not a permission to skip the measurement.

The fix is one command, and it takes the numbers from the runner's log:

```
python .github/remeasure_shards.py <run-id>
```

where `<run-id>` is the GitHub Actions run id of a run of the branch carrying
this change. The command reads the per-file seconds out of each shard job's
`--durations=0` section, writes the costs and the commit they were measured
at into `.github/ci-shards.json`, and rebuilds the partition from them with
`.github/make_ci_shards.py`.

**A run has to be started first**, and starting one is the owner's decision:
the tree's rule is not to push to start a run and not to open a pull request
without the owner saying so. The sequence is therefore:

1. The owner decides to push this branch and start a run.
2. `python .github/remeasure_shards.py <that-run-id>` reads the runner's
   numbers and rewrites `.github/ci-shards.json`.
3. **The figures the new costs move are carried into the three places the
   witness reads**: `.github/CI.md`, `.github/workflows/python.yml` and
   `docs/plans/LC-P1-13-evaluation-ci.md`. Each of them must print the new
   anchor (`measured_at`) and the new Ubuntu five-class total, and the plan
   must print the new Windows one too —
   `tests/test_ci_shard_coverage.py::test_the_cost_figures_the_documents_print_are_the_costs_the_table_measures`
   re-reads the figures from the table and goes red when they have drifted.
   The workflow's own narration of the balance (the `1645.9 s × 6` line and
   the `280.0 s` figure) moves with them.
4. `python .github/make_ci_shards.py --check` confirms the partition the
   re-measurement wrote is the one on disk.

**Until step 2 happens, the shard file still describes the tree before this
change, and that is the correct state for it to be in.**

## The one thing this record does not settle

**Whether the shard count should stay at six.** With the setup cost removed,
the Windows total would fall from 9875.3 s to roughly 5750 s, and six legs of
roughly 960 s each — which is under the runner's per-job budget and leaves
room for more shards if the floor file wants it. **That is a question about
the runner's numbers, and the runner's numbers do not exist yet.** The
authority for the answer is `.github/make_ci_shards.py`, which balances
against whatever costs are in the file; the count is the owner's call, and the
partition the tool writes after the re-measurement is the thing to read.


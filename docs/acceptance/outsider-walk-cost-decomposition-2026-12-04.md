# The witness walk's 146 seconds, decomposed — and nothing in it can be made cheaper

**Date:** 2026-12-04.
**Scope:** `tests/test_outsider_claim_count.py`, measured only. **No file
changed; no test changed; no assertion touched.** This record answers the
question the measurement left open after the previous round
(`outsider-walk-run-once-2026-12-03.md` and the claim-count memo of
2026-12-04): the file's cost is one shared `--mode witness` run, so can
*that run itself* be made cheaper?

**Type:** a measurement record. Every number below is a **local**
measurement on the development machine (Windows 11), not a runner figure;
the shard costs in `.github/ci-shards.json` are untouched and have **not**
been re-measured, because nothing under `tests/` or `src/` changed.

## What the re-measurement says first

`pytest tests/test_outsider_claim_count.py --durations=0`, own `--basetemp`
outside the repository:

```
178.78s setup  test_the_walk_was_run_in_the_witness_mode_and_held
 0.75s call   test_an_archived_count_is_the_count_its_own_revision_makes
 0.04s call   test_the_count_the_witness_mode_makes_is_the_count_the_records_print
 ...every other call <= 0.02s
11 passed in 179.78s
```

**The whole cost is the one setup**: the shared `witness_run` walk. The
eleven calls together cost under a second. The file is already optimal on
its own side: every test reads the one report the shared fixture handed
out, `quickstart`/`record` are module-scoped document reads, and the
history read is memoised (the previous round's change). Nothing inside
the file repeats anything.

## Where the walk's seconds go

One real run of `scripts/outsider_path.py --mode witness`, read out of the
report it wrote (`outsider-path-report.json`), which carries the script's
own per-stage timers:

| stage | seconds | share |
|---|---:|---:|
| clone (`git clone --no-hardlinks`) | 0.797 | 0.6% |
| `uv sync` (the install) | 5.687 | 4.2% |
| `uv run pytest --collect-only -q tests` | 27.985 | 20.6% |
| `uv run ruff check .` | 0.250 | 0.2% |
| `uv run ruff format --check .` | 0.125 | 0.1% |
| **`uv run mypy`** | **38.984** | **28.7%** |
| `uv run labcairn --help` | 0.672 | 0.5% |
| the five `pnpm` commands | 0.000 | 0.0% |
| the walk body (bind, task, report, revise, restart, compare) | 61.203 | 45.1% |
| **total** | **135.703** | |

(The five pnpm rows are 0.0 s because the witness mode does not run them —
that reduction is already in place, see below.)

## Which steps this file's witnesses must really do

**Every one of them, and the reason is the count.** This file exists to
hold the records' printed claim count against a real run, and the count is
`12 clone facts + 2 x (commands that ran) + 1 held-check + walk body`. Each
row of the table is therefore load-bearing for the property the file
watches:

* **the clone and the install** are the outsider claim itself — a run
  from a clean clone under the clone's own interpreter. Cutting them
  deletes the claim the file watches.
* **the collection** is the *forced* reduction of the suite command: the
  README shows `uv run pytest`, and running the whole suite from inside
  the suite would recurse. `--collect-only` is the cheapest faithful form
  of that command. It is already the reduction; it cannot be reduced
  further without running nothing, which is not the command.
* **`mypy` (38.984 s, the single most expensive sweep row) is a README
  command the README shows, and every command that ran makes two claims.**
  Skipping it would change the count — the records print a number for
  *the mode*, and a mode that silently drops a command is a different
  mode. The file would then be watching a property the run no longer
  measures.
* **the walk body (61.203 s)** is the thing the whole walk exists to
  demonstrate: bind the material, make a task, report, revise, restart,
  compare. This file holds its claims against the report; a shorter walk
  is a different walk.

**So the answer to "can the shared walk be cheaper?" is: not without
changing what the witness mode measures.** The three reductions that
*were* available have already been taken — the suite command reduced to a
collection, the web package's five commands not run in this mode (the web
workflow's job, stated in the sweep), and the run shared between the two
files that read it. What is left is the cost of the claim itself.

## The one measurement worth recording from the failed first attempt

The first run of the walk was started with `PYTHONPATH` inherited from the
development shell, and it **failed**: *"the walk runs the clone's own code,
not the developer's"* — the walk's own check caught the developer's tree
being loaded instead of the clone's. That is the isolation working, and it
is the reason `tests/outsider_support.py`'s `walk_environment()` strips
`PYTHONPATH` before the run. It is also a reminder that a decomposition
run must be started the way the fixture starts it, or the report you read
is a report of a run that refused to be one.

## Conclusion

**Do not change this file, the fixture, or the script** on the strength of
its cost. The 146.4 s (Windows, runner) / 90.0 s (Ubuntu, runner) in
`.github/ci-shards.json` anchored at `fdf08ade` is the price of a real
witness-mode run, and the file's own tests cost under a second on top of
it. If a future round wants this number down, the lever is the script's
sweep or the walk body — and both are the subject of a different walk's
review, not of this file's cost.

# Batch 29 review — the workbench's screen, and the gap under the pilot's copy

**Ticket:** the two cards of 2026-11-28 — make the workbench show the gate's
verdict, and measure the gap between the tree and the pilot's own workspace.
**Date:** 2026-11-29.
**Tree:** the two windows' commits merged into the local `main` (`0ea13369`,
`1cba3c6a`).
**Status:** local evidence. The batch's shard costs are red until a runner
re-measures them.

## What each window did

- **The workbench's screen** (`1cba3c6a`). The workbench **now draws the
  gate's verdict** ✓, and **the Evidence panel's false sentence is gone** ✓.
  The web package's five commands are clean ✓ — 273 tests ✓ — and no test file
  was added ✓, no `src/` file changed ✓.
- **The gap under the pilot's copy** (`0ea13369`). Measured and recorded ✓,
  **with the pilot's own workspace untouched** ✓. The finding that matters:
  **revision 0035 carries the abstention type ✓, so a store at 0034 cannot
  record an abstention at all** ✓. A witness in
  `tests/test_store_migrations.py` holds it ✓, mutation-checked ✓.

## R1. No witness depends on a build artifact the runner does not have

The migration witness runs against a store it makes ✓; the workbench's
witnesses are the web package's own ✓.

## R2. No witness hard-codes one platform's facts

The migration witness is about a **revision** ✓, not a platform ✓. The
workbench's witnesses are the package's own ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The migration witness is mutation-checked ✓ — it fails when the property
breaks ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

Neither window handled material ✓; the pilot's workspace was not touched ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The Evidence panel's sentence is **true now** ✓ — the screen shows what it
says ✓. The gap record says what the pilot's copy can and cannot hold ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The gap's numbers name the revisions ✓ and the workspace's event count ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The migration witness **builds a store and migrates it** ✓ — the property is
what the migration leaves behind ✓, not what a store was told ✓.

## What the integrating session found while merging them

Both windows reported that `mypy` was red on the tree they started from ✓ —
that was true ✓ and is **fixed** ✓. The fix has a wrinkle worth recording:
**ruff's own rule rewrites the two-argument `getattr` back** ✓, so the
repair had to be a **three-argument** `getattr` behind a `None` check ✓ —
otherwise the linter quietly undoes the fix ✓ and the tree stays red ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The workbench dropped the verdict and claimed otherwise | closed — the screen draws the verdict, and the false sentence is gone |
| The pilot's copy is a revision behind | measured and recorded — the cost of closing it, and what may be done to it by whom |
| A 0034 store cannot record an abstention | closed — the witness in the migration tests holds it |
| The two type errors the windows reported | closed here — the tree is typed, formatted and lint-clean |
| The batch's shard costs | owed to a runner — red until the re-measurement |

# Batch 27 review — the round's witness, and what the workbench does with the verdict

**Ticket:** the two cards of 2026-11-28 — give the pilot round a witness, and
measure what the web workbench does with the gate's verdict.
**Date:** 2026-11-29.
**Tree:** the two windows' commits merged into the local `main` (`c0983366`,
`35ad6fb9`).
**Status:** local evidence. The batch's shard costs are red until a runner
re-measures them.
**The checklist** is `docs/review-checklist-2026-11-14.md` (R1–R6); R7 is
this batch's own.

## What each window did

- **The round's witness** (`35ad6fb9`). The round's **four load-bearing
  properties** now have a witness ✓ — `tests/test_pilot_round_witness.py` ✓,
  each property **mutation-checked red** ✓. The pilot's own workspace is
  **untouched** ✓ (revision `0034` ✓, 10,401 events ✓) and **no material was
  read** ✓.
- **The workbench's read path** (`c0983366`). Measured: **the workbench drops
  the gate's verdict** ✓, and four witnesses in
  `web/src/app/reportVerdict.test.tsx` say so ✓. The gate record's frontend
  exception is **closed** ✓.

## R1. No witness depends on a build artifact the runner does not have

The round's witness works on a **copy** ✓ — the pilot's own workspace is not
touched ✓ — and reads no material ✓.

## R2. No witness hard-codes one platform's facts

The workbench's witnesses are the web package's own ✓ — its tests, its
runner ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The round's witness is the guard of the guard ✓: it watches what the round
measures ✓, and each property fails when the property breaks ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

Both windows handled no material ✓ — the round's witness reads a **copy** and
the **product** reads the material ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The gate record's exception — the workbench's read path — is **closed** ✓
with the measurement that closed it ✓, and the workbench's **false sentence**
is reported rather than left ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

Both records name the commit they were measured at ✓. The shard costs are
red until a runner re-measures them ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The round's witness drives the **product's commands** over a copy ✓ — it does
not build the state it watches ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The round's properties were watched by nobody | closed — four witnesses, each mutation-checked red, over a copy |
| The workbench's read path was only described | closed — measured (it drops the verdict) and watched |
| The workbench's Evidence panel says something false | **reported, not fixed** — the next batch's card takes it |
| The merge left the tree unlinted and untyped | closed here — the imports sorted, the long lines split, the records named before they are read |
| The batch's shard costs | owed to a runner — red until the re-measurement |

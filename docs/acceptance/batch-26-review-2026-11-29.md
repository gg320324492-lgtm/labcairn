# Batch 26 review — the gate on a rule-verified record, and the remedy the refusal names

**Ticket:** the two cards of 2026-11-28 — measure what the gate does with a
record a rule verified, and give the surfaces a way to carry out the remedy
the refusal names.
**Date:** 2026-11-29.
**Tree:** the two windows' commits merged into the local `main`
(`99458dd7`, `9c5e5acf`).
**Status:** local evidence. The batch's shard costs are red until a runner
re-measures them.
**The checklist** is `docs/review-checklist-2026-11-14.md` (R1–R6); R7 is
this batch's own.

## What each window did

- **The gate on a rule-verified record** (`99458dd7`). Measured: **the gate
  re-verifies** ✓, and a disagreement between the logged verdict and the
  re-verification is **one drift finding that refuses the report** ✓. Three
  items the unreachable-status record had listed as dead are **live** ✓ — the
  second half of `CITABLE_STATUSES` ✓, the gate's C2 and C3 re-verification
  ✓, the middle member of `FINDING_STATUSES` ✓ — with **one exception**: the
  web workbench's read path still only *describes* the behaviour ✓. Seven
  tests, mutation-checked ✓.
- **The remedy the refusal names** (`9c5e5acf`). The gap the pilot round
  found is **closed** ✓: `task claim-relocate` and `POST /records/{id}/relocate`
  re-bind a drifted claim and return it to `extracted` ✓, so **a task whose
  material moved can produce a report again** ✓. Fourteen witnesses in two
  files ✓, nine mutations all caught ✓.

## R1. No witness depends on a build artifact the runner does not have

Neither window needs one ✓.

## R2. No witness hard-codes one platform's facts

Both are about the tree's own behaviour ✓ — what the gate does with a
record ✓, and what a surface does to one ✓ — not about a platform's ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The gate's disagreement arm is a **finding that refuses the report** ✓ —
the refusal is the property ✓, not a message ✓. The relocation's witnesses
cover the operation ✓, the surfaces ✓, and the event it writes ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

Neither window handled material ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The unreachable-status record's claim that the machinery describes an
unreachable state is **now false** ✓, and the record says so ✓ — with the
one exception named ✓ rather than left implied ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

Both records name the commit they were measured at ✓. The shard costs are
red until a runner re-measures them ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The gate's witnesses **drive the gate** ✓ over records built through the
store ✓, and the relocation's drive the **surfaces** ✓ — a witness that
built the state itself could not tell the door from a shortcut ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The gate's behaviour on a rule-verified record was unmeasured | closed — it re-verifies, and a disagreement refuses the report |
| Three items the gap made dead | closed — they are live; the workbench's read path is named as the one exception |
| The refusal's remedy no surface could carry out | closed — the relocation returns a drifted claim to `extracted`, and the report is written again |
| The workbench's read path | still described — named as the exception, and the next batch's card measures it |
| The batch's shard costs | owed to a runner — red until the re-measurement |

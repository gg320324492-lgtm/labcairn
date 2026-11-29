# Batch 30 review — what an older store cannot hold

**Ticket:** the card of 2026-11-28 — say what in the tree's own records a
store at the pilot's revision cannot hold, and what it would cost to close
that.
**Date:** 2026-11-29.
**Tree:** the window's commit merged into the local `main` (`f0a9c002`).
**Status:** local evidence. The batch's shard costs are red until a runner
re-measures them.

## What the window did

The gap between the tree and the pilot's own workspace is **exactly one event
type** ✓ — the abstention ✓ — and **four records cite it for three different
reasons** ✓. Closing it costs **0.22 s and 9.56 MiB** ✓. The pilot's own
workspace was read read-only and **never touched** ✓.

**One number in the previous record was wrong** ✓ — 33 types, not 34 ✓ — and
is corrected ✓. That is the record correcting itself against a measurement
✓, which is the rule the tree works by ✓.

A new witness holds the finding ✓ (`tests/test_older_store_cannot_hold_the_abstention.py` ✓,
mutation-checked ✓), and the integrating session registered it ✓.

## R1. No witness depends on a build artifact the runner does not have

The witness builds its own store ✓ and migrates it ✓ — the pilot's
workspace is not touched ✓ and not read ✓.

## R2. No witness hard-codes one platform's facts

The property is a **revision** ✓ and an **event type** ✓ — neither is a
platform's ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The witness is mutation-checked ✓ — it fails when the property breaks ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

The workspace was read read-only ✓ and no material entered the tree ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The four citing records are named ✓, with the reason each one cites it ✓ — the
difference between a claim nobody reproduces ✓, a person's evidence ✓ and the
tree's own bookkeeping ✓ is the difference the owner is weighing ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The types ✓, the cost ✓ (0.22 s ✓, 9.56 MiB ✓) and the correction ✓ are
all measured ✓ — and the number the previous record got wrong is corrected
rather than carried ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The witness **migrates a store it made** ✓ and asks what it can hold ✓ —
the property is what the migration leaves behind ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| What the tree's records need from a newer store | closed — one event type, four citations, three reasons, and the cost of closing it |
| The previous record's type count was wrong | corrected against the measurement |
| The witness was unregistered | closed here — registered by the class its marker declares |
| The batch's shard costs | owed to a runner — red until the re-measurement |

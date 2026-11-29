# Batch 33 review — what a store a dead writer left is

**Ticket:** the card of 2026-11-28 — make a store that a child left
mid-write openable by the next connection.
**Date:** 2026-11-29.
**Tree:** the window's commit merged into the local `main` (`acd530f5`).
**Status:** local evidence.

## What the window did

The three failures of one class were taken apart and **two of the three were
closed and the third named** ✓:

- The **`disk I/O error`** on `PRAGMA journal_mode=WAL` ✓ — **reproduced and
  closed** ✓. The store's **journal mode is now set at build time** ✓, so no
  connection has to write it to find out ✓, and the **read-only engine no
  longer writes** ✓.
- The **post-kill remedy** now **keeps the `-wal`** ✓, so a store a dead
  writer left is still a store the next connection can open ✓.
- The **failure that did not reproduce here** ✓ is named as such ✓, and the
  **first failure was a wait defect** ✓ — which the deadline sweep had
  already closed ✓ — so it is not this class's ✓.

**Four new witnesses** ✓, each **red under its own mutation** ✓.

## R1. No witness depends on a build artifact the runner does not have

The witnesses build their own stores ✓.

## R2. No witness hard-codes one platform's facts

The rule is about **what a store is left as** ✓, not about a platform's ✓ —
and the failure that did not reproduce is reported as not reproducing ✓ rather
than as a pass ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

Four witnesses ✓, each with its own mutation ✓ — and the **control** is the
store that is left **readable** ✓, which is what the next connection needs ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

No material ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The rule is **stated in the tree** ✓ — what a store a dead writer left is ✓,
and what the next connection may assume ✓ — and the code and the record
say the same thing ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The failure that did not reproduce is reported **as not reproducing** ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The witnesses **kill a writer and open the store afterwards** ✓ — they do not
build the state they report ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The `disk I/O error` on the WAL pragma | closed — the journal mode is set at build time, and the read-only engine does not write |
| The post-kill remedy dropped the `-wal` | closed — the remedy keeps it |
| The failure that did not reproduce here | named as such, not as a pass |
| The first failure was a wait defect | closed by the deadline sweep |
| The new witness was unregistered | closed here — registered by the class its marker declares |
| The batch's shard costs | owed to a runner — red until the re-measurement |

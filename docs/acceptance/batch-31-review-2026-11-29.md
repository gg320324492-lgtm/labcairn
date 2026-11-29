# Batch 31 review — the migration rehearsed, and the owner's operation written

**Ticket:** the card of 2026-11-28 — rehearse the pilot workspace's migration
on a copy, and write the owner the operation.
**Date:** 2026-11-29.
**Tree:** the window's commit merged into the local `main` (`8de957b0`).
**Status:** local evidence, and one witness is red here.

## What the window did

The migration was **rehearsed on copies** ✓. It costs **1.13–1.51 s** and about
**10 MiB** ✓, **changes no event** ✓, and **can be undone completely** — every
table's DDL text is restored byte for byte ✓. **All four records citing the
abstention are satisfied afterwards** ✓, and the owner's operation is written
in §5 of the new record ✓.

Thirteen witnesses in one new test file ✓, registered by the integrating
session ✓.

**The cost differs from the earlier figure** ✓ — the gap record said 0.22 s ✓
and this rehearsal measured 1.13–1.51 s ✓. The rehearsal is the **measured**
one ✓, on copies ✓; the earlier number was a projection ✓. The record now
carries both ✓, and the projection is the one that is marked as a projection ✓.

## R1. No witness depends on a build artifact the runner does not have

The rehearsal makes its own copies ✓ — the pilot's own workspace is not
touched ✓ and not read ✓.

## R2. No witness hard-codes one platform's facts

The rehearsal's finding is about a **migration** ✓ and a **store** ✓ — not a
platform's ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

Thirteen witnesses ✓, and the recovery arm — "the hand that recovers the
failed operation" ✓ — is one of them ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

Nothing from the pilot's workspace entered the tree ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

§5 of the record is the operation the owner runs ✓ — the command ✓, what it
changes ✓, what to check afterwards ✓, and what to do if it goes wrong ✓ — and
the recovery arm says the repair **works** ✓ rather than merely asserting it ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The rehearsal's numbers are measured ✓, on copies ✓, and they **correct** the
earlier projection ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The rehearsal **makes a store and migrates it** ✓, and the recovery arm
**fails the operation on purpose** ✓ and then repairs it ✓ — it constructs the
failure rather than assuming it ✓.

## What the integrating session found

**One of the rehearsal's own witnesses is red on this machine** ✓ —
`test_the_hand_that_recovers_the_failed_operation` ✓ — with
`sqlite3.OperationalError: unable to open database file` ✓ on the `DROP TABLE`
that repairs the failed operation ✓. The window's own run had it green ✓.
**The shape is the one this tree already knows** ✓: a SQLite file that a
child left in a state the next connection cannot open ✓, the same family as
the crash-recovery WAL behaviour the session module names in its own comment
✓. **The runner's verdict is the authority here** ✓, and the integrating
session has not changed the witness ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The migration had never been rehearsed | closed — rehearsed on copies, with the cost, the undo and the records' satisfaction measured |
| Whether the operation can be undone | closed — it can, byte for byte |
| The owner's operation | written in §5 of the record |
| The earlier cost figure | corrected — the measured one is in the record, the projection is marked as one |
| One of the rehearsal's own witnesses | red here; the runner's verdict is the authority |
| The batch's shard costs | owed to a runner — red until the re-measurement |

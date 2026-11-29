# Batch 25 review — three windows that made the tree watch itself

**Ticket:** the three cards of 2026-11-28 — price removing the verify door,
hold the tree's own tools to the type checker, and make the project's temp
conventions and its external-path ledger agree.
**Date:** 2026-11-29.
**Tree:** the three windows' commits merged into the local `main`.
**Status:** local evidence. The batch's shard costs are red until a runner
re-measures them.
**The checklist** is `docs/review-checklist-2026-11-14.md` (R1–R6); R7 is
this batch's own.

## What each window did

- **The door's other side** (`da63d670`). The options table priced what the
  verify door **costs** and what option B would cost; it did not price
  **removing** it. That price is now measured: the removal is **-266 lines
  of `src/`** against the door's **+266**, with **8 witnesses red** and
  **17 documents' pointers** to re-point ✓. The record also found that the
  threat model's correction had been **partial** ✓ — two places still said
  "not verified by it" ✓, and no witness read them ✓ — and that is closed
  ✓.
- **The tools held to the checker** (`ffaea21c`, `0f980b83`). The scope
  grew from `src`, `conftest.py` and `tests` to **every Python file the
  repository ships** ✓ — `scripts/`, `examples/`, `migrations/`, `shell/`
  and `.github/` ✓ — and the scope is now **watched** ✓: a shipped file
  that no scope path names is a finding ✓. Two things the widening found
  are fixed ✓: the shell tests' frozen build output held two copies of one
  module name ✓ — a duplicate module, not a type ✓ — and the blind
  evaluation script reaches the harness package by putting `tests/` on the
  path at runtime ✓, which the checker could not see ✓.
- **The conventions and the ledger** (`f4175728`). The ledger now carries
  a **presence axis** ✓ — 291 entries ✓ — and the fresh-machine gate is
  fixed ✓. **Following `CLAUDE.md` exactly leaves the witness green** ✓ —
  measured, not argued ✓: 10 passed ✓.

## R1. No witness depends on a build artifact the runner does not have

The build output is **excluded** ✓ and the recipe is not ✓ — the tree ships
the recipe ✓. The type-check scope names **paths** ✓, not artefacts ✓.

## R2. No witness hard-codes one platform's facts

The type-check scope is a **list of paths** ✓ — the same on every platform ✓
— and the checker itself is the platform's ✓. The ledger's presence axis is
a **fact about the tree**, read from the disk ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The scope's witness is the guard of the guard ✓: it watches **what the
checker covers** ✓, which is a claim about the checker's own configuration
✓.

**One arm was missing and the integrating session found it.** The witness
scanned the **filesystem** ✓, so it read **another window's worktree** ✓ and
this project's own scratch directory ✓ — neither of which the repository
ships ✓. It now reads the **tracked files** ✓ (`git ls-files` ✓), which is
what the claim is about ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

None of the three windows handled material ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The threat model's two un-watched sentences are closed ✓. The door's
removal price is in the record where the options live ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The door's price is in lines and in counts ✓, measured against this tree ✓.
The shard costs are red until a runner re-measures them ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The type-check scope's witness reads the **configuration** ✓ and the
**shipped files** ✓ — neither is something it constructed ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The door's removal was unpriced | closed — the removal's lines, its red witnesses and the pointers it would move |
| Two threat-model sentences still said "not verified by it" | closed — and a witness now reads them |
| The scripts were outside the checker's scope | closed — the scope covers every shipped file, and the scope is watched |
| The build output broke the checker | closed — excluded, with the reason written |
| The checker could not see the harness package | closed — `mypy_path`, and the script's own return type is no longer `Any` |
| Following `CLAUDE.md` turned a witness red | closed — the ledger's presence axis, and the fresh-machine gate measured green |
| The scope witness read the filesystem rather than the tree | closed — it reads the tracked files |
| The batch's shard costs | owed to a runner — red until the re-measurement |

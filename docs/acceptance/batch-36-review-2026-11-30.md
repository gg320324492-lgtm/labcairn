# Batch 36 review — the records carried across the store's own code

**Ticket:** the card of 2026-11-28 — carry the records across the new code.
**Date:** 2026-11-30.
**Tree:** the window's commit `a361de83`, pushed on `claude/batch-22-cards`.
**Status:** local evidence.

## What the window did

The three record-keeping checks that the new code had outrun are **green** ✓:

- the **anchors** in `docs/THREAT-MODEL.md` and the other records are
  re-pointed at the lines the code now carries ✓ — each one checked against
  the words it quotes ✓;
- **§1.2 names the three missing writes** ✓ — the threat model's write
  enumeration now matches the tree ✓;
- the **external-path ledger** files the paths the records name ✓.

**711 tests pass** ✓, and `ruff` ✓, `ruff format --check` ✓ and
`mypy --strict` ✓ are clean ✓. No CI run was started ✓ and no pull request
was opened ✓ — the integrating session pushes ✓.

## R1. No witness depends on a build artifact the runner does not have

The records are read from the tree ✓ — the ledger is refreshed from the tree
itself ✓.

## R2. No witness hard-codes one platform's facts

The ledger's presence axis ✓ and the anchors ✓ are the same on every
platform ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The witness that the ledger is **well formed** ✓ and the witness that a
**path that is gone is never named bare** ✓ both hold ✓ — a stale path named
without an announcement is still a finding ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

The ledger names paths ✓ and ids ✓ — no material ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The threat model's enumeration **is** the tree's write surface ✓, and the
witness says so ✓ — the two cannot drift apart without a red ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The ledger's entries are refreshed from the tree ✓ and anchored at the
revision they were read at ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The ledger is built by reading the tree ✓, not by being told what to say ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The anchors named lines the code had left | closed — re-pointed, each checked against its words |
| The threat model's write list was short by three | closed — §1.2 names them |
| The ledger did not hold the paths the records name | closed — the ledger was refreshed |
| The rewrite tool's rule derivation is one process per blob | open — a measured performance finding, and the next card |
| The batch's shard costs | owed to a runner — red until the re-measurement |

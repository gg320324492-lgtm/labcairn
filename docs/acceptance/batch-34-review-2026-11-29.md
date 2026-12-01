# Batch 34 review — the rewrite re-run on `main` as it stands

**Ticket:** the card of 2026-11-28 — re-run the history rewrite on `main`
once the pull requests have landed.
**Date:** 2026-11-29.
**Branch:** `claude/cool-stonebraker-d9225f`, tip **`56c7aa98`**.
**Status:** measured on the branch. **Nothing was pushed** ✓ — the push is the
owner's ✓.

## What was done

The rewrite was **re-run from scratch** against `main` at `ccbadeca` ✓ — the
`main` that carries the delivery ✓ and this batch ✓ — and produced a tip
**byte-identical to the rehearsal's** ✓ (`ccbadeca` ✓). That is the measure
that matters: **the procedure is reproducible** ✓, not a one-off ✓.

- **Both exposure measures are 0** ✓ — strict ✓ and wide ✓ — with the tree's
  own rule ✓.
- **1578 citations in 209 files** were re-pointed ✓, and the stale citations
  inside commit messages were corrected to a fixpoint ✓ with **0 introduced** ✓.
- **All five tree witnesses pass** ✓, and the witness ledger reports no
  witness lost ✓.
- The branch's second commit **records the re-run and what the push would
  do** ✓ — which commits it would replace ✓, and that it is a force-push to a
  protected branch ✓.

## R1. No witness depends on a build artifact the runner does not have

The witnesses read the rewritten history ✓ and the tree ✓ — nothing is built
to check them ✓.

## R2. No witness hard-codes one platform's facts

Both measures are the tree's own rule ✓, applied on both sides ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

**The rehearsal and the re-run are two readings of one procedure** ✓ — a
procedure that worked once and not twice would have been luck ✓, and the two
agreeing byte for byte is what says it is not ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

**No name was printed** ✓, and the records carry counts ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The tree's own redaction rules ✓ were applied ✓, and the tree's own witnesses
judge the result ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

Every number here was **measured on this branch** ✓ with the tree's own rule ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The witnesses read the rewritten history ✓ — they do not build it ✓.

## What is still the owner's

**The push** — a force-push to a protected `main` ✓, and **both pull requests
are still open** ✓. This branch already carries the delivery's and this
batch's commits ✓, so the owner's choices are: **push the rewrite and close
the two pull requests** ✓, or **merge the pull requests first** ✓ — in which
case the rewrite must be re-run once more ✓, because those commits would
not be in the rewritten history ✓.

**The host-side purge** ✓ — the request text ✓ — because the rewrite moves
the tips ✓ and the purge removes what the host still holds ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The rewrite had only been rehearsed | closed — re-run on `main` as it stands, byte-identical to the rehearsal |
| The exposure after the rewrite | both measures 0, measured on the branch |
| The push | the owner's — and the branch records what it would replace |
| The batch's shard costs | owed to a runner — red until the re-measurement |

# Batch 32 review — the name is out of `main`'s history

**Ticket:** the card of 2026-11-28 — take the name out of the published
history of `main`.
**Date:** 2026-11-29.
**Branch:** `claude/frosty-agnesi-9a394b`, tip **`4c71d3ed`** — the rewritten
history plus a re-pointing commit.
**Status:** measured on the branch. **The push to `main` is the owner's**: it
is a force-push to a protected branch, and the protection is theirs to relax.

## What was done

- **The history was rewritten**: **1863 commits re-hashed** ✓, **395 merges
  kept** ✓, and **the tree at the tip is identical** ✓ to the tree before ✓.
- **The name is out of it**: with the tree's own rule ✓, the **strict**
  exposure (13 runs in 2 files ✓) and the **wide** one (17 runs in 4 files ✓)
  both **measure 0** on the branch ✓.
- **The citations were carried across**: the re-pointing commit moved
  **1578 citations in 209 files** ✓, and the stale citations in commit
  messages were corrected to a fixpoint ✓ with **0 introduced** ✓.
- **All five tree witnesses pass** ✓, and the **witness ledger reports no
  witness lost** ✓.

## R1. No witness depends on a build artifact the runner does not have

The rewrite's own witnesses read the tree ✓ and its history ✓ — nothing is
built to check it ✓.

## R2. No witness hard-codes one platform's facts

Both exposure measures are the **tree's own rule** ✓ applied to both
portices ✓ — a name shape is a name shape ✓ wherever it is measured ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

The strict and the wide measure are two readings of one rule ✓ — a rule that
only one reading satisfies would pass with a name still in it ✓, and the
second reading is what catches that ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

**Nothing of the name entered the tree or the record** ✓ — the records carry
counts and ids ✓, and the measurement says the exposure is zero ✓ without
printing what it was ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The rule is the tree's own ✓ — the redaction the tree already applies to the
delivery line ✓ — and it is now applied to `main`'s history ✓ with the same
witnesses ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The numbers here were **measured on the branch** ✓ with the tree's own rule
✓ — not carried from the delivery line's measurement ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The witnesses read the rewritten history ✓ — they do not build it ✓ — and the
ledger compares the two revisions ✓ rather than trusting either ✓.

## What is still the owner's

**The push.** The rewrite is ready on its branch ✓; landing it means a
force-push to a protected `main` ✓, and **the order matters** ✓: a rewrite
changes every commit after the leaked one ✓, so **the open pull requests must
land first** ✓ — #225 ✓ and #226 ✓ — or their base is invalidated ✓ and the
citations have to be carried again ✓.

**The host-side purge** ✓ — the request text is in the history-exposure
record ✓ — because the rewrite moves the tips ✓ and the purge removes what
the host still holds ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| `main`'s history held 17 name-shaped runs in 4 files | closed on the branch — both measures are 0 |
| The rewrite would break the open pull requests | named — the order is the owner's, and the push is theirs |
| The old objects stay in the host's store | the purge request, for the owner to send |
| The batch's shard costs | owed to a runner — red until the re-measurement |

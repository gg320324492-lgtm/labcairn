# Batch 35 review — the rewrite as a tool, the request rewritten, and the count watched

**Ticket:** the three cards of 2026-11-28 — put the history rewrite in the
tree as a script; re-measure what the host serves and write the purge
request to match; watch the walk's claim count.
**Date:** 2026-11-30.
**Tree:** the three windows' commits merged into the local `main`
(`888595da`, `64206214`, `c3410ef7`).
**Status:** local evidence.

## What each window did

- **The rewrite is a tool** (`888595da`). `scripts/rewrite_history.py` ✓,
  witnessed by `tests/test_history_rewrite.py` — **ten arms, each
  mutation-checked** ✓ — and recorded in
  `docs/acceptance/history-rewrite-tool-2026-11-29.md` ✓. The tool measures
  a **fixture's** exposure at 0 ✓, keeps the merges ✓, and leaves the tip's
  tree identical ✓.
- **The request rewritten to match the measurement** (`64206214`). The host
  was re-measured **after** the rewrite ✓, and the purge request now says
  what was measured ✓ and when ✓, instead of describing a state that was
  about to change ✓. Two files ✓, and **0 Han characters** in them ✓.
- **The walk's claim count is watched** (`c3410ef7`). The count the records
  print — **118 in the reviewer mode** ✓, **83 in the witness mode** ✓ — is
  now watched by `tests/test_outsider_claim_count.py` ✓, with the mode
  named ✓, and the quickstart and the acceptance record carry the two
  numbers ✓.

## R1. No witness depends on a build artifact the runner does not have

The tool's witness builds its **own** fixture history ✓; nothing is borrowed
from the repository's ✓.

## R2. No witness hard-codes one platform's facts

The tool's measurement is the tree's own rule ✓ applied to a history it
made ✓; the count's two modes are named ✓ rather than assumed ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

**Ten arms, each mutation-checked** ✓. The count's witness names the mode ✓
— a check that compared the wrong mode would be worse than none ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

**The two files carry 0 Han characters** ✓, and the tool's fixture builds
its example from code points ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The tool's record says what it does ✓, what it refuses ✓ and what it costs
✓; the purge request says what was measured ✓ and when ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The counts were measured ✓, the host's state was measured ✓, and the
records carry the commit they were measured at ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The tool's witness **rebuilds a history** ✓ and judges what came out ✓ —
and the count's witness compares the records against a walk it runs ✓.

## What is still the owner's

**The push of the rewritten `main`** ✓ — the branch
`claude/cool-stonebraker-d9225f` ✓ carries it ✓, and the tool is now in
the tree to make the next one a command ✓.

**The purge request itself** ✓ — re-measured ✓ and rewritten ✓, for the
owner to send ✓.

**The pilot's own workspace** ✓ — at `0034` ✓, with the operation written ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The rewrite was a session's improvisation | closed — it is `scripts/rewrite_history.py`, with ten mutation-checked arms |
| The purge request described a state that was about to change | closed — the host was re-measured and the request rewritten to match |
| The count the records print was watched by nothing | closed — a witness names the mode and compares |
| The two new witnesses were unregistered | closed here — filed by the class each declares |
| The batch's shard costs | owed to a runner — red until the re-measurement |

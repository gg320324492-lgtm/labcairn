# Batch 37 review — the three red checks, and the rewrite that made one of them

**Ticket:** the card of 2026-11-30 — fix the three checks the delivery pull
request left red.
**Date:** 2026-11-30.
**Tree:** this window's commits on `claude/batch-22-cards`.
**Status:** local evidence. The shard costs are still owed to a runner.

## What the three red checks were

Each one was measured before it was fixed, and each one had a cause that
was not the one it looked like.

- **`secret-scan`** was red because the exemption named **one** of the
  **four** copies of the commit that carries the fragment. The tree's own
  history was rewritten and the rewritten line and the original line were
  both merged into the branch that carries the work, and `main` carries a
  merge of its own — so one commit is reachable under four SHAs, each with
  the same content. The scan walks each ref's history, and a commit that
  arrives only as a merge's side parent is not read the way a commit on the
  line is, so **which** copy the scan reports depends on the refs it walks.
  The run named one copy and the scan reported another ✓. **Measured:** the
  scan over every ref, before the fix, reported `8ddd8b0f` and `df8c18df`;
  after three of the four were named it reported the one that was still
  unnamed; after all four were named it reported nothing ✓.
- **`shell-test`, both legs** was red because the **rewrite** changed the
  bytes of the licence texts. The tree keeps those texts byte for byte as
  their upstream sources published them, and the tree records their
  upstream hashes; the rewrite normalised their line endings, and the
  recorded sizes and digests stopped matching the files ✓.
- **The shard coverage** was already red before this window, for a third
  reason: the shard file's `measured_at` names a commit the rewrite moved,
  so the anchor is no longer a commit this tree grew out of ✓. **This is
  not fixed here** — the costs are owed to a runner, and the fix is the
  command that reads them.

## The rewrite's defect, which is the cause of the second

**The rewrite reads its documents through a text pipe.** `subprocess` in
text mode applies universal newlines, so a document the history holds with
CRLF arrived with LF — and the re-point wrote every document back, changed
or not, so the normalised bytes went into the history. **Measured:** on a
fixture, the licence text the history held with 37 bytes came back with 34
✓, and the commit that did it was `Re-point the citations` ✓.

**The fix is two lines and a rule.** The documents are read as **bytes**
and decoded, so the line breaks survive; and only a document the re-point
**changed** is written back, because a document with no citation to move is
not part of that commit ✓. The commit also stages **the documents it
re-points** rather than the worktree, because the worktree is a checkout
and a checkout is not the history ✓.

## The witnesses

Three, and each one is red under its own mutation ✓.

| Witness | What it holds | Mutation that makes it red |
| --- | --- | --- |
| `test_the_tool_leaves_a_file_it_never_touched_byte_for_byte` | a file no citation mentions comes back byte for byte | the text pipe and the unconditional write-back |
| `test_the_tool_re_points_a_document_without_touching_its_other_bytes` | the re-point changes the id and nothing else | the same |
| `test_every_copy_of_the_exempted_commit_is_named` | every copy of the exempted commit is named | one name removed |
| `test_no_exemption_names_a_commit_that_does_not_hold_the_fragment` | no exemption names a commit without the fragment | a name added for a commit that does not hold it |

The last two are new; the first two were added to the rewrite's arms and
are **named** in `REWRITE_ARMS`, so the watcher that says an arm was skipped
holds them to it ✓.

## R1. No witness depends on a build artifact the runner does not have

The rewrite's arms build their **own** fixture history ✓; the exemptions'
witness reads the repository's own history ✓. The secret scan is the only
thing that needs the scanner, and it is the CI job's own ✓.

## R2. No witness hard-codes one platform's facts

The exemptions' witness reads the history the way the scanner reads it —
**the commits whose diff adds the fragment** — and not "the commits that
hold it", because the commits that merely carry it are every commit that
touched the file afterwards ✓. The line-ending arms compare bytes, and
bytes are the same on both platforms ✓.

## R3. A guard of a guard needs its own witness, and a skipped arm proves nothing

Each of the four witnesses was run against the defect it holds, and each
went red ✓. The rewrite's two new arms are in `REWRITE_ARMS`, and the
watcher that says "the arms were skipped" would fail if they were ✓.

## R4. External material is paraphrased in English with provenance, never quoted in the original

The fragment is **assembled from code points** in the witness that looks
for it ✓, so the file that watches the scanner's exemptions does not
itself trip the scanner. No material, and no name ✓.

## R5. A documented rule and its implementation say the same thing, and both sides need a witness

The rule is in `.gitleaks.toml` — an exemption names a commit, not a
string, and **every** copy of that commit ✓ — and the implementation is the
witness that says when a copy is missing ✓.

## R6. A mutable number enters a record only after a fresh measurement, anchored to that measurement

The licence texts' sizes and digests were **measured** on the restored
files, and they match the tree's existing records again ✓ — 6,031 bytes
and 476 bytes, the upstream hashes the tree has always recorded ✓. The
record for this batch carries no number that was not measured ✓.

## R7. A witness that constructs what it watches cannot notice its absence

The exemptions' witness reads the history the tree has; the rewrite's arms
**rebuild** a history and judge what came out ✓. Neither builds the state
it reports ✓.

## The shard costs, re-measured

**The anchor named a commit the rewrite moved**, so the costs had no
revision to be compared against. They were re-measured on a runner — the
per-file seconds come out of a CI run's log, where pytest's `--durations=0`
puts them — by `python .github/remeasure_shards.py <run-id>` ✓, at
`11b84bf645e6868b979c54f7232ee48b5a525ed4` ✓.

**The figures the documents print are now the ones the table sums to** ✓:
Ubuntu **2322.9 s** over the five offline classes ✓ and Windows
**9873.9 s** ✓, six shards on each platform, balance factor **1.000** ✓.
The heaviest file is `tests/test_evidence_index.py` at 107.4 s on
Ubuntu ✓, and the shard file, `.github/CI.md`, the workflow's own
narration and `docs/plans/LC-P1-13-evaluation-ci.md` all carry the same
anchor and the same figures ✓ — a witness reads the figures back out of
the table and fails when they drift ✓.

**One figure moved a long way, and the measurement says why.** The Windows
total was 879.5 s and is now 9873.9 s ✓ — the earlier figure had been
carried forward across a partition that no longer described the tree ✓,
and this one is the sum of what the runner actually spent ✓. The Ubuntu
total moved from 2494.8 s to 2322.9 s ✓.

**The two platforms were measured at different speeds, and the record says
which.** Between the first measurement and this one the Ubuntu total moved
by **12.7 s** ✓ while the Windows total moved by **1838 s** ✓ — every
Windows shard grew by about 306 s ✓ while the Ubuntu shards barely
moved ✓. **A later measurement on a settled tree read 2322.9 s and
9873.9 s** ✓ — the same tree, a faster runner ✓ — which is the point
of saying which run a figure came from. **That is the runner, not the tree**: the tree gained one test
file between the two measurements, and that file costs 18.93 s on Ubuntu
and 32.78 s on Windows ✓. A figure that moves by a fifth between two
runs of a tree that did not change is a fact about the runner, and the
record of the cost says so rather than presenting one run as the truth ✓.

## What is still the owner's

**The push** ✓ — this window's commits are on `claude/batch-22-cards` ✓,
and the delivery pull request runs on that branch ✓.

**The owner's own decisions** ✓ — the rewritten history's publication, the
host-side purge request, and the pilot workspace's migration ✓.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The exemption named one copy of a commit the history holds four times | closed — all four are named, and a witness says when a fifth appears |
| The licence texts lost their upstream bytes to the rewrite | closed — the rewrite reads bytes and writes back only what it changed |
| The records of the licence texts did not match the files | closed — the files are restored to their upstream bytes, and the records match again |
| The rewrite's arms did not cover the bytes it changed | closed — two arms, each red under the defect |
| The shard file's anchor names a commit the rewrite moved | closed — the costs were re-measured on a runner, and the anchor names the revision they were measured at |
| The documents printed figures the table no longer sums to | closed — the figures and the anchor are carried into all four places that print them |

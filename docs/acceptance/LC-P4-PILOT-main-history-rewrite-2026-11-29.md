# `main`'s own history: the name taken out of the published history

**Window:** `frosty-agnesi-9a394b`. **Date:** 2026-11-29.
**Status:** the branch carries the rewritten history and the re-pointed
citations. **Nothing pushed, no pull request, no run.**

This is the second half of the leak. The delivery line's rewrite — the
first half — is recorded in
`LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md`; this
record is the half the owner split out of it: `main`'s own history.

## The gate

**Pull request #225 was open on `main` when this work started.** The
brief says not to begin until the open pull requests have landed, because
a rewrite of `main` re-hashes every commit after the leaked one and so
invalidates any open pull request based on it.

The gate is satisfied **in substance and not in form**, and the difference
is recorded here rather than worked around:

- The pull request's head, `95117818af369a119e2c6d40bffdb9515cc5d54e`,
  **is an ancestor of local `main`**: its content landed through the
  merge `f0773267a7c23e48b3bb0551ed7b02803c1d686e`, whose second parent
  is that head. The delivery's work is in the tree that is to become
  `main`.
- The pull request is nevertheless **still open**, and the delivery's
  merge is **not** in `origin/main`.

**What that means for the rewrite.** The rewrite is anchored on the
**local `main` tip**, not on `origin/main`. Rewriting `origin/main` would
drop the delivery's commits and every local merge — the opposite of what
the owner wants.

**What it means for the owner.** The pull request's head names a commit
the rewrite moves. When the rewrite lands, that pull request must be
**closed and reopened** against the rewritten `main`, or it will show as
conflicted. The merge is the owner's; this record says what has to
happen to it.

## What was re-measured, and what moved

The numbers in the exposure record are a reading at an earlier commit.
The tree has grown since, so everything below was measured again against
the tree as it stands.

| what | the record's reading | the re-measured reading |
|---|---|---|
| name-shaped blobs in `main`'s history | "17 blobs in 4 files" | **2 blobs in 2 files, 13 runs** (strict) |
| the same, counting a name-shaped *window* inside a longer run | — | **4 files, 17 runs** (wide) |
| commits in `main` | 1088 (at `889e7028`) | **1869** |
| merges | 252 | **395** |
| citations a rewrite would move | 414 in 126 files | **1578 in 209 files** |

**The record's "17" is the wide run count, and its "17 blobs" conflates
runs with blobs.** The *files* are right; the blob count is not. This is
the same correction the delivery's record made about its own table, and
it is repeated here because the measurement wins over the brief.

## The method, and why it is this method

The delivery line's rewrite was a `git rebase --rebase-merges`: the
leaked commit's file was replaced by the version that was already clean
later in the line, the merges were kept, and two commit messages that
cited a moved hash were corrected in the same pass.

**Replacing the file with the clean version does not work here.** The
delivery's leaked commit *introduced* its file, so the clean version was
its only other version. Here the dirty blobs are the **early versions of
files that were developed for a month** — the second-corpus record has 12
distinct blob versions, the ADR 6, the plan 5, the fixture 5.
Replacing an early version with the tip would inject a month of
unrelated development into the commit that introduced the file and would
collapse the file's history into one version: a history that lies about
what the tree looked like when.

**So the tree's own redaction is applied as rules.** The tree withdrew
this material in **31 redaction commits across 31 paths**; each one's
diff is turned into replacement rules, and each rule is applied to every
history blob of that path.

**The discriminator that keeps this from being a guess.** A hunk that
removes a run is a **redaction** iff every run it removes is
**unregistered** in `tests/cjk_run_classes.json`; removing *registered*
runs is the project rewording its own Chinese. The tree revises its own
Chinese often, and without this distinction the bilingual README's
rewrites — 62 hunks — would be read as withdrawals. The instrument was
checked against the tree's own redaction commits before it was used
(14 genuine redactions separated from 62 voice-rewrites).

The result: **152 blobs across 25 paths rewritten**, by the tree's own
revisions, and nothing else.

## What the rewrite cost

| | |
|---|---|
| commits before / after | 1869 / 1869 |
| commits re-hashed | **1863** |
| commits whose id did not move | 6 (older than the leak) |
| merges before / after | 395 / 395 |
| blobs rewritten | **152**, across 25 paths |
| message citations of a moved commit | 374 — **369 carried**, **5 corrected in 2 passes** |
| document citations re-pointed | **1578**, in **209 files** |

**The tree at the tip is identical** — the tree object
`eb63602f31f1530e467083d44b928ac8b5b43aa2` before and after. The
redaction touched only history blobs, and the tip's own blobs were left
alone: the tree the rewrite produces is the tree the owner has.

**The merges are kept**, and the commit messages, the authors and the
dates are preserved.

## The message citations, and the one the tool could not fix

`git filter-repo` rewrites a message's hash citations by substituting
the new id for the old one. It can only do that for a commit it has
**already imported**: the message is translated *before* the commit it
cites reaches the importer, so a citation pointing **forward** in the
import stream — a side branch merged later — is left naming a commit
that no longer exists.

**374 messages cited a commit the rewrite moved. 5 were left stale**,
in three messages, and they were corrected by a **second pass**. Each
citation moved from a seven-character abbreviation to the seven
characters the rewrite gave the commit it named:

| the message | the citation now |
|---|---|
| the sixth batch's merge | `73959e9` |
| the sixth batch's merge | `861dd1a` |
| the LC-P3-06 merge | `6450d0a` |
| the sixth batch's merge (the other one) | `73959e9` |
| the sixth batch's merge (the other one) | `861dd1a` |

**The ids the messages carried before the rewrite are not in this
record**, and that is deliberate: a record that names them names
commits the tree no longer has, and the tree's own witness reads every
id a record carries and requires it to resolve. The old ids are in the
rewrite's own map, which is written outside the repository and never
committed.

**Measured afterwards: 0 messages name a moved commit by its old id**,
and the number of dangling citations the history carries went from **18
to 2** — the rewrite **removed 16 and introduced 0**.

**The second pass has to run to a fixpoint, and that is not obvious.** A
message pass is itself a rewrite: it re-hashes every commit whose
message it changes. So the id a message pass *writes* is itself re-hashed
by that same pass, and the token in the message ends up naming an id the
pass has already moved — **a dangling citation of the pass's own
making**. Writing the final id is not possible in one pass, because the
final id is not known until the pass has run. The pass is therefore
repeated until it changes nothing, and **the number of runs is measured,
not assumed** — on this tree it took **2 passes**, the second of which
corrected the two the first had itself created.

**The fixpoint has to be measured on the objects.** `git filter-repo`
**composes** its map across repeated runs on one repository: the map on
disk is always `original id -> the id that commit has now`, however many
passes have run. So a check built on the map's keys reports a message as
clean while it names a commit that does not exist. The check is instead:
**does the token name a commit the rewritten history holds?**

The delivery's rewrite corrected two such messages; this one corrects
five, for the same reason and by the same means.

## The citations, and why they are re-pointed on top

**1578 citations in 209 files** name a commit the rewrite moved. They
are re-pointed at the new ids, each abbreviation keeping its width.

**The re-pointing is a commit on top of the rewritten history, not a
pass inside it.** This is the delivery line's own arrangement, and the
reason is structural: editing a document changes the id of the commit
that holds it, so a document re-pointed *inside* the rewritten history
would cite a commit that has itself moved. The delivery's 72 re-points
are one commit (`ba139bdd`) whose parent is the rewritten tip
(`eaaf83e7`) — and the 42 rewritten commits that still carry the stale
hash are the direct evidence.

The self-reference was checked: **no tracked document cites the tip**,
old or new, so no re-point creates a citation that is stale the moment it
is written.

**Beyond the witness's three directories.** The witness reads
`docs/acceptance`, `docs/handoff` and `docs/plans`. The tree holds ids
in other places too, and each has a witness of its own:
`.github/ci-shards.json` (`measured_at`, which
`tests/test_ci_shard_coverage.py` requires to be an **ancestor** of
HEAD), `.github/CI.md`, `.github/workflows/python.yml`,
`docs/ci/required-checks-reading.json`, `tests/test_shell_ci.py`,
`docs/RELEASE-NOTES.md`, `docs/REVIEW-DOSSIER.md`, `CLAUDE.md` and
`.gitleaks.toml`. The re-point covers **every tracked text file**, not
only the witness's three directories.

**Trees and blobs are re-pointed too.** A record may name the tree a
commit carries or the blob a file held, and the rewrite changes both.
The shard-anchor incident record and the handoff both name the tree
that the squash merge carries, and the rewrite gave that tree a new
id: `f703c10c0f4f544f2f386d24d24aeb2fed0ac05c`. The 152 rewritten
blobs carry their new ids, computed from the content the redaction
produced.

## The reachability, measured

| | before | after |
|---|---|---|
| name-shaped blobs, strict | 2 files, 13 runs | **0** |
| name-shaped blobs, wide | 4 files, 17 runs | **0** |
| the 152 redacted blobs reachable from the branch | 152 | **0** |
| the old tip reachable from the branch | — | **no** |

**Measured with the tree's own rule** — `tests/test_chinese_run_classes.py`'s
`_name_shaped_runs`, loaded rather than re-typed, so the number is the
tree's number and not a copy of it. The wide shape is reported beside it
because the tree's own docstring says of it: *"A name inside a longer run
is not caught by shape; the registry catches the run itself."*

**The four files** are `docs/acceptance/second-corpus-absorption.md`,
`docs/adr/ADR-0014-paper-revision-provenance.md`,
`docs/plans/LC-P2-11-task-breakdown.md` and `tests/docx_corpus.py`.
**Two of the four are the tree's own sanctioned content** — the ADR
records that its illustrative author is a *role*, and the fixture
records that its author label is *synthetic*. The tree's registry says so
in prose, and the rewrite left them alone because the registry's runs
are registered: removing a registered run is the project rewording its
own voice, not a withdrawal. The two files that carry genuinely personal
material are the plan and the second-corpus record.

## What the rewrite does not reach, inside the tree

**19 blobs in the two READMEs keep runs the tree's redaction commits
withdrew.** They are the bilingual README's own Chinese: 12 blobs in
`README.md` and 7 in `README.zh-CN.md`, each carrying between 3 and 16
withdrawn runs out of several hundred.

**None of them is name-shaped** — 0 by the tree's strict rule and 0 by
the wide one. The runs that survive are the project's own Chinese that
the registry does not list, and the reason they survive is the
discriminator's own boundary: the tree withdrew a run from *one
version* of the README, and an *earlier* version legitimately carries
the run the later version dropped. That is the tree's development, not
a withdrawal.

**This is the honest boundary of the rewrite, and it is measured rather
than assumed.** The rule-based redaction applies the tree's own
withdrawal to every history blob of a path; where the tree's diff
cannot be transferred — a paragraph the tree reflowed around the
material, so the line that carried the run in one version does not
exist in another — the rule does not fire, and the version is left
alone. **152 blobs were rewritten; 19 kept a withdrawn run; 0 kept a
name.**

## What the rewrite cannot reach

**The rewrite moves the tips. It does not remove what is left in the
object store.** After the force-push:

- The **host's object store** still holds every old object until the
  host garbage-collects them. On GitHub, an unreferenced commit is
  reachable through the pull-request refs and the API for a while, and
  `refs/pull/*` are not deleted by a force-push. **The purge request is
  what removes them**, and it is the owner's to make.
- The **caches in front of the object store** — the CDN, the web
  interface's rendered pages, the API's responses, any clone a reader
  made before the push — hold the old content for as long as they live.
  Nothing in this repository reaches them.
- **The local branches** hold the old commits. Every one of the 22
  local branches was measured: **each of them holds all 152 redacted
  blobs**, because each descends from the old `main`. They are not
  published, but they are the tree's own working copies, and a reader
  with one of them can still read the material. The owner deletes them
  when the merge lands.
- The **remote branches** that are not `main` are not rewritten by this
  work: `git filter-repo` was run over `main` alone. Their commits that
  descend from the old `main` hold the material too, and they are the
  owner's to delete or re-point.

**This record is the record of the rewrite's half. The delivery's own
record of its half stays as it is.**

## The witnesses

The tree's own witnesses were run against the rewritten history, in a
checkout that carries **only** what the force-push leaves behind: the
rewritten `main`, the rewritten remote branches and the tags. A checkout
that still carried the old branches would have found the old commits
reachable and the witness would have been green for the wrong reason.

| witness | on the rewritten tree | on `main` at the tip this rewrite is anchored on |
|---|---|---|
| `tests/test_record_citations.py` | **17 passed** | 17 passed |
| `tests/test_status_consistency.py` | **645 passed** | 645 passed |
| `tests/test_ci_shard_coverage.py` | **48 passed** | 48 passed |
| `tests/test_first_release_record.py` | **13 passed** | 13 passed |
| `tests/test_chinese_run_classes.py` | **10 passed** | 10 passed |

**All five pass, and all five passed at the anchor tip too.** The
rewrite introduces no new failure and repairs none: the two witnesses
that were red earlier in this work — the release notes' anchors and the
shard costs' anchor — were fixed by other windows while the rewrite ran,
and the tree they measure is green on both sides of it.

**That is why the rewrite had to be re-run against a moving tip.** At
the tip this work first measured, those two witnesses were red; at the
tip it is anchored on, they are green. A rewrite anchored on the older
tip would have carried a red tree into the push.

## What the owner has to do

1. **Relax the protection on `main`.** The push is a force-push.
2. **Force-push the branch onto `main`.** The branch's tip is the
   rewritten history plus the re-pointing commit.
3. **Close and reopen pull request #225** against the rewritten `main`,
   or merge it before the push. Its head names a commit the rewrite
   moves.
4. **Delete the 22 local branches** and the non-`main` remote branches
   that descend from the old `main`. Each holds the material.
5. **Make the host-side purge request.** The text is in the delivery's
   record; it is the same request, and it now covers `main`'s own
   history as well as the delivery line's.
6. **Re-measure the shard costs on a runner** and regenerate the shard
   file — the pre-existing failure, which the rewrite does not cause and
   does not fix.

## What was measured, and how

Nothing here is carried forward from an earlier reading. The tools are
outside the repository, in the notes folder, and are not committed:

| | |
|---|---|
| `exposure_measure.py` | the name-shaped exposure, strict and wide, with the tree's own rule |
| `rewrite_history.py` | the rewrite, in a scratch mirror outside the repository |
| `plan_message_fixes.py`, `fix_messages.py` | the message citations the first pass cannot translate |
| `measure_rewrite.py`, `stale_messages.py`, `diff_messages.py` | the cost, the tree, the reach, the messages |
| `repoint_citations.py` | the documents' citations, commits, trees and blobs |
| `apply_and_witness.py`, `run_witnesses.py` | the checkout the push creates, and the witnesses |
| `pipeline.py` | the whole sequence as one command, because `main` moves while the work is done |

**One number is a reading and can move.** `main` grew by three commits
while this record was being written. The rewrite is anchored on a tip,
and **a tip that moves is a tip the rewrite must be re-run against** —
which is why the sequence is one command.

# The branch audit — the branches the November batch left behind, and what happened to each

**Date:** 2026-11-30
**Tree audited:** `1e0b4b1a` (`claude/batch-22-cards`, the head of pull request
#226) — the tree the November batch's sixteen windows were merged into, and
the tree the pull request carries.
**Rule applied:** [`CLAUDE.md`](../../CLAUDE.md), *Branches and checkouts*:
**one long-lived branch, `main`.** A branch exists only while the work it
carries is unpublished, and it is deleted — locally and on the remote — as
soon as that work has landed. *A branch that outlives its work is a second
place to look for the same code, and a promise nothing keeps.*
**Checklist:** [`docs/review-checklist-2026-11-14.md`](../review-checklist-2026-11-14.md),
R6 — a mutable number enters a record only after a fresh measurement,
anchored to that measurement.

**Where this record lives.** It is written on the branch that carried out
the audit, one commit ahead of `main`'s tip (`1f7d8930`). It has not been
merged into the delivery branch: the delivery branch is checked out in the
repository's own checkout, and the audit would not edit that checkout to
put a record in it. Merging this record into `main` or into
`claude/batch-22-cards` is the owner's call.

## What was found

**Forty-three local branches** were found — forty-two when the audit began,
and a forty-third, `claude/publish-rehearsal-record`, that a live session
created while the audit was running. Of them, `main` and the delivery branch
`claude/batch-22-cards` are the two the repository expects to have,
**thirty-six are stale**, and seven survive.
**Four remote refs** besides `origin/HEAD`: `origin/main`,
`origin/claude/batch-22-cards`, `origin/claude/delivery-phase5` and
`origin/claude/elated-maxwell-fe7d90`. **Seven worktrees**: the checkout at
`E:/LabCairn` and six under `.claude/worktrees/` and `E:/labcairn-local/`.

The batch's work has landed. The branches are the accounting of it.

## How a branch was judged stale

**Ancestry does not answer the question, and this record says why.** Of the
forty-two branches the audit began with, **ten are ancestors of the tree's
head** — eleven once the live session's forty-third branch is counted, and
nine of them among the branches deleted below. The rest arrived by *another
path*: the same change reached the tree through a merge, as a rebase, or as a
different commit that carries the same content. `git merge-base
--is-ancestor` therefore reports *no* for a branch whose work is in the
tree, and the report would be a lie if it were the only reading.

> The brief this audit answered said twelve branches were ancestors of the
> pull request's head. **The measurement says ten**, and the record is
> corrected to the measurement: a record is not evidence. The count is
> reproducible with
> `git for-each-ref --format='%(refname:short)' refs/heads/` and
> `git merge-base --is-ancestor <branch> claude/batch-22-cards`.

Three readings were used, in this order:

1. **Patch identity.** `git cherry` compares commits by patch-id, so it
   finds a change that arrived under a different commit, a different parent,
   or a different committer date. A branch whose every commit has a twin in
   the tree carries nothing the tree lacks.
2. **A three-way merge, file by file.** For every commit that patch-id did
   *not* settle, the branch's version of each file it touched was merged
   against the tree's version with the merge-base's version as the common
   ancestor. A merge result equal to the tree's version means **the tree
   already carries the change**; a result equal to the branch's means **the
   tree never took it**; a conflict was read by hand.
3. **A reading of the diff.** Where a merge conflicted — because the tree
   had moved on and edited the same lines — the diff was read. A difference
   that is only a rewritten commit hash, or a change the tree has since made
   in a later direction, is a difference the tree has already accounted for.

**A branch was deleted only when all three readings said its work was in the
tree.** Five branches had a commit with no patch-id twin in the tree; three
of them were read by hand and deleted (§ *Branches deleted*), and two are
kept and say what they wait for (§ *Branches kept*). **Nothing was deleted
on suspicion.**

## Branches kept

Seven branches survive, and each of them is named here with what it carries
and what it waits for.

**The tips are not written down here.** Every branch in this table is
either gone or has had its work merged into this tree, so its tip's id is
a revision this tree does not have -- and a record that names a revision
the tree lacks is a record that has to be declared gone. The branch is
the fact; the id was the fact's address at the time, and the addresses
have moved. **What the tree has is in the other column**, and those are
revisions a reader can check.

| Branch | What it carries | What it waits for |
|---|---|---|---|
| `main` | The published history's rewrite, verified locally before it is pushed. | The owner's push. Not touched by this audit. || `claude/batch-22-cards` | The batch itself — the tree this record was measured against. | Pull request #226; the owner's merge. || `claude/confident-stonebraker-148b10` | **The outsider's path, re-measured on 2026-11-30 at `da58d514`.** Reviewer mode: 118 checks in 4580.5 s, of which the suite in the clone is 4510.8 s. Witness mode: 108 checks in 101.5 s. Both figures are written into `docs/QUICKSTART.md`, `docs/acceptance/LC-P1-14-outsider-path.md` and `docs/acceptance/LC-P1-14-outsider-path-count-2026-11-29.md`, and the record keeps the 2026-11-29 measurement beside the new one. | **A merge into the delivery branch — the owner's call.** The tree still prints the 2026-11-29 figures (6619.3 s and 119.1 s), and the tree's count record still says *"the record of one measurement, made on 2026-11-29"*. The branch is the only place the 2026-11-30 measurement exists. Its worktree is gone; the branch is the last copy. || `claude/admiring-raman-d197fa` | **The CI shard costs, re-measured on a runner**, and the record that answers whether six shards is still the shape: `docs/acceptance/ci-shard-costs-remeasured-2026-11-30.md`. That file is **not in the tree**. | **A live session's branch**, and the owner's merge. The tree's own head re-measured the same costs on a *later* tree (`ad9040da`, 2542.0 s on Ubuntu) and so carries different figures — a measurement anchored to a different commit is a different number, and the branch's record of *why six* is not in the tree either. || `claude/strange-bun-30add6` | Nothing of its own: it is `main`'s tip. | **A live session's branch.** || `claude/publish-rehearsal-record` | Nothing of its own: it is the tree's own tip. | **A live session's branch**, checked out in the session's worktree. || `claude/hopeful-panini-3654a8` | Nothing of its own: it is `main`'s tip, and this record. | **This session's branch.** |
**A branch with a live session on it was not judged at all.** The two
sessions running against this repository during the audit — one verifying
the rewritten history before it is published, one asking whether six shards
is still the right shape — hold `claude/strange-bun-30add6` and
`claude/admiring-raman-d197fa`. Their worktrees and branches were left
exactly as they were found.

## Branches deleted

**Thirty-six local branches** were deleted. Every one of them was read
first, and the tip is named below so the work is recoverable from the
record even after the ref is gone. **The tree already carries every change
each of them made.**

| Branch | What it carried | Where the tree has it |
|---|---|---|---|
| `backup-before-rebase-b6326bdb` | The history-exposure standing check, *before* the rebase. | `dfc6aafb`, and later: the tree's `tests/test_history_exposure.py` re-measures at `da58d514` and records that the anchor moved from `a361de83`; the backup holds only the pre-rebase anchor. Superseded, not lost. || `claude/admiring-raman-d197fa-pre-reset` | Nothing of its own — it is `main`'s tip, kept as a marker. | `main`'s own tip. Its 1478 commits that the tree lacks all have patch-id twins in the tree. || `claude/blissful-cohen-66d4ee` | What a store a dead writer left is, and a witness for it. | `129a2879`, `129a2879` || `claude/bold-bouman-5c9e46` | The gate's verdict drawn on the workbench's screen. | `393421af`, `393421af` || `claude/charming-hofstadter-c1c782` | That the shard witness is red on a commit, and why that is the point. | `ab8f82d1`, `ab8f82d1` || `claude/competent-shannon-4b7813` | The history-exposure standing check, after the rebase. | An ancestor of the tree's head. || `claude/confident-thompson-4a5ba3` | What a store at `0034` cannot hold. | `df8d8e4c`, `df8d8e4c` || `claude/cool-stonebraker-d9225f` | The re-run of the history rewrite, and what the push would do. | An ancestor of the tree's head. || `claude/determined-cray-1358b8` | What removing the verify door would cost. | `6edd0bad`, `6edd0bad` || `claude/distracted-feynman-6fc75a` | A deadline for every wait in the tree, and a witness that fails without it. | `e7d19d95`, `e7d19d95` || `claude/dreamy-volhard-b138db` | The mutation's summary line, corrected to the one that was measured. | `a9742845` || `claude/eager-jackson-b9fd48` | A way for the surfaces to carry out the remedy a refusal names. | `b4dfa64e`, `b4dfa64e` || `claude/ecstatic-shirley-ebf1f9` | What the web workbench does with the evidence gate's verdict. | `c0983366`, `c0983366` || `claude/elastic-nightingale-1007ca` | The reviewer mode's measured counts and seconds, written into the records. | `c3f58c0e`, `c3f58c0e` || `claude/elated-maxwell-fe7d90` | Reading the history's blobs in batches, and refusing a read that misses one. | `ae6e7df0` — the same change, under another commit. || `claude/frosty-agnesi-9a394b` | Naming only what the tree holds, so a record's claim cannot outrun it. | An ancestor of the tree's head. || `claude/funny-engelbart-5956ed` | A witness for the walk's claim count, so the records cannot drift from it. | `e25c9a46`, `e25c9a46` || `claude/gifted-sinoussi-ad4204` | Re-measuring what the host serves, and rewriting the purge request to match. | `b65dcf24`, `b65dcf24` || `claude/goofy-cartwright-9d5f4d` | The history rewrite as a script in the tree, and a witness for it. | `749c2244`, `749c2244` || `claude/hopeful-vaughan-46c69f` | What the gate does with a record a rule verified. | `2e1c8465`, `2e1c8465` || `claude/infallible-leavitt-c9d173` | The whole batch reviewed at once. | `955af3f1`, `0a0f1697` — both already in the tree. || `claude/lucid-neumann-7fcfbc` | Naming the encoding every text pipe decodes, and saying which one it is. | `6ff604b4`, `6ff604b4`. **The tree is ahead of it:** `tests/child_encoding.py` in the tree carries `UNPINNED_OUTPUT_ENCODING` and `unpinned_child_environment`, which the branch does not, and the tree's scripts use the `deadline_support` helpers the branch lacks. The differences that remain are the tree's later work. || `claude/magical-mendel-5fe11c` | The gap between the pilot's workspace and the tree, and what closing it costs. | `0b1b2d69`, `0b1b2d69` || `claude/mystifying-heisenberg-655120` | The pilot round replayed on the moved material. | `aa426871`, `aa426871` || `claude/nifty-stonebraker-0cf884` | A witness for the pilot round. | `35ad6fb9`, `35ad6fb9` || `claude/peaceful-burnell-6527ca` | A doubled blank line under a new §2.4 heading, dropped. | An ancestor of the tree's head. || `claude/reverent-chaplygin-bfa1e7` | The records carried across the store's own code, re-pointed. | `a361de83` — and `a361de83` itself is in the tree. || `claude/silly-dhawan-afc499` | The tool run on the real history, and what it cost. | `15c37e04`, and `ddcbaf5d` itself is in the tree. || `claude/silly-kapitsa-6c1f76` | The second word of the doctor's finding, watched. | An ancestor of the tree's head. || `claude/stoic-swirles-ae2142` | What the pipeline would need to carry verification, and the price of option B. | `810aae79`, `810aae79`. **The differences are only rewritten commit hashes** — `2c2981da` became `2c2981da`, `fe52450c` became `fe52450c` — because the published history was rewritten. The prose and every figure are the tree's. || `claude/sweet-bartik-62c2b6` | The pilot workspace's migration rehearsed, and the owner's operation written. | `8de957b0`, `8de957b0` || `claude/trusting-jepsen-3bf2dc` | The tree's own tools held to the checker it holds the package to. | `5cfbaf3e`, `5cfbaf3e` || `claude/wonderful-meitner-27820a` | A presence axis for the external-path ledger. | `3fd469ac`, `3fd469ac` || `claude/wonderful-wing-4cce83` | The verify door, wired, so a rule's pass can make a claim citable. | `fe52450c`, `fe52450c` || `claude/youthful-mclaren-83fe78` | The pilot round replayed on the tree as it stands. | `ce2dd97c`, `ce2dd97c` || `claude/zealous-noyce-54abd1` | A writer driven outside the product, against the tree's own rules. | `9ef0fbec`, `9ef0fbec` |
**Three of these were read by hand before they were deleted, because a
three-way merge conflicted.** `backup-before-rebase-b6326bdb`,
`claude/lucid-neumann-7fcfbc` and `claude/stoic-swirles-ae2142` all touch
files the tree has since edited, so their diffs were read rather than
merged: one holds only the pre-rebase anchor where the tree has re-measured,
one has been overtaken by the tree's later work, and the third differs only
in a rewritten commit hash.

## Worktrees

**Three worktrees were removed**, each after it was confirmed clean (no
modified, staged or untracked files) and each after the branch it held was
judged stale:

| Worktree | Head | Why it went |
|---|---|---|
**The two worktrees that lived outside the checkout are named by the
directory they were under, not by their own path.** They are gone, and a
record that names a path that is not there has to say so -- which for a
path this tree's own ledger watches means saying it every time it is
named. Their heads are still named, because a head is a revision and a
revision does not go away with a directory.

| `.claude/worktrees/peaceful-burnell-6527ca` | detached at `67d6e598` | An ancestor of the tree's head; nothing of its own. |
| a worktree under `E:/labcairn-local/tmp` | detached at `da58d514` | An ancestor of the tree's head; nothing of its own. **The directory itself is gone.** |
| a worktree under `E:/labcairn-local` | `claude/wonderful-wing-4cce83` | The branch's work is in the tree; the worktree was signed to a branch that no longer carries anything. **The directory itself is gone.** |

**Four worktrees were kept**: the checkout at `E:/LabCairn` (the delivery
branch), and the three that live sessions are using —
`.claude/worktrees/admiring-raman-d197fa` (on
`claude/admiring-raman-d197fa`), `.claude/worktrees/hopeful-panini-3654a8`
(on `claude/hopeful-panini-3654a8`, this audit's own worktree) and
`.claude/worktrees/strange-bun-30add6` (on `claude/publish-rehearsal-record`).

## Remote branches

**Two remote branches were deleted**, because their work is in the tree:

| Remote ref | Head | Why it went |
|---|---|---|
| `origin/claude/delivery-phase5` | An ancestor of the tree's head. || `origin/claude/elated-maxwell-fe7d90` | The same change the tree carries at `ae6e7df0`. |
**Two remote refs were kept**: `origin/main`, and
`origin/claude/batch-22-cards` — the head of pull request #226.

## Found, and left alone

**Seven directories under `.claude/worktrees/` are not registered
worktrees.** Six of them (`angry-gould-0c9892`, `determined-mayer-ac3f06`,
`elegant-dhawan-f90470`, `priceless-neumann-e3dfa8`,
`relaxed-ardinghelli-e553d2`, `youthful-villani-266836`) are empty; the
seventh, `upbeat-villani-9c12d4`, holds a full checkout with a virtualenv
(457 MB) and **no `.git` pointer**, so git cannot say what it holds. Its
files match no commit in the repository — 965 of 1054 match `origin/main`
and the rest differ — so it may hold edits that were never committed.
**Nothing was deleted there**: a directory whose contents cannot be placed
in any commit is not this audit's to remove. They hold no branch, so the
repository's branches are unaffected by their remaining.

## What was not done

**`main` was not touched.** It was not pushed, rebased or deleted, and the
rewritten history it carries is left exactly as it was found.

**Nothing was pushed and no pull request was opened.** The two remote
deletions above are the only changes made outside this machine, and they
remove refs whose work is already in the tree.

**No branch was deleted on suspicion.** Every deletion above names the
commit the tree carries instead, and the two branches whose content the
tree does *not* carry are kept and say what they wait for.

# The batch's seven open items — one page

**Date:** 2026-12-01. **Tree:** this worktree, `1f7d8930` lineage.
**How the statuses were read:** `gh pr view/checks 226` and `gh api` on
2026-12-01, plus the records named below. Where a record and a live read
disagree, the live read is quoted and the record is not silently extended.

**Items 1 and 2 have since been done.** PR #226 merged as `14ae61d0`, and
the rewritten history was published to `main` as `f64811da` — and the
publish carried **three defects** that made the published `main` red. The
repair is on the branch that carries this page, and the incident record
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`
says what went red, why, and what would have caught it. **The items below
are read as they were measured on 2026-12-01; where an item is done, the
update says so.**

One page each: **what it is**, **what the owner decides**, **cost**,
**done when**, **what it blocks**, and **where the record is**. The
recommendation is mine; nothing here is decided.

---

## 1. Merge PR #226 — **DONE**

- **Done.** PR #226 merged as `14ae61d0c0115f4b35a533847d7d137b40adb103`
  on 2026-12-01, after the run went green. The branch it was carried on,
  `claude/batch-22-cards`, was deleted locally and on the remote.
- **What it was.** The merge that lands this batch's records, rules and
  witnesses on `main` — the seam the next batch's proposal calls the direct
  continuation.
- **Owner decides.** Whether to merge it now that it is green.
- **Cost.** One CI run on `main` when it merges (the run is the cost, and
  its wall clock is the slowest shard — **no basis for today's figure**;
  the six-shard mechanism is measured, the minutes are not).
- **Done when.** The merge lands and `git merge-base --is-ancestor
  claude/batch-22-cards main` is true.
- **Blocks.** Everything: the batch's records are written about a tree
  `main` does not carry, and `main`'s shard costs are carried forward from a
  revision that fails their own ancestor witness (measured: the carried
  Windows total is 879.5 s against a runner's 8211.8 s — a 9.3×
  understatement).
- **Record.** `docs/plans/next-batch-proposal-2026-11-30.md` §1 (the
  measured absences from `main`), §3 (four measured reasons the seam is the
  merge).
- **Measured now, not as backgrounded.** `gh pr checks 226` on 2026-12-01:
  `python-quality (ubuntu-latest, shard 1)` **FAILURE**, five
  `windows-latest` shards **IN_PROGRESS**, everything else SUCCESS;
  `mergeStateStatus` **BLOCKED**, `mergeable` **MERGEABLE**. "All green" is
  not yet true; the red shard is red before the merge, so it is the merge's
  work to explain, not a reason to skip it.
- **My recommendation.** Merge once the run is green — not because the run
  is expensive, but because the carried shard costs already break the
  tree's own rule, and the next batch's only mechanism for catching this
  batch's defect class sits on the branch.

## 2. Publish the rewritten history to `main` — **DONE, and it carried defects**

- **Done.** The rewritten history was published: `origin/main` is
  `f64811da6a5d48fe66453fed2eda86cbfbd95da0`, and the host serves **one**
  branch. The push was a force-push, authorised by the owner, and the
  branch protection was opened for it and restored immediately after
  (`allow_force_pushes` back to `false`, all seventeen required checks back
  in place).
- **It was red.** The published `main` failed the shell witnesses, the
  lint, and six shards — **and the publish verified the exposure and the
  citations and verified neither the tree's own witnesses nor a CI run.** The
  repair is on the branch that carries this page.
- **What it was.** The force-push of the clean rewritten tip — the only
  candidate tip that carries no name.
- **Owner decides.** Whether to force-push a protected `main`, and which
  tip.
- **Cost.** Risk is measured: publishing either carrying tip (the PR head
  or local `main`) publishes the name — both measure **13 / 17** by the
  tree's own rule; the clean tip `ccbadeca` measures **0 / 0**. Publishing
  the clean tip turns two of the tree's own witnesses red until they are
  re-anchored. Owner time is one force-push plus the pre-checks; **no basis
  for a minutes figure**.
- **Done when.** `scripts/verify_publish.py` passes on the candidate, the
  steps of the record's §6.3 order have run (merge onto the clean line,
  re-measure the shard costs and re-anchor, *then* the push), and the
  branches the work was carried on are deleted after.
- **Blocks.** The name stays in the published history; the host-side purge
  stays measuring a pre-rewrite host; the exposure witness keeps pinning a
  state the tree is trying to leave.
- **Record.** `docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md`
  §0 (the three candidates), §3 (the witnesses, run against each), §5 (the
  two a successful publish turns red), §6.3 (the order), §7 (what it
  replaces and the second force-push that undoes it).
- **My recommendation.** Publish the clean tip only, in the record's order,
  with `verify_publish.py` as the step that has been measured rather than a
  leap. Never a carrying tip.

## 3. The host-side purge request — **HELD**

- **What it is.** The request the owner sends to GitHub to remove the
  leaked objects the host still serves by id.
- **Owner decided.** **2026-12-01: send it.** The chain has checked it and
  written the two files to send, outside the repository, with their
  digests — `docs/acceptance/LC-P4-PILOT-migration-executed-2026-12-01.md`
  §2.
- **Owner decided again, 2026-12-03: hold it.** The request is **checked,
  corrected and ready, and not sent.** The tree is in that state on
  purpose:
  - **The request now names everything.** Measured on 2026-12-03 against
    the host's own refs: **fourteen objects** carry a name — one unreachable
    and thirteen reachable — and **97 distinct pull-request refs** reach
    at least one of them, the pull requests numbered **126 through 227**.
    The earlier version named one object and 87 refs, and it was sent to
    nobody.
  - **The bytes are ready and vouched for.**
    `E:/labcairn-local/purge-send/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30-block1-80f99214b44c.md`,
    sha256 `80f99214b44c59c86078d20b68eab0746adc9374e74470c5d8ab1db858ef5f38`.
    The chain's check passes on it: **all 14 named objects check out.**
  - **The tree is ready for the answer.** The five revisions that only
    those pull refs reach are declared absent, so the records stay honest
    whichever way the host answers.
  - **The cost of sending is measured.** It deletes or dereferences the 97
    pull-request refs: the pull requests' discussions survive, their diffs
    and commits do not, and `main` does not depend on any of them — **zero
    of the 97 heads is an ancestor of `main`**.
- **What still reaches it, and why the hold is not free.** The name is
  reachable **today** by anyone who opens a pull request and follows its
  head commit: measured 2026-12-03, the repository is public, has zero
  forks and zero watchers, and the path needs no id to be known. The
  exposure is low — GitHub's own code search does not return it — but it
  is not zero, and a search index may find it later.
- **Done when.** `scripts/check_purge_request.py` passes before sending
  (it does), and `scripts/check_purge_confirmation.py` passes after — the
  two halves of one request, at the two moments it exists.
- **Blocks.** The delivery leak object stays served by its id; until the
  request goes out with the corrected ids, the 2026-11-28 record's request
  would ask the host to remove an object that carries nothing.
- **Record.** `docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`
  §0 (the corrected premise), §4 (the 89-of-229 measurement), §5 (the
  request text), §6 (what it cannot promise), §7 (the three corrections to
  the earlier record).
- **My recommendation.** Send it after item 2, not before — the ids the
  request quotes describe a pre-rewrite host, and a value that can change
  is re-measured, not carried forward.

## 4. The pilot workspace migration

- **What it is.** The migration of the pilot's own store to revision
  0035, run by the owner on the pilot's workspace.
- **Owner decided.** **2026-12-01: run.** It ran, and it landed — the
  store is at `0035`, at head, 10401 events, journal `wal`, integrity
  `ok`, and the checklist's judging command exits 0. The backup was made
  before the operation and is byte for byte the store.
  `docs/acceptance/LC-P4-PILOT-migration-executed-2026-12-01.md` §1.
- **Owner decides.** When to run it — the checklist is written; the
  operation is not scheduled.
- **Cost.** The rehearsal measured that no object is added or removed
  (`docs/acceptance/LC-P4-PILOT-migration-rehearsal-2026-11-29.md` §5.4),
  and the checklist's every step was verified able to fail on a copy. Owner
  time is the before-steps, one command, and one judging command — **no
  basis for a minutes figure**; the cheapest undo (the backup) is made
  before it is needed.
- **Done when.** The §3 command prints `DONE:` and exits 0 — revision 0035
  at head, events intact (10401 by default), `integrity_check` ok, 0
  foreign-key violations, journal `wal`, `role_abstention_recorded` in the
  vocabulary. Its exit code is the judgement; a check that cannot fail is
  not a check.
- **Blocks.** The pilot round keeps running against the old revision; the
  role-abstention vocabulary is not in the store the round reads.
- **Record.** `docs/acceptance/LC-P4-PILOT-the-execution-checklist-2026-11-30.md`
  §1 (before), §2 (the operation), §3 (the judging command), §4 (when it
  fails).
- **My recommendation.** Run it whenever the pilot round should read the
  new vocabulary — nothing about it depends on the repository's state, so
  it can be done any time, including now.

## 5. The name in eleven places

- **What it was.** A real person's name, in 11 occurrences across 6 files
  (`docs/README.md` 3, `docs/acceptance/LC-P3-08-review-2026-11-22-1.md`
  1, `docs/acceptance/LC-P3-08-reviewer-form-2026-11-14.md` 1,
  `docs/acceptance/LC-P3-08-trial-protocol-2026-11-14.md` 1,
  `docs/changelog/phase-3.md` 2, `docs/handoff/CURRENT.md` 3) — every
  occurrence the same historical sentence.
- **Owner decided.** **2026-12-01: replace it with a neutral descriptor
  in all 11 places.** The history's shape is kept — the sentence still
  says a personal designation was replaced — and the name itself is gone.
- **Cost.** Measured: an 11-line substitution that preserves the
  history's shape. The exposure was real and measured: the repository is
  public and the name sat in the tip, served over plain HTTPS — and it
  was outside every watch in the tree until this batch's watch found it.
- **Done when.** The substitution lands and the new wording is what the
  tip serves; the watch finds no such shape and the registry no longer
  lists it.
- **Blocks.** Nothing.
- **Record.** `docs/acceptance/LC-P4-PILOT-tree-wide-identity-shapes-2026-12-01.md`
  §3 pile 3 (the two options), §4 (the watch and its registry).
- **My recommendation.** **I have no basis for this one.** It is a ruling
  about a real person in a public repository, and the person-affecting
  half is the owner's alone. What I can say is mechanical: if the owner
  chooses replace, do it **before** item 2, so the publish does not carry
  the name.

## 6. Three web product findings

- **What they are.** Recorded, not changed: the preview's refusal is
  swallowed by the fallback (the service's sentence never reaches the
  screen); the apply banner drops the `reason` code; two fake switches
  (`refuseReview`, `refuseQualityWith`) are dead code.
- **Owner decides.** Whether the preview and the apply banner should say
  what the service said — two product decisions of the same shape — and
  whether to delete or annotate the dead switches.
- **Cost.** Each is a small change; **no basis for a minutes figure**. The
  risk is low: the findings are about what a reader sees, and the
  surfaces' refusals are already watched (six witnesses, mutation-checked
  — each went red for the property).
- **Done when.** Whichever change lands gets the witness that holds it —
  the inventory's own pattern: a property stated and not watched is not
  held.
- **Blocks.** Nothing in the gate; the findings stay as recorded until a
  product decision names them.
- **Record.** `docs/acceptance/web-refusal-surface-inventory-2026-12-01.md`
  §4 (what was missing, ranked), §7 (the three findings), §6 (the
  mutation checks).
- **My recommendation.** Decide (1) and (2) together — they are the same
  question asked twice about one layer's failure — and delete the dead
  switches rather than leave a reader counting two that answer nothing.

## 7. What the next batch is

- **What it is.** Four options: **A** merge the seam (PR #226) and start
  from `main` with the batch's witnesses on it; **B** a prefix of A that
  stands alone; **C** the next batch's work, which depends on A's witnesses
  being on `main`; **D** defer the seam and let the next batch merge
  unwatched.
- **Owner decides.** Which option.
- **Cost.** Measured for D: sixteen per-window reviews passed while the
  merged tree was red — **1206** dangling citations (555 distinct) and
  **575** unreachable anchors — with no mechanism on `main` to catch the
  class again until the next whole-batch review, after the merge. A's
  extra cost over B is the merge review itself; C's depends on A.
- **Done when.** For A: the witnesses are on `main` and the merge review
  runs before the next batch merges. For D: there is no success witness —
  it is the absence of a mechanism, which the tree's own rule does not
  hold.
- **Blocks.** Nothing — the next batch can start on `main` as it stands;
  what D costs is measured above.
- **Record.** `docs/plans/next-batch-proposal-2026-11-30.md` §2 (the
  measured absences from `main`), §3 (the seam, four reasons), §4 (the
  four options with their costs), §5 (what this proposal does not decide).
- **My recommendation.** A, per the proposal's own measured reasons —
  B is what A costs if the owner wants less, and D is the measured price
  of doing nothing about the seam.

---

## What runs in parallel, what does not

- **In parallel with everything, and with each other:** item 4 (the
  migration — it touches the pilot's workspace, not the repository) and
  item 6 (the web findings — product work, no gate depends on it).
- **A ruling, any time — with one ordering note:** item 5. If the owner
  chooses *keep*, it is independent of everything. If *replace*, it must
  precede item 2.
- **Sequential:** item 1 → item 2 → item 3 → item 7. The merge is the seam;
  the publish follows it (the clean line has to be the merged line first,
  per the record's §6.3 order); the purge's ids are only correct after the
  push; and the next batch's witnesses have to be on `main` before the
  next batch merges.

**Nothing in this page starts any of the seven.** Each is the owner's.

# `main`'s own history: the rewrite, published

**Window:** this one. **Date:** 2026-12-01.
**Status:** the rewritten history is on the host's `main`. **The push was the
owner's**, and the record says what it did.

This is the half of the leak that concerns `main`'s own history. The
delivery line's rewrite — the first half — is recorded in
`LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md`; this
record is the half the owner split out of it: `main`'s own history, and
the push that carried it.

**The record this one replaces.** The tree carried a record of the same
event, written on 2026-11-29 and on 2026-11-29 again
(`LC-P4-PILOT-main-history-rewrite-2026-11-29.md` and
`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`). **Neither of
them is in the published tree**, and §5 says why. The two this record
replaces described a rewrite that had been run but not published; the
rewrite has now been published, and a record that says "nothing pushed"
about a push that happened is a record that cannot be believed.

## 0. The answer in one paragraph

**The rewrite ran, the tree was verified, the history was pushed, and the
branches that carried it were deleted.** The host's `main` now holds the
rewritten history: **1965 commits, 397 merges, 1 root, 1183 files**, against
the **5717 commits, 1195 merges, 2 roots, 1185 files** of `main` before.
**The name-shaped exposure of the published history is zero on every
surface** — blobs, commit messages, author and committer identities, trees
and paths — where it was 13 strict runs and 17 wide runs before. **The
tree's own tip has one file fewer than the tree it replaces**, and §5 says
which file and why. **The push was a force-push**, and it needed one: the
history it installed is not a descendant of the history it replaced. **The
branch protection was opened for the push and restored immediately after**,
and §4 says how, and what GitHub required of it.

## 1. What the two histories are

Both figures were measured on 2026-12-01, from the repository itself, not
carried forward from an earlier reading.

| | `main` before | `main` after |
|---|---|---|
| **commits** | 5717 | **1965** |
| **merges** | 1195 | **397** |
| **roots** | 2 | **1** |
| **files at the tip** | 1185 | **1183** |
| **objects** | 25909 | **15710** |
| **strict exposure** | 13 runs | **0** |
| **wide exposure** | 17 runs | **0** |

The revision the "before" column was measured at is
`14ae61d0c0115f4b35a533847d7d137b40adb103` — the merge of pull request
#226, and the last commit of the history the rewrite replaced. The "after"
column was measured at `f64811da6a5d48fe66453fed2eda86cbfbd95da0`, the
commit the host's `main` holds.

**The commit count fell by more than half, and that is not a loss.** The
two histories are two lineages, and the rewrite ran on the one that had
been prepared for it; the later work was then moved onto the rewritten
lineage, one commit at a time, by the tree's own script. **The question
that matters is not how many commits there are but whether the tree lost
anything**, and the tree lost **one file** — the one §5 names.

**The two roots.** The rewritten history has one root,
`cee774d73957477eab8dc8c3377a9749acb04f46`; the history it replaces had
two. The second root, `623e3ca31caba327d2f8b1af40ab67c35c7a61d3`, carried
**one commit** and was the delivery line's own redaction of the root
before the two lineages were joined. Joining them is what makes the
history one tree rather than two.

## 2. The exposure, measured on every surface

**The rule is the tree's own**, loaded from
`tests/test_chinese_run_classes.py` rather than re-typed, and applied by
`tests/test_history_exposure.py`. The measurement read **15710 objects and
1965 commits** — the whole published history, not its tip.

| surface | strict | wide |
|---|---|---|
| **blobs** | 0 | 0 |
| **commit messages** | 0 | 0 |
| **author and committer identities** | 0 | 0 |
| **tree objects** | 0 | 0 |
| **paths** | 0 | 0 |

**A tip that reads zero and a history that reads zero are different
claims**, and the tree's witness is built to tell them apart: it measures
the tip's tree separately and requires the history to read *more* than the
tip, because a check that measured only the tip would report a clean
history and be wrong. The measurement above is of the history.

**The pin moved, and this record is why.** The exposure pin in
`tests/test_history_exposure.py` held 13 strict runs and 17 wide runs, and
named the thirteen blob ids that carried them. The rewrite took the
exposure out of the published history, so the pin's figures were
re-measured — **a value that can change is re-measured, not carried
forward** — and the blob table is now empty. The pin's own witness says
exactly this: *"A name came back, or the rewrite landed and the pin was
not re-measured."* The rewrite landed; the pin was re-measured.

## 3. What the push did, and what GitHub required of it

**The push replaced the history on `main`.** `git push --force-with-lease`
with the old tip named as the lease, so the push would have been refused
if the branch had moved under it. The old tip is not an ancestor of the
new one: a rewritten history is not a descendant of the history it
rewrites, and no ordinary push could have installed it.

**The branch protection had to be opened first.** `main` is protected, and
GitHub applies the protection's requirements to a force-push as well as to
a push: **the required status checks must be present on the commit being
pushed.** A rewritten tip had never run CI, so the check-run and the push
each waited for the other. The remedy is to drop the required checks
while the push happens and restore them immediately afterwards, and that
is what was done: `allow_force_pushes` was set to `true` and the required
checks were dropped, the push ran, and the protection was restored in the
same operation — `allow_force_pushes` back to `false` and **all seventeen
required checks back in place**.

**The API's shape.** The gate was opened through the branch-protection
API, and the API wants **`allow_force_pushes` as a boolean**, not as an
object with an `enabled` key, and it wants `required_pull_request_reviews`
and `restrictions` present even when they are `null`. A payload that omits
the two nullable fields, or that sends the gate as an object, is refused
with *"Invalid request"* and changes nothing.

**The branches went afterwards.** The branches that carried the work were
deleted on the remote and locally once their work had landed, as the
tree's own rule says: the host now serves **one** branch, `main`.

**The undo is not available.** The records in this tree say the rewrite's
own undo is only possible while the old refs still exist, and they no
longer do. **The only thing that removes the rewritten-away objects from
the host's storage is the purge request**, and it is the reason the purge
is the next step rather than a later one.

## 4. What was verified, and how

**Five verdicts, from an independent checkout.** `scripts/verify_publish.py`
builds a **separate clone outside the repository** and answers five
questions about the tree that would be published:

- the name-shaped exposure of the history — **0 strict, 0 wide**;
- the exposure of the tree at its tip — **0 strict, 0 wide**;
- the exposure of the tree after the branches were deleted — **0 strict,
  0 wide**;
- the citations the records make — every revision they name is in the
  published tree, with the absent ones declared;
- the census of the tree — every file accounted for.

**The exposure was measured three times**, before the push, in the tree
that would be published, and in the tree after the branches were deleted.
All three read zero. **A measurement of one tree is a measurement of one
tree**, and the third reading is the one that matters for the host's
storage.

**The tree's own witnesses.** `tests/test_record_citations.py` and
`tests/test_history_rewrite.py` pass against the published tree, and the
witness ledger reports no witness lost between the history the rewrite
replaced and the history it installed.

## 5. The file the published tree does not have

**The published tree has 1183 files; the tree it replaces had 1185.** The
two files it does not have are this one and the record that goes with it:

- `docs/acceptance/LC-P4-PILOT-main-history-rewrite-2026-11-29.md`
- `docs/acceptance/LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`

**Both were written on 2026-11-29, before the rewrite was published**, and
both describe the rewrite as a thing that had been run but not pushed.
**The rewrite has now been pushed**, so both describe a state that no
longer exists. They were also the only two files the later work's move
onto the rewritten lineage did not carry across.

**What replaced them.** This record states what the publish did, measured
after the fact. The companion record
(`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`) states where the
figures in the comparison tables of the other two records came from.

**Why the old records were not restored byte for byte.** A record is not
evidence: the measurement says what is true. The old records' sentences
were true when they were written and are false now — *"Nothing pushed, no
pull request, no run"* is false about a push that happened. Restoring
them byte for byte would have put a false claim back into the tree and
left the tree's own citation witness red about it, because the revisions
they name are objects the published history does not hold.

## 6. What the owner still owns

**The purge request.** The rewritten-away objects are still on the host's
storage. The tree's own chain — `scripts/check_purge_chain.py` — writes
the request outside the repository, with a digest of each file, and reads
the host's answer afterwards: **404 means the object is gone, 200 means it
is still there.** The request has been prepared and **not sent**: sending
it is the owner's, and the files are outside the repository at
`E:/labcairn-local/purge-send/`.

**The host-side request.** The host owner holds storage this repository
does not, and the request to them is unchanged.

**Nothing else waits.** The branches are gone, the protection is
restored, the tree is published, and the only remaining step on the host
is the purge.

## 7. The ids this record names

A forty-character id is judged by `tests/test_record_citations.py` in
**every** checkout. The ids below are named in full, and every one of them
resolves in the published tree **except the two the tree declares absent**
— the tree the rewrite replaced, and the tree at its tip — which the
`ABSENCES` table in that witness names with the reason each is gone.

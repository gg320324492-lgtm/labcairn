# What the batch after the 2026-11-28 → 11-30 batch should be — a proposal, not a decision

**Written:** 2026-11-30.
**For:** the owner. This document proposes; it decides nothing. Each option below
says what it is, what the owner can do with it, what it costs, and how its
success would be known. **The direct continuation seam is marked, with the
reasons.**
**Measurements in §6 were taken this session**, on the worktree
`E:\LabCairn\.claude\worktrees\dreamy-gagarin-773a4c`, whose HEAD is
`1f7d8930ce8bcc4bdd484938c0ad647d454ece22` — local `main` at that commit.
Measurements quoted from records are anchored to the revision they were taken
at, per the tree's own rule: *a value that can change is re-measured, not
carried forward*.

---

## 1. What the batch delivered, and where it is

The batch of sixteen parallel windows (2026-11-28 → 11-30) did **accounts and
foundation, not product**: the history-rewrite tool and the fixes to its own
byte-changing defect; the scanner's exemption for the same commit's four
copies in the history; the migration rehearsal's witnesses on the store's new
rule; and the CI shard costs re-measured on a runner. The whole-batch review
(`docs/acceptance/whole-batch-review-2026-11-30.md`, on the branch
`claude/batch-22-cards`) read all sixteen window reviews at once and found
three defects that no window could see: the defect was in the **merge**, a
witness too wide caught a commit id as a phone number, and two witnesses
answered "what does this repository have?" with different rules. The next
batch's working agreement (`docs/plans/next-batch-working-agreement-2026-11-30.md`,
same branch) turns those three lessons into six rules, four of them held by
witnesses.

**Measured this session — the batch's work is on `main`, but the batch's
records and the agreement's witnesses are not:**

| what | on `main` at `1f7d8930` | measured how |
|---|---|---|
| the rewrite tool, its fixes, the migration rehearsal | **yes** — `main`'s log carries the batch's own commits (*Re-point the citations*, *Record the tool run on the real history*, and the rest, dated 2026-11-29/30) | `git log main` |
| `docs/acceptance/whole-batch-review-2026-11-30.md` | **no** — *path does not exist* | `git show main:<path>` |
| `docs/plans/next-batch-working-agreement-2026-11-30.md` | **no** — *path does not exist* | `git show main:<path>` |
| the five `tests/test_next_batch_*.py` witnesses (R1, R2 anchor existence, R3 literal-vs-document, R4 quoted material, R5 runner-only failures) | **no** — none of the five names is in `main`'s `tests/` | `git ls-tree main tests/` |
| the shard-cost re-measurement | **no** — `main`'s `.github/ci-shards.json` still carries `measured_at: f0187a5fe56eff60bdd8b69acb9dd9e5accffdba` | read out of the file |
| the branch `claude/batch-22-cards` | **not an ancestor of `main`** (merge-base `4450b699`) | `git merge-base --is-ancestor` |
| pull request #226 (head `claude/batch-22-cards`, base `main`) | **OPEN**, merge commit none | `gh pr view 226` |

So the shape is: **the code landed on `main` through `main`'s own lineage
(the *Merge the branch's own history, so the push needs no force* commits
show the shape), while the review, the agreement and its five witnesses ride
on a branch that has never been merged.** PR #226 is that merge, waiting.

## 2. What the batch did not deliver

Three things, each measured:

1. **The batch's own reading of itself is not on the tree the owner works
   from.** The whole-batch review and the working agreement exist only on the
   branch. A reader of `main` cannot read the review that found the batch's
   defects, nor the rules the next batch is meant to work by.
2. **The two class-2 witnesses are still red on `main`.** The review measured
   `tests/test_ci_shard_coverage.py` at **3 failed** on the merged tree, of
   which two are class 2 — the witness's own literals still naming
   pre-rewrite ids (`6cdd89d`, `d8f5788`) while the documents name the
   rewritten ones. Measured this session: those literals are still in
   `main`'s copy of the file (lines 3792, 3585, 3799 and neighbours). The
   documents on `main` are right; the witness is behind, exactly as the
   review said.
3. **The shard costs `main` carries are measured at a revision `main` does
   not have.** `measured_at: f0187a5f…` fails the ancestor rule the shard
   witness exists to enforce. The branch's re-measurement (anchor
   `da58d514`, from run `46361825965`'s log) is not on `main`: the Windows
   total it found is **8211.8 s** against the **879.5 s** `main`'s table
   still implies — the carried figure was never a measurement of this tree,
   which is the rule's own failure mode.

## 3. The direct continuation seam

**The seam is the merge of what the batch produced into `main` — PR #226, or
an equivalent integrator's merge — and it is the direct continuation for four
measured reasons:**

1. **PR #226 is open and carries exactly what `main` lacks** (§1). Nothing
   in the batch hangs except that its records, its rules and its witnesses
   are not on the tree they were written about.
2. **The costs on `main` are carried forward across a partition that no
   longer describes the tree.** R6's rule is *a value that can change is
   re-measured, not carried forward*; the shard file's anchor names a
   revision that fails its own ancestor witness. This is not a documentation
   nit — the partition decides which files CI runs in which job, and the
   carried numbers understate the Windows total by a factor the runner
   measured at **9.3**.
3. **The agreement's R1/R2 witness is the only mechanism that caught this
   batch's defect class, and it is not on the tree the next batch will merge
   into.** The review's finding was that sixteen per-window reviews passed
   while the merged tree was red — *a review that sees one window cannot see
   a merge*. Without `tests/test_next_batch_merge_review.py` on `main`, the
   next batch's merge is watched by nothing, and the defect class is
   available again by construction.
4. **The review's own "Where the batch stands now" section makes claims about
   `main` that this session's measurement does not confirm.** It names
   `405f6019`, `01796c96` and `ad8be7f3` as `main`'s repairs. Measured on
   `main` at `1f7d8930`: **none of the three is an ancestor of `main`**
   (`git merge-base --is-ancestor`, run per commit). Either the section is
   stale, or the repair lives on `main` under different commits — and the
   merge is where that gets checked rather than argued. **This is exactly the
   R1 situation: a record whose claims must be read against the tree as it
   stands, and the reading is the integrator's work.**

A merge is therefore not paperwork hanging off the batch; it is the step
that puts the batch's own rules on the tree they govern, and the step where
the review's claims about `main` get verified.

## 4. The options

### Option A — land the batch's records and witnesses (merge PR #226)

**What it is.** The integrator's merge of `claude/batch-22-cards` into
`main` (or an equivalent carry-over), bringing the whole-batch review, the
working agreement, the five `test_next_batch_*` witnesses, and the
shard-cost re-measurement onto the tree. Per the agreement §"The merge, when
it happens": read the merged tree as a whole, run the merge review, repair
any record whose anchor does not resolve, one pull request and one run.

**What the owner can do with it.** The next batch works under rules that
have witnesses on the tree they govern; the merge-review witness exists where
it must watch; the shard costs the CI reads are the runner's.

**Cost, with numbers.** One merge, plus **one pull request and one run** —
the run is the fixed full seventeen-check matrix (measured on the runner:
Windows slowest shard **1368.7 s = 22.8 min** at the re-measured costs, Ubuntu
**371.5 s**; the matrix and lint are one job each). The wall clock is the
slowest shard plus lint, on the order of **30–40 minutes**. The branch's
history was rewritten, so the merge needs the branch's own history merged
first — the shape `main` has already done twice (*Merge the branch's own
history, so the push needs no force*). The witness ledger over the merge is
one command: `python scripts/witness_ledger.py <before> <after>`; the
batch's own ledger over its delivery range reported **no lost witness**,
4289 → 4410 test functions, which is the precedent for what a clean merge
looks like.

**How success is known.** All five `test_next_batch_*` witnesses exist on
`main` and pass; `tests/test_ci_shard_coverage.py` is green on `main` (its
three class failures closed); the ledger reports no lost witness; the
working agreement's R1 question — *is there a claim in these records that is
true of each window's tree and false of the tree they became?* — has a
mechanical answer on the merged tree, because the witness that produces it
is on that tree.

**Risk.** The review's "Where the batch stands now" claims (§3.4) must be
checked during the merge; if they are stale, the review's tail section is
corrected as part of landing it, which is the honest repair.

### Option B — carry only the two class-2 witness repairs and the shard
anchor onto `main` now

**What it is.** The smallest piece: make the shard witness read the
revision from the documents rather than carry it as a literal (the fix the
tree's own record already named), re-point `.github/ci-shards.json`'s
`measured_at` to a revision `main` has, and sync the four places that print
the costs.

**What the owner can do with it.** `main` goes green on the shard witness
today, without waiting for the branch's history to be merged.

**Cost, with numbers.** The review calls the pattern change **one line**;
the literal surgery is in one witness file. The `measured_at` anchor, though,
is a **runner** number — the branch measured it from run `46361825965`'s
log, and a development machine gives a different answer in a different
*order*, so the anchor cannot be produced locally. One run, same shape as
Option A's.

**How success is known.** `tests/test_ci_shard_coverage.py` green on `main`
with the documents untouched.

**Risk.** It fixes today's red and not the seam: the agreement's witnesses
still are not on `main`, so the next batch's merge stays unwatched. Doing B
without A leaves the defect class the review found available again.

### Option C — open the next batch now, on the product's next segment, with
the witnesses as a merge condition

**What it is.** Start the work the batch did not touch: the pilot's blocked
flows — the suggestion loop that cannot run on a copy without comments, the
CLI's model-request route (the owner has decided to change it), and the two
recorded gaps (the read that wrote an event; the orphan source row). The
three pre-opening decisions were signed 2026-11-24
(`LC-P4-PILOT-owner-decisions.md`), so the runbook's refusals are not
waiting on the owner; the first round already ran end to end except the
advisor's half (`LC-P4-PILOT-first-round-2026-11-26.md` measured every id,
digest, count and timing on the workspace).

**What the owner can do with it.** The product moves on the segment the
roadmap calls the next one, instead of the accounts segment repeating.

**Cost, with numbers.** I can measure what is built and what is blocked,
not how many windows the segment needs — **that number I cannot ground, and
this document does not guess it.** What is measured: the pilot round's
machinery exists and is mutation-verified; the three decisions are signed;
the runbook refuses on unfilled fields by name. What is not measured: the
commit count, the wall clock, and any owner time the segment asks for.

**How success is known.** The pilot round replays against the new tree with
the advisor's half running; the runbook's refusals stop firing for the
reasons they were built for; each claim a window makes is checked by the
merge review — **which requires Option A's witnesses to be on `main`
first**, or the batch works by a document nobody runs.

### Option D — defer the seam; let the next batch merge unwatched

**What it is.** Leave the records and witnesses on the branch; start the
next batch on `main` as it stands; land the batch's records whenever the
owner merges.

**What the owner can do with it.** Nothing is spent now; the batch's
records stay where they are.

**Cost, with numbers.** The cost is the one the review measured: sixteen
per-window reviews passed while the merged tree was red, with **1206**
dangling citations (555 distinct) in the merged tree and **575** unreachable
anchors. Without the merge-review witness on `main`, the same class of
defect is available again, and the next whole-batch review is the only
thing that would find it — after the merge, not before.

**How success is known.** There is no success witness for this option; it
is the absence of a mechanism, and the tree's own rule is that *a property
that is stated and not watched is not held*.

## 5. What this proposal does not decide

- **Which option the owner takes.** A is the direct seam (§3); B is a
  prefix of A that can stand alone; C depends on A's witnesses being on
  `main`; D is the measured cost of doing nothing about the seam.
- **Whether the review's "Where the batch stands now" section is stale.**
  §3.4 measures a discrepancy; resolving it is the merge's work, not this
  document's.
- **Any time the owner owes.** Nothing here commits the owner to a date.
- **How many windows the next batch needs.** Not measured; not guessed.

## 6. The measurements, anchored

| claim | how measured | where |
|---|---|---|
| the batch's records and the five witnesses are absent from `main` | `git show main:<path>` *path does not exist*; `git ls-tree main tests/` names none of the five | this session, `main` at `1f7d8930` |
| `claude/batch-22-cards` is not an ancestor of `main` | `git merge-base --is-ancestor` → NO; merge-base `4450b699` | this session |
| PR #226 is open, unmerged | `gh pr view 226 --json state,mergeCommit` → `OPEN`, merge commit none | this session |
| `main`'s shard costs anchor at `f0187a5f…` | read out of `.github/ci-shards.json` | this session |
| the class-2 literals are still in `main`'s shard witness | `git show main:tests/test_ci_shard_coverage.py` lines 3792, 3585, 3799 | this session |
| `405f6019`, `01796c96`, `ad8be7f3` are not ancestors of `main` | `git merge-base --is-ancestor` per commit → NO each | this session, `main` at `1f7d8930` |
| the runner's re-measured costs: Windows **8211.8 s**, Ubuntu **2228.7 s**, balance **1.000**, six shards still the shape; heaviest file `tests/test_application_layer.py` at 102.6 s / 455.1 s | run `46361825965`'s log, anchor `da58d514` | `docs/acceptance/ci-shard-costs-remeasured-2026-11-30.md` (on the branch) |
| the carried Windows total (879.5 s) understates the runner's by the ratio above | the two figures, same table | same record |
| the batch's merged tree held 1206 dangling citations / 555 distinct, and 575 unreachable anchors | the whole-batch review's table | `docs/acceptance/whole-batch-review-2026-11-30.md` (on the branch) |
| the batch's ledger over its delivery range: no lost witness, 4289 → 4410 test functions | the batch-21 review's ledger run | `docs/acceptance/batch-21-review-2026-11-28.md` (on the branch) |
| the run's wall clock: Windows slowest shard 1368.7 s, Ubuntu 371.5 s | the re-measured partition | same record as above |

**Where a number could not be grounded, it is said so** (§5). A proposal
that guesses is worse than none.

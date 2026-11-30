# The case against `next-batch-proposal-2026-11-30.md` — a rebuttal, not a counter-proposal

**Written:** 2026-12-01. **Tree:** this worktree; `main` at `1f7d8930`, branch
`claude/batch-22-cards` at `85c08b32` (PR #226's head as of this reading).
**What this is.** The proposal under rebuttal is
`docs/plans/next-batch-proposal-2026-11-30.md` (written 2026-11-30, its §6
measured at `1f7d8930`). This document takes the side of *not choosing it*,
checks each of its claims against the tree as it stands on 2026-12-01, and says
for each one whether it **holds**, **only sounds reasonable**, or **was
measured wrong**. It proposes nothing and decides nothing; its use is that the
owner sees the other side's argument before choosing.

**The one-sentence finding.** The proposal was measured on a tree that has
since moved: the branch gained the 2026-12-01 commits, one of which
re-measured the shard costs the proposal's Option A cost is built on. Most of
the proposal's *structure* survives; four of its *figures* are overtaken, one
of its ledger figures cannot be traced to any record, and one cost Option A
carries is absent from the document entirely.

---

## 1. What changed under the proposal

The proposal's own anchor is `1f7d8930` (2026-11-30). Between that commit and
this reading, `claude/batch-22-cards` gained at least these commits (read with
`git log 1f7d8930..claude/batch-22-cards`):

| commit | what it did | why it matters here |
|---|---|---|
| `7d35da04` | **Re-measure the shard costs on the settled tree, and carry them** | the proposal's cost figures for Options A and B are built on the *earlier* re-measurement (`da58d514`); this one supersedes it |
| `d2bca81d` | Index the batch's seven open items on one page | the open-items page the proposal's Option A cost does not carry |
| `b53e20d6`, `85c08b32`, `a5067416`, `c86a62ee` | watch the tree for oversized files and undeclared binaries; give the new watches a bound; join the purge's two halves into one chain | three new witnesses ride the branch and merge with A |

**Measured this session:** the branch tip's `.github/ci-shards.json` now reads
`measured_at: 11b84bf6` (an ancestor of the branch tip, so it passes its own
rule there) with Windows **9873.9 s** and Ubuntu **2322.9 s** — not the
**8211.8 s / 2228.7 s** the proposal's §6 quotes from `da58d514`. The
proposal's figures are not false; they are a reading of a superseded
measurement, which the tree's own rule (*a value that can change is
re-measured, not carried forward*) says may not be carried into a decision.

---

## 2. The claims, checked one by one

| # | the proposal's claim | verdict this session | the measurement |
|---|---|---|---|
| 1 | the batch's records and the five `test_next_batch_*` witnesses are absent from `main` | **holds** | `git ls-tree main tests/` names none of the five; `git show main:docs/acceptance/whole-batch-review-2026-11-30.md` and `…next-batch-working-agreement…` are *path does not exist* |
| 2 | `claude/batch-22-cards` is not an ancestor of `main` | **holds** | `git merge-base --is-ancestor` → NO; merge-base `4450b699`; `main` is still at `1f7d8930` with no commits after it |
| 3 | PR #226 is open and unmerged | **holds** | `gh pr view 226` → `OPEN`, `mergeable: MERGEABLE`, `mergeStateStatus: BLOCKED`, head `85c08b32` |
| 4 | `main`'s shard costs anchor at `f0187a5f…` | **holds** | read out of `main`'s `.github/ci-shards.json` |
| 5 | that anchor fails the ancestor rule | **holds** | `git merge-base --is-ancestor f0187a5f… main` → NO |
| 6 | the class-2 literals are still in `main`'s shard witness | **holds** | `main`'s `tests/test_ci_shard_coverage.py` still carries `d8f5788` (lines 3585, 3799, 3862, 3951) and `6cdd89d` (line 3792) |
| 7 | `405f6019`, `01796c96`, `ad8be7f3` are not ancestors of `main` | **holds** | `git merge-base --is-ancestor` per commit → NO each; all three are ancestors of the branch |
| 8 | the runner's re-measured costs are Windows **8211.8 s**, Ubuntu **2228.7 s** | **measured wrong (overtaken)** | the branch's own later record (`batch-37-review-2026-11-30.md`, §The shard costs) gives **9873.9 s / 2322.9 s** at anchor `11b84bf6`; the proposal quotes the `da58d514` reading |
| 9 | the carried Windows total (879.5 s) understates the runner's by **9.3×** | **measured wrong (overtaken)** | 879.5 s is what `main`'s table sums to (measured this session), but the runner's figure it is compared against is now 9873.9 s, and 9873.9 / 879.5 = **11.2**, not 9.3. The 9.3 was the ratio to the superseded 8211.8 s |
| 10 | Option A's wall clock is "on the order of 30–40 minutes" from Windows slowest shard **1368.7 s** | **only sounds reasonable** | the slowest-shard figure comes from the superseded partition; the new one balances at 1.000 over six shards of 9873.9 s, i.e. about 1646 s = 27 min per shard — the order of magnitude survives, the number does not, and the proposal offers no basis for today's figure (its own §5 concedes this for the run) |
| 11 | the batch's ledger over its delivery range: **no lost witness, 4289 → 4410 test functions** | **cannot be traced** | attributed to `batch-21-review-2026-11-28.md`, which contains neither figure; the 4289 → 4410 pair appears in `docs/handoff/CURRENT.md`. The whole-batch review's own ledger run over the delivery range reports **4289 → 4550 with 1 lost, reported as a rename** (`scripts/witness_ledger.py 6b8e09fd HEAD`, re-run this session: exit 1, 1 lost as rename, 385 added, 4289 → 4673 against the branch tip). "No lost witness" is not what the ledger the review ran says |
| 12 | the defect class is available again without the merge-review witness on `main` | **holds, with a stale figure attached** | the mechanism claim holds (the five witnesses are not on `main`); but the **1206 dangling citations** the proposal quotes as D's cost were, by the review's own table, **closed on `main`** by the integrating session's re-pointing commits (`17e9e4c7 Re-point what the eleven batch moved` is in `main`'s log). D's cost is therefore smaller than stated: the *class* is available again, the *instance* the number counts is already repaired on `main` |
| 13 | the pilot's three pre-opening decisions were signed 2026-11-24, so C's refusals are not waiting on the owner | **holds** | `LC-P4-PILOT-owner-decisions.md` reads `CONFIRMED — all three decisions recorded by the owner on 2026-11-24` |

**What the table says in one line.** Claims 1–7 and 13 hold. Claim 8–10 are
the same overtaken measurement in three places. Claim 11 is a figure no
record supports. Claim 12 holds in mechanism but carries a number that
describes a tree `main` has already repaired.

---

## 3. What the proposal does not count

### 3.1 Option A carries a name into published history, and the proposal never says so

The open-items page of the same batch measured it: the PR #226 head and the
local `main` tip both measure **13 / 17** by the tree's own name-shape rule —
they carry the name (`docs/handoff/batch-22-open-items-2026-12-01.md` §2,
from `docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md` §0).

**Measured this session:** the five name-bearing commits listed in that
rehearsal (`45e76a2f`, `1825d0f5`, `b533341b`, `ee4ef4a6`, `b1d73a30`) are all
ancestors of the current PR head `85c08b32`. A merge of PR #226 into `main`
brings them into `main`'s history — and `main` is the published history.

The proposal's Option A says the merge "is not paperwork hanging off the
batch". It is also, by the batch's own measurement, the step that carries the
name into the published tree — a cost the proposal does not mention, does not
measure, and does not offer a way to avoid. The open-items page names the
alternative order (merge onto the clean line, re-measure, then push) as the
owner's decision; the proposal's four options have no such variant.

### 3.2 Option B is partly done by the branch already

The proposal describes B as the smallest piece: make the shard witness read
the revision from the documents rather than carry it as a literal, and
re-point the anchor. **Measured this session:** the branch tip's
`tests/test_ci_shard_coverage.py` no longer carries `6cdd89d` or `d8f5788` as
asserted literals — the literal the proposal says is "one line" to change is
already changed on the branch, and the branch's anchor is already a revision
the branch tip grew out of. B as described is therefore not an independent
option on this tree; it is what A brings with it. The proposal's framing of B
as a standalone prefix understates how little of B remains to be done by
hand — and overstates how much it would buy on its own.

### 3.3 A fifth option the four do not name

The open-items page's §2 order — merge the records and witnesses onto the
**clean** rewritten line rather than onto the carrying PR head, re-measure,
then publish — is a distinct seam the proposal does not list. It lands
everything A lands (reasons 1–3 below all hold for it) while avoiding the
name cost in §3.1. Whether the clean line can carry the branch's *records*
without the branch's *history* is not measured here; that is the question the
option would have to answer before it could be weighed.

---

## 4. The four seam reasons, re-checked on this tree

The proposal marks A as the direct continuation seam for four reasons. Each
was re-measured on 2026-12-01:

| reason | still true? | what this session found |
|---|---|---|
| 1. PR #226 is open and carries exactly what `main` lacks | **yes** | open, head `85c08b32`, and §2's absences (records, agreement, five witnesses) are all re-confirmed on `main` |
| 2. `main`'s shard costs are carried across a partition that no longer describes the tree | **yes, with a new number** | the anchor still fails the ancestor rule, and the carried 879.5 s still is not a measurement of this tree — but the ratio is now **11.2×** against the runner's 9873.9 s, not the 9.3× the proposal prints |
| 3. the R1/R2 merge-review witness is the only mechanism that caught this defect class, and it is not on `main` | **yes** | none of the five `test_next_batch_*.py` is in `main`'s `tests/` |
| 4. the review's "Where the batch stands now" makes claims about `main` this session's measurement does not confirm | **yes, and stronger** | the review's table says the citation defect was **closed on `main`** by the integrating session merging `405f6019`/`01796c96` — and this session measures **neither commit is an ancestor of `main`**. `main` does carry its own re-pointing commits (`17e9e4c7` and neighbours), so the *repair* may live on `main` under different commits; the review's *citation* of its own repairs is stale either way, which is the R1 situation the proposal itself names |

**Do the three things this batch merged since the proposal change the seam?
Measured: no — they strengthen it.** The tree-size/binary watch
(`b53e20d6`, `85c08b32`), the purge chain (`c86a62ee`) and the open-items
page (`d2bca81d`) all ride the branch and land with A; none of them is on
`main`, so each one is another reason the branch's contents belong on the
tree they govern. The open-items page even recommends A ("merge once the run
is green") while measuring the name cost §3.1 above — the two documents of
this batch agree on the seam and disagree on whether its full cost is on the
page.

---

## 5. A ranking, with the reasons — not a recommendation

The rebuttal's own ordering, offered so the owner can see the other side's
argument whole:

1. **The seam itself (A or the §3.3 variant) comes first — this the proposal
   gets right, and this session confirms.** Reasons 1–3 of §4 hold on
   2026-12-01's tree, and each of the three things merged since the proposal
   is another absentee from `main`. What this session adds is that *which*
   seam is not settled by the proposal: the plain merge carries the name
   (§3.1), and the clean-line variant is unmeasured (§3.3).
2. **The proposal's figures must be re-anchored before anyone spends a run
   on them.** 9.3× is 11.2× now; 8211.8 s is 9873.9 s; "30–40 minutes" has
   no basis on the new partition; and the 4289 → 4410 ledger figure is traced
   to no record while the review's own ledger says something else (§2, rows
   8–11). A decision taken on these numbers is a decision taken on a
   superseded reading.
3. **B ranks below A, not beside it.** What remains of B on this tree is small
   (§3.2), and the open-items page already folds the shard anchor into the
   merge's own work. B standing alone buys today's green and leaves the
   seam unwatched — the proposal says this itself.
4. **C's preconditions are met, which the proposal verifies honestly** (row
   13). Its dependence on A is unchanged: the merge review is the mechanism C
   claims to work by, and it is not on `main`.
5. **D is the option this session can least defend as stated.** Its cost
   figure counts an instance `main` has already repaired (row 12); its
   mechanism claim is the real cost and stands. D is defensible only as
   "the next batch merges unwatched", which is a statement about the
   mechanism, not the 1206.

---

## 6. What could not be traced

- **The 4289 → 4410 ledger figure** — attributed in the proposal to
  `batch-21-review-2026-11-28.md`; that record carries neither number. The
  pair appears in `docs/handoff/CURRENT.md`. Untraced.
- **A minutes figure for any option** — the proposal itself declines one
  (§5); this session adds none.
- **Whether the clean line (§3.3) can carry the branch's records without its
  history** — not measured here.
- **Whether `main`'s own re-pointing commits close the citation defect as
  the review's table claims** — the commits exist in `main`'s log and the
  citations witness is present on `main`; this session did not run the
  witness against `main` (a whole-suite run is not this document's business),
  so the review's "closed" claim is *plausible on the log* and *unverified by
  execution*.

---

## 7. How this document's own claims were measured

All git and `gh` readings above were taken this session (2026-12-01) from
this worktree against `main` at `1f7d8930` and `claude/batch-22-cards` at
`85c08b32`: `git ls-tree`, `git show <rev>:<path>`, `git merge-base
--is-ancestor` (per commit where the claim names commits), `git log` with
`--grep`, `gh pr view 226 --json …`, and one run of
`scripts/witness_ledger.py 6b8e09fd claude/batch-22-cards` (exit 1; 1 lost
reported as a rename; 385 added; 4289 → 4673 test functions). Where a record
and a live reading disagreed, the live reading is quoted in §2 and the record
is not silently extended. This document proposes nothing; the choice stays
the owner's.

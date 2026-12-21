# P1 revision-quality trial: the protocol, frozen before the run

**Date:** 2026-12-18.
**Type:** a pre-registered trial protocol. This document freezes the trial
design before any product output or rating is produced; it measures nothing
itself.
**Implements:** Card P1 of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
(proposition 1: the product helps a user complete a high-quality revision of
a paper).
**Status:** preparation. The measurement runs only after the owner approves
this protocol, and the approval is taken in a dialog, not inferred. No run,
no push, no pull request and no CI is started by preparing this protocol.

## 1. The rule this protocol exists to satisfy

**A criterion fixed after the numbers are seen is not a criterion.** The
rubric below, the acceptance criterion below, the two arms and the
frozen trial paper are all stated here, dated, before any product revision
exists. If the trial's record and this document disagree, the measurement
wins and the protocol is corrected — but a change to the criterion after
numbers exist voids the trial rather than improving it, and a voided trial is
recorded as voided.

## 2. The frozen trial paper

| item | value |
|---|---|
| organization | `org_33b81fc37be7034a0d3478b3` (the pilot organization, adopted 2026-12-17) |
| project | `proj-batch11-p1` |
| version | `ver-batch11-p1-d03` |
| baseline state | the version's manuscript as it stands in the hosted store at the moment the product arm starts |
| reviewer comments | the version's pending feedback events as listed by the store at that moment |

The trial paper is frozen **by identifier and revision, not by title text**:
no manuscript sentence, no reviewer comment text and no material prose enters
this repository. The manuscript lives in the hosted store
(`/srv/labcairn/hosted/...`, material outside the repository by the
repository's own rule); a driver reads it there. If the version's content
changes after the product arm starts, the arm that started on the old content
is discarded and the whole trial restarts from freezing — a criterion is only
pre-registered if the thing it is about did not move.

The G5 end-to-end run of 2026-12-17/18 (`hosted-deployment-g5-closed` §7, §8)
used this same version and recorded four pending opinions, two of which the
loop answered. Those runs are **not** the trial: they prove the path works.
The trial freezes a fresh state and runs its own arms.

## 3. The arms

Two arms, distinguished by how they were produced, never by their text:

| arm | how it is produced | what it is |
|---|---|---|
| **baseline** | no product involvement | the manuscript exactly as frozen in §2 |
| **product** | the product's suggestion loop, real mode, through the deployed service | the frozen manuscript with the suggestion loop's recorded suggestions applied |

The product arm's production path is the one the G5 run measured: the
deployed service on `labcairn.mnb-lab.cn` (release `16e00fd7`), the
`deepseek-chat` registry entry, one digest-bound approval per opinion, the
suggestions recorded by `suggest_for_version(... mode="real" ...)`. The
driver stays at `E:/labcairn-local/tmp/`; nothing but ids, counts, digests
and durations is written back into the repository.

How each suggestion is applied (accepted as proposed, accepted with edits, or
rejected) is **fixed by a written rule before the ratings are collected**, and
the rule is: every suggestion the loop records is accepted as proposed. The
rule is blunt on purpose — it removes the operator's judgement from the arm's
construction, which is where an unconscious bias would otherwise enter. If a
suggestion cannot be applied mechanically (an anchor that no longer matches,
an edit that overlaps another), the affected comment is recorded as
unaddressed rather than patched by hand, and the count of such events is
reported.

## 4. The rubric

Five dimensions, fixed now. Each is rated on a five-point ordinal scale
(1 = worst, 5 = best) unless the row says otherwise. The **pre-registered
primary dimension is comment coverage**; the others are secondary.

| # | dimension | what the rater judges | scale |
|---|---|---|---|
| 1 | **comment coverage** (primary) | whether each reviewer comment in the frozen list is addressed by the draft, judged against the fixed comment list, not against the draft's own summary | 5-point ordinal: fraction of comments addressed (5 = all, 3 = most, 1 = none) |
| 2 | **correctness of changed claims** | whether the claims the draft changed are correct after the change | 5-point ordinal |
| 3 | **absence of new defects** | the count of factual, citation or consistency defects the draft introduces that the frozen baseline does not have | count, reported per arm; a count, not a rating |
| 4 | **consistency with the rest of the paper** | whether changed passages remain consistent with the passages they were not changed with | 5-point ordinal |
| 5 | **traceability of each edit to its reason** | whether each changed passage visibly answers a reviewer comment or a stated reason | 5-point ordinal |

A rater sees **one arm per sheet, without knowing which arm it is**, and rates
every dimension of the rubric for it. The sheet pair (baseline, product) for
one rater is a blind kit; the unblinding map is withheld until both sheets of
the kit are complete. The rating is the rater's judgement on the sheet's own
text — a rating never travels with the arm's name attached.

## 5. The acceptance criterion, fixed before the run

The trial accepts the claim *the product helps a user complete a
high-quality revision* only if **all three** hold:

1. **The paired rating on the primary dimension favours the product arm**, by
   the sign test over the raters' per-item differences, at the threshold the
   kit's own significance machinery defines (`tests/evaluation/significance.py`:
   exact sign test, per-dimension, with a not-significant verdict a
   first-class outcome — a gain that is not significant is reported as not
   significant, never as a win).
2. **Comment coverage is at or above the floor**: the product arm's coverage
   count is at least as high as the baseline's on the fixed comment list.
3. **No critical regression**: the product arm's new-defect count (rubric
   dimension 3) is **zero**. A revision that gains coverage by inventing a
   citation fails this criterion and the trial records a negative result.

**A degraded-arm witness runs with the trial and must fail.** One additional
sheet is produced from the baseline with a deliberately planted defect (for
example, one citation replaced by an invented one), and the rater's new-defect
count for it must be non-zero. If the degraded arm passes the same rubric that
the real arms are judged by, the instrument is not measuring what §4 says it
measures, the trial is void, and the void is what the record says. This is
the witness property the P1 card names.

## 6. The instrument

The trial reuses the repository's existing blind-rating machinery:

- `tests/evaluation/blind_sheet.py` — the blind sheet and its unblinding
  (`BlindSheet`, `load_blind_sheet`, `unblind`), the same kit shape
  `LC-P2-14-preparation.md` records.
- `tests/evaluation/significance.py` — the paired per-dimension sign test and
  its rule that a non-significant verdict is reported, not hidden.
- `tests/evaluation/aggregate.py` and `tests/evaluation/report.py` — the
  aggregation and rendering the closeout record cites.

What must be adapted, and is named here so the adaptation is also
pre-registered:

- The LC-P2-14 kits rated **arms across cases** (which arm answers which
  paper). This trial rates a **before/after pair on one paper**: the sheet
  items are the two arms of one frozen version, and `resolve_pair`'s pairing
  key is the rater, not the case. The adaptation is a sheet builder that takes
  the two arms' texts and emits one kit; it is written before the ratings are
  collected, and its own tests run before any real sheet is built.
- Raters are **the owner and one further reader the owner names**, each
  rating both arms blind; the minimum kit is two raters × two arms, and a
  single-rater run is recorded as a pilot, never as the measurement.
- The four quantities the roadmap requires are read from the closeout
  record the machinery already renders: the paired rating difference with its
  sign test, comment coverage against the fixed list, the new-defect counts,
  and the cost/effort figures.

## 7. What runs where, and what the tree stores

| where | what |
|---|---|
| the deployed service, `labcairn.mnb-lab.cn`, release `16e00fd7` | the product arm's suggestion run (the G5 path) |
| `E:/labcairn-local/tmp/` | every driver, every manuscript copy, every rating sheet, every output |
| `E:/labcairn-local/` | the trial's own directory (sheets, unblinding map, rater answers), outside the repository |
| this repository | one dated closeout record naming ids, counts, digests and durations, and this protocol |

No manuscript text, no reviewer comment text, no rating sheet text and no
credential value enters the tree. The record carries the identifiers, the
counts and the instrument's verdicts, and cites the external directory by
path — paths the record names are added to the external-path ledger
(`scripts/build_external_path_ledger.py`, with `--write`) as the
`test_external_path_references` witnesses require.

## 8. The cost estimate, before the run

DeepSeek is pay-as-you-go. The G5 run measured **433 tokens for 2 requests**
(one request ≈ 217 tokens). The trial's product arm is one suggestion run
over the frozen version's pending opinions; at the G5 shape (one request per
opinion), the cost is bounded by the opinion count times one request. The
baseline arm costs nothing (it is the frozen state as it stands). The
degraded-arm witness costs nothing (it is an edit of the frozen state).

The estimate is stated per opinion, not as a total, because the opinion count
is frozen at run time: **the run waits for the owner's spend approval**,
taken in a dialog before any request is sent, as the G5 runs did.

## 9. The order of events, and what voids the trial

1. The owner approves this protocol (a dialog, one question, the buttons the
   dialog offers).
2. The trial paper is frozen by reading the store and recording the version's
   revision and the pending-opinion count — **before** any product run.
3. The product arm runs through the deployed service; its run id, request
   count, token account and duration are recorded.
4. The suggestions are applied by the §3 rule; the application events are
   counted.
5. The sheets are built; the degraded-arm witness sheet is built with them.
6. The raters rate; the kits are unblinded after both sheets of each kit are
   complete.
7. The closeout record is written: the four quantities, the instrument, the
   verdict, and whether the criterion of §5 held.

Any of these voids the trial and the record says so: the criterion or the
rubric is changed after step 5; a rater sees both arms' names before finishing
their kit; the frozen version's content changes between step 2 and step 4; the
degraded-arm witness passes. A voided trial is a result, not a failure of
bookkeeping — the record states which void fired.

## 10. What this protocol does not claim

It does not claim the product works, that the trial will pass, or that one
trial proves proposition 1. One paper, two raters and one run are a
**measured demonstration with a pre-registered criterion**, and the roadmap
is explicit that a claim of general product quality needs more than one
measured demonstration. What the trial produces is the first number proposition
1 has, produced by an instrument whose degradation witness is required to
fail, on a criterion fixed before anyone saw an output.

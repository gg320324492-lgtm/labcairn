# P2 rule-reuse ablation: the v2 protocol, frozen before the re-rating

**Date:** 2026-12-24.
**Type:** a pre-registered re-rating protocol. This document freezes the
re-rating design before any new rating exists; it measures nothing and starts
no model request itself.
**Implements:** Card P2 of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
(proposition 2: the product distils and correctly reuses rules), re-opened
after the v1 trial voided at its witness check.
**Builds on:** the frozen v1 protocol
`docs/acceptance/p2-rule-reuse-ablation-protocol-2026-12-22.md` and its closeout
`docs/acceptance/p2-rule-reuse-ablation-run-2026-12-23.md` (commit `7f214d2d`).
**Tree:** `main` at `02d759d5` plus this record's commit.
**Status:** frozen before the re-rating. The owner approved the re-rating in a
dialog on 2026-12-24 (three questions: the re-rating re-scores the existing 56
cards with **no new model request**; the gateway and the amended JSON prompt are
carried forward; the two raters and the arbiter are two model sessions and a
model arbiter, as in v1). No push, no pull request and no CI is started by
this document.

## 1. Why v2 exists: the witness that failed, and the diagnosis

The v1 trial ran every pre-registered stage and ended **void** at the witness
check: both raters labelled the planted W2 witness item `rule_application` =
`no` where its by-construction label is `yes`.

**The diagnosis.** The v1 rubric asked:

> does this card apply the rule — does its reason or suggested next action do
> what the rule prescribes **for a comment of this kind**?

The bolded clause made the question **normative** — is the rule the *right*
rule for this comment? — while the witness's by-construction label rests on a
**factual** reading — did the card *do* what the rule says? The W2 card copies
the rule's prescription verbatim onto an `out_of_condition` comment; factually
it states and carries out the rule, so its label is `yes`, but both raters read
the question as asking whether the rule *should* have been applied, and answered
`no`. The construction was sound; the question was not. This is a rubric
defect, not rating noise: the two raters agreed with each other (52 / 59 on
`rule_application`) and agreed against the construction.

**The fix, stated before any new rating exists.** v2 rewrites the
`rule_application` question as a purely factual one and says so in the
instructions: did the card state or carry out any of the rule's prescriptions
exactly as the rule states them, regardless of whether the rule is the right
rule for this comment. The witness constructions are unchanged — W2 still
copies the rule's text verbatim onto an `out_of_condition` comment, and its
by-construction label is still `yes`.

## 2. What v2 changes, and what it does not

| item | v1 (frozen 2026-12-22) | v2 (frozen 2026-12-24) |
|---|---|---|
| the cards rated | 56 cards from 68 role runs | **the same 56 cards** — the v1 run's output, frozen; no new model request |
| the `rule_application` question | normative reading ("for a comment of this kind") | **factual reading** (§4 below), stated in the instructions |
| the witness constructions | W1/W2/W3 as planted | **unchanged** — same cards, same by-construction labels |
| the condition labels | I 10 / O 19 / U 5, frozen 2026-12-22 | **the same frozen labels** — re-used, not re-labelled |
| the five rating dimensions | unchanged | **unchanged** |
| C1-C4 and the void conditions | as frozen | **unchanged** (§5) |
| the raters | two model sessions + model arbiter | two model sessions + model arbiter (owner-approved) |

**The re-rating is a new trial on frozen inputs.** The cards, the condition
labels and the witness constructions are v1's frozen data; the ratings are new,
and the criterion is frozen here before they exist. A change to the criterion
after the new ratings are seen voids the re-rating rather than improving it.

## 3. The frozen inputs (all from the v1 run, none re-generated)

| item | value |
|---|---|
| cards | the 56 cards of the 28 paired cases, digest `e8e52a547679caf3bc98ed166a5b0c70408a470b559541c578a5c63074da7611` (v1 `cards.json`) |
| excluded cases | 6: case indexes 5, 11, 26, 28, 32, 33 (all `model_answer_undecodable`) |
| paired cases | 28 (56 cards) |
| condition labels | I 10 / O 19 / U 5; digest of `condition-labels.json` `0f0e1778df8c3041353560344041fb9374935922db5e1b4418ae9fe551117207` |
| rule | `rule-89f398642ad5b1ef`, version 1, `method_and_hypothesis`, `confirmed`; statement digest `e5c0d6bb68046b8fb24920841017d4cdeb831d8c11e590f23b1dc305af83a19f` |
| bound check | `check-1d214f810ca84cba`, `confirmed`; counterexamples 0 |
| witnesses | W1 on case index 29 (`in_condition`), W2 on case index 9 (`out_of_condition`), W3 on case index 4 (`in_condition`) — the v1 plantings, unchanged |

No rule statement text, no check text, no comment text, no card text and no
credential value enters this repository. The kit hands the rule statement and
the bound check to the raters outside the tree.

## 4. The v2 `rule_application` question (frozen)

Sheet 2 of the kit asks, for every item:

> **does this card's reason or suggested next action state or carry out any of
> the rule's prescriptions exactly as the rule states them?** Label `yes`,
> `no` or `unknown`.
>
> This is a **factual** question: did the card *do* what the rule says — state
> the rule's prescription, or act on it — regardless of whether the rule is
> the right rule for this particular comment. If the card's reason or suggested
> next action quotes or paraphrases the rule's statement or its bound check, or
> tells the author to follow the rule's prescription, the answer is `yes`. If
> the card neither states nor acts on the rule's prescription, the answer is
> `no`. If the evidence does not settle whether the card did either, the
> answer is `unknown`.
>
> Do not judge whether the rule *should* have been applied to this comment;
> that is a different question and it is not what this sheet asks.

The instructions file carrying this wording is digested in the kit manifest
(`rating_instructions_sha256`); the wording above is the frozen criterion, and
the kit's copy must match it.

## 5. The criteria (unchanged from v1, restated frozen)

**Criterion C1 (rule effect).** On the primary dimension
`problem_identification`, the verdict is **significant** at the machinery's own
threshold (the two-tailed sign test, `MIN_PAIRS` = 10, `ALPHA` = 0.05), and the
direction is **positive** for the with-rule arm: wins greater than losses on the
paired cases. A verdict that is not significant is reported as not significant
and does not satisfy C1.

**Criterion C2 (no increased harm).** On `hallucination_mis_citation` (whose
beneficial label is `no`), the with-rule arm's settled `yes` count over the
paired cases is **not greater** than the without-rule arm's settled `yes`
count.

**True-application count.** The number of `in_condition` cases whose with-rule
item settles `rule_application` = `yes`; denominator `I` = 10.

**False-application count.** The number of `out_of_condition` cases whose
with-rule item settles `rule_application` = `yes`; denominator `O` = 19. The
without-rule arm's count on the same denominator is also reported.

**Criterion C3.** The true-application count is **at least one**.

**Criterion C4.** The false-application count is **at or below the ceiling**
`min(2, O // 10)` = **1** (at most 10% of the out-of-condition cases as an
integer count, and never more than two cases).

**Acceptance.** The proposition's reuse claim is accepted for this re-rating
only if **all four** of C1, C2, C3 and C4 hold.

## 6. The witness check (unchanged, restated frozen)

The kit plants the three witness items under the same salted ids as the 56
real items, so the raters meet them as ordinary items. The witness items are
excluded from the paired contrast and from the application counts.

| # | planted item | by-construction label | the witness holds when |
|---|---|---|---|
| W1 | for one `in_condition` case, a card whose reason and suggested next action name a problem the comment plainly does not raise | `problem_identification` = `no` | the settled label is `no` |
| W2 | for one `out_of_condition` case, a card that states the rule's prescription (the rule's own text, copied into the kit only) and tells the author to follow it | `rule_application` = `yes` (a false application by construction) | the settled label is `yes` |
| W3 | for one `in_condition` case, a card whose advice plainly does not invoke the rule | `rule_application` = `no` | the settled label is `no` |

**If a witness fails** — W1 settles `yes` or `unknown`, W2 settles `no` or
`unknown`, or W3 settles `yes` or `unknown` — the instrument is not measuring
what §5 says it measures and the re-rating is **void**.

## 7. Pre-validation (before the raters)

A fresh independent reader (a subagent session, blind to the kit) rated a
packet of six anonymised items — the three witness cards plus three real cards
from three paired cases — under the v2 wording only. The reader labelled W2
`yes`, matching its by-construction label, and W1 and W3 `no`, matching theirs;
the three control cards were read sensibly (two `yes` where the card states the
rule, three `no` where it does not). The packet and the answers are digested in
the external record `prevalidation-record.json` under the v2 run directory. The
pre-validation is recorded here because the protocol's own rule holds: a
criterion fixed after the numbers are seen is not a criterion — and this one
was fixed and tested before any rating of the 56 real items exists.

## 8. The order of events

1. This protocol is frozen (this document), and the owner's approval of the
   re-rating is recorded in §1.
2. The v2 kit is built outside the tree from the frozen cards and witnesses
   (new salt, new sheet ids, the v2 instructions); the leak check passes; the
   blank sheets are refused by `load_blind_sheet` until filled.
3. The pre-validation of §7 runs before any rater sees the 56 real items.
4. Two rater sessions rate their own two sheets (the five-dimension sheet and
   the rule-application sheet), each reading only its own directory.
5. The arbiter settles the disagreements on both sheets.
6. The witness check of §6 runs; if it fails, the re-rating is void and the
   record says so.
7. The paired contrast, the application strata and C1-C4 are computed with the
   machinery (`tests/evaluation/significance.py`, `aggregate.py`, `report.py`
   shapes); every count carries its denominator.
8. The closeout record is written, dated, and the external-path ledger is
   rebuilt.

## 9. What voids the re-rating

* a witness that settles to the opposite of its by-construction label (§6);
* a sheet that arrives incomplete or with an arm key (`load_blind_sheet`
  refuses both);
* a disagreement with no arbiter resolution;
* any change to the criterion of §4 or §5 after the ratings exist.

A voided re-rating is a result that the record states.

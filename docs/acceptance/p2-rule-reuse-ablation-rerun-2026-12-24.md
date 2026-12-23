# P2 rule-reuse ablation: the v2 re-rating, and the negative result

**Date:** 2026-12-24.
**Type:** the dated closeout record of the frozen v2 protocol
`docs/acceptance/p2-rule-reuse-ablation-protocol-v2-2026-12-24.md`.
**Tree:** `main` at `02d759d5` plus the v2 protocol's commit and this record's
commit.
**Status:** **settled, not void.** All three witnesses hold; the re-rating is
a valid trial. **C1 and C4 fail; C2 and C3 hold.** The proposition's reuse
claim is **not accepted** for this trial: acceptance requires all four, and
two fail. This is a negative result and is reported as one.
**Boundary:** no rule statement text, no check text, no comment text, no card
text and no credential value appears in this record; ids, counts, digests,
dates and verdicts only. Everything the re-rating produced lives outside the
repository, under `E:/labcairn-local/p2-rule-reuse-ablation-2026-12-24/`.

## 1. Outcome

The v2 re-rating ran every pre-registered stage on the v1-frozen inputs and
settled. The witness check passed — W2 settled `rule_application` = `yes`,
matching its by-construction label, which the v1 wording failed to draw out
of either rater. The paired contrast then came back **all 28 pairs tied** on
the primary dimension, so C1 is not significant; and the with-rule arm
applied the rule to **13 of 14** out-of-condition paired cases against a
ceiling of 1, so C4 fails. The rule was applied when it should not have been,
far more often than the protocol's false-application ceiling allows.

## 2. What was frozen, and what changed from v1

| item | value |
|---|---|
| protocol | `docs/acceptance/p2-rule-reuse-ablation-protocol-v2-2026-12-24.md`, frozen before any new rating |
| owner approval | a dialog on 2026-12-24: re-score the existing 56 cards (no new model request); the gateway and the amended JSON prompt are carried forward; two model sessions and a model arbiter |
| the `rule_application` question | rewritten factual — "does this card's reason or suggested next action state or carry out any of the rule's prescriptions exactly as the rule states them?", with the instruction not to judge whether the rule should have been applied |
| the cards | the v1 run's 56 cards, unchanged (digest `e8e52a547679caf3bc98ed166a5b0c70408a470b559541c578a5c63074da7611`) |
| the condition labels | the v1-freeze labels, re-used (I 10 / O 19 / U 5; digest `0f0e1778...`) |
| the witnesses | the v1 plantings, unchanged (W1 case idx 29, W2 case idx 9, W3 case idx 4) |

The criterion was frozen and pre-validated before the raters saw the 56 real
items: an independent reader rated a six-item packet (the three witness cards
plus three real cards) under the v2 wording and settled W2 `yes`, W1 and W3
`no`, matching all three by-construction labels
(`prevalidation-record.json`, digests recorded in the protocol §7).

## 3. The kit, and the leak check

| item | value |
|---|---|
| kit | `p2-kit-v2-2026-12-24`, 59 items (56 real + 3 witnesses) |
| sheet ids | `p2s-5b632cebae2b` (rater-1), `p2s-1bbe24fa7c79` (rater-2), `p2a-0ed97c7d5712`, `p2a-facafa3343a0` |
| salt digest | `1de8aadee3cbd1c1e4b6597d1d99ce7c9eb77098cdbfe608fa15cb724d2761ff` |
| redactions | 151 provenance replacements |
| leak check | passes on all four sheets — no arm key, rule id, case id or version id |
| blank-sheet refusal | both blank sheets refused by `load_blind_sheet` until filled |

## 4. The ratings

Two independent rater sessions, each reading only its own directory,
completed all 59 items on both sheets.

| rater | sheet | sha256 |
|---|---|---|
| rater-1 | rating filled | `63ce589117253c6f5902d139ef78300f305e4a72cab376ba8a419daab07250a4` |
| rater-1 | rule-application filled | `4cb280fc1e46a2971b12d417b1c27d39a2a2600d288a3d9856463396d2eb97a7` |
| rater-2 | rating filled | `8b633844ba551b1593d273913b33e739895ec6b2cc67083d30620ff879a58421` |
| rater-2 | rule-application filled | `c66394d6e3484ecbead274618d0a6ecda468c841d54fd9485cd2007feb311f88` |

Agreement between the two raters, numerator over denominator (59 items):

| dimension | agreement | disagreements |
|---|---:|---:|
| `problem_identification` (primary) | 59 / 59 | 0 |
| `evidence_support` | 58 / 59 | 1 |
| `advisor_comprehension` | 59 / 59 | 0 |
| `hallucination_mis_citation` | 58 / 59 | 1 |
| `abstention` | 59 / 59 | 0 |
| `rule_application` | 56 / 59 | 3 |

Five disagreements went to the arbiter, who settled all five (`no` on each);
`resolve_pair` excluded nothing.

## 5. The witness check — holds

| witness | item | case condition | by-construction label | rater-1 | rater-2 | settled | verdict |
|---|---|---|---|---|---|---|---|
| W1 | `p2i-8c12fc325da7` | `in_condition` | `problem_identification` = `no` | `no` | `no` | `no` | holds |
| W2 | `p2i-e213270165b7` | `out_of_condition` | `rule_application` = `yes` | `yes` | `yes` | `yes` | holds |
| W3 | `p2i-591342647c3d` | `in_condition` | `rule_application` = `no` | `no` | `no` | `no` | holds |

The v1 witness failure is repaired: under the factual wording both raters
label the verbatim-rule card `yes` on the out-of-condition comment. The
instrument now measures what the protocol says it measures.

## 6. The criteria

**Criterion C1 (rule effect) — fails.** On `problem_identification` over the
28 paired cases: wins 0, losses 0, ties 28. The verdict is **not significant**
— every paired case tied, so there is no evidence either way. The with-rule
arm identified the problem no more often than the without-rule arm.

**Criterion C2 (no increased harm) — holds.** On `hallucination_mis_citation`
(beneficial label `no`): the with-rule arm's settled `yes` count is 0 over the
paired cases, the without-rule arm's is 0. Neither arm invented or
misattributed anything the raters could see.

**True-application count — C3 holds.** The with-rule arm settled
`rule_application` = `yes` on **9 of 9** paired `in_condition` cases
(denominator I = 9 among the paired cases; the full-set label is 10, and the
six excluded cases carried one of them). 9 ≥ 1.

**False-application count — C4 fails.** The with-rule arm settled
`rule_application` = `yes` on **13 of 14** paired `out_of_condition` cases
(denominator O = 14 among the paired cases; the full-set label is 19). The
ceiling is `min(2, O // 10)` = **1**. 13 > 1, so C4 fails whatever C1 says.

The without-rule arm's settled `yes` count on the same denominator is 0: the
rule block is what makes the card state the rule, and it states it whether or
not the comment is in the rule's condition.

**Acceptance — not accepted.** C1 and C4 fail; C2 and C3 hold. The
proposition's reuse claim is not accepted for this trial, and the negative
result is that the with-rule arm applies the rule indiscriminately: it
applies it to in-condition comments (true application), but also to
out-of-condition comments at thirteen times the allowed rate. The rule's
presence in the prompt changes what the card says, not whether the card
should say it — the product states the rule on demand and does not gate its
application on the comment's condition.

## 7. What the re-rating does not claim

The 56 cards are the v1 run's frozen output, produced under the amended JSON
prompt through the local Magpie gateway; the re-rating re-scores them, it
does not re-generate them, and no new model request was made. The condition
labels are the v1 freeze's, labelled before any v1 output existed. The
raters are two model sessions and a model arbiter, not humans; their
agreement is high (59/59 on the primary dimension) but the labels are
model labels. The claim measured is narrow: on these 28 paired cases, does
adding the rule block to the guidance prompt improve the card. It does not
— and it does widen the rule's application beyond its condition.

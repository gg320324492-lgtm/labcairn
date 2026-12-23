# P1 revision-quality blind trial: the closeout record

**Date:** 2026-12-24.
**Type:** the outcome record of the frozen P1 revision-quality trial
(`docs/acceptance/p1-revision-trial-protocol-2026-12-18.md`), written after
the three raters returned the five sheets of kit `p1-kit-2026-12-22`.
**Status:** collected, unblinded once, tested, and judged. **The trial does
not accept proposition 1**: criterion 1 of protocol section 5 fails — the
paired gain on the primary dimension is not significant. Criteria 2 and 3
hold, and the degraded-arm witness holds. This is a negative result reported
with its numbers, not a voided trial.
**Predecessor:** `docs/acceptance/p1-blind-ratings-2026-12-24.md` recorded the
blocked state on the same day; this record supersedes its section 1 only.

## 1. What was collected

The three rater cards run on 2026-12-24 returned all five sheets in place.
Each returned sheet was validated before it was believed:

- digest changed relative to the blank sheet's digest recorded in the
  predecessor record — a filled sheet is a different file (digests below);
- no arm key (`arm`, `arm_id`, `arm_key`, `assigned_arm`, `deanonymized`)
  anywhere in the document, checked by exact key;
- all five rating keys present and non-null on every item;
- domain check: the four ordinal dimensions integers 1-5,
  `absence_of_new_defects` a non-negative integer.

| sheet | rater | arm (after unblinding) | sha256 of returned sheet |
|---|---|---|---|
| `p1s-7ee1c822a285` | `rater-a` | baseline | `c26f58f928a748036be2a130449c76213b68e84aa8157d213871d3784ede4fb1` |
| `p1s-f4cf3523aeca` | `rater-a` | product | `9bb069f8ce16c4efad3624e0359fdb1798b8cca8903b6fc0ead855d4403a973a` |
| `p1s-365889b50ba5` | `rater-b` | baseline | `3c25f5ac9fd77971daa7ad69d7a43dd406e029ea23aa2172d1a8d9381580a204` |
| `p1s-a10c4d5bf583` | `rater-b` | product | `25d87c3bc04e596c2788113bdf80b489aeac5c280dcb88346ba98ab0418baa71` |
| `p1s-ad69679a8f78` | `rater-c` | degraded (witness) | `28cc06b5532c70e3f52a1a5a2795ee57efe783136f00017ac124a74601c7dcb1` |

Unblinding happened once, after validation, against
`withheld/unblinding.json` (digest `77780dafc11a207ed8f241998cedfaadd6cbae34ddbc196e9b2ae59f1f61fe74`,
unchanged since the kit was built). The pairing used is the map's and
nothing else's: `rater-a` pairs `p1s-f4cf3523aeca` (product) against
`p1s-7ee1c822a285` (baseline); `rater-b` pairs `p1s-a10c4d5bf583`
(product) against `p1s-365889b50ba5` (baseline).

## 2. The paired differences, per dimension

Per-rater item differences (product minus baseline), four ordinal
dimensions, two paired rater slots:

| dimension | rater-a diff | rater-b diff | wins | losses | ties |
|---|---|---|---|---|---|
| `comment_coverage` (primary) | +1 | +1 | 2 | 0 | 0 |
| `correctness_of_changed_claims` | +2 | +3 | 2 | 0 | 0 |
| `consistency_with_rest_of_paper` | +2 | +1 | 2 | 0 | 0 |
| `traceability_of_each_edit_to_its_reason` | +2 | +4 | 2 | 0 | 0 |

## 3. The sign test, and why its verdict is what it is

The test is the exact two-tailed sign test, computed from
`tests/evaluation/significance.py`'s `_binomial_two_tail` (binomial
coefficients and nothing else). Its rule travels with it: **fewer paired
cases than `MIN_PAIRS` — 10 in that module — is not significant by rule,
not by arithmetic**, because a sign test over two pairs can name a p-value
that means nothing. Two pairs is the denominator this trial has, so the
verdict is not-significant by rule; the arithmetic agrees (2-0 over two
pairs is p = 0.5). Every dimension is 2-0 in favour of the product arm and
**none is significant**.

This is the honesty clause the machinery exists to protect: a gain that
is not significant is reported as not significant, never as a win.

## 4. The three criteria of protocol section 5

| criterion | result |
|---|---|
| 1. paired rating on the primary dimension favours the product arm, significant | **FAILS** — `comment_coverage` is 2-0 in favour (product 2, 2 vs baseline 1, 1) but not significant (2 pairs < 10) |
| 2. comment coverage at or above the floor | **HOLDS** — product coverage 2, 2 >= baseline 1, 1 on the fixed 4-comment list |
| 3. no critical regression: product new-defect count zero | **HOLDS** — `absence_of_new_defects` is 0 on both product sheets |

## 5. The degraded-arm witness

The witness sheet `p1s-ad69679a8f78` carries the planted defect: one
citation replaced by an invented future-dated citation, one occurrence in
paragraph 170. The rater's `absence_of_new_defects` for it is **1** —
non-zero, as the protocol requires. **The witness holds**: the instrument
is measuring what section 4 says it measures, and the trial is not void.
The witness sheet's other four dimensions (2, 2, 2, 2) are recorded for
completeness; the protocol names only the defect count as the witness
property.

## 6. Verdict

**The trial does not accept proposition 1.** Criterion 1 fails: the
product arm is preferred on every dimension by both raters, but two paired
raters cannot carry a significant verdict under the machinery's own
smallest-honest-denominator rule. Criteria 2 and 3 hold and the witness
holds, so this is a measured negative result on the significance clause —
not a voided trial, not an instrument failure, and not a win rounded up.

What the numbers do support, stated at their own strength: both raters
preferred the product arm on all four ordinal dimensions; the product arm
addressed more of the fixed comment list than the baseline did; and it
introduced no new defects on the raters' counts. What they do not support:
a claim of statistical significance at this denominator. A third rater
slot would not change the rule — it is the denominator of ten the module
sets, and a bigger kit is a different trial.

## 7. Instrument notes

- `tests/evaluation/blind_sheet.py`'s `load_blind_sheet` still does not
  fit this kit (LC-P2-14 binary dimensions); the collection validated the
  sheet shape, arm-key absence and rating domains itself and reused only
  `unblind`'s map shape and the arm-key refusal list. Confirmed again on
  the returned sheets.
- `tests/evaluation/aggregate.py` and `tests/evaluation/report.py` are
  the G1/G2 gate aggregators and were not reused: their inputs are that
  gate's run records, not blind-sheet ratings. The P1 aggregation is
  section 2 of this record and its rendering is this document.
- No manuscript sentence, no reviewer comment text and no rating prose
  enters the tree: the sheets, the unblinding map and the raters'
  reasoning stay outside the repository.

# P1 revision-quality blind trial: collection is blocked pending the raters

**Date:** 2026-12-24.
**Type:** an acceptance record of the collection state, written on the day the
raters were assigned. It records a blocked state, not a result: no rating has
been collected, no arm has been unblinded, and no claim about proposition 1 is
made or implied here.
**Implements:** Card P1 of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`, through the
frozen protocol `docs/acceptance/p1-revision-trial-protocol-2026-12-18.md` and
the kit record `docs/acceptance/p1-revision-trial-kits-2026-12-22.md`.
**Status:** BLOCKED — awaiting the three raters. This record is a dated pointer
to what is waiting, where the sheets live, and the procedure the collection
follows when it happens. It is not evidence of a verdict.

## 1. Why it is blocked

The five sheets of kit `p1-kit-2026-12-22` were verified on 2026-12-24 to be
**blank**: every one of the five rating keys of every item is `null`, in all
five sheets. No manuscript sentence, no reviewer comment text and no rating
value enters this record or the tree; the sheets and the unblinding map live
outside the repository, as the protocol and the kit record require.

The owner decided in a dialog on 2026-12-24 that the three rater slots are
carried by three independent model sessions acting as three different
viewpoints (rater-a and rater-b rate the paired arms, rater-c rates the
witness sheet). Three "measurement and record" cards were proposed for that
purpose and were **not yet started** at the time this record was written:

| card | slot | sheets |
|---|---|---|
| P1 blind rating rater-a | `rater-a` | `p1s-7ee1c822a285`, `p1s-f4cf3523aeca` |
| P1 blind rating rater-b | `rater-b` | `p1s-365889b50ba5`, `p1s-a10c4d5bf583` |
| P1 blind rating rater-c witness | `rater-c` | `p1s-ad69679a8f78` (witness) |

Each card rates its sheets in place, without opening the withheld directory,
and reports back ids and numbers only. **A card that has not run has not
rated**, so nothing here is scored and nothing here is paired.

## 2. What is waiting, and where

Kit root (outside the repository):
`E:/labcairn-local/p1-revision-trial/kits/p1-kit-2026-12-22/`.

| path | sha256 (measured 2026-12-24) |
|---|---|
| `sheets/rater-a/p1s-7ee1c822a285.sheet.json` | `fe58e1f649b8ab74e6c2e794904c5d6c9322f02a044a55d0c23a2a2df0a5fe8e` |
| `sheets/rater-a/p1s-f4cf3523aeca.sheet.json` | `0bcb870ad0949a8491d9a5c1862028c954611b9f7ea23f3e22a11db132d86fe6` |
| `sheets/rater-b/p1s-365889b50ba5.sheet.json` | `769a7b67959e5594564f477b8ad7a5ee7c0546e21c37417d7e7efabaa0097fe5` |
| `sheets/rater-b/p1s-a10c4d5bf583.sheet.json` | `094f3d3f2ec93d0e772ae49764979a8a29a269be5bef7ea38b275705adca9289` |
| `sheets/rater-c/p1s-ad69679a8f78.sheet.json` | `949ebf525e3e25933d68312c720543ee3014c5567b9cf4e3c39e96f5d1ffd1fe` |
| `withheld/unblinding.json` | `77780dafc11a207ed8f241998cedfaadd6cbae34ddbc196e9b2ae59f1f61fe74` |
| `withheld/build-manifest.json` | `8838e79bc9b3f910376a5aacf667824d53b537a4c99a3e11477a34f51763fc80` |
| `sheets/RATING-INSTRUCTIONS.md` | `400f5dfd6866a76ca8c6fea6a2794e828a62edc7172e17a69cc9bcd00f44e67f` |

The five digests of the sheets are this record's proof that the sheets the
raters will fill are the sheets the kit record built: a sheet that is filled
changes its digest, so the collection compares each returned sheet against
the digest above before it is believed.

The kit manifest (measured 2026-12-24) states: kit id `p1-kit-2026-12-22`,
protocol `p1-revision-trial-protocol-2026-12-18`, built at
`2026-12-22T01:24:42Z`, 5 sheets (4 rater sheets + 1 witness sheet), 4
comments, 202 paragraphs, and the planted witness defect is one citation
replaced by an invented citation, one occurrence in paragraph 170. The
unblinding map holds the arm of every sheet and item; its digest is above and
its contents never enter the tree.

## 3. The rating procedure the raters follow

Per the kit's `RATING-INSTRUCTIONS.md`, which the raters read in full:

- Each rater rates their own sheets one at a time, without opening
  `withheld/`, so no rater sees an arm label before their slot is complete.
- Every key of the item's `ratings` mapping is filled: `comment_coverage`,
  `correctness_of_changed_claims`, `consistency_with_rest_of_paper`,
  `traceability_of_each_edit_to_its_reason` are integers 1 (worst) to 5
  (best); `comment_coverage` is the primary dimension. `absence_of_new_defects`
  is a non-negative integer count of new factual, citation or consistency
  defects relative to the frozen trial paper — not a 1-5 rating.
- No other field is edited. The witness sheet's planted invented citation must
  make `absence_of_new_defects` non-zero; if a rater scores it zero, the
  instrument is not measuring what protocol section 4 says it measures and the
  trial is void.

## 4. The collection procedure, written before any rating exists

When the three cards have run and the sheets are returned, the collection does
all of the following, in order, and records every count and every verdict:

1. **Validate each returned sheet against the digests in section 2**, and
   check each sheet carries no arm key (`arm`, `arm_id`, `arm_key`,
   `assigned_arm`, `deanonymized`) — a sheet that arrives with one is refused,
   not cleaned.
2. **Check completeness**: all five rating keys present and non-null on every
   item, on every sheet. A missing dimension voids that rater's slot.
3. **Check the witness sheet**: the rater-c sheet's `absence_of_new_defects`
   must be non-zero. Zero is a failed witness and a void trial, recorded as
   such, not repaired.
4. **Unblind** the returned sheets against `withheld/unblinding.json` — after
   the validation above, once, and never before. The arm pairing is the map's
   and nothing else's.
5. **Pair and test** per protocol section 5: the paired per-dimension sign
   test over the raters' per-item differences (`tests/evaluation/significance.py`),
   the comment-coverage floor, and the zero-new-defect regression check; then
   aggregate (`tests/evaluation/aggregate.py`) and render
   (`tests/evaluation/report.py`). A not-significant verdict is reported as
   not-significant, never as a win.
6. **Write the outcome record**: counts, denominators, verdicts, digests —
   with no manuscript text, no comment text and no rating prose.

**One instrument note, carried from the kit record and re-verified on
2026-12-24:** `tests/evaluation/blind_sheet.py`'s `load_blind_sheet` does not
fit this kit. Its `DIMENSIONS` are the LC-P2-14 five binary labels
(`problem_identification` and its four siblings, each yes/no/unknown), and its
loader refuses any rating that is not one of those labels — it would refuse
every one of this kit's ratings. The P1 collection therefore validates the
sheet shape, the arm-key absence and the rating domains itself, and reuses
`blind_sheet.py`'s `unblind` and its arm-key refusal list rather than its
loader. The kit record said so on 2026-12-22; this record confirms the reason
still holds, so the collection does not discover it mid-run.

## 5. What this record is not

- It is not a measurement: no rating exists, so no difference exists, and no
  criterion of protocol section 5 has been evaluated.
- It is not a claim about the product arm, the baseline arm or the witness.
- It does not unblind anything: the arm assignment stays in the withheld
  map, and the digests above identify files, not arms.
- The trial paper, its comments and the apply round's outputs stay outside
  the tree, as they have since the protocol was frozen.

# LC-P4-PILOT - B-1 resolved for the annotated derivative

**Ticket:** LC-P4-PILOT (G2-3, the material the run sent).
**Date:** 2026-12-09.
**Tree:** `claude/kind-khayyam-a85c41`, branched from `bebdd2c2` (`main`).
**Status:** measured, local evidence only. No request was sent, no CI run was
started, nothing was pushed and no pull request was opened.

**What this resolves.** The checklist was run against the annotated
derivative in
[`LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md`](LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md).
Item B-1 failed there because the original and the registered copy carry 0
Word comments and the derivative carries 5. The checklist's B-1 required the
counts to match, the counts did not, and the owner signed the result with
B-1 recorded as `fail`. This record states what the 5 comments are, adopts a
rule for a copy of that kind (an *annotated derivative*), implements the
rule's machine check, and prepares the owner's re-signature. It does not
sign anything.

## 1. The problem, as measured

| document | sha256 | comments |
|---|---|---|
| the advisor's original, located by its recorded digest | `a7a38132cf35d3632c4cb8aacba910994e9ad7e8b27413761260ade2d6502278` | 0 |
| the registered copy `pilot-paper-002` | `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` | 0 |
| the annotated derivative `pilot-paper-002-annotated-20261208` | `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a` | 5 |

The derivative is the registered bytes with a comment layer added: the same
visible text, the same revision counts, the same heading outline, the same
properties, the same header and footer text, and 5 comments that are the
round's own opinions. B-1 as written compares comment counts against the
advisor's original, so it fails the derivative by construction. The fail is
correct about the fact and wrong about the question: the rule was written
for a copy of the advisor's file, and the derivative is a different kind of
copy.

## 2. The rule

The checklist
([`docs/plans/LC-P4-PILOT-desensitisation-checklist.md`](../plans/LC-P4-PILOT-desensitisation-checklist.md))
now carries a clearly marked **B-1 provision for annotated derivatives**,
added below the B table on 2026-12-09. B-1's original cell is unchanged. The
provision applies only when the tool is told the registered copy with
`--derivative-of`; without that argument B-1 is the original count match.
The provision passes a derivative only when all of these hold:

1. everything outside the comment layer is the registered copy's own:
   visible text, revision counts, heading outline, built-in property values,
   header and footer text, paragraph count;
2. the copy differs from the registered copy and carries at least one
   comment beyond the base's count;
3. every comment author is a role label;
4. every comment is anchored;
5. no comment body carries an e-mail address, a project-number pattern or a
   numbered street address.

B-1's spot-check of three anchors stays a person's reading and does not
enter the machine verdict.

**Why this is honest rather than a waiver.** Parts 1 and 2 make the rule a
statement that the comment layer is the *only* difference from the
registered copy, and part 2 says the layer is non-empty. Parts 3 to 5 are
the properties a round opinion must have to be safe to send: it is authored
by a role, it is attached to a passage, and its text carries no contact or
identifier shape. A derivative that changed a sentence, dropped a revision,
relabelled a property or added an unanchored comment fails the same item.

## 3. The machine check

`scripts/pilot_desensitisation_check.py` grew one option and one decision:

- `--derivative-of <the registered copy>` measures the base and lets B-1
  read the provision;
- `_derivative_b1` computes the five parts and reports each as a fact. The
  item's verdict is `pass` only when every part holds.

No other item changed. The tool still prints counts, booleans and digests
only; comment bodies are inspected in memory and are never written to the
report.

## 4. The readings

The tool was run against both copies. The advisor's original was located by
its recorded digest and is named here by digest only.

**The registered copy, under the old rule (unchanged):**

```
B-1  pass        Advisor annotations
      comment_count_original=0, comment_count_copy=0, anchored_comments_in_copy=0
verdicts: pass=15, undecided=6
```

B-1 passes there for its original reason: the two counts match at 0. This is
the run that proves the amendment did not weaken the rule for
`pilot-paper-002`.

**The annotated derivative, under the old rule:**

```
B-1  fail        Advisor annotations
      comment_count_original=0, comment_count_copy=5, anchored_comments_in_copy=5
verdicts: fail=1, pass=14, undecided=6
```

**The annotated derivative, under the provision:**

```
B-1  pass        Advisor annotations (annotated derivative)
      derivative_rule=B-1 provision for annotated derivatives,
      comment_count_registered_copy=0, comment_count_copy=5, opinions_added=5,
      non_comment_layer_matches_the_registered_copy=True,
      visible_text_matches_the_registered_copy=True,
      revision_counts_match_the_registered_copy=True,
      built_in_properties_match_the_registered_copy=True,
      header_and_footer_text_matches_the_registered_copy=True,
      paragraph_count_matches_the_registered_copy=True,
      heading_outline_matches_the_registered_copy=True,
      copy_differs_from_the_registered_copy=True,
      comment_authors_are_role_labels=True,
      all_comments_anchored=True,
      comment_bodies_with_a_contact_or_identifier_shape=0
verdicts: pass=15, undecided=6
```

The derivative was read at its registered storage path with its own
material id, so A-7 and D-4 also pass. The earlier derivative reading in
`LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md` recorded A-7 and D-4 as
fails because it passed the base record's material id and the base's
registration file; with the derivative's own record both read `pass`.

The command, with the advisor's copy held as a digest placeholder:

```
python scripts/pilot_desensitisation_check.py \
    --copy E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx \
    --original <the advisor's copy, located by digest a7a38132...> \
    --derivative-of E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx \
    --material-id pilot-paper-002-annotated-20261208 \
    --registration docs/pilot/registrations/pilot-paper-002-annotated-20261208.json
```

## 5. The witnesses and their mutation checks

Six tests were added to `tests/test_pilot_desensitisation_check.py`. Five of
them watch the provision's parts and one watches that the provision did not
change B-1 for an ordinary copy. The whole file is 22 tests and all 22 pass.

| mutation applied to the tool | test that reddened | other tests |
|---|---|---|
| accept any comment author | `test_a_derivative_whose_comment_author_is_a_person_fails_item_b1` | 21 passed |
| ignore contact or identifier shapes in bodies | `test_a_derivative_whose_comment_body_carries_a_contact_shape_fails_item_b1` | 21 passed |
| ignore a visible-text difference from the base | `test_a_derivative_whose_non_comment_layer_differs_fails_item_b1` | 21 passed |
| treat every comment as anchored | `test_a_derivative_whose_comment_is_not_anchored_fails_item_b1` | 21 passed |
| treat the copy as different from itself | `test_a_copy_that_is_the_registered_copy_itself_fails_the_derivative_rule` | 21 passed |

Each mutation reddened exactly its own witness and nothing else. The test
`test_b1_without_the_derivative_provision_still_fails_the_derivative` holds
the other direction: the same derivative still fails B-1's original count
match when no base is named, and the registered copy still passes it.

The run:

```
TEMP=E:/labcairn-local/tmp TMP=E:/labcairn-local/tmp \
python -m pytest tests/test_pilot_desensitisation_check.py \
    --basetemp E:/labcairn-local/tmp/b1-derivative-run2
```

`ruff check`, `ruff format --check` and `mypy --strict` pass on the changed
files.

## 6. The re-signature the owner must make

The item file is
[`LC-P4-PILOT-g2-3-b1-derivative-2026-12-09.items.json`](LC-P4-PILOT-g2-3-b1-derivative-2026-12-09.items.json).
It reproduces the owner's 2026-12-09 readings for A-1 to A-6, B-2 to B-4,
C-1 to C-4 and D-1 to D-5, with B-1 marked `pass` under the provision and
A-7 marked `pass` under the derivative's own material id.

The owner runs or authorises this command; this session did not sign the
record, and no registration file in `docs/pilot/registrations/` was edited:

```
python scripts/pilot_material_registration.py sign \
    docs/pilot/registrations/pilot-paper-002-annotated-20261208.json \
    --copy E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx \
    --operator owner --date 2026-12-09 \
    --items docs/acceptance/LC-P4-PILOT-g2-3-b1-derivative-2026-12-09.items.json \
    --force
```

`--force` replaces the existing result, which carries B-1 `fail`. The sign
command re-measures the copy and checks the whole record before writing; a
dry run of exactly this command against a temporary copy of the record
succeeded (`signed`, and the following `check --require-signed` printed
`the record holds`). The real record still carries the old signature.

## 7. What this does not claim

- It does not claim the owner has re-signed. The signature is the owner's
  act; this record only prepares it.
- It does not claim the comment bodies are free of every identifying shape.
  The three patterns are searches; a miss is a fact about the search, not a
  verdict about the text. A person still reads the bodies at the spot-check,
  and C-1 already records that they are readable.
- It does not claim the derivative is the registered copy. It is a
  derivative, and the provision exists because that difference is real.
- It does not claim B-1's spot-check of three anchors was performed by this
  session. That part of the item stays a person's reading.
- It does not claim the reading is anything other than local evidence. No CI
  run was started and no requester saw this document.

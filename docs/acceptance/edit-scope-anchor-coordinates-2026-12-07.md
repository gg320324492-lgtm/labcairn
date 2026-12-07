# The edit_scope failure is a real misalignment, not two coordinate systems that were never meant to meet

**Ticket:** measurement requested by the G1-1 pilot walk's Serious section
(`LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md`).
**Date:** 2026-12-07.
**Tree:** `62955cf2` for the measurement; the fix landed at `f0272aa0`, and
§8 records it.
**Method:** the code path was read end to end, then a minimal reproduction
(a scratch script under the local temp area, outside the repository — the
temp area is cleared, so the script is not carried and no address is given
for it) drove the reader, the seam and the substitute suggestion source over
one hand-built DOCX and ran `check_edit_scope` over a manifest built from the
numbers each produced.

## 1. Verdict

**The applied edit really is outside the anchored paragraph.** The two
numbers the check compares are addresses in two different coordinate
systems — the reader's 0-based index into `w:p`, the seam's 1-based
ordinal among `w:p` — and **the suggestion source skips the documented
conversion between them**, so the edit lands one paragraph before the one
the comment anchored. The pilot's `expected 8, actual 7` is that off-by-one,
measured, not inferred.

The conversion itself is not disputed anywhere in the tree:

* `quality_checks.py:352` computes `expected_paragraph = opinion.anchor_paragraph + 1` —
  the check converts the anchor to the seam's vocabulary before comparing;
* `drafts.py:120-127` documents `ApprovedEdit.paragraph` as *"the 1-based
  ordinal of a `w:p` in document order — the numbering `read_document` uses"*.
  **The second clause of that sentence is false** — `read_document` counts
  from 0 — and it is corrected in §8.

What is broken is the producer of that 1-based number.

## 2. The two coordinates, each taken from its own definition

**The reader's coordinate — 0-based.** `ooxml.py:870-876` enumerates the
document's paragraphs with `enumerate(paragraphs)` starting at 0, and
`feedback.py:410` stores `anchor.paragraph` verbatim. A comment anchored in
the document's fourth `w:p` is recorded as `anchor_paragraph == 3`.
`tests/test_feedback_events.py:205` pins this: the first paragraph is 0.

**The seam's coordinate — 1-based.** `survey.py:552-565` counts
`w:p` from 1 (`ordinals["count"]` starts at 0 and increments before
assigning), and `review.py:585-588` numbers the workbench's paragraphs the
same way. The same fourth paragraph is ordinal 4 there.

**The conversion is one, and only one, step:** `seam_ordinal =
reader_paragraph + 1`. Both sides enumerate *all* `w:p` elements in
document order — neither skips empty or invisible ones — so no other
difference (empty-paragraph skipping, visible-paragraph filtering,
1-vs-0 origin) exists between them. The reproduction confirms it on one
file: the reader reported `paragraph=3` with anchor text
`'The paragraph the advisor commented on.'`; the seam's ordinal 4 held
exactly that text.

## 3. Where the conversion is skipped

`model_suggestions.py:527-528` (the real-model path) and
`:589-594` (the substitute) both do:

```python
paragraph = event.anchor_paragraph or 1
old_text  = self._paragraph_text(paragraph, fallback=event.anchor_text)
```

The anchor's raw 0-based number is handed straight to `_paragraph_text`,
which addresses `self._paragraphs[paragraph - 1]` — the 1-based list. For an
anchor at 0-based 3 the source emits `paragraph=3` and takes its `old_text`
from ordinal 3, one paragraph to the left of the anchored one. The
reproduction's output, verbatim:

```
reader  : anchor status='resolved' paragraph=3 (0-based index into w:p)
seam    : ordinal 4: 'The paragraph the advisor commented on.'  <-- the anchored paragraph
suggest : edit.paragraph=3 (the anchor's raw number, verbatim)
suggest : edit.old_text='Paragraph three.'
check   : suggestion paragraph=3 -> passed=False
check   :   fact: check='edit_scope' ... paragraph=3 expected='4' actual='3'
check   : suggestion paragraph=4 -> passed=True
```

Two consequences, both measured:

1. **The address is off by one** — the fact the quality check reports.
2. **`old_text` is taken from the wrong paragraph too** — but from the
   *same* wrong paragraph the address names, so the pair is self-consistent
   and the seam splices it cleanly. That is why the pilot's preview said
   `applied 1` while the edit was aimed outside the reviewed set: the seam
   cannot see the semantic error; only the address-level check can.

The pilot's own numbers fit this exactly: anchor 7 (0-based) → the source
emits 7 → the check expects 8.

## 4. Why the tree's own witnesses stayed green

The check's witness (`tests/test_quality_checks.py:398-416`) tampers with
the *record* and asserts `fact.expected == str(opinion.anchor_paragraph + 1)` —
it holds the check honest, not the sources. The suggestion fixtures use
`anchor_paragraph=0` (`tests/test_model_suggestions.py:1098, 1157`), where
`event.anchor_paragraph or 1` yields 1 and `0 + 1` is also 1: **the
off-by-one is invisible at paragraph 0**, and no fixture drives a source
with an anchor at 1 or beyond. The binding fixture's substitute
(`tests/binding_support.py:309-330`) hardcodes `paragraph=1`/`paragraph=2`
and never reads `event.anchor_paragraph` at all. The conversion has never
been exercised by any test that produces an edit from an anchor.

## 5. Which side to fix

**Fix the suggestion sources, not the reader.** `model_suggestions.py:527`
and `:589` should emit `paragraph = (event.anchor_paragraph or 0) + 1` and
take `old_text` from `self._paragraphs[event.anchor_paragraph or 0]`.
Reasons:

* The reader's 0-based coordinate is load-bearing far from the seam:
  `ooxml.py:1104-1106` cuts the anchor's own text with
  `baseline_paragraphs[paragraph][start:end]`, so the anchor's paragraph
  number and its offsets are one coordinate system, and rows already in
  stores carry 0-based numbers. Changing the reader's base would break
  that pairing and migrate history for a cosmetic gain.
* `ApprovedEdit`'s documented vocabulary is 1-based, and the seam, the
  binding and the workbench all read that vocabulary; the sources are the
  only writers that translate into it, so they are where the translation
  belongs.
* `drafts.py:120-127`'s claim that `read_document` numbers 1-based is
  wrong as written and should be corrected in the same change — it is the
  sentence that let the two spellings drift apart in the first place.

The fix is two expressions in two methods (both paths, real and
substitute, so a future real-model run inherits it too).

## 6. The witnesses the fix needs

1. **A source witness with an anchor at 1 or beyond.** Drive
   `SubstituteSuggestionSource` (and the real path's
   `ModelSuggestionSource` through its transport) with a resolved anchor at
   0-based 3 and assert `edit.paragraph == 4` **and**
   `edit.old_text == the anchored paragraph's whole text`. The paragraph
   must not be 0: that is the value that masked the bug.
2. **A check-level witness already exists and stays.**
   `tests/test_quality_checks.py:398-416` keeps holding the check honest.
3. **Mutation check.** Reverting the fix (raw `anchor_paragraph` into
   `paragraph`) must turn witness 1 red; a green witness 1 after the
   revert is not holding the property.
4. **A re-walk of the G1-1 path** after the fix, so the record's `edit_scope`
   failure is observed as passing on the same material — until then this
   record's verdict stands on the reproduction, and the pilot's own record
   is unchanged.

## 7. Provenance

* Code read: `quality_checks.py:319-364`, `drafts.py:119-127, 174-184,
  306-316`, `survey.py:472-565`, `ooxml.py:220-243, 860-901, 1050-1106,
  1148-1284`, `feedback.py:104-135, 361-431`, `model_suggestions.py:455-
  549, 572-611, 1180-1255, 1487-1501`, `review.py:537-588, 652-762`,
  `binding.py:212-424`.
* Reproduction: the scratch script under the local temp area, run against
  this tree's `src/` with the repository venv; output quoted in section 3.
  No file under the repository was written. The temp area is cleared, so the
  script is not carried and no address is given for it.
* Pilot record read: `LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md`
  §3 (quality row) and §5 Serious.

## 8. The fix, as landed — `f0272aa0`

**The measurement found two more boundaries with the same defect**, so the
fix is four expressions, not two. Every one of them is a place where a
0-based number from the chain met a 1-based reader.

| boundary | before | after |
| --- | --- | --- |
| `ProviderSuggestionSource._wrap` | `paragraph = event.anchor_paragraph or 1` | `anchor_index = event.anchor_paragraph or 0`; `paragraph = anchor_index + 1`; `old_text` from `_paragraph_text(anchor_index, …)` |
| `SubstituteSuggestionSource.__call__` | same expression, `self._paragraphs[paragraph - 1]` | same conversion; `old_text` from `self._paragraphs[anchor_index]` |
| `read_review_opinions` | `anchor_paragraph=event.anchor_paragraph` | `None` stays `None`, else `event.anchor_paragraph + 1` |
| `response_table._location_cell` | `paragraph {opinion.anchor_paragraph}` | `paragraph {opinion.anchor_paragraph + 1}` |

**Why the second and third are the same defect and not a scope creep.**
`web/src/views/reviewContract.ts:98,191` documents `anchor_paragraph` as
1-based and joins it to the manuscript read's `index` by equality, and
`docs/plans/LC-P4-CAP-review-api-contract.md:140` promises the same. The
service served the stored 0-based number, so the desk's scroll-sync matched
only where both numbers happened to agree — never, since no manuscript
paragraph is numbered 0. `tests/test_review_api.py`'s own witness asserted
`anchored & indexes`, a set *intersection*, which is satisfied by any one
accidental agreement; it now names, per located opinion, the paragraph the
anchor's text was cut from.

The response table is the deliverable's own rendering: it printed
`paragraph 0` in the Location cell beside a Suggestion cell naming
`paragraph 1` for the same opinion, because `OpinionEntry` carries the
chain's number verbatim and the renderer did not convert. The field's
docstring now says 0-based; the display converts.

**The docstring corrected.** `ApprovedEdit.paragraph` claimed
`read_document` numbers paragraphs the same way. It does not, and the
sentence is what let the two spellings drift; it now states both
coordinates and says the conversion is the caller's.

### The witnesses, and their mutations

Each was run with the fix in place, then with the old expression restored,
then restored from a copy (not `git checkout`).

| witness | holds | mutation | result |
| --- | --- | --- | --- |
| `test_model_suggestions.py::test_a_source_lands_the_edit_on_the_paragraph_the_anchor_names` | both sources, anchor at 0-based 3, emit `paragraph == 4` and the fourth paragraph's text | old `or 1` expression in both sources | **red** — `assert 3 == 4`, and `old_text` came from the third paragraph |
| `test_review_api.py::test_the_manuscript_is_read_in_the_anchor_numbering` | the served anchor is a paragraph the manuscript read names, and its text sits in that paragraph | `anchor_paragraph=event.anchor_paragraph` | **red** — `assert 0 in {1, 2, 3}` |
| `test_binding_loop.py::test_the_response_table_prints_the_paragraph_a_person_counts` | the Location cell prints `paragraph 1`, not `paragraph 0`, and agrees with the row's Suggestion cell | the raw field in the cell | **red** — the cell rendered `resolved, paragraph 0` beside `paragraph 1, by substitute-model` |

**What is still not done.** Section 6 item 4 — a re-walk of the G1-1 path
so the `edit_scope` failure is *observed* passing on the pilot paper — has
not run. The fix is measured on fixtures and on the reproduction's own
numbers; the pilot record's `expected 8, actual 7` stands as the evidence
that the defect was real, and the re-walk is what would show it gone on
that material. Until it runs, this record claims the conversion is correct,
not that the pilot paper's round is green.

**Not a green run.** `tests/test_model_suggestions.py`,
`tests/test_quality_checks.py`, `tests/test_binding_loop.py`,
`tests/test_review_api.py`, `tests/test_review_desk_live.py`,
`tests/test_apply_cancel_recover.py` and
`tests/test_recovery_quality_api.py` ran together: **121 passed** at
`f0272aa0`, local only, with `--basetemp` outside the repository. No CI run
was started for it.

# The edit_scope failure is a real misalignment, not two coordinate systems that were never meant to meet

**Ticket:** measurement requested by the G1-1 pilot walk's Serious section
(`LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md`).
**Date:** 2026-12-07.
**Tree:** `62955cf2` (this worktree, `claude/blissful-wu-fffbfe`). Read-only
measurement; no file under `src/` was changed.
**Method:** the code path was read end to end, then a minimal reproduction
(`E:\labcairn-local\tmp\edit_scope_coordinates.py`, outside the repository)
drove the reader, the seam and the substitute suggestion source over one
hand-built DOCX and ran `check_edit_scope` over a manifest built from the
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
* Reproduction: `E:\labcairn-local\tmp\edit_scope_coordinates.py`, run
  against this tree's `src/` with the repository venv; output quoted in
  section 3. No file under the repository was written.
* Pilot record read: `LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md`
  §3 (quality row) and §5 Serious.

# P1 revision trial: rendered-page-break marker defect (2026-12-18)

## Measured defect

On 2026-12-18, against the deployed service at release `6a98990e` (pilot
organization), the P1 revision-quality trial ran its product arm on
`materials/batch11-F033.docx` (202445 bytes, 202 paragraphs). Both accepted
suggestions were handed off instead of applied: one with reason
`paragraph_holds_no_plain_run`, one with `text_not_located`.

The `text_not_located` hand-off is a seam defect. Paragraph 16 (1-based) reads
508 characters in the accepted view (`read_review_manuscript`), while the seam
assembles 503 characters from its plain runs. The missing 5 characters sit in
a single run whose children are:

```
w:rPr, w:lastRenderedPageBreak, w:t
```

`w:lastRenderedPageBreak` is Word's rendering-cache marker: it carries no text
and Word rebuilds it on open. `run_is_plain` required every child of a `w:r`
to be `w:rPr` or `w:t`, so the whole run was rejected and its text vanished
from the editable sequence; `_located_windows` could not find the edit's text
and the binding handed the suggestion off as `text_not_located`. Any real Word
manuscript that has been paginated carries these markers. The local suite did
not see it because its fixtures were synthetic documents built without the
marker.

## What the fix does

- `run_is_plain` now admits `w:lastRenderedPageBreak` as a child of a plain
  run, in addition to `w:rPr` and exactly one `w:t`. No other tag is admitted:
  `w:tab`, `w:br`, `w:cr`, a second `w:t` and every other child still
  disqualify the run and the paragraph keeps its existing refusal reason.
- The marker is carried through the rewrite, not dropped. The plan keeps the
  marker's exact bytes split around the run's `w:t`; `clean_payload` emits
  them in the rebuilt run on the same side of the text, and `marked_payload`
  emits each marker once on the accepted run (`w:ins` for the segment carrying
  the new text, `w:del` for later segments that have no inserted run), so a
  single original marker is not duplicated into both branches.
- Witnesses in `tests/test_docx_edit_fidelity.py` cover the accepted run,
  the still-refused non-plain children, the marker surviving both forms, and
  the byte-level invariance outside the located runs.

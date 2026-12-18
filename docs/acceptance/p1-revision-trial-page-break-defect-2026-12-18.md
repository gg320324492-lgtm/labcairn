# P1 revision trial: rendered-page-break marker defect (2026-12-18)

## Measured defect

On 2026-12-18, against the deployed service at release `6a98990e` (pilot
organization), the P1 revision-quality trial ran its product arm on
`materials/batch11-F033.docx`. The package is 4,443,105 bytes and its
`word/document.xml` part is 1,353,045 bytes, both measured on the local pilot
copy whose SHA-256 is
`9154e56c5fe47da151fdb636b3cc4f8170965a8ccdbca94f292390254607652d` — the
digest the trial version row carries. The seam reads 202 paragraphs from it,
and the accepted view reads 202. Both accepted suggestions were handed off
instead of applied: one with reason `paragraph_holds_no_plain_run`, one with
`text_not_located`.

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
- `element_spans` in `src/labcairn/editing/survey.py` now computes a
  self-closing element's end from its own start tag instead of from the offset
  expat reports to the end handler. Expat reports the *next* token's offset
  for a self-closing element, so when a `w:tab` or `w:br` was the last child
  of its parent the span ran past the parent's closing tag and
  `_children` never saw the child. That overrun is what made the refusal
  witnesses for `w:tab` and `w:br` pass for the wrong reason; without the
  correction the widened allow-list could have admitted a run carrying a tab.
- Witnesses in `tests/test_docx_edit_fidelity.py` cover the accepted run,
  the still-refused non-plain children, the marker surviving both forms, and
  the byte-level invariance outside the located runs.

## Re-measurement on the real manuscript

Measured on the same local pilot copy (digest above) under both rules, so the
two columns are one statistic rather than two: `_accepted_plain_runs` and
`run_text` are the seam's own functions, and the "before" column is produced
by installing the pre-fix `run_is_plain` over the module attribute for the
duration of the measurement, then restoring it.

| quantity | before | after |
| --- | --- | --- |
| paragraph 16, characters the seam can assemble | 503 | 508 |
| paragraph 16, characters the accepted view reads | 508 | 508 |
| paragraph 16, seam text equal to the accepted view's text | no | yes |
| paragraphs whose seam text differs from the accepted view | 19 | 4 |
| runs the seam accepts as plain, of 4,842 | 3,920 | 3,935 |

The document carries 22 `w:lastRenderedPageBreak` occurrences, and the fix
makes 15 more runs reachable.

The four paragraphs that still differ are not this defect: paragraphs 91, 95,
96 and 97 each hold two runs whose only child besides `w:rPr` is `w:tab`, and
the accepted view renders each tab as a character while the seam reads none.
A tab is a structural element the seam does not emit, so refusing the run is
the honest answer and the paragraph is handed to a person.

## Witness mutations

Each witness was re-measured against a mutation that breaks the property it
claims, on this tree, with the mutated file restored afterwards:

| witness | mutation | result |
| --- | --- | --- |
| a run carrying a rendered page break is plain | restore the strict child-tag rule | RED, `paragraph_holds_no_plain_run` |
| tab, break and a second text node are still refused | admit `w:tab` | RED, the `tab` parameter |
| same | admit `w:br` | RED, the `break` parameter |
| same | admit a second `w:t` | RED, the `two-text-nodes` parameter |
| the marker survives the rewrite | drop the markers from the rebuilt run | RED, `assert 0 == 3` |
| the rewrite moves nothing outside the located runs | have `splice` insert one byte after the payload | RED, the bytes after the range differ |

The editing surface was run at the fix's commit: `80 passed, 1 skipped` over
`tests/evaluation_docx_edit_fidelity.py` and the four `tests/test_docx_edit_*`
files, plus `103 passed` over the other five files that import
`labcairn.editing`. `ruff check`, `ruff format --check` and `mypy --strict`
on the changed files are clean. The skip is the Windows path-length case that
does not exist on this machine.

## What this does not settle

The fix widens what the seam can edit; it does not make the P1 product arm
pass. The other hand-off, `paragraph_holds_no_plain_run` at paragraph 121,
stays: the model proposed inserting text into a paragraph that holds no plain
run, and whole-run replacement is the only shape this seam emits. The trial's
product arm is re-run against this fix before any rating sheet is produced.

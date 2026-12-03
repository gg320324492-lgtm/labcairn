# C3 names its address only when it resolves; C2 names none

Recorded 2026-12-03, from the window that added the first C2 and C3 witnesses
for Word (`docx`) and spreadsheet (`xlsx`) addresses. The task's most
important possible output was a behavioural defect, and this is it: **the
two checks name the address behind a refusal inconsistently, and neither
names it at all in the most common refusal.**

## What was measured

The witnesses were written first against expectations, then against the
refusals the product actually produced, and the second pass changed the
assertions in three places. That is the measurement: the product's own
refusal text, quoted verbatim below.

### C3 — `check_numeric_consistency`

| branch | refusal text as produced |
|---|---|
| anchor not registered | `anchor 'a-doc-paragraph' is not registered, so C3 has no source to read the number from` |
| locator does not resolve | `anchor 'a-doc-paragraph' points at docx: word/document.xml /w:body/w:p[3] (rejected), which is not in the material. The number has no address, and nothing is read in its place` |
| segment not a quantity | `anchor 'a-doc-paragraph' holds 'The original methods paragraph.', which is not a single quantity C3 can read. Nothing contradicts the record; the comparison is simply not available at this address` |
| unit mismatch | `anchor 'a-xls-cell' reads '3.5 kg', whose unit is 'kg', but the record declares 'g'. C3 compares unit tokens as written and does not convert between units` |
| difference exceeds tolerance | `anchor 'a-xls-cell' reads 4.0 but the record claims 3.5: a difference of 0.5 exceeds the declared tolerance of 0.01` |

`describe_locator` appears in **one** of the five branches — the
`UNRESOLVABLE` one. Every other branch names the anchor id and nothing
else. So a reader of the last four refusals is told *which anchor* failed
but not *where* it points, and a Word address is the one case where that
loss is hardest to recover: `a-doc-paragraph` is a bare string, and the
difference between "the paragraph at `/w:body/w:p[3]` in the rejected view"
and "some other anchor in some other document" is not visible from it.

The inconsistency is internal to C3: two branches of the same check render
the same address differently, so a reader cannot tell which rendering is the
contract.

### C2 — `quotation_match`

The most common refusal — the located spans resolved and the quote is not
in any of them — reads:

```
the quoted span does not appear in any located span, even under the most
lenient profile (word_boundaries_removed). The located text does not
contain it
```

No anchor id, no address. The store may hold many anchors for one record,
and this sentence is about all of them at once, so the reader learns
nothing about which address was read and failed. C1 and C3 both name the
anchor in the same situation; C2 does not.

## Why this is a defect rather than a gap in coverage

A refusal that cannot be acted on is a softer failure than no refusal: the
reader is routed to a person, and the person has no way to open the file
and look. ADR-0004 A1's requirement that a report cite nothing rather than
fall back to the nearest page is about *not inventing* an address; it
says nothing about *not naming* one that resolved. The address resolved and
was read — the refusal is about its content — so naming it is not a
fallback, it is the subject of the sentence.

The witnesses now assert what the product does, so the tree is green and
the property is held as observed. **The fix is the owner's call**: either
C3's five branches render uniformly, or the contract says which branches
name the address; and either C2's missing-quotation refusal names the
anchor or it is accepted that the reader gets no location at all.

## What the witnesses assert

`tests/test_cite_c2.py` — six new witnesses over one `office` fixture
(a Word document and a spreadsheet, each with one stored address):

- `test_a_quote_from_a_word_paragraph_passes` — `"the quoted span appears
  character-for-character in the located text"`
- `test_a_quote_that_is_not_in_the_word_paragraph_is_refused` —
  `"does not appear in any located span"`, profile
  `word_boundaries_removed`
- `test_the_view_is_part_of_a_word_quotation` — the accepted-view anchor
  of the same element resolves to nothing: `"anchor 'a-doc-accepted' does
  not resolve"`, which is the view being part of the address
- `test_editing_the_stored_word_paragraph_after_the_quote_breaks_it` —
  drift on a paragraph address, `fail` after the rewrite
- `test_a_quote_from_a_spreadsheet_cell_passes` — a cell quote, exact
  profile
- `test_a_quote_that_is_not_in_the_cell_is_refused` — `"does not appear
  in any located span"`, profile `word_boundaries_removed`

`tests/test_cite_c3.py` — six new witnesses over the same fixture shape:

- `test_a_spreadsheet_cell_agreeing_with_the_record_passes` —
  `"value 3.5 matches every cited anchor within the declared tolerance of 0.01"`
- `test_a_spreadsheet_cell_disagreeing_with_the_record_fails` —
  `"anchor 'a-xls-cell' reads 4.0 but the record claims 3.5"` plus
  `"exceeds the declared tolerance"`
- `test_a_spreadsheet_cell_with_a_unit_the_record_does_not_declare_fails` —
  `"anchor 'a-xls-cell' reads '3.5 kg', whose unit is 'kg', but the record
  declares 'g'"` plus `"does not convert between units"`
- `test_editing_the_spreadsheet_cell_after_the_record_breaks_the_agreement` —
  drift on a cell address, `fail`
- `test_a_word_paragraph_is_prose_and_not_a_quantity` —
  `"anchor 'a-doc-paragraph' holds 'The original methods paragraph.'"` plus
  `"not a single quantity"`
- `test_a_word_paragraph_holding_a_bare_number_is_read_as_one` — a
  paragraph address holding `3.50` passes, which is the case saying C3's
  reading is not keyed to a locator kind

## Mutation checks

Each witness was mutation-checked by breaking the branch it asserts and
confirming it goes red; all mutations were reverted and `git diff src/` is
empty.

| mutation | witnesses that went red |
|---|---|
| `index.py` docx branch ignores the view component of the key | C2 `test_the_view_is_part_of_a_word_quotation` (and C1's) |
| `index.py` xlsx branch ignores the cell component of the key | 6 witnesses: the two C2 cell witnesses and the four C3 cell witnesses |
| `c2.py` a match reached only under a lossy profile is promoted to `pass` | the three pre-existing indeterminate witnesses (the new ones are exact `pass`/`fail`) |
| `c2.py` located spans are dropped from the comparison | C2 `test_a_quote_from_a_word_paragraph_passes`, `test_a_quote_from_a_spreadsheet_cell_passes`, `test_editing_the_stored_word_paragraph_after_the_quote_breaks_it` |
| `c2.py` a missing quotation returns `pass` | C2 `test_a_quote_that_is_not_in_the_word_paragraph_is_refused`, `test_a_quote_that_is_not_in_the_cell_is_refused` |
| `c3.py` units are not compared | C3 `test_a_spreadsheet_cell_with_a_unit_the_record_does_not_declare_fails` |
| `c3.py` the display string is compared, not the parsed value | C3 `test_a_spreadsheet_cell_disagreeing_with_the_record_fails`, `test_editing_the_spreadsheet_cell_after_the_record_breaks_the_agreement` |
| `c3.py` prose is read as zero instead of refusing | C3 `test_a_word_paragraph_is_prose_and_not_a_quantity` |

The xlsx mutation was first run against a fixture addressed at cell `B2`,
where it turned **no** witness red — the mutation hard-coded `B2`, which
was the fixture's own cell. The fixture now addresses `C7`, and the same
mutation turns six witnesses red. A witness that a mutation cannot reach
is not holding the property; the cell move is recorded here because the
first run is the kind of green that proves nothing.

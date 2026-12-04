# C2 and C3 refusals now name their address: the gap is closed

Recorded 2026-12-03, the window that applied **Option A** (uniform: every
branch that holds a locator names its address) from
[`c2-c3-refusal-address-proposal-2026-12-03.md`](c2-c3-refusal-address-proposal-2026-12-03.md).
That proposal measured the defect — C3's `UNRESOLVABLE` branch was the only
one of nine branches in either check that named an address, and C2's most
common refusal named neither anchor nor address — and stopped at "the fix
is the owner's call". The owner chose Option A. This record says what
landed, what it costed in witnesses, and where the proposal's count was
wrong.

## What changed

### C3 — `check_numeric_consistency`

The locator is now threaded from `_read_one` into `_compare` and
`_compare_units` (one new parameter each), and every branch that holds a
locator renders it with `describe_locator`:

| branch | refusal text now |
|---|---|
| C3-2 registered, yields no content | `anchor 'a-doc-paragraph' is registered but yields no content at docx: word/document.xml /w:body/w:p[3] (rejected), chars 0-27` |
| C3-4 material unaddressable | `anchor 'a-doc-paragraph' at docx: word/document.xml /w:body/w:p[3] (rejected), chars 0-27 points at material that cannot be read, so the cell behind the number is unknown. That is not a disagreement; it is a comparison that could not be made` |
| C3-5 segment not a quantity | `anchor 'a-doc-paragraph' at docx: … holds 'The original methods paragraph.', which is not a single quantity C3 can read. Nothing contradicts the record; the comparison is simply not available at this address` |
| C3-6 no tolerance declared | `anchor 'a-cell' at csv: row 2, column 'latency_ms' reads 3.5 and the record claims 3.5. No tolerance was declared, so C3 will not assert exact equality on a comparison nobody specified` |
| C3-7 unit mismatch | `anchor 'a-xls-cell' at xlsx: Data!C7 reads '3.5 kg', whose unit is 'kg', but the record declares 'g'. C3 compares unit tokens as written and does not convert between units` |
| C3-8 exceeds tolerance | `anchor 'a-xls-cell' at xlsx: Data!C7 reads 4.0 but the record claims 3.5: a difference of 0.5 exceeds the declared tolerance of 0.01` |
| C3-9 within tolerance (pass) | `value 3.5 matches every cited anchor within the declared tolerance of 0.01; re-read at xlsx: Data!C7` |

C3-1 (anchor not registered) and the two no-anchor guards keep their
wording: there is no locator to name, and inventing one would break
ADR-0004 A1. C3-3 already named its address and is unchanged.

The pass branch (C3-9) gained the addresses too. The proposal counted it
among the branches to watch, and the per-branch detail is not part of the
top-level pass verdict, so the pass verdict itself now names where it
re-read — otherwise the proposal's own witness count would not have been
holdable.

### C2 — `quotation_match`

Every per-anchor branch names its address; the final refusal (C2-10) names
the anchor and address of every located span:

| branch | refusal text now |
|---|---|
| C2-5 registered, yields no content | `anchor 'a-doc-paragraph' is registered but yields no content at docx: word/document.xml /w:body/w:p[3] (rejected), chars 0-27` |
| C2-6 locator unresolvable | `anchor 'a-far' at pdf: page 99 does not resolve, so the quotation cannot be located. Nothing is compared in its place` |
| C2-7 material unaddressable | `anchor 'a-scan' at pdf: page 1 points at material that cannot be read, so no comparison was possible. The profile recorded here is the strictest one; it names the attempt, not a comparison that ran` |
| C2-10 quote in no located span | `the quoted span does not appear in any located span (a-doc-paragraph at docx: word/document.xml /w:body/w:p[3] (rejected), chars 0-27), even under the most lenient profile (word_boundaries_removed). The located text does not contain it` |

C2-1…C2-4 keep their wording: no anchor exists yet, so there is no address
to name. C2-8/9 (pass and lossy-match) are outcomes, not refusals, and
carry no address requirement.

## Where the proposal's count was wrong

The proposal asserted **0 existing assertions break** under Option A,
because every C2/C3 refusal assertion is a substring (`in`) check and each
edit "only prepends/inserts the address". That is wrong for five
assertions: inserting `at <address>` *inside* the sentence breaks a
substring that spans the insertion point. Five existing assertions had to
be synchronised (the proposal's rule — keep the old substring — could not
be kept for them without keeping the old text, which is the defect):

- `tests/test_cite_c3.py` — the two `anchor 'a-xls-cell' reads …` sentences
  (C3-8, twice: the disagreement case and the drift case) and the two
  `anchor 'a-doc-paragraph' holds …` / unit sentence (C3-5, C3-7);
- `tests/test_cite_c2.py` — `anchor 'a-doc-accepted' does not resolve`
  (C2-6).

Each was updated to the new sentence with the address inserted, which
keeps every property the old assertion held (the anchor id, the numbers,
the refusal's own words) and adds the address. No assertion was weakened:
no `in` check was dropped, and none now accepts less than before. The
proposal's load-bearing fact — no `.detail ==` comparison exists in either
file — held, and that is why the cost was synchronisation rather than
rewrite.

## New witnesses

One per newly-naming branch, each asserting the address as
`describe_locator` renders it (not a fragment of the locator):

- C3-2 and C2-5: `test_an_anchor_that_yields_no_content_names_its_address` in
  each file. `LabCairnIndex.locate` never returns `None`, so each test
  drives the branch through a Protocol implementation that does
  (`_IndexWithNoContent`), the same shape `test_cite_c1.py` uses for
  C1's equivalent branch.
- C3-4: `test_material_that_cannot_be_read_names_its_address` — a scan
  source (readability `unreadable_no_ocr`) with stored OCR text, asserting
  `pdf: page 1` appears in the indeterminate refusal.
- C3-5/6/7/8/9: assertions added inside the tests that already reach those
  branches (the office fixture's docx paragraph and xlsx cell render
  `docx: word/document.xml /w:body/w:p[3] (rejected), chars 0-27` and
  `xlsx: Data!C7`).
- C2-6/7/10: assertions added inside the tests that already reach those
  branches (`pdf: page 99`, `pdf: page 1`, and the anchor-plus-address
  pair for C2-10).

## Mutation checks

Each new address was removed in turn and the witness driven red:

- C3-8 address removed → both C3-8 tests red.
- C2-10 address list removed → both C2-10 tests red.
- C3-7 address removed → the unit-mismatch test red.
- C3-2 address removed → the no-content test red.
- C3-4 and C2-7 addresses removed together → both unaddressable tests red
  (the C2-7 one by exact node id; a `-k` filter that did not match its
  name initially let it pass, which is recorded here because it is the
  kind of silence a mutation check must not produce).

## Verification

- `tests/test_cite_c1.py`, `test_cite_c2.py`, `test_cite_c3.py`:
  93 passed.
- The three other files that call the two checks
  (`test_evidence_store.py`, `test_evidence_outside_writer.py`,
  `test_evidence_contracts.py`): 88 passed — none of them asserts refusal
  text.
- `ruff check` and `ruff format --check` on the four touched files: clean.
- `mypy --strict` on both check modules: clean.

## Shard costs

The touched test files are `tests/test_cite_c2.py` and
`tests/test_cite_c3.py`, so the shard costs for them are stale under the
project's own rule. **They are not re-measured here: the re-measurement
reads per-file seconds out of a runner log
(`python .github/remeasure_shards.py <run-id>`), and no run id exists for
this window's tree. The costs are to be re-measured from the next run that
covers these files; nothing here guesses them.**

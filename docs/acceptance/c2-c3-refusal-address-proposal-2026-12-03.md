# C3 and C2 refusals: what each branch can name, and three ways to fix it

Proposed 2026-12-03, from the window that measured the two refusal surfaces
recorded in
[`c3-names-its-address-only-when-it-resolves-2026-12-03.md`](c3-names-its-address-only-when-it-resolves-2026-12-03.md).
That record states the defect and stops at "**the fix is the owner's call**".
This document is the measurement that call needs: for every refusal branch,
what the code actually has in hand at the moment it builds the message; three
candidate fixes with their line cost; and — counted, not estimated — how many
witness assertions each fix touches.

**No product code is changed by this document.** The owner has not chosen among
the three fixes, and the project rule is that a stated property is not held
until it is watched. Choosing is the owner's; this is the evidence.

## 1. What each branch can name

The unit of account is the *address*: the rendered form of an anchor's locator
(`docx: word/document.xml /w:body/w:p[3]`, `xlsx: Data!C7`, `pdf: page 2`).
`describe_locator(anchor.locator)` (from `labcairn.sources.locators`) is what
renders it. The question for each branch is whether, at the line that builds
the message, the code holds (a) the anchor id, (b) the `anchor` object (and so
its locator), or only (c) the anchor id string.

### C3 — `check_numeric_consistency` → `_read_one` → `_compare` / `_compare_units`

`_read_one` loads the anchor and holds the `anchor` object for its first four
branches, so the locator is in hand there. It then calls `_compare(text,
anchor_id, value, declared_unit, tolerance)` and `_compare_units(declared,
reading, anchor_id)`, **both of which receive only the anchor id string** — the
locator is not threaded through.

| # | branch | outcome | names address today? | what the branch holds |
|---|---|---|---|---|
| C3-1 | anchor not registered | fail | no (anchor id only) | anchor id; no `anchor` object exists |
| C3-2 | registered, yields no content | fail | no (anchor id only) | anchor id; `content is None`, `anchor` in hand |
| C3-3 | locator unresolvable | fail | **yes** (`describe_locator`) | anchor id + `anchor.locator` |
| C3-4 | material unaddressable | indeterminate | no (anchor id only) | anchor id + `anchor.locator` in hand |
| C3-5 | segment not a single quantity | indeterminate | no (anchor id only) | anchor id only — inside `_compare` |
| C3-6 | no tolerance declared | indeterminate | no (anchor id only) | anchor id only — inside `_compare` |
| C3-7 | unit mismatch | fail | no (anchor id only) | anchor id only — inside `_compare_units` |
| C3-8 | difference exceeds tolerance | fail | no (anchor id only) | anchor id only — inside `_compare` |
| C3-9 | value within tolerance | pass | no (anchor id only) | anchor id only — inside `_compare` |

(Branches C3-5…C3-9 are the five `_compare`/`_compare_units` outcomes; the
record groups them as the four "value" refusals plus the pass. C3-1…C3-4 are
the four `_read_one` guards.)

### C2 — `quotation_match`

C2 is a single function with an explicit `anchor = index.load_anchor(anchor_id)`
inside the loop, so **every** per-anchor branch holds the `anchor` object and
can call `describe_locator(anchor.locator)` without any signature change.

| # | branch | outcome | names address today? | what the branch holds |
|---|---|---|---|---|
| C2-1 | record carries no quoted text | indeterminate | no (no anchor consulted) | nothing — no anchor yet |
| C2-2 | span contradicts its own hash | fail | no (no anchor consulted) | nothing — no anchor yet |
| C2-3 | record cites no anchors | indeterminate | no (no anchor exists) | nothing |
| C2-4 | anchor not registered | fail | no (anchor id only) | anchor id; `anchor is None` |
| C2-5 | registered, yields no content | fail | no (anchor id only) | anchor id + `anchor` in hand |
| C2-6 | locator unresolvable | fail | no (anchor id only) | anchor id + `anchor.locator` |
| C2-7 | material unaddressable | indeterminate | no (anchor id only) | anchor id + `anchor.locator` |
| C2-8 | quote in some located span | pass | no | anchor id + `anchor.locator` |
| C2-9 | quote matches only under lossy profile | indeterminate | no | anchor id + `anchor.locator` |
| C2-10 | **quote in no located span** | fail | **no — no anchor id, no address** | the loop's `located` list; the anchor ids are in scope but not named |

The defect the record names is C2-10: it is the branch reached *after* the loop
has resolved every anchor, and its message names neither the anchor nor the
address. C3-3 is the only branch in either check that names the address.

## 2. Three candidate fixes

All three keep the existing anchor id in every message; they differ in whether
and how the address is added.

### Option A — uniform: every branch that has a locator names it

Every branch that holds an `anchor` gains `points at {describe_locator(...)}`
(or, for C2-10, names the anchors and their addresses). C3-1, C2-4 (no anchor
object) and the three no-anchor C2/C3 guards (C2-1…C2-3) cannot name an address
and keep their current wording.

- C3: import already present. Thread the locator into `_compare` and
  `_compare_units` (add one parameter each, pass `anchor.locator` from
  `_read_one`), then edit 7 message strings (C3-2…C3-9).
- C2: add `from labcairn.sources.locators import describe_locator`; edit 6
  message strings (C2-5…C2-10), C2-10 naming the anchor list.
- New/changed lines: ~2 signatures + ~1 import + ~13 message edits.
- New address text, C3-8 (exceeds tolerance), as an example:
  `anchor 'a-xls-cell' at xlsx: Data!C7 reads 4.0 but the record claims 3.5: a
  difference of 0.5 exceeds the declared tolerance of 0.01`
- C2-10, as an example:
  `the quoted span does not appear in any located span (a-xls-cell at xlsx:
  Data!C7), even under word_boundaries_removed`

### Option B — C3 only, and only the branches already in `_read_one`

Leave `_compare`/`_compare_units` alone (they keep the anchor id only). Add the
address to C3-2 and C3-4, which already hold `anchor.locator`, so C3-3 is no
longer the only branch that names it. C2 unchanged.

- C3: no signature change; 2 message edits.
- C2: 0 edits.
- New address text, C3-4 (unaddressable), as an example:
  `anchor 'a-doc-paragraph' at docx: word/document.xml /w:body/w:p[3]
  (rejected) points at material that cannot be read, so the cell behind the
  number is unknown`
- This is the smallest change that removes the "only one branch names it"
  asymmetry the record leads with, but it leaves the four `_compare` refusals
  (the most common ones) naming the anchor only.

### Option C — C2-10 only: name the anchor, not the address

Add the anchor id(s) to C2-10 without rendering the address. This closes the
"no location at all" gap the record names for C2's most common refusal, at the
cost of one string, and leaves C3 exactly as it is.

- C3: 0 edits.
- C2: 1 message edit (C2-10 names `record.anchor_ids`).
- New text, C2-10, as an example:
  `the quoted span does not appear in any located span of anchor(s)
  'a-xls-cell', even under word_boundaries_removed`
- Smallest possible change; addresses the C2 half of the record but not the C3
  half.

## 3. Witness impact — counted

The count below is from reading every assertion in `tests/test_cite_c2.py` and
`tests/test_cite_c3.py` that touches a refusal `detail`, not from an estimate.

**The load-bearing fact: every C2/C3 refusal assertion is a substring (`in`)
check.** A whole-tree search for `.detail ==` returns two hits, neither of them
C2/C3 (`tests/test_analysis_service.py:885` compares an exception's `__cause__`;
`tests/test_evidence_contracts.py:335` is C4's fixed detail). So **no existing
witness assertion breaks under any of the three options**, provided each edit
keeps the old substring intact and only prepends/inserts the address — which all
three options above do. The witness cost is therefore not *repair*; it is the
**new assertions that must be added** so the new address-naming is itself
watched (the project rule: a property stated and not watched is not held).

Refusal-naming assertions by branch (file:line → substring asserted):

C3 (`tests/test_cite_c3.py`):
- C3-1 not registered → `:381` `"not registered"`
- C3-3 unresolvable → `:401` `"no address"` (this branch already names the address)
- C3-5 not a quantity → `:751`–`:752` (also asserted at `test_cite_c2.py:762`)
- C3-6 no tolerance → `:205` `"No tolerance was declared"`
- C3-7 unit mismatch → `:696`–`:699` `"…whose unit is 'kg'…"` + `"does not convert between units"`
- C3-8 exceeds tolerance → `:669`–`:670`, `:731`–`:732` (and `:214`)
- C3-9 within tolerance (pass) → `:641`, `:779` `"value 3.5 matches every cited anchor…"`

C2 (`tests/test_cite_c2.py`):
- C2-2 hash contradiction → `:446` `"does not match its own"`
- C2-4 not registered → `:613` `"not registered"`
- C2-6 unresolvable → `:472`–`:473`, `:984` `"anchor 'a-doc-accepted' does not resolve"`
- C2-7 unaddressable → `:656` `"cannot be read"` / `"no comparison was possible"`
- C2-8/9 pass & lossy → `:520`, `:862` `"character-for-character"`; `:883` `"word_boundaries_removed"`
- C2-10 not in any span → `:882`, `:948` `"does not appear in any located span"`

Counted totals:

| option | existing assertions that go red | new assertions to add (to watch the new address) |
|---|---|---|
| A (uniform) | **0** | one per newly-naming branch: ~11 (C3-2,4,5,6,7,8,9 + C2-5,6,7,10; C2-8/9 already pass and need none) |
| B (C3 `_read_one` only) | **0** | 2 (C3-2, C3-4) |
| C (C2-10 anchor only) | **0** | 1 (C2-10) |

So the choice among the three is **not** forced by witness breakage — none
breaks a witness. It is forced by how much new watching the owner wants to add
and by which half of the record (C3's asymmetry, C2's missing location) the
owner wants closed. Option A closes both and costs the most new assertions;
Option B closes the C3 asymmetry the record leads with at the smallest C3 cost;
Option C closes only C2's missing-anchor gap.

## 4. Recommendation

If the goal is that a reader of *any* refusal is told where the check looked,
**Option A** is the only one that achieves it, and the witness cost is bounded
(≈11 new substring assertions, 0 repairs). If the owner wants the smallest
change that removes the specific asymmetry the record opens with, **Option B**.
If the owner's concern is only C2's "no location at all", **Option C**.

This window does not choose. The product code is unchanged; the decision and
the follow-up (apply the chosen option, add its new witnesses, re-measure the
shard costs for the two touched test files via
`python .github/remeasure_shards.py <run-id>` from a runner log) are the
owner's.
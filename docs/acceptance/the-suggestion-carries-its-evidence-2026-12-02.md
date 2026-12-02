# A suggestion carries its evidence — 2026-12-02

**What was asked.** `docs/handoff/CURRENT.md` records a gap: a suggestion's
*evidence* has no field to live in — `ReviewSuggestionData` and
`ReviewOpinion` carry no citation, and plan §6.2's "the advice and the
evidence it rests on" has nowhere to be shown. This record says what was
measured, what shape the evidence takes, and what each witness holds.

**What was measured.** The plan's own words, read rather than invented:

* `docs/plans/PHASE_4-execution-plan.md` §6.2 — each opinion shows "建议依据和
  证据入口": the advice's basis **and an evidence entry**, beside the paired
  texts, in the right panel.
* `docs/adr/ADR-0018-agent-roles-and-routing.md` D3 — the advice's typed output
  carries `evidence_refs`, "the evidence it rests on".
* `docs/adr/ADR-0017-feedback-chain.md` D5 — `evidence_refs` means "what decided
  it — the evidence rows, the check log, or the person".

So the shape is the tree's **own existing vocabulary**: `tuple[str, ...]` of
opaque reference strings — the same field the chain already carries on
`response_links`, `followup_assessments` and `reply_settlements`, and the same
field `RoleRunBody` already crosses the API with. It is **not** a
file-path-plus-line-number citation schema; inventing one would be a second
spelling of a vocabulary two ADRs already fixed.

## What changed

| Surface | Change |
|---|---|
| `src/labcairn/application/review.py` | `ReviewSuggestionData.evidence_refs`; `record_review_suggestion` accepts it; `read_review_opinions` reads it off the stored row |
| `src/labcairn/api/contracts.py` | `ReviewSuggestionBody.evidence_refs` — the write's door |
| `src/labcairn/api/routes.py` | `POST /review/suggestion` passes it through |
| `web/src/api/generated.ts` | regenerated; the drift test compares it byte-for-byte with the models |
| `web/src/views/reviewContract.ts` | `ReviewSuggestion.evidence_refs` — the desk's own type, stricter than the wire (required, not optional) |
| `web/src/views/ReviewDeskView.tsx` | an evidence entry beside `SuggestionPair`, naming each reference as recorded |
| `web/src/styles/views/review-desk.css` | the entry's rules |
| `web/src/fixtures/review-sample.json` | the sample round's first suggestion cites `ev-dossier-04`; the rest cite none |
| `tests/test_review_suggestion_evidence.py` | the witnesses (new file) |
| `tests/evaluation/manifest.py` | one line registering the new file |

## The witnesses, and what each holds

1. **`test_a_suggestion_carries_its_evidence_end_to_end`** — written with one
   reference, read back with the same one, on both the write's response and
   the opinions read. *Holds: the advice and its evidence travel together.*
2. **`test_a_suggestion_without_evidence_reads_back_empty`** — a proposal
   standing on its own words is a first-class answer, so the field is optional
   on the write and reads back as `[]`, not as an absent key.
3. **`test_a_suggestion_with_evidence_is_refused_where_the_store_cannot_hold_it`**
   — while the schema carries no column, the write is refused by name rather
   than recorded smaller. *Holds: a stated property is not silently dropped.*
   Mutation-checked: removing the refusal turns this witness red.
4. **`test_an_empty_reference_in_the_list_is_refused`** — an empty member of
   the list is a hole in the list, not a citation of nothing.
5. **`test_the_contract_carries_the_field_on_the_suggestion`** — the key is on
   the wire on both the write and the read, so the web surface's type has
   something to mirror.
6. **Web:** four witnesses in `ReviewDeskView.test.tsx` — the entry draws the
   reference; a silent suggestion says so rather than leaving a blank; an
   opinion with no suggestion renders no entry; the fixture carries the
   contract's shape. Mutation-checked: removing the entry's mount turns two of
   them red.

## The store, closed: revision 0036

**The feature is now whole.** The schema's `review_suggestions` table carries
`evidence_refs` — one JSON column mirroring the three that already exist
(`db/models.py:2464, 2581, 2890`), added by revision `0036` off head `0035`
(`migrations/versions/0036_review_suggestion_evidence.py`). The column is
`nullable=False` with a server default of `'[]'`, because the table it joins is
not empty: every suggestion recorded before this revision was a proposal
standing on its own words, and the empty list is that state — the default is
the fact about those rows, the way revision 0030's `shared_scope` default
names the scope every rule predating it had.

**The application layer needed no new code for the migration.** It probes the
column, writes it when present, and reads it back with the post-write
comparison that turns a mapper/schema disagreement into a refusal rather than
a silent drop — so the same witnesses that asserted the refusal before the
column existed now assert the round-trip, and the refusal witness asserts the
opposite (the write succeeds), which is what stops it from staying green past
its property.

## What the migration moved, and the two records it corrected

A revision that moves the head is a fact the tree's own guards anticipate —
`test_the_head_revision_is_the_one_the_tests_expect` reads the chain rather
than hard-coding it. Two files hard-coded the *landing* revision, and both
were corrected the same way:

* `tests/test_store_migrations.py`'s `_GAP_REVISION` now reads
  `head_revision()` instead of `"0035"`, with the comment saying why.
* `tests/test_pilot_workspace_migration_rehearsal.py`'s `REVISION` does the
  same.

And one record's command contradicted itself once the head moved: it demanded
`rev == '0035'` **and** `rev == head_revision()`, which no store can satisfy.
The record already parameterized the event count through the environment
(`LABCAIRN_EXPECTED_EVENTS`); the revision literal was the part that had been
carried forward. `docs/acceptance/LC-P4-PILOT-the-execution-checklist-2026-11-30.md`
§3 now reads the head the same way, and its §5 rows and the two witnesses that
quote the command's failure message follow it — none of them names a revision
any more, so the next revision moves no test and no record.

## Verification

Local, measured on this machine — not a runner:

* `pytest tests/test_review_suggestion_evidence.py` — **5 passed, 0 skipped**;
  before revision 0036 the same file was 3 passed / 2 skipped, the skips being
  the schema's own statement of the gap;
* the tree's own migration witnesses, run because a migration is not verified
  by the file it adds: `tests/test_store_migrations.py` — 25 passed (three of
  them failed on the hard-coded landing revision before it was corrected);
  `tests/test_pilot_workspace_migration_rehearsal.py` — 22 passed (seven
  failed before the same correction); `tests/test_older_store_cannot_hold_the_abstention.py`
  — 11 passed, unedited: its constant names a revision it *builds* stores at,
  which 0035 still is;
* `pytest tests/test_review_api.py tests/test_api.py
  tests/test_quality_checks.py` — 140 passed, 1 skipped (the skip is a
  POSIX-permission witness on Windows);
* `pytest tests/test_evaluation_harness.py` — 84 passed, so the manifest line
  is registered;
* `mypy --strict` on the three changed modules — clean;
* `ruff check` / `ruff format --check` — clean;
* web: `pnpm typecheck` clean, `pnpm test` **32 files / 303 tests passed**
  (the tree was at 299; four witnesses were added, and one pre-existing
  collision the new entry surfaced — see below);
* mutation checks: dropping the application-layer refusal fails witness 3;
  dropping the entry's mount fails two web witnesses.

**One collision the new entry surfaced, and what it cost.** The entry's title
was an `<h4>Evidence</h4>`, and `workbench.test.tsx` asserts one unique heading
named "Evidence" — the Evidence *page* owns that name. The title is now a
`<p>` inside a container that already carries the accessible name, so the
heading stays unique. That is the collision the web suite caught, not a
property anyone stated.

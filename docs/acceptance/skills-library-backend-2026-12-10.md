# The Skills library's backend: the six tables, the distillation, the selection and the witnesses

**Written:** 2026-12-10.
**Branch:** `claude/elastic-kepler-be048e` (worktree `elastic-kepler-be048e`),
from `main` at `40e73dbb`, a commit on that branch.
**Status:** implementation and local measurement. Not pushed, no pull request,
no merge, no CI run. The whole suite was not run; the files this work touches
were, and the pinned suites that read the changed surface were.
**Design it implements:** `docs/design/skills-library-2026-12-10.md` (sections
3-6 and 10 are the contract and the task book), whose frontend round is
recorded in `docs/acceptance/skills-library-2026-12-10.md`.
**The draft this card re-checked:** the backend kept outside the tree at the
location the design record names, with its own README. Its verdict is section
3 below.

## 1. What landed

### 1.1 Tables (migration `0041`, down revision `0040`)

Six tables, and no column on an existing one.

| table | what it holds |
|---|---|
| `skills` | one row per version of one skill: `skill_id`, organization, display name, version, status, the six source counts, `unplaced_change_count`, `created_at`, `archived_at`, `distilled_by`, `archived_by` |
| `skill_edit_kinds` | `(skill_id, kind, event_count)`; `kind` in `insert`, `delete`, `move` |
| `skill_phrasing_moves` | `(skill_id, move, paragraph_count)`; `move` in `add`, `cut`, `compress`, `expand`, `reword`, `reorder` |
| `skill_decision_patterns` | `(skill_id, pattern, feedback_count)`; the nine labels of the review verdict, the chain response, and `undecided` |
| `skill_sources` | `(skill_id, source_kind, source_id)`, one row per chain row a count came from; unique per triple; `source_kind` in `feedback_event`, `revision_event`, `decision`, `edit_action` |
| `round_skill_selections` | `(project_id, version_id, skill_id, organization_id, selected_by, selected_at)`; unique per `(project_id, version_id)` |

The rules the design names are the schema's, not a caller's:

- `version >= 1`; unique per `(organization_id, display_name, version)`;
- `revision_event_count >= 1` and the other counts `>= 0`: a skill with no
  marker change is refused by the schema as well as by the service;
- `(status = 'archived') = (archived_at IS NOT NULL)`; the same equality holds
  for `archived_by`, and `distilled_by` is non-empty;
- the three closed vocabularies are CHECK constraints, so a label outside a
  vocabulary cannot be stored;
- **no column in any of the six tables can hold a sentence.** The free-text
  columns are ids, the bounded display name the service shapes as a role
  pseudonym, and status values the constraints hold. A count is an integer.

### 1.2 Modules

- `src/labcairn/skill_library/style.py` -- the pure derivation and the
  rendering: no store, no file, no id.
- `src/labcairn/skill_library/models.py` -- the six tables.
- `src/labcairn/skill_library/refusals.py` -- the library's own reasons.
- `src/labcairn/application/skill_library.py` -- distil, list, read, archive,
  select, clear, the round's selection map, the prompt's skill.
- `src/labcairn/api/skill_routes.py` -- the six routes, thin and typed.
- `src/labcairn/api/request_context.py` -- the request context moved out of
  `api/routes.py` so three routers can depend on it without a cycle.
- `migrations/versions/0041_skill_library.py` -- the schema.

### 1.3 Routes

Every route acts for a signed-in person. The account session travels in
`X-Labcairn-Session` or the account cookie; the organization is read from the
session and is never a parameter. A request with no session is refused with
`session_missing`; a presented session that is expired, revoked or invented is
refused the same way, not downgraded to anonymous. The four mutating routes
are also behind the service token, as every other mutating route is, and
`tests/test_api.py`'s mutating-surface witness lists them.

| route | answer |
|---|---|
| `GET /skills` | `SkillSummary[]`, newest version of each name, by name |
| `GET /skills/{skill_id}` | `SkillDetail`; another organization's skill is `skill_not_found` |
| `POST /skills` | `SkillDetail`, `201`; the refusal's `reason` on failure |
| `POST /skills/{skill_id}/archive` | `SkillDetail`; idempotent, the first moment and first actor stand |
| `PUT /review/round/skill` | `RoundSkillSelection`; replaces whatever the round selected |
| `DELETE /review/round/skill?project_id=&version_id=` | `204` |

The round reads (`GET /review/rounds`, `GET /review/round`) gained
`skill_id: string | null`, filled from the selection rows. The round read
names the skill; it does not carry it, so a round listing shown to a reader
does not show another organization's style.

The conversation send (`POST /conversations/{conversation_id}/messages`)
gained `agent_prompt: AgentPrompt` -- `{ text, skill_id, skill_display_name,
skill_version }`. **Nothing is sent:** the prompt is composed and returned
with the turn, and `reply_deferred` stays true. The prompt carries the
standing instructions, the project's id, and, when the newest round's
selection is a skill the requesting organization owns and has not archived,
that skill's summary lines. A request with no session gets no skill; an
archived skill and another organization's skill are not consulted.

### 1.4 The distillation

The gates are asked before the first chain row is read:

1. the organization exists; the display name matches the closed nine-word role
   vocabulary (`advisor`, `reviewer`, `mentor`, `editor`, `chair`, `coauthor`,
   `lab`, `panel`, `journal`) followed by lowercase segments joined by
   hyphens;
2. every named project exists; every named version belongs to one of them;
   no `version_ids` means every version of every named project;
3. every version's material is in the ledger, and the policy permits all of
   them under `source.inventory` -- all, not the first that passes;
4. the grant the project names is in force for `store_read` / `read` on that
   project -- the check `record_version` and the review binding run. The
   provisional read-purpose constant stands; the design's open question about
   a purpose of its own was not among the owner's four decisions, so the
   default is kept and named here.

The derivation counts the marker's tracked changes by the chain's own actor
kind (`advisor`), never by the name a file records. The three families are
counts over the closed vocabularies; the detail carries **the whole
vocabulary, zero counts included**; every provenance row names a chain row by
its own id. The stored row carries the counts, the status, and the actors; it
carries no manuscript text and no person's name. Distilling again under a
name the organization already uses writes the next version beside the first;
a version is immutable, and only `status`, `archived_at` and `archived_by`
ever change.

The refusals the design's section 4.4 branches on are implemented and
mapped: `skill_not_found` (also the answer for another organization's skill),
`skill_name_not_a_role`, `skill_version_not_in_project`,
`skill_material_not_found`, `skill_without_source`, `skill_not_active`,
`skill_selection_not_found`, and the existing `permission_denied` /
`consent_*` for the policy and the grant.

### 1.5 The owner's decisions of 2026-12-10

| decision | how it is implemented | witness |
|---|---|---|
| shared within the organization and with nobody else | every read and write takes the organization from the session; `_the_skill` filters by it; another organization's skill is `skill_not_found` | the list, detail, selection, archive and prompt tests against `other` |
| only papers the policy permits whose project names a grant in force | gates 3 and 4 above, asked over all named versions before the chain is read | the denied-policy, no-grant, withdrawn-grant and missing-material tests |
| the closed nine role words | `ROLE_WORDS`, compiled into the name pattern; the seed is the first segment | the seven refused names and the accepted pseudonyms |
| any member may distil and archive, and the record carries the actor | `skills.distilled_by` and `skills.archived_by` record the signed-in account; no role check; the selection already carries `selected_by` | `test_a_member_may_distil_and_archive_and_the_row_names_the_actor` |

**Superseded 2026-12-14.** The owner closed user-facing distillation for the
initial trial on 2026-12-13, and `POST /skills` now admits only the
deployment's configured Skill operators
(`docs/acceptance/skill-creation-operator-guard-2026-12-14.md`). The row above
records what was true when it was written; the witness it names was replaced
by `test_a_member_is_refused_creation_and_may_select_download_and_archive`.
Archive still carries the actor and has no role check, because the decision
closed distillation and not archive.

The design's fourth decision, a second reader, was not among the owner's four.
The draft's default stands: a distilled skill is `active` at once, because its
provenance is its evidence and the derivation is arithmetic. The record says
so rather than implying the owner decided it.

## 2. The draft re-check, item by item

The draft was read against the design's contract and the owner's decisions,
then restored onto this branch and measured again.

| draft item | verdict | what changed |
|---|---|---|
| migration `0041`, six tables, the constraints | holds | added `distilled_by` and `archived_by` with their checks, for the owner's actor decision |
| `skill_library/{style,models,refusals}.py` | holds | the vocabularies match the design's section 4.2 label for label |
| the gates of section 10.2 | holds | none |
| the request context moved to `api/request_context.py` | holds | none; `api/routes.py` still exposes the dependency under its old name |
| the six routes | holds | the two write routes pass the actor from the session |
| the round reads' `skill_id` | holds | none |
| the prompt's `AgentPrompt` | holds | none |
| `read_response_links` and the provenance ids | holds | none |
| `tests/test_skill_library_style.py` (15) | holds | none |
| `tests/test_skill_library_api.py` (32) | holds | one witness added for the actor decision; the file now has 33 |
| the 23 mutation checks | holds | two added for the actor columns; the run is 25, read to the end |
| shard registration and the workflow narration | holds | the two files are registered at local estimates; the narration says so and says the anchor is unchanged |
| `web/src` changes in the draft's patch | **left out** | the card is backend only; the frontend wiring card regenerates `web/src/api/generated.ts` and its fixtures |

No draft item was found wrong against the contract. The one deliberate
departure is the actor columns, which the design's table does not name and the
owner's decision requires; the record above says why they are there.

## 3. What was measured

Commands are the repository's: pytest with `--basetemp` outside the checkout,
`COLUMNS=200`, and a temporary directory that is outside the repository.

| what | result |
|---|---|
| `tests/test_skill_library_style.py` | 15 passed |
| `tests/test_skill_library_api.py` | 33 passed |
| the two skill files together | 48 passed |
| `test_store_migrations.py`, `test_api.py`, `test_review_api.py`, `test_ci_shard_coverage.py` | 220 passed, 1 skipped, 1 failed |
| `test_home_api.py`, `test_accounts_api.py` | 32 passed |
| `test_declared_workflow_is_executed.py`, `test_external_path_references.py`, `test_chinese_totals_pin.py`, `test_chinese_run_classes.py` | 34 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 666 files already formatted |
| `mypy --strict` | success, 669 source files |
| the mutation checks | 25 of 25 caught, none green, none skipped |

**The one red is named and deliberate.**
`test_the_checked_in_typescript_is_what_the_python_models_produce` fails
because the six new routes and the changed round and conversation shapes moved
the OpenAPI document, and `web/src/api/generated.ts` is not regenerated on
this card. The card is backend only and `web/src` is untouched, so the red is
the expected state. The frontend wiring card regenerates it with:

```
uv run python -m labcairn.api.typescript web/src/api/generated.ts
```

**The mutation checks.** The throwaway script edits one tracked file at a
time, runs the witness that is supposed to notice, restores the file, and
reports RED only when the witness fails. It was run outside the tree, against
this worktree, and the tally was read to the end. The 25:

1. the marker's filter counts every attributed change;
2. the provenance rows are not written;
3. a comment's words are stored as its provenance id;
4. the display name may be any string;
5. the policy is not asked about the material;
6. the named grant is not checked (two witnesses);
7. a source with no marker hand is accepted (the schema's count check
   refuses the insert; the witness still goes red for the property);
8. the versions named are ignored (two edits);
9. a second distillation reuses version 1;
10. the list route does not require a session (two edits);
11. a skill is found without its organization;
12. the rounds read does not return the selection;
13. selecting again adds a second row instead of replacing;
14. an archived skill may be selected;
15. clearing a selection leaves the row;
16. another organization may clear a selection;
17. the prompt omits the skill's summary;
18. the prompt path ignores which organization asks;
19. a request with no session is given the selection's organization;
20. an archived skill is still consulted;
21. a presented bad session is treated as none;
22. a change with no judgement is counted;
23. the tolerance is dropped from the compression test;
24. the distilling account is not recorded (added for the owner's decision);
25. the archiving account is not recorded (added for the owner's decision).

**The shard costs are local estimates, and the anchor is unchanged.** The two
new test files are registered in `.github/ci-shards.json` at 13.0 s and 0.1 s,
the partition was rebuilt on them and repaired by hand where the `together`
group was split, and the workflow's narration says both facts. The costs must
come from a runner: after the push, the main window runs

```
python .github/remeasure_shards.py <run-id>
```

and the narration is re-read from the table, as the repository's rule says.

## 4. What is deferred

- **The frontend wiring.** `web/src/api/generated.ts`, the fake API and the
  review-round fixture follow the new shapes; the card that wires the
  interface does that, and the one red above is its first task.
- **The review desk's suggestion loop does not consult the skill yet.** The
  plan puts the skill into the home conversation's prompt only, and the
  design says so rather than drawing a desk that implies otherwise.
- **A skill's version history is not listed.** The list shows the newest
  version of each name; older versions are reachable by id.
- **The pilot store** is at revision `0035` and has no organizations table. A
  distillation against it needs the store migrated to head and an
  organization; both write to a live store and are the owner's to authorize.
- **The design's second-reader decision** was not among the owner's four; the
  active-at-once default stands until it is taken.

## 5. Where the work is

| what | where |
|---|---|
| the six tables | `migrations/versions/0041_skill_library.py` |
| the pure derivation and the rendering | `src/labcairn/skill_library/` |
| the operations | `src/labcairn/application/skill_library.py` |
| the routes and the shared request context | `src/labcairn/api/skill_routes.py`, `src/labcairn/api/request_context.py` |
| the witnesses | `tests/test_skill_library_style.py`, `tests/test_skill_library_api.py` |
| the shard registration and its narration | `.github/ci-shards.json`, `.github/workflows/python.yml` |

## 6. How to re-run

```
python -m pytest tests/test_skill_library_style.py tests/test_skill_library_api.py \
  --basetemp=<a directory outside the repository>
```

The mutation checks are a throwaway script kept outside the repository, as
the design record says; it edits tracked files in place and restores them, so
it must not run in a checkout another measurement is using.

## 7. The first CI run's red legs, and the repair

**The first run (48489529426) settled 17 pass, 9 fail, 1 skipping.** The
failed legs were the shards carrying the tree-level registries, and the
causes were the registries this card's own local run did not read:

- **The two new test files were in no gate class.** They were missing from
  `tests/evaluation/manifest.py` and `test_skill_library_style.py` declared
  no protocol marker; four `test_evaluation_harness.py` /
  `test_next_batch_local_verification_covers_the_red_witness.py` witnesses
  said so.
- **The layer's account of itself had not been updated.** The capability
  table in `labcairn.application.__init__` lacked the seven new operations,
  and `labcairn.application.skill_library` / `labcairn.skill_library.models`
  were outside `_ALLOWED_STORE_READERS`; three `test_application_layer.py`
  witnesses said so.
- **A circular import that only a first-import process sees.** The
  module-level import of `list_feedback_events` in `skill_library.py` closed
  a cycle through `papers.feedback`'s own import of
  `labcairn.application.consent`; `test_every_first_party_module_can_be_imported_first`
  caught it. The import now sits inside `_read_sources`, with the reason in
  a comment.
- **A zero-default fold.** `_selected_round_count` ended in `or 0`; the
  count now reads `session.execute(...).scalar_one()`, which is a row
  count that always returns exactly one value.
- **The wiring record named a scratch basetemp path** that was not in the
  external-path ledger; the record now writes the placeholder the repository
  uses.
- **Twenty-three status anchors had drifted** across eighteen documents as
  the backend moved lines in `routes.py`, `app.py`, `chain.py`,
  `generated.ts`, `fakeApi.ts` and `test_api.py`; each now cites the line
  that carries its words, and the two `forked = base.store.fork()` anchors
  cite `request_context.py:53`, where the extraction moved.
- **The documents' five-class totals lagged once the two test files joined
  the manifest.** `test_ci_shard_coverage.py` recomputes them from the
  table; `.github/CI.md`, the workflow's narration and
  `docs/plans/LC-P1-13-evaluation-ci.md` now print 1433.8 s and 2820.1 s,
  the sums the table gives with the registered files.

**Re-measured after the repair, on the branch:** the ten witness files the
run had red, the two skill suites and `test_api.py` read 1298 passed, 1
skipped (the POSIX permission-bits test); `ruff check .`, `ruff format
--check .` and `mypy --strict` are clean. The record before this section
said the branch's local run was green; it was green on the files that run
read, and the run did not include these registries. The correction is
recorded here rather than carried.
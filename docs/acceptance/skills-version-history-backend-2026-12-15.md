# The Skills version history, served

**Date:** 2026-12-15.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-15 with the command quoted beside it, unless it is marked
as a runner's number.
**Tree:** branch `claude/brave-jepsen-a88d17`, a worktree over `2c74b347`.
**Status:** measured locally. The first delivery run (PR #328) had four red
legs from two causes, both fixed in the follow-up commit; the second run's
result is recorded in the pull request.

## 1. What the card serves

The frontend half landed on `main` as PR #324 (`2f7af226`). Its record —
`docs/acceptance/skills-version-history-frontend-2026-12-15.md` — names the
contract the service had to grow, and until now the sheet drew only the
version it opened, with a line saying so. The route is:

```
GET /skills/{skill_id}/versions
```

signed in, scoped to the session's organization exactly as
`GET /skills/{skill_id}` is. `200` answers an array of entries, **newest
first**, each with:

| field | type | meaning |
|---|---|---|
| `skill_id` | string | the version's own id, the id a round selects |
| `version` | integer | `1, 2, ...`; immutable per name |
| `status` | string | `draft`, `active` or `archived` |
| `summary` | string or null | the operator's note recorded with the version |
| `distilled_by_role` | string or null | the distiller's membership role (`owner`/`member`) |
| `created_at` | string | ISO 8601 UTC |
| `archived_at` | string or null | present exactly when archived |

An id this organization does not hold is answered `skill_not_found` with
status `403`, exactly as the detail is: the two answers are deliberately
indistinguishable, so a caller cannot learn which opaque ids exist.

**The actor is a role, never a person.** `distilled_by_role` is read from
the account's `organization_members` row for the skill's own organization.
The account's display name does not cross the boundary; the witness asserts
that the signer's display name does not appear in the response text at all.

## 2. What changed

| File | Change |
|------|--------|
| `src/labcairn/skill_library/models.py` | `SkillRow.summary` (nullable `String(500)`), `MAX_SKILL_SUMMARY`, and `ck_skills_summary_bounded`; the module docstring now says why this one note column is not a hole in the structured-fields rule — it is the operator's sentence, never derived from the chain |
| `migrations/versions/0045_skill_version_summary.py` | the column and its check constraint, added in batch mode; existing rows stay `NULL` rather than gaining an invented note |
| `src/labcairn/skill_library/refusals.py`, `src/labcairn/application/refusal.py` | `skill_summary_invalid`, and its entry in the layer's refusal table |
| `src/labcairn/application/skill_library.py` | `SkillVersionEntry`, `list_skill_versions`, `_author_roles`, `_the_version_note`, and an optional `summary` on `distil_skill` |
| `src/labcairn/api/skill_routes.py` | `GET /skills/{skill_id}/versions`; `summary` on `DistilSkillBody`, bounded by the same constant |
| `web/src/api/paths.ts`, `web/src/skills/api.ts` | the route moves into `API_PATHS` (as the frontend card said its serving commit would), and the client type becomes an alias of the generated `SkillVersionEntry`, so the two cannot drift |
| `web/src/api/generated.ts` | regenerated with `uv run python -m labcairn.api.typescript web/src/api/generated.ts` |
| `tests/test_skill_library_api.py` | three witnesses and one extended isolation witness |

The list includes drafts and archived versions: a name is one skill and a
version is a row, and the history is the whole chain of the name under the
organization. The route itself does not decide who may see a draft; the
detail route never did either, and the selection rules are what keep a draft
out of a round.

## 3. What was measured

**Python, the changed behaviour.**

```
uv run pytest tests/test_skill_library_api.py tests/test_store_migrations.py -q
# 88 passed, 2 warnings in 88.96s
```

**Python, the surrounding surface.**

```
uv run pytest tests/test_store_migrations.py tests/test_api.py \
    tests/test_application_refusal_words.py -q
# 152 passed, 1 skipped in 82.22s
```

The skip is the existing POSIX-permission-bits test, which cannot run on this
machine.

**Python, the pins the card could move.**

```
uv run pytest tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py -q
# 118 passed in 28.47s
```

No Chinese was added to any source file (the note column holds runtime
content, not interface copy), so the Han totals did not move.

**Static checks, exactly the three the `lint` job runs.**

```
uv run ruff check .            # All checks passed
uv run ruff format --check .   # 611 files already formatted
uv run mypy                     # Success: no issues found in 710 source files
```

**Web.**

```
pnpm typecheck      # ok
pnpm lint           # 0 errors, 12 warnings (all pre-existing, react-refresh)
pnpm format:check   # All matched files use Prettier code style
pnpm test -- src/api/paths.test.ts src/skills/SkillsLibrary.test.tsx
# 2 files passed, 47 tests passed
```

`paths.test.ts` scans the service's own route decorators, so moving the path
into `API_PATHS` is checked against `skill_routes.py` rather than asserted.

## 4. The witnesses, and what each mutation did

| Witness | Property | Mutation applied | Result |
|---|---|---|---|
| `test_the_version_history_is_the_chain_newest_first_with_its_notes` | the chain, newest first; note/status/archive times | `order_by(version.desc())` → `asc()` | red |
| the same witness | the note is the row's note | `summary=version.summary` → `summary=None` | red |
| `test_the_history_names_the_actors_membership_role_not_the_account` | `owner`/`member` by membership; `null` without one | the role replaced by `version.distilled_by` (the account id) | red |
| `test_another_organizations_skill_is_answered_as_one_that_is_not_there` (extended) | organization isolation on the new route | the scoped `_the_skill` replaced by an id-only read | red |
| `test_the_migrated_schema_matches_the_orm_models` | the migration and the models describe one schema | the migration's `add_column` removed | red |

`test_a_note_is_one_bounded_line` holds the bound at both edges: the route
answers `422` for a 501-character note, and the layer refuses a long or
multi-line note with `skill_summary_invalid` for a caller that does not pass
through the route.

## 5. The first delivery run, and what it caught

Run `49515227880`: 22 passed, 4 failed, 1 skipped. The four legs were two
causes, and neither was the new route's behaviour:

1. **Five anchor pointers in `docs/design/ui-spec-2026-12-05.md` pointed one
   or two lines off.** The generated file grew a line in `DistilSkillBody`
   and `paths.ts` grew two, so the cited words moved; the pointers now name
   the lines the words are on. `test_status_consistency.py` is the witness
   that noticed, and it passes locally after the correction.
2. **A date bomb in a neighbouring witness.** `tests/test_hosted_extraction.py`
   expired its approval a day after its fixed `_MOMENT`; the run happened
   after that day, so the extraction was refused as expired. The horizon is
   now measured from the wall clock (`datetime.now(UTC) + 30 days`), which
   is what an expiry is read against. This is unrelated to the Skills work
   and is fixed here only because it blocked the delivery.

After both fixes:

```
uv run pytest tests/test_status_consistency.py tests/test_hosted_extraction.py -q
# 959 passed in 15.97s
```

## 6. What was not verified

**The seventeen required checks are the second run's**, and the result is
recorded in the pull request.

**The shard costs did not need re-measuring.** Files under `src/` and
`tests/` changed, so the anchor was checked rather than assumed: the changed
test files are all light enough that the partition's slack absorbs them, and
no shard count changed.

```
uv run pytest tests/test_ci_shard_coverage.py tests/test_shard_cost_drift.py -q
# 60 passed in 28.69s
```

**No browser was driven.** The route is a backend read and the sheet already
renders its answer; the fallback line is still in `SkillsProvider.tsx` and
will simply stop being reached while the route answers. **Removing the
fallback is the frontend card's**, as is any wording change; this card does
not touch the sheet.

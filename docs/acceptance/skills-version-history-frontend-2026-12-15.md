# The Skills version history in the interface (O5, frontend)

**Follow-up, 2026-12-16.** The route this record declared is now served:
`GET /skills/{skill_id}/versions` landed in PR #328 -> `fde9dc29`
(`docs/acceptance/skills-version-history-backend-2026-12-15.md`). The fallback
line and its current-version-only path were removed by the follow-up card
(`docs/acceptance/skills-version-history-live-2026-12-16.md`); the sections
below are kept as the record of the first card and its measurements.

**What this is.** The curation runbook's O5 gap — *a Skill's version history in
the interface* (`docs/plans/skill-curation-runbook-2026-12-14.md`, §12) — closed
on the frontend side. The Skill detail sheet now draws a **version history**
section: every version of the style's name, newest first, each entry carrying
its version number, its creation date, its status, the curator's note when the
service records one, and the actor's **role label** when one is named.

**What this card is not.** It does not serve the backend route and does not
write a distillation, a publish or an archive. The sheet reads the route this
record names; until that route exists, the sheet draws the current version from
the detail it already holds and says so, rather than presenting a one-entry list
as the whole chain.

## 1. What the sheet draws

The section sits in the detail sheet between the provenance line and the prompt,
under the heading the interface words as *version history*:

- **The version chip** (`v2`) and **the status chip** (the interface's words for
  active, archived and draft), in the sheet's existing chip language.
- **The creation date**, drawn as `YYYY-MM-DD` from the service's timestamp. It
  is the service's own calendar, not a locale's wording, so two readers compare
  the same string.
- **The curator's note**, when the entry carries one, drawn verbatim in the
  language the service sent (like the prompt lines: it is content, not a label).
- **The actor's role label** (the interface's word for *distilled by* followed
  by the owner or member role), when the service names one. **No person's name
  is drawn.** The entry's role label is the
  membership role (`owner`/`member`), not `distilled_by_display_name`; a
  history is about which version, not who typed it.
- **The fallback line** (the interface's sentence saying only the current
  version is listed) when the route is not served. The
  section still draws the current version (from the detail), so a reader sees
  the style's version and date; the line prevents that single row from
  claiming to be the complete chain.

The entries are an ordered list, so the newest-first order is part of what is
drawn, not only of what is sorted.

## 2. The backend contract this card expects

**Route.** `GET /skills/{skill_id}/versions`, under the same session and
organization scope as `GET /skills/{skill_id}`: the organization is read from
the signed-in session, and an id the session's organization does not hold is
answered `skill_not_found`.

**Answer.** An array of entries, **newest first**. Each entry:

| field | type | meaning | status |
|---|---|---|---|
| `skill_id` | string | the version's own id — the id a round selects | the row already holds it |
| `version` | integer | `1, 2, ...`; immutable per name | already held |
| `status` | string | `draft`, `active` or `archived` | already held |
| `summary` | string or null | the curator's note recorded with this version | **not stored yet**; needs a column written at distillation or publish |
| `distilled_by_role` | string or null | the actor's organization role (`owner`/`member`), or null when none can be named | **not served yet**; the backend card must join the account's membership role (or snapshot it per version) |
| `created_at` | string | the version's creation time (ISO 8601) | already held |
| `archived_at` | string or null | the archive time, present exactly when archived | already held |

The first entry is the version the detail was opened for. The page draws the
`display_name` (the role pseudonym) from the header it already has; the history
entries do not repeat it.

**Why the route is named locally rather than in `web/src/api/paths.ts`.**
`API_PATHS` is *the routes the service declares*, and
`web/src/api/paths.test.ts` holds that table to the service's own route
decorators. Since this route is not served yet, it is declared in
`web/src/skills/api.ts` next to `SkillVersionListed`; the backend card moves it
into `API_PATHS` in the commit that serves it.

**A failure is not an error the page shows.** The provider reads the route when a
skill opens; a refusal or a failure leaves the state `idle`, which is the same
answer as *no route*, and the sheet draws the fallback. A read that fails for
want of a session is already handled by the library's own signed-out state.

**The archive re-reads the chain.** Archiving a Skill increments the history
read's cycle, so the entry whose row changed is drawn with its new status; the
fake's archive route updates both the detail and the history row, and the
witness that archives a skill still passes.

## 3. What was measured

Measured on 2026-12-15 in this worktree, with `web/node_modules` installed by
`pnpm install --frozen-lockfile --prefer-offline` (4 s).

- **`pnpm --dir web test`: 729 passed, 67 files.** The new describe is
  *state 10 — the version history*:
  - `draws every version of the name, newest first, with its date, note and role
    label` — asserts two entries, `v2` before `v1`, the dates, the curator's
    note, the member role label on the newest entry, no actor line on the entry
    whose role is null, and **no person's name** in the section.
  - `draws the current version alone, and says so, when the service does not
    serve the route` — empties the fake's history map, asserts one entry, the
    current version and date, and the fallback line.
- **Mutation checks.** Each mutation was applied, the named witness went red,
  and the mutation was reverted; the suite was green again afterwards:
  - reversing the served list reddens the newest-first witness;
  - drawing the fixture person's name in an entry reddens the no-person-name
    assertion;
  - dropping the fallback entry reddens the unserved-route witness.
- **`pnpm --dir web typecheck`: clean.** `pnpm --dir web lint`: no errors (the
  repository's existing fast-refresh warnings only). `pnpm --dir web
  format:check`: all files match. `pnpm --dir web build`: built, and
  `third-party-notices: THIRD-PARTY-NOTICES is in order`; the chunk-size and
  dynamic-import warnings are the tree's existing ones.
- **`tests/test_status_consistency.py`: 944 passed.** Adding fixture lines to
  `web/src/test/fakeApi.ts` moved the code a ui-spec pointer cites, and the
  anchor witness reported it; `docs/design/ui-spec-2026-12-05.md` now cites
  `web/src/test/fakeApi.ts:2749`. The witness is green, and its guard-of-the-
  guards test with it.
- **`tests/test_ci_shard_coverage.py`: 57 passed.** The shard costs still
  describe the tree; no re-measurement was needed.
- **The two route-table and style witnesses were run with the change:**
  `src/api/paths.test.ts` and `src/app/designSystem.test.ts` both pass. The
  first is why the route is declared locally (§2); the second is why
  `.skills-history__actor` has its own rule.
- **Han accounting re-measured** with `python scripts/cjk_ceilings.py`, not
  carried forward. The new strings are product vocabulary:
  - `web/src/app/strings.ts`: longest run unchanged (22); Han total **7863 →
    7885** (+22: the six new interface strings — the section title, the
    fallback line, the actor prefix, the two role labels and the draft status).
  - `web/src/test/fakeApi.ts`: longest run **2 → 7** (the fixture note
    `SKILL_VERSION_SUMMARY`); Han total **6 → 13**.
  - `tests/cjk_run_classes.json` re-recorded for both files; every new run is
    `product-vocabulary`, and `--classify` reports no `unclassified` run.

## 4. What was not verified

- **The route is not served.** No run of the real FastAPI service answers
  `GET /skills/{skill_id}/versions`; the full list is drawn only against the
  fake, and the real page draws the fallback until the backend card lands.
- **No packaged or browser window was opened.** The section is asserted by the
  component witnesses; it has not been inspected in the Electron window or
  against a live service.
- **No CI run was started from this branch at the time of writing**; the local
  run is the evidence until a runner says otherwise. The shard costs are
  re-measured from the run this branch's pull request starts, because this
  change edits two Python test files.
- **The `summary` field has no storage.** The backend card must choose where the
  curator's note is written (a column on the version row, set at distillation or
  publish); until then a served entry may carry `null` and the sheet draws no
  note.

## 5. The files that carry it

- `web/src/skills/api.ts` — `SkillVersionListed` and `listSkillVersions`, with
  the contract above in the doc comment.
- `web/src/skills/SkillsContext.ts` — `SkillVersionsState`.
- `web/src/skills/SkillsProvider.tsx` — the read, its staleness guard, the idle
  fallback, and the archive re-read.
- `web/src/skills/SkillSheet.tsx` — the section, the entry, the status and role
  label maps.
- `web/src/app/strings.ts` — the six Chinese strings.
- `web/src/styles/views/skills.css` — the section's rules, on the existing
  tokens.
- `web/src/test/fakeApi.ts` — the fixture history, the route, and the archive
  update.
- `web/src/skills/SkillsLibrary.test.tsx` — the two witnesses.
- `docs/design/ui-spec-2026-12-05.md` — one pointer to the fixture line the
  new entries moved.
- `tests/test_no_reference_leakage.py`, `tests/test_chinese_totals_pin.py`,
  `tests/cjk_run_classes.json` — the re-measured pins.

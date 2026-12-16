# The Skills version history reads the live route

**Date:** 2026-12-16.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-16 with the command quoted beside it, unless it is marked
as a runner's number.
**Tree:** branch `claude/cool-mcnulty-bede48`, a worktree over `9d97e263`.
**Status:** measured locally. The runner's result is recorded in the pull
request.

## 1. What closed

The frontend card (`docs/acceptance/skills-version-history-frontend-2026-12-15.md`)
shipped the detail sheet's version-history section against a route it declared
locally, with a fallback that drew the current version alone and the sentence
key `detail.history.currentOnly` when the route did not answer. The backend
card then served `GET /skills/{skill_id}/versions`
(`docs/acceptance/skills-version-history-backend-2026-12-15.md`, PR #328 ->
`fde9dc29`), so the fallback and its sentence are now obsolete.

This card removes them:

- **No fallback path.** `VersionHistory` draws only what
  `listSkillVersions` answered. It no longer synthesises a one-entry history
  from the detail the sheet already holds, and it no longer needs the detail
  prop. While the read is in flight the section draws its heading alone; a
  failed read draws the service's own refusal message and no version row, so
  an empty or missing history is never dressed as the whole chain.
- **The stale sentence is gone.** `detail.history.currentOnly` is removed
  from `web/src/app/strings.ts`. No Chinese or English copy was added.
- **The generated type is read directly.** The `SkillVersionListed` alias in
  `web/src/skills/api.ts` is removed; `SkillsContext.ts`, `SkillsProvider.tsx`,
  `SkillSheet.tsx` and `web/src/test/fakeApi.ts` all use the generated
  `SkillVersionEntry` directly. `listSkillVersions` reads
  `API_PATHS.skillVersions`.
- **The fake matches the live route's refusal.** An id absent from the fake's
  history map is answered `403` with reason `skill_not_found` and the same
  message the detail route gives, not the old `404 not_found` unserved-route
  answer.
- **The state union reflects the live route.** `SkillVersionsState` is
  `loading | failed | ready`, matching the detail read's three states. The
  provider reports a failed history read's `describeError` message instead of
  collapsing it to an absent route.
- **Newest-first order and role-only labels are unchanged.** The history list
  is still an ordered list in the order the service served, and each entry
  still draws the version, status, `created_at` date, optional `summary` and a
  membership role label (`owner`/`member`) — never a person's name.

## 2. What was measured

All commands were run from this worktree on 2026-12-16.

**Web, full suite and static checks.**

```
pnpm --dir web test           # 68 files, 739 passed
pnpm --dir web typecheck      # exit 0
pnpm --dir web lint           # exit 0, 0 errors (12 pre-existing warnings)
pnpm --dir web format:check   # exit 0
pnpm --dir web build          # exit 0; third-party-notices in order
```

**The version-history witnesses.** `web/src/skills/SkillsLibrary.test.tsx`
*state 10* now has two tests:

- `draws every version of the name, newest first, with its date, note and
  role label` — asserts the versions request was made once to
  `/skills/{SKILL_ACTIVE_ID}/versions`, two entries in newest-first order,
  the dates, the curator's note, the member role label on the newest entry,
  the archived chip and no actor line on the older entry, and no person's
  name in the section.
- `draws the service's own refusal, not a one-entry history, when the
  versions read fails` — removes the history entry from the fake, asserts
  the service's refusal sentence is drawn, zero list items and no `v2` row.
  This replaces the old fallback-specific test.

**Mutation checks.** Each mutation was applied to the working tree, the named
witness was run with
`pnpm --dir web exec vitest run src/skills/SkillsLibrary.test.tsx -t "state 10"`,
went red, and the mutation was reverted; the two state-10 tests were green
again afterwards.

| mutation | witness that went red |
|---|---|
| reverse the served list in `VersionHistory` | newest-first witness |
| draw the raw `distilled_by_role` instead of the role label | newest-first witness (role label assertion) |
| make the failed read a `ready` empty list | failed-read witness |
| aim `listSkillVersions` at the detail route `/skills/{id}` | both witnesses |

**Python checks touching the tree's pins.**

```
uv run pytest tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py tests/test_no_reference_leakage.py -q
# 128 passed in 15.65s
uv run pytest tests/test_status_consistency.py -q
# 954 passed in 5.95s
uv run pytest tests/test_ci_shard_coverage.py tests/test_shard_cost_drift.py -q
# 60 passed in 15.94s
```

**Han accounting, re-measured and re-pinned.**

- `web/src/app/strings.ts`: Han total **7885 -> 7877** (-8, the removed
  `detail.history.currentOnly` sentence); longest run unchanged at **22**.
- `tests/cjk_run_classes.json`: one `product-vocabulary` run removed from
  `web/src/app/strings.ts` (digest `091879b69dbc1075`, length 8); every
  remaining run keeps its class, and `python scripts/cjk_ceilings.py
  --classify --json` reports no `unclassified` run.
- `tests/test_chinese_totals_pin.py`: the `strings.ts` total re-pinned to
  7877.
- No new Han run was added anywhere, so `tests/test_no_reference_leakage.py`
  ceilings did not move.

**Anchor repair.** Removing lines from `web/src/test/fakeApi.ts` shifted the
line `tests/test_status_consistency.py` cites in
`docs/design/ui-spec-2026-12-05.md` from `fakeApi.ts:2808` to `fakeApi.ts:2807`;
the anchor was updated to the line it cites.

**CI shard costs.** The changed Python files are
`tests/test_chinese_totals_pin.py` and `tests/cjk_run_classes.json`; the shard
coverage and cost-drift checks passed without re-measurement (the costs remain
inside the partition's slack).

## 3. Files

- `web/src/skills/SkillSheet.tsx` — fallback removed; `VersionHistory` draws
  `ready` entries, a `failed` message, or the heading alone while loading;
  uses generated `SkillVersionEntry`.
- `web/src/skills/SkillsContext.ts` — `SkillVersionsState` is
  `loading | failed | ready` over `SkillVersionEntry`.
- `web/src/skills/SkillsProvider.tsx` — the history read reports a failure's
  message instead of an idle fallback; uses `SkillVersionEntry` through the
  context type.
- `web/src/skills/api.ts` — `SkillVersionListed` alias removed;
  `listSkillVersions` returns `SkillVersionEntry[]` from
  `API_PATHS.skillVersions`.
- `web/src/skills/SkillsLibrary.test.tsx` — fallback test replaced with the
  live-route request assertion and failed-read witness.
- `web/src/app/strings.ts` — `detail.history.currentOnly` removed.
- `web/src/test/fakeApi.ts` — generated `SkillVersionEntry`; history route
  answers `403 skill_not_found` for an unknown id.
- `docs/design/ui-spec-2026-12-05.md` — the shifted `fakeApi.ts` line anchor.
- `tests/test_chinese_totals_pin.py`, `tests/cjk_run_classes.json` — the
  re-measured Han pins.
- `docs/acceptance/skills-version-history-frontend-2026-12-15.md` — dated
  pointer that the route is live and the fallback removed.
- `docs/plans/skill-curation-runbook-2026-12-14.md` — O5 rows note the route
  is live and the fallback is gone.

## 4. What remains unverified

- **No packaged or browser window was opened.** The live-route behaviour is
  asserted by component witnesses against the fake at the fetch boundary; the
  section has not been inspected in the Electron window or against a running
  FastAPI service in this card.
- **The fake is not the live service.** Organization scoping and the
  role-only `distilled_by_role` read are served and witnessed on the backend
  (`tests/test_skill_library_api.py`); the frontend fake mirrors the refusal
  shape but does not re-test session scoping.
- **CI was not run before this record was written.** The local run is the
  evidence above; the pull request's runner result is recorded in the PR.

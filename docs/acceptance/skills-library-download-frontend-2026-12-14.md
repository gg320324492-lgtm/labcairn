# The Skills download route, in the route table

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14 with the command quoted beside it.
**Tree:** branch `claude/bold-dirac-bb0c31`, a worktree over `3ae0bb7f`
(`origin/main`). This record is committed with the work it describes.
**Status:** measured, local evidence only at the time of writing. No push, no
pull request and no CI run when this record was written; the delivery runs
that follow it are recorded in the pull request.

## 1. What this card closes

The backend half landed on `main` as PR #297 (`b994bacb`): the service now
declares `GET /skills/{skill_id}/download` with the `SkillDownload` response
model, and `web/src/api/generated.ts` carries `SkillDownload`
(`format`, `exported_at`, `skill`). The frontend had implemented the download
against a contract the service did not yet serve: `web/src/skills/download.ts`
built the path by hand and said in prose that the route would move into
`api/paths.ts` once the backend card landed.

This card moves it. There is no backend change and no Python under `src/`;
the work is `web/src` only, plus one repaired ui-spec anchor.

## 2. What changed

| File | Change |
|------|--------|
| `web/src/api/paths.ts` | `API_PATHS.skillDownload` (`/skills/{skill_id}/download`) beside `skillDetail` and `skillArchive`; `skillDownloadPath(skillId)` beside `skillDetailPath` |
| `web/src/skills/download.ts` | the hand-built path and the hand-written `SkillDownload` interface are gone; the prose that said the service had no route is gone; the module keeps the file name and the save, and points at `generated.ts` for the document's type |
| `web/src/skills/api.ts` | `downloadSkill` addresses the route through `skillDownloadPath` from `api/paths.ts` |
| `web/src/test/fakeApi.ts` | the fake body is typed by the generated `SkillDownload`, not by a page-local copy |
| `web/src/skills/SkillsLibrary.test.tsx` | the download test finds its request by the route table's exact path, not by a `endsWith('/download')` suffix |
| `web/src/skills/SkillSheet.tsx` | the docstring names the two modules that now hold the route and the file name |
| `docs/design/ui-spec-2026-12-05.md` | the `REVIEW_SUGGESTION_WINDOW_MINUTES` anchor repaired from `api/paths.ts:580` to `:587`, which is where the same line now sits |

`paths.test.ts` needed no edit: it enumerates `Object.values(API_PATHS)`, so
the new entry is held against the service's own route table automatically.

## 3. What was measured

| Command | Result |
|---------|--------|
| `pnpm --dir web test` | 67 files, 722 tests passed |
| `pnpm --dir web typecheck` | clean |
| `pnpm --dir web lint` | 0 errors, 12 warnings (the tree's pre-existing fast-refresh warnings) |
| `pnpm --dir web format:check` | clean |
| `pnpm --dir web build` | built; `third-party-notices: THIRD-PARTY-NOTICES is in order` |
| `pytest tests/test_chinese_totals_pin.py tests/test_status_consistency.py tests/test_no_reference_leakage.py` | 1036 passed |

The three Python files are the ones that watch the surfaces this card
touches: the Han accounting (no Chinese string changed), the ui-spec anchors
(one line number repaired), and the reference-leakage rules. No Python file
under `src/` or `tests/` changed, so the CI shard-cost anchor is untouched.

### The witness, and its mutation

`paths.test.ts` is the witness that the route table and the service cannot
drift apart. Checked by a mutation that makes the path one the service does
not declare:

| Mutation | Result |
|----------|--------|
| `API_PATHS.skillDownload` changed to `/skills/{skill_id}/downloads` | `paths.test.ts` failed with *"the workbench asks for paths the service does not declare: /skills/{param}/downloads"*; the tree was restored and re-run clean |

The download test's own witness is the exact-path lookup: a client that went
somewhere else would leave no matching request, and the test would fail on
the missing one rather than passing on a suffix.

## 4. What was not verified

- **No browser run.** The route and the saving code are the ones the earlier
  fake-backed tests already exercised; the button's visible behaviour is
  unchanged. No screenshot or real-service browser pass was taken in this
  card.
- **No CI run yet.** The numbers above are this machine's. The delivery run
  that follows is recorded in the pull request.
- **The generated type is `format: string`, not the literal.** `generated.ts`
  mirrors the service's `str` field; `SKILL_DOWNLOAD_FORMAT` remains the
  client's spelling of the marker. The service's own witness for the literal
  is in the backend card's tests, not here.

## 5. Where this lives

- the backend card: `docs/acceptance/skills-library-download-backend-2026-12-14.md`
- the frontend contract: `docs/acceptance/skills-library-download-2026-12-13.md`
- the route table: `web/src/api/paths.ts`
- the drift check: `web/src/api/paths.test.ts`

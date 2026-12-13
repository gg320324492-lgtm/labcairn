# The Skills library without user-facing distillation, and the download

**Date:** 2026-12-13.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-13 with the command quoted beside it.
**Tree:** branch `claude/peaceful-chaplygin-7d475c`, a worktree over
`0dec389b`. This record is committed with the work it describes.
**Status:** measured, local evidence only at the time of writing. No push, no
pull request and no CI run when this record was written; the delivery run
that follows it is recorded in the pull request.

## 1. The decision this card implements

The owner decided on 2026-12-13 that **user-facing distillation is closed
for the initial trial**. The product is still a design under a small trial,
and reopening self-service distillation is a future decision for when the
trial expands. Until then the Skills are curated by the operator and served
from the server — the operator-side distillation capability remains the
intended path — and a member's part is to (a) pick a Skill in the library,
(b) pick one while revising a paper, and (c) download a Skill the server
provides. The mentor-consent rule the owner recorded the same day governs
that operator-side workflow on the service, not a control in the app. The
consent-gate frontend (PR #293) was withdrawn unmerged and nothing here
builds on it. The owner-decision record is amended with a dated note in
place.

## 2. What was removed

The work is in `web/src` only. There is no backend change: the service keeps
`POST /skills` for the operator's curation, and `generated.ts` keeps the
types it generates.

| Surface | File | What changed |
|---------|------|--------------|
| the distil dialog | `skills/DistilDialog.tsx` | deleted — papers, role pseudonym, submit and its refusals |
| the sidebar's `+` | `skills/SkillsSidebar.tsx` | removed; the group is read-only and the empty shelf says the operator feeds it |
| the frame | `app/Workbench.tsx` | no longer draws the dialog |
| the provider | `skills/SkillsProvider.tsx`, `skills/SkillsContext.ts` | the dialog's state, `openDialog`/`closeDialog` and `distil` are gone; the paper-project read stays because the rail and the composer draw it |
| the client | `skills/api.ts` | `distilSkill` is gone |
| the words | `app/strings.ts`, `skills/copy.ts` | 16 `distil.*` keys, `sidebar.add`, the role-word list and the example pseudonym are gone; the scope labels no longer say the member distilled |
| the stylesheet | `styles/views/skills.css` | the dialog's rules are gone; the design-system guard named each orphan class |

The library selection is untouched: the sidebar rows, the detail sheet, the
upload card's picker, the composer's chip and the review desk's chip all
still select through `PUT /review/round/skill`, and the organization-shared
scope from PR #292 still groups and attributes every row.

## 3. What was added: the download

The detail sheet's footer now carries **Download** on an active skill. The
service has no download route yet, so the page is built against a documented
contract: `web/src/skills/download.ts` names the route, the file's format,
the header and the fallbacks, and the button saves the service's own bytes
under the service's own name. An archived skill keeps the design's rule that
it has no footer action.

**The backend card must provide:**

- `GET /skills/{skill_id}/download`, read through the signed-in session and
  scoped to its organization, like every other Skills route.
- `200` with `Content-Type: application/json; charset=utf-8` and
  `Content-Disposition: attachment; filename="<role>-v<version>.skill.json"`.
- The body is one JSON document with `format` (literal `labcairn.skill/1`),
  `exported_at` (ISO 8601, UTC) and `skill` — exactly the `SkillDetail` shape
  `GET /skills/{skill_id}` serves, including the author fields `scope.ts`
  names once that contract is wired.
- Refusals in the API's `{reason, message}` shape: `session_missing`,
  `session_invalid` or `session_required` without a usable session, and
  `skill_not_found` for an id the organization does not hold.

Until that route lands, a real service answers the button with a 404 and the
sheet quotes the service's sentence. That is why the route is **not** in
`api/paths.ts`: `paths.test.ts` holds `API_PATHS` against the service's own
route table, and the path would be a drift the test should report. It moves
into `paths.ts` with the backend card.

## 4. What was measured

| Command (in `web/`) | Result |
|---------------------|--------|
| `pnpm test` | 67 files, **722 tests passed** (was 722: the dialog's 4 tests were replaced by the download's 3 and the empty shelf's stronger witness) |
| `pnpm typecheck` | clean |
| `pnpm lint` | clean; only the tree's pre-existing `react-refresh` warnings |
| `pnpm format:check` | clean |
| `pnpm build` | clean; the pre-existing chunk-size advisories only |

The Python guards were run against this worktree with
`PYTHONPATH=<worktree>/src` and the shared worktree venv:
`tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py`,
`tests/test_status_consistency.py` and `tests/test_ci_shard_coverage.py` —
**1081 passed, 1 failed**. The failure is
`test_no_reference_leakage.py::test_wheel_installs_clean_and_imports`, and it
is the documented PYTHONPATH shadow (the editable source tree wins over the
wheel); it is not about this card's property.

**The Han accounting moved and was re-pinned.** `web/src/app/strings.ts`
went from **7856 to 7704** Han characters (`python scripts/cjk_ceilings.py
--totals`), and `tests/cjk_run_classes.json` was re-pinned run by run: the
removed dialog's runs are gone, the changed scope labels are
`product-vocabulary`, and no new run needed another class. `fakeApi.ts`
stayed at 6. The re-pin was done in place, keeping line endings and order.

**The ui-spec's code anchors moved and were repaired by the lines the test
named:** `web/src/app/Workbench.tsx:465 → 464`, `Workbench.tsx:516 → 514`
and `web/src/test/fakeApi.ts:2547 → 2561` in
`docs/design/ui-spec-2026-12-05.md`.

**The mutation checks.** Each mutation was applied, the named witness ran
red, and the mutation was reverted:

| Mutation | Witness that went red |
|----------|----------------------|
| a `+` control is drawn again in the sidebar | state 4, *offers no way to make one* |
| the download reads the bytes and drops them | state 3, *saves the service's bytes…* |
| the fallback file name is the empty string | state 3, *falls back…* |
| a refused answer settles as a success | state 3, *quotes the service's refusal…* |

The full suite was run after the last revert: 722 passed.

## 5. What was not verified

- **No browser screenshot.** The page was measured through jsdom at the
  fetch boundary, not in a real browser; the download's anchor click is
  captured by the test, not by a browser's download shelf.
- **No real service route.** The backend has no download route, so the
  contract in §3 is a design the page is tested against and not an answer a
  runner has served.
- **No CI run.** The local suite is the evidence until the pull request's
  run reports; the delivery run and the witness ledger are recorded there.
- **The docs' history is not rewritten.** `docs/design/skills-library-2026-12-10.md`
  keeps the original design and marks the distil surfaces closed for the
  initial trial in place, so a reader can see what changed and what a later
  trial decision could reopen; `docs/design/home-workbench-2026-12-13.md`
  was read and names no distillation surface, so it was not edited.

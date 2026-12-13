# The distillation consent gate, frontend half — acceptance record, 2026-12-13

**Worktree:** `E:\LabCairn\.claude\worktrees\sleepy-villani-528e18`, branch
`claude/sleepy-villani-528e18`. **Base:** `aee1e745` on `main`. No backend
under `src/`, no route, no migration and no CI file changed; the change is
the web package, three witness tables, one design anchor, and this record.

**The decision this implements.** `docs/acceptance/owner-decisions-2026-12-13.md`
(the Skills library, second bullet) and the plan's §4 Q8
(`docs/plans/PHASE_5-hosted-platform-and-skills.md`): *distilling a mentor's
style requires the mentor's consent, recorded before the style is distilled;
the material and consent rules apply unchanged.* The owner's rule that
frontend and backend tasks are split with the frontend first puts this card
on the screen; the backend card wires the routes this record names.

## What the page now does

- **The distil dialog draws the consent first, above the papers.** Its
  heading is 「导师的同意」 with one sentence on what a consent is. Three
  states are drawn: the record (role label, scope, day, who recorded it, in
  the ok role), a shut gate saying which fact is missing — no record, or a
  record that does not cover every checked paper — and a read that failed,
  quoted in the service's words.
- **The submit button is still there to press, and a press without a consent
  sends nothing.** It opens the form that records one and puts the caret in
  its first field. That is the dialog's existing rule for a press with
  nothing to send, applied to the new gate: the page says what is missing by
  going to it, not by greying the button out.
- **The consent form asks four facts and nothing about the person:** the
  mentor's role pseudonym (placeholder 「例如 mentor-lab」, the pseudonym
  rule under it), the day (`YYYY-MM-DD`, today's day filled in), the scope
  (one radio, 「用于提炼修订风格」 → `style_distillation`), and who records
  it — the signed-in account's display name, drawn as 「登记人：…」 and
  answered by the service, not asked.
- **A person's name is refused on the page, and the service refuses it
  again.** The label is held to the distillation's own rule — one of
  `advisor`, `reviewer`, `mentor`, `editor`, `chair`, `coauthor`, `lab`,
  `panel`, `journal`, then lowercase segments joined by hyphens — so `Lin`
  turns the hint red with 「这看起来像人名，不像角色代号…」 and nothing is
  sent. A day that is not a day is refused the same way. A refusal the
  service sends back is quoted and the form stays open with the reader's
  answers.
- **The detail sheet draws the consent a style was distilled under:**
  「导师 mentor-lab 于 2026-11-27 同意用于提炼修订风格。」, the scope, the
  recorder and the record's id; a skill with no record says 「这个风格没有
  登记导师的同意。」. The archived fixture carries no record, so both states
  are drawn by the tree's own fixtures.
- **Labels carry roles; the only name drawn is the recorder's.** The mentor
  is named by the role pseudonym throughout. The account display name is a
  fact about the person who pressed the button, and it is the service's own
  answer.
- **The checked papers are held by the frame now, not by the dialog.** The
  consent is read for the checked set (a paper taken out of the distillation
  is a paper no consent has to cover, and a paper put back is one that does),
  so what the reader unchecked had to move above the dialog. The frame keeps
  it per opening of the dialog, so a new opening still starts afresh — the
  dialog's old rule, held by the new owner.

## The contract the backend card must provide

Named in the frontend, used by the fixtures and the fake, and not a route
the service declares today:

| piece | shape |
| --- | --- |
| `ConsentRecord` (`web/src/skills/consent.ts`) | `record_id: string`, `role_label: string`, `scope: string`, `date: string` (`YYYY-MM-DD`), `recorded_by: string` |
| `POST /skills/consents` | body `{role_label, scope, date, project_ids[]}` → `201` with `ConsentRecord` |
| `GET /skills/consents?project_ids=a,b` | `{record: ConsentRecord, project_ids: string[]}` — the record and the papers it covers — or `null` when none covers them |
| `SkillDetail.consent` | the `ConsentRecord` a skill was distilled under, or absent |
| `POST /skills` | body gains `record_id`; a body that names none, or a record that does not cover every `project_id`, is refused with `skill_consent_required` |
| refusal reasons the page branches on | `skill_consent_required`, `consent_role_not_a_role`, `consent_date_not_a_day` |
| scope vocabulary | `style_distillation` (the only one today) |

**Why the paths are not in `web/src/api/paths.ts`.** `API_PATHS` is the list
the drift check (`web/src/api/paths.test.ts`) holds against the service's own
route table; naming a route the service does not declare would redden it.
The consent path lives in `consent.ts` (`CONSENTS_PATH`) until the backend
card lands it, and moves to `paths.ts` then.

**What is not in `web/src/api/generated.ts`, and why.** That file is
generated from the OpenAPI document and a test holds it byte-for-byte
(`tests/test_api.py`). The consent shapes are the frontend's contract for the
backend card; they become generated types when the backend card's models
land, and the fixtures here are the shape those types must produce.

## What was measured

Local, on this machine, in this worktree's own `uv sync` venv and its own
`web/node_modules`:

| check | result |
| --- | --- |
| `pnpm --dir web test` (`vitest run`) | 67 files, **730 passed** |
| `pnpm --dir web typecheck` (`tsc -b --force`) | clean |
| `pnpm --dir web lint` (`eslint .`) | **0 errors** (warnings only, the tree's standing fast-refresh kind) |
| `pnpm --dir web format:check` (`prettier --check .`) | clean |
| `pnpm --dir web build` | built; `third-party-notices` in order |
| `tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py`, `tests/test_chinese_run_classes.py` | **128 passed** |
| `tests/test_status_consistency.py`, `tests/test_declared_workflow_is_executed.py`, `tests/test_threat_model.py`, `tests/test_external_path_references.py`, `tests/test_scaffolding.py` | **979 passed** |
| `tests/test_ci_shard_coverage.py`, `tests/test_api.py` | 162 passed, 1 skipped (POSIX bits) |

## The witnesses, and the mutations that break them

The gate is held by one describe in `web/src/skills/SkillsLibrary.test.tsx`
(state 10) and by `web/src/skills/consent.test.ts` for the rules underneath
it. Each mutation was applied in place and reverted; each turned witnesses
red:

| mutation | witnesses red |
| --- | --- |
| the dialog stops checking the gate (`if (gate !== 'open')` → `if (false)`) | 1 |
| a partial record opens the gate (`every` → `some` in `coversAll`) | 3 |
| the page stops checking the label (`consentProblem` drops its role check) | 2 |
| the distillation names no record (`record_id: ''`) | 3 |
| the detail sheet does not draw the consent | 1 |

The state-3 tests that send a distillation now seed a record in the fake's
store, so they still hold what they held — and the body they assert now
carries `record_id`, which is the gate made visible in the request.

## What was not verified

- **Against a real backend.** There is no consent route to walk; the fake
  answers the contract above. The page's read and write paths are exercised
  through `fetch`, but no service has answered them.
- **In a browser.** The change is verified by the test suite, the type
  checker and the build; no screenshot of the new dialog states was taken.
- **The refusal vocabulary in the backend.** The three reasons above are the
  frontend's proposal; the backend card's own refusal table decides their
  final names and wording, and `tests/test_consent_refusal_vocabulary.py`
  is where the service's consent refusals already live.
- **CI.** The local run is the evidence until a runner says otherwise.

## The witness tables this moved

- `tests/test_chinese_totals_pin.py`: `web/src/app/strings.ts` carries the
  consent copy now; its total was re-measured with
  `scripts/cjk_ceilings.py --totals`, not carried forward.
- `tests/cjk_run_classes.json`: the 50 new runs in `strings.ts` are
  classified `product-vocabulary`, the file's own class, from the re-run of
  `--classify`; the diff is insertions only.
- The longest-run table did not move.
- `docs/design/ui-spec-2026-12-05.md` cited `web/src/test/fakeApi.ts:2483`;
  the fake's new route moved that line to **2515**, and the anchor now names
  it. `tests/test_status_consistency.py` is what found it.

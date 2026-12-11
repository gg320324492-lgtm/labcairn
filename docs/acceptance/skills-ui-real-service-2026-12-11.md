# The Skills library against a running service, walked in the real page

**Date:** 2026-12-11.
**Type:** a dated acceptance record. Every number and every quoted answer
below was measured on this machine on 2026-12-11 with the command named
beside it.
**Tree:** branch `claude/agitated-allen-ba348b`, a worktree over `11e8328c`.
The records and the screenshots in this file are the only changes this
session makes to the tree.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request.

## 1. What this closes

The Skills UI merge (PR #268) drew its nine states from a fixture. The
Skills routes had never been exercised against a running service, and the
screenshots in `skills-ui-2026-12-11.md` were rendered from that fixture.
This record exercises the routes over HTTP against a real service, and
drives the real page — the built bundle served by that same service — with
a headless browser, capturing each state as a screenshot.

The page's reader-facing copy is Chinese; this record describes it in
English and does not reproduce the strings, so the file holds no Han
character.

## 2. The scratch workspace

The service was started against a **scratch workspace**, not the live pilot
store. The workspace was made and migrated by the product's own command:

```
.venv/Scripts/labcairn.exe -w E:/labcairn-local/tmp/skills-e2e/ws init
# exit 0; schema 0041
```

A seed script (`E:/labcairn-local/tmp/skills-e2e/seed.py`, outside the
repository) wrote the rows through the product's own application layer, the
same calls the integration tests use:

- a task with two manuscript versions and a version edge, built by
  `tests/feedback_chain_fixtures.build_chain`;
- the advisor's six tracked changes and the student's one, recorded as
  revision events, with the roster that says whose they are;
- two comments, recorded as feedback; one response marked `addressed`; one
  review decision marked `rejected`;
- an active `store_read` grant (`grant-skill-1`) named by the project's
  `consent_ref`;
- an organization (`org_9e5d6bfb5d0a03cc211986b2`) and its owner account
  (`owner@example.com`), created through `AccountsService`;
- one skill distilled through `application.skill_library.distil_skill`,
  named `advisor-2`, version 1.

The seed script printed (exit 0):

```
ACCOUNT owner@example.com a sentence of twelve
ORGANIZATION org_9e5d6bfb5d0a03cc211986b2
PROJECT proj-1
SKILL 01a263d1-9f08-739c-97d6-e465fe1d922f 1 advisor-2
```

The live pilot store at `E:/labcairn-local/pilot-ws/labcairn.db` was not
opened for writing.

## 3. The service and the page

`web` was built first (`pnpm build`, exit 0), then the service was started
with the built bundle as its static directory, so the page and the API share
one origin and no development proxy sits between them:

```
.venv/Scripts/labcairn.exe -w E:/labcairn-local/tmp/skills-e2e/ws serve \
  --task 01a263d1-9dfa-718e-8a44-b7fc1b1f0e83 \
  --host 127.0.0.1 --port 8100 \
  --static-dir E:/LabCairn/.claude/worktrees/agitated-allen-ba348b/web/dist
```

The service's own report named the origin `http://127.0.0.1:8100`, the
token file under the scratch workspace, and the workbench directory. The
page was driven in headless Google Chrome 159.0.8154.58 through its
DevTools protocol; screenshots were captured with `Page.captureScreenshot`
at 1440x900. The sign-in in the page was the page's own form: the address
and password were typed into its inputs and its sign-in button pressed.

## 4. The routes, and what each answered

Every row is a real HTTP exchange against the service above. The bodies were
recorded to `E:/labcairn-local/tmp/skills-e2e/responses.json` by
`E:/labcairn-local/tmp/skills-e2e/walk.py` (exit 0). The session was the
account session cookie (`labcairn_session`) plus the service token in
`Authorization`, which is exactly the pair the page's account client sends.

| # | Route | Request | Answer |
|---|-------|---------|--------|
| 1 | `POST /accounts/signin` | the seeded address and password | **200**; the account view for `acct_f687bd0a3bc910ee4e410516`, organization `org_9e5d6bfb5d0a03cc211986b2`, and a session id |
| 2 | `GET /skills` | the session | **200**, a list of two rows: `advisor-2` v1 active, `advisor-3` v2 archived (the second was distilled and archived during the walk) |
| 3 | `GET /skills/{skill_id}` | `01a263d1-9f08-739c-97d6-e465fe1d922f` | **200**; the counts (`edit_kinds` insert 3 / delete 3 / move 0, `phrasing_moves` compress 1 / expand 1 / reword 1, one rejected verdict and one addressed response), four provenance rows, and five prompt lines beginning `Selected revision style: advisor-2 (version 1)` |
| 4 | `GET /projects/cards` | the session | **200**, one paper card for `proj-1` with `consent_ref` `grant-skill-1`, title `manuscript-2.docx`, one opinion, one undecided |
| 5 | `GET /review/rounds` | the session | **200**, two rounds for `proj-1`: `ver-2` and `ver-1` |
| 6 | `POST /skills` | `{"display_name": "advisor-3", "project_ids": ["proj-1"]}` | **201**, `advisor-3` version 1 |
| 7 | `GET /review/round` | the session | **200**, `proj-1` / `ver-2`, `skill_id` null before the selection |
| 8 | `PUT /review/round/skill` | `advisor-2` on `proj-1` / `ver-2` | **200**, the selection row naming the skill, the organization and the account |
| 9 | `PUT /review/round/skill` | `advisor-3` on the same round | **200**, the replacement selection |
| 10 | `DELETE /review/round/skill?project_id=proj-1&version_id=ver-2` | the session | **204**, the selection cleared |
| 11 | `POST /skills/{skill_id}/archive` | the `advisor-3` row from step 6 | **200**, `status` `archived`, `archived_at` set, the record and provenance kept |
| 12 | `GET /skills` | after the archive | **200**, `advisor-2` v1 active and `advisor-3` v2 archived |
| 13 | `GET /skills` | no account session | **401** `{"reason": "session_missing", "detail": "no account session was presented"}` |

The one route the page uses that this walk did not exercise is
`POST /skills` from the dialog's own submit button: the dialog was opened
and photographed (state 09), but not submitted from within it, because the
distillation of a third skill would have added a row the walk did not need.
The route itself was exercised (step 6) with the same body the dialog
builds. The conversation routes in `skills/api.ts` (the conversation list
and their messages) were not exercised: they belong to the hosted
conversation line and need a configured model provider, and this walk's
purpose is the library.

## 5. The states, as the page drew them

The screenshots are outside the repository, in
`E:/labcairn-local/acceptance-shots-20261211/real-service/`.
Each one was taken after the page had settled; the click that produced it
is named with it.

| file | state | what the page showed |
|------|-------|----------------------|
| `01-signed-out.png` | the accounts gate | the sign-in sheet with the two inputs, the stay-signed-in box and the sign-in button, drawn before any session existed |
| `02-home-skills-list.png` | the library list | the home rail's styles group: `advisor-2` (1 paper, 6 tracked changes) and `advisor-3` carrying the archived tag; the composer's style chip reads the selected style `advisor-2` |
| `03-skill-detail-sheet.png` | the detail sheet | `advisor-2` v1, the active badge, one round used; six stat tiles; the three closed-vocabulary panels with bars; four provenance chips; five prompt lines; the footer's archive action and the use-for-this-round action |
| `05-import-style-card.png` | the import screen's choice | the style question for this round, with `advisor-2` selected and the not-now row beside it |
| `06-review-desk-chip.png` | the review desk | the top bar's style chip naming `advisor-2`, the opinion column and the manuscript column |
| `09-distil-dialog.png` | the distil dialog | the distil sheet, the paper row `manuscript-2.docx` (ver-2, one opinion), the role field reading `advisor-2`, and the cancel and distil buttons |
| `10-composer-popover.png` | the composer's popover | the style question for this round, the active `advisor-4` row selected, the not-now row, and the note naming the round |
| `08-archive-confirmation.png` | the archive | `advisor-2` v1 carrying the archived tag, the notice that an archived style can no longer be selected, the prompt block replaced by the archived note, and the footer reduced to the archived notice |

State 08 was produced by pressing the archive action in the sheet, after
state 07's popover had been put away by navigating home again. The archive is
therefore also exercised from the page, not only from the walk script.

## 6. What could not be exercised, and why

- **The distil dialog's submit**, as noted above: the route was exercised
  with the dialog's own body, but the button was not pressed in the page.
- **The desk's and the composer's chip after an archive**: the two chips
  read the round's selection, which the walk cleared before the archive.
  The popover's not-now row is the same state the clear leaves.
- **The packaged app's Skills surfaces**: they are walked in
  `packaged-ui-2026-12-11.md`, which is the second half of this task.
- **A model-backed conversation**: no provider is configured in this
  scratch workspace, so the composer's send action would refuse rather than
  answer.

## 7. Commands, with exit statuses

```
uv sync                                                        exit 0
pnpm install --frozen-lockfile --prefer-offline (web/)         exit 0
.venv/Scripts/labcairn.exe -w <ws> init                        exit 0
.venv/Scripts/python.exe seed.py <ws>                          exit 0
pnpm build (web/)                                              exit 0
.venv/Scripts/labcairn.exe -w <ws> serve --task ... --port 8100  (ran until stopped)
.venv/Scripts/python.exe walk.py                               exit 0
.venv/Scripts/python.exe shots.py                              exit 0
.venv/Scripts/python.exe shots2.py                             exit 0
```

Not run: no test suite, no CI, no push, no pull request. The worktree's
branch is committed and reported; nothing was merged.

# Authenticated browser re-walk on hosted release bcdd9f60

**Date:** 2026-12-29 (observations 21:36-21:54 CST).
**Type:** a dated acceptance record. It covers the authenticated browser walk
left open by the 2026-12-29 hosted deployment record and the read-only items
§6 of `docs/audit/unified-improvement-plan-2026-12-27.md` left uncovered:
post-import parsing and batch generation, review-desk three-column
synchronization, state switching, blank areas, and return/reopen persistence.
**Site:** `https://labcairn.mnb-lab.cn`, release `bcdd9f60` (the release the
2026-12-29 deployment record placed live), ECS `MNBS`.
**Organization:** one signed-in organization account (the account holder's
own organization; the account display name and destination are not reproduced
here).
**Method:** headless Edge over CDP at `1440 x 900`, direct connection with
`--no-proxy-server`, a fresh browser profile, and sign-in through the page's
own form so the browser held the `HttpOnly` session cookie. Credentials were
read by the probe from the existing file outside the repository and are not
printed, stored or quoted here. Raw observations (counts, hashes, ids and DOM
state) live outside the repository; no manuscript or opinion prose is
reproduced in this record or in that raw file. No external path is named in
this record.
**Status:** read-only after sign-in. The only non-GET request in the whole walk
was the sign-in `POST /accounts/signin` (`200`). No upload, verdict,
suggestion run, apply, approval, account change or sign-out was exercised.

## 1. Result in one line

**Sign-in and the home workbench render on `bcdd9f60` with no `401` after
sign-in and no sample-data banner; the synthetic import and its clean title
are visible in the UI; the review desk's three columns stay in step in both
directions; state switching and reload/reopen persistence hold.** The
imported synthetic round renders its four paragraphs and its empty-opinion
state; it reports zero comments and zero opinions, so batch generation has
nothing to process and was not run.

## 2. Method boundary that kept the walk read-only

On the hosted release `GET /health` answers `200` with `status: ok`,
`port: 8100` and an **empty `task_id`**. The workspace `pilot` names
`01a212be-ddd1-7c9a-aaad-c1db083b8bc1` as its `current_task_id`, so clicking a
home project card would send `POST /task/select` (a service write). To keep
this walk read-only, the pilot round was addressed by writing the page's own
browser-local `labcairn.entered-round` entry and reloading `#/review`; the
synthetic round was entered through the import screen's own "open review"
button, which only sets that same browser-local entry and navigates. No card
click and no task-switcher selection was performed. This means the card-click
task-binding path itself is **not verified** in this walk.

## 3. Sign-in, home and title readings

The signed-out page rendered the sign-in form (3 inputs; account and password
fields present; 5 buttons). It made one expected `GET /accounts/me` `401`
before sign-in and one `/favicon.ico` `404`.

After sign-in the page was at the root `/` (empty hash, which the router
treats as home) and drew **11 project cards** in the one workspace `pilot`
(`project_count: 11`). The walk observed 104 responses in
total: 100 `200`, 3 `404` (all `/favicon.ico`) and 1 `401` (the signed-out
`/accounts/me`). **Zero `401` responses and zero failed requests other than
`/favicon.ico` occurred after sign-in.** No uncaught JavaScript exception
occurred; the only console errors were the three favicon `404`s and the
signed-out `401`.

The sample-data flags were false on every screen: no sample-data banner, no
`proj-lc-p4-cap`, no `ver-baseline-04`.

| Reading | Value |
|---|---:|
| Home project cards | 11 |
| Cards whose title starts with `#` | 0 |
| Synthetic card `proj-b8e8cf3dfa4f2620` title length | 15 characters |
| Synthetic card title UTF-8 SHA-256 | `472a20a46fd51f24314c7d0a24cf356f2d12ca4d069d1243a0bca1c4a3feada6` |
| Synthetic card `title_source` | `content_first_paragraph` |
| Tasks listed by `GET /tasks` | 3 |
| Existing pilot task `01a212be-ddd1-7c9a-aaad-c1db083b8bc1` display title SHA-256 | `adf5cea14e74e3b3eafb8f0516270756729ae540e48124ae9a7e29b3eb09ffc3` (29 characters, unchanged from the 2026-12-29 deployment record) |
| Existing pilot task bound sources | 197 |
| Synthetic task `01a2c18c-c31f-75fe-adf0-4da7f1ecf121` display title SHA-256 | `472a20a46fd51f24314c7d0a24cf356f2d12ca4d069d1243a0bca1c4a3feada6` (15 characters) |
| Synthetic task `display_title_source` | `content_first_paragraph` |
| Synthetic task bound sources | 198 |
| Synthetic task raw title length | 23 characters (`LabCairn-synthetic-test`) |

The top-bar manuscript switcher listed all three tasks plus the all-manuscripts
command. Their display-title lengths were 119, 29 and 15 characters; the
hashes matched `08326a71...`, `adf5cea14e74...` and `472a20a4...`
respectively. None of the listed names starts with `#`. The synthetic title
hash matches the clean 15-character title recorded for the 2026-12-29 import,
and the existing pilot task's display title hash matches the pre-import value.

## 4. Import screen and the imported synthetic round

The `#/import` screen was opened read-only. `GET /imports/context` answered
`200` with `workspace_ready: true` and `remedy: null`; `GET /imports` answered
`200` with one import. The page drew the job panel in the succeeded state with
all **8 job steps** in the succeeded class, one "open review" button, a file
input and a choose button, zero selected files, zero refusal notices and the
browser continue section. No file was chosen or uploaded.

| Import job reading | Value |
|---|---|
| `import_id` | `imp-b8e8cf3dfa4f2620` |
| State | `succeeded` |
| Project / version | `proj-b8e8cf3dfa4f2620` / `ver-b8e8cf3dfa4f2620` |
| Task / source | `01a2c18c-c31f-75fe-adf0-4da7f1ecf121` / `src-7e6f7d1ffa2f6a7c` |
| Project name | `LabCairn-synthetic-test` (23 characters) |
| Comment count / opinion count | 0 / 0 |
| `round_created_at` | `2026-12-29T11:25:57.403483+00:00` |
| Job steps | 8, all `import__job-step--succeeded` |

Pressing the job panel's own "open review" button navigated to `#/review` and
addressed the synthetic round directly. The page fetched `/review/round`,
`/review/manuscript`, `/review/opinions` and `/review/assertions` for
`proj-b8e8cf3dfa4f2620` / `ver-b8e8cf3dfa4f2620`; all four answered `200`.

| Synthetic review desk reading | Value |
|---|---:|
| Live-data note names the synthetic round | yes |
| Columns rendered | 3 |
| Paragraph blocks | 4 |
| Table blocks | 0 |
| Opinion buttons | 0 |
| Empty-opinion state | present |
| Suggestion panel | absent |
| Verdict controls | 4, all disabled |
| Pane scroll height / client height | 334 / 334 |
| Sample-data banner | absent |

**What this verifies and what it does not.** The import-to-review handoff is
reachable and the imported Markdown has four rendered paragraph blocks; the
empty-opinion state and disabled verdict controls are drawn rather than a
sample round. The import reports zero comments and zero opinions, so the
batch-generation/suggestion loop has no item to run; the model path was not
invoked (it would be a write and spend). That half remains **not verified**.

## 5. Review desk three-column synchronization

The pilot round `proj-pilot-2` / `ver-pilot2-yangci` was addressed read-only
through the remembered-round entry. The desk drew 25 opinion buttons, 95
paragraph blocks and 1 table in three columns at `1440 x 900`: left 298px,
manuscript 789px, decision 353px, each 844px tall; the manuscript pane was
362px tall with 9905px of scroll content. No sample-data flag was set.

| Action | Active opinion | Active paragraph | Decision title SHA-256 prefix | Comment SHA-256 prefix / length | Pane scrollTop |
|---|---:|---:|---|---|---:|
| Initial load | 1 | 12 | `369f62ad...` | `4e8b4b03...` / 3 | 1235 |
| Click opinion 2 (anchor paragraph 59) | 2 | 59 | `aa505d34...` | `d26e763e...` / 37 | 3022 |
| Scroll manuscript to opinion 1's block (paragraph 12) | 1 | 12 | `369f62ad...` | `4e8b4b03...` / 3 | 1235 |

The three columns stayed synchronized in both directions: selecting another
opinion changed the active row, the active paragraph and anchor mark, the
decision title and comment, and the manuscript scroll position; scrolling the
manuscript back to paragraph 12 changed the active opinion and the decision
pane back. Every state had exactly one active opinion and one active anchor
mark. No verdict or suggestion control was pressed.

## 6. State switching, layout and blank areas

| State switch | Observed |
|---|---|
| Home `#/` | 11 project cards; 1440px document width; no horizontal overflow |
| Import `#/import` | Job panel, 3 service steps, file chooser and continue section; 756px-wide section 1123px tall inside the 900px viewport |
| Synthetic review `#/review` | 3 columns, 4 paragraphs, empty-opinion state, disabled verdict controls |
| Pilot review `#/review` | 3 columns, 25 opinion rows, 95 paragraphs, 1 table |
| Column toggle | First toggle added `review-desk--left-hidden`: left column 0px, manuscript 1087px, pane scrollTop 1182 (content 9747px); second toggle restored `review-desk`, left 298px, manuscript 789px, scrollTop 1235 |
| Home via top-bar home button | `#/`; 11 cards; remembered pilot round still stored |
| Manuscripts `#/manuscripts` | 11 project cards under the top bar; top-bar spacer present; remembered pilot round still stored |
| Home again | `#/`; 11 cards |
| Reopen `#/review` | Pilot round still addressed: 25 opinions, 3 columns, active ordinal 1, paragraph 12, scrollTop 1235 |

**Blank area.** In the measured states no main panel was blank: the home drew
11 cards, the import screen drew its context, job and three service steps, the
synthetic desk drew four paragraphs plus the empty-opinion state, and the
pilot desk drew all three columns with content and scroll regions. Document
`scrollWidth` equalled the 1440px viewport (`scrollWidth == clientWidth ==
1440`) and no horizontal overflow appeared. The tall import section and the
9905px manuscript scroll are scroll regions rather than empty space.

## 7. Return and reopen persistence

The page stored the entered round in browser-local `labcairn.entered-round`.
After entering the synthetic round from the import screen, the stored value
named `proj-b8e8cf3dfa4f2620` / `ver-b8e8cf3dfa4f2620`. After seeding and
reloading the pilot round, it named `proj-pilot-2` / `ver-pilot2-yangci`.

Reloading `#/review` re-read the same pilot round directly
(`GET /review/round?project_id=proj-pilot-2&version_id=ver-pilot2-yangci` and
its opinions/manuscript/assertions reads all answered `200`), drew the same 25
opinions, 3 columns and initial selection (ordinal 1, paragraph 12,
scrollTop 1235), with zero `401` responses and no uncaught exceptions. The
way-home button returned to `#/` with 11 cards while keeping the remembered
pilot round; navigating to `#/manuscripts` and back to `#/` kept it; reopening
`#/review` returned to the same pilot round with the same initial selection.
"Reopen" here is a page reload and hash return in the same browser profile; a
new browser process or device was not exercised.

## 8. What is not verified

- **Browser file upload and a new import.** The import screen was observed
  read-only; no file was chosen, no upload was sent and no new import was
  created. The synthetic round observed is the one card A created on
  2026-12-29.
- **Batch generation / model suggestions.** The synthetic import has 0
  comments and 0 opinions, so the suggestion loop had no item; no model
  request, approval or spend was exercised.
- **Verdicts, apply, export and deliverable bytes.** No verdict button,
  suggestion run, apply, preview or delivery action was pressed; `#/apply`
  was not visited because it sends a preview POST.
- **Card-click task binding and task switching.** Hosted `/health.task_id` is
  empty and a card click would send `POST /task/select`; the pilot round was
  addressed through the remembered-round entry instead. The card-click
  binding and task switcher selection are therefore not verified.
- **Packaged Electron shell and other viewports.** The walk used headless
  Edge at `1440 x 900` only; no packaged shell, native dialog, narrow
  viewport or other browser was exercised.
- **No real material prose.** The pilot round rendered in the page to test
  the three columns, but only counts, hashes, ids and DOM measurements were
  recorded; no manuscript or opinion prose is reproduced here or in the raw
  observations.

## 9. Hand-off

The 2026-12-29 hosted release `bcdd9f60` passes this read-only authenticated
browser walk for sign-in, home rendering, clean synthetic card and task
titles, import-to-review handoff, empty synthetic round state, three-column
review synchronization, column and screen state switching, layout without
horizontal overflow, and reload/reopen persistence. The unverified items
above stay open for a later card that may perform writes or drive the
packaged shell.

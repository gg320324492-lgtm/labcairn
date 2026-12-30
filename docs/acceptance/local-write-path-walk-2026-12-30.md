# Local write-path walk: import to review, apply and export

**Date:** 2026-12-30.
**Type:** dated acceptance record for card F, the local write-path browser walk.
It records the two defects the walk found and the fixes that closed them, and
the final re-walk on the merged main.
**Base:** `origin/main` `190959e1` (`Fit the three review columns inside a
768px viewport (#385)`, which includes `7ae427b1`,
`Refresh the home cards after a successful import (#384)`), on branch
`docs/local-write-path-walk-2026-12-30`.
**Method:** a local loopback service serving the rebuilt `web/dist`; a
synthetic DOCX with three paragraphs and two anchored comments; a synthetic
local account seeded in memory; headless Edge over CDP at 1440 x 900 and
768 x 1024, with additional 700 x 900 and 1024 x 900 viewport checks; a fresh
browser profile. No hosted store, real material, credential value, external
network, provider model call or spend was used. No external path is named in
this record.

## 1. Result in one line

**The final walk on `190959e1` passes 32 steps and 145 checks with zero
failures.** The home draws the new project card after a successful UI import
without a page reload; the review desk's three columns fit a 768 x 1024
viewport with `scrollWidth == clientWidth == 768`; card-click task binding,
the task switcher, verdict persistence, preview, apply, six quality checks,
four byte-exact exports, narrow-column collapse and restore, and the desktop
1440 x 900 geometry all hold.

## 2. Defects found and fixed during the walk

### 2.1 Home cards did not refresh after a successful UI import - PR #384

The first walk found that after a successful import and a top-bar return to
the home, the new project card did not appear until a full page reload. The
service already had the card: after the import, `GET /projects/cards` and
`GET /workspaces/default/projects/cards` each returned one card, while the
home still showed zero cards and made no cards read on the return.

Root cause: `SkillsProvider` stayed mounted across the home/revision switch,
and its papers/workspaces effects depended on `[signedIn, papersCycle,
openWorkspace]`. Returning from `#/import` to `#/` left those dependencies
unchanged, and the successful import never advanced a read cycle.

Fix, merged as `7ae427b1` in PR #384: `SkillsProvider` takes an optional
`cycle` prop (default `0`) included in the papers/workspaces read
dependencies; `Workbench` passes `cycle={readCycle}` to both provider
branches and `onChanged={readAgain}` to `ImportView`; `ImportView` fires
`onChanged` after a successful import POST.

Witness: `web/src/app/importHomeRefresh.test.tsx` starts from an empty home,
performs a UI import, asserts `/projects/cards` and `/workspaces` are each
re-read once more after the 201 import response, then clicks the top-bar home
button and asserts the new card renders without a reload. Verified red (test
timeout) when the `onChanged` call was temporarily removed.

### 2.2 Review desk overflowed horizontally at 768 x 1024 - PR #385

The re-walk on `7ae427b1` found that the review desk's initial three-column
state overflowed inside the work area at 768 x 1024. The measured
`.workbench__area` and `.review-desk` `scrollWidth` was 824 against
`clientWidth` 768; the columns were left 208 (x 8-216), manuscript 320
(x 224-544), and decision 272 (x 552-824, 56px beyond the viewport). The
decision column was clipped and a horizontal scrollbar appeared.

Root cause: the narrow `@media (max-width: 70rem)` rule in
`web/src/styles/views/review-desk.css` used
`minmax(13rem, 1fr) minmax(20rem, 1.5fr) minmax(17rem, 1.1fr)`; its 800px
minimum track sum plus the gap and padding tokens exceeded 768px.

Fix, merged as `190959e1` in PR #385: the narrow tracks are now
`minmax(0, 1fr) minmax(0, 1.5fr) minmax(0, 1.25fr)`, keeping proportional
allocation and the existing gap and padding tokens. The desktop rule at wider
than 70rem is unchanged.

Witness: `web/src/app/reviewDeskStyles.test.ts` parses the narrow media
query, resolves the token values, computes the sum of the minimum track widths
plus horizontal gaps and padding, and asserts it is at most 768px and at most
700px; a control substitutes the old fixed minimums and asserts the computed
width exceeds 768px. Verified red when the fix was temporarily reverted:
3/3 tests failed, with the first assertion reporting `expected 832 to be less
than or equal to 768`.

## 3. Walk setup and initial state

The workspace was initialised fresh and held one seeded task,
`01a2c49c-bfbb-75df-b74c-a08a898d6d8d` (`Synthetic baseline task`), with
no project cards. `GET /health` bound the service to that task. The synthetic
DOCX was 2148 bytes with SHA-256
`b653eec5b5ff1bc419be71806250e47f23935e28b9a58a3cba76cce14921f7d6`.

| Initial reading | Value |
|---|---|
| Home project cards / empty state | 0 / 1 |
| Workspace | `default`, `project_count: 0`, `current_task_id: null` |
| Seeded task | `01a2c49c-bfbb-75df-b74c-a08a898d6d8d` |
| Service health task | same as the seeded task |
| Initial home document width | 1440 scrollWidth / 1440 clientWidth |

## 4. Import and home refresh

The import screen opened from the empty home; the synthetic DOCX was selected
through the file input and the project name was set to `Synthetic baseline
review` (25 characters, no leading hash). The upload posted `POST /imports`
and answered `201` with `state: succeeded`.

| Import reading | Value |
|---|---|
| Import / project / version | `imp-95a130fdcbe5dcf4` / `proj-95a130fdcbe5dcf4` / `ver-95a130fdcbe5dcf4` |
| New task / source | `01a2c49c-f59a-79d9-a4f6-3b019fdb7ab6` / `src-48782909471e6a55` |
| Source SHA-256 | `b653eec5b5ff1bc419be71806250e47f23935e28b9a58a3cba76cce14921f7d6` |
| Steps | 8, all succeeded |
| Comments / opinions | 2 / 2 |
| `round_created_at` | `2026-12-30T01:42:30.549890+00:00` |
| Job panel | succeeded state, 8 succeeded steps, open-review button present |

Returning to the home through the top-bar home button, without reloading, drew
one project card: title length 47, UTF-8 SHA-256
`a00c27886281891ae485e8be4975b33251775a9638b2f9768375b9695cca23fb`,
`starts_hash: false`, `title_source: content_first_paragraph`, with one open
button and one workspace. The workspace reported `project_count: 1` and
`current_task_id` equal to the imported task. The walk observed fresh
`GET /workspaces`, `GET /projects/cards` and
`GET /workspaces/default/projects/cards` `200` responses after the import;
no page reload occurred before the home card was read.

## 5. Review desk, suggestions and verdicts

Clicking the card's open button navigated to `#/review` and posted
`POST /task/select` with the imported task and `workspace_id: default`
(`200`); the response named the imported task, and `GET /health` and the
workspace `current_task_id` both followed it. The desk drew three columns,
three paragraphs, two opinion buttons, one active opinion and one active
anchor mark; the initial verdict buttons were disabled until suggestions
existed. The desk was not blank, reported no sample-data banner or sample
project/version, and had no horizontal overflow at 1440 x 900.

Both opinions were located with no suggestion or decision. Running the
suggestion loop posted `POST /review/suggest` and answered `201`:

| Suggestion run reading | Value |
|---|---|
| Run id | `01a2c49d-0fda-7b01-b2cb-9cf86a738eea` |
| Mode / model | `substitute` / `substitute-model` |
| Requests made / tokens estimated | 2 / 61 |
| Suggestions recorded / opinions skipped | 2 / 0 |
| Stopped reason | `null` |
| Requests | 2, both `answered`, one attempt each, `approval_spent: false` |

The desk showed the run record and the localized placeholder source label.
The two suggestions belonged to feedback `fb-4f8675f4be9d42bd` (old 59
characters, new 117) and `fb-e0ec61ab0163d758` (old 70, new 128); both
authors were `substitute-model`.

Accepting ordinal 2 posted `POST /review/decision` for
`fb-e0ec61ab0163d758` with `verdict: accepted`, `operator: user`,
`needs_evidence: false` (`200`, decided at
`2026-12-30T01:42:41.072510+00:00`); ordinal 1 still had no decision.
Rejecting ordinal 1 posted `POST /review/decision` for
`fb-4f8675f4be9d42bd` with `verdict: rejected` (`200`, decided at
`2026-12-30T01:42:44.599771+00:00`). The all-decided state showed the apply
button and hid the suggestion loop. A page reload restored both verdicts, the
two opinions and the all-decided state; the stored round in browser-local
storage named `proj-95a130fdcbe5dcf4` / `ver-95a130fdcbe5dcf4`.

## 6. Task switcher and card-click task binding

The task switcher listed two tasks plus the all-manuscripts command; none of
the displayed names started with a hash. The initial task appeared with length
23 and the imported task with length 47. Selecting the initial task posted
`POST /task/select` with task `01a2c49c-bfbb-75df-b74c-a08a898d6d8d` and
`workspace_id: null` (`200`); `GET /health` followed it and the switcher
button showed the initial title. Selecting the imported task posted
`POST /task/select` with task `01a2c49c-f59a-79d9-a4f6-3b019fdb7ab6`
(`200`); `GET /health` followed it and the switcher button showed the
imported display title. Returning to the review desk still showed both
verdicts.

## 7. Preview, apply, quality checks and exports

The apply screen opened from the review desk's done button. `POST
/review/preview` answered `200` and left the round unapplied; the preview
carried one edit for `fb-e0ec61ab0163d758` in paragraph 1 with old length 70
and new length 128.

| Preview reading | Value |
|---|---|
| Applied / pending / rejected | 1 / 0 / 1 |
| Affected paragraphs | `[1]` |
| Marked size / SHA-256 | 2318 / `f0e6586554ccbb057972e5f346e3eb4ce0620d326eff701e5ffbaff1d6b95ed3` |
| Clean size / SHA-256 | 2227 / `bf024677a067173aa18a34523541dce4632c20be19bc51d6ab7d0768cc95f42f` |
| Original size / SHA-256 | 2148 / `b653eec5b5ff1bc419be71806250e47f23935e28b9a58a3cba76cce14921f7d6` |

The UI preview showed the 1 applied / 0 pending / 1 rejected attributes, one
change card, no export buttons yet, and an enabled apply button. The apply
screen's data-source strip was sample-toned while the deliverables panel had
not yet been read, as the existing delivery-centre design and test specify;
after apply it became live.

`POST /review/apply` answered `200` with output version
`pv-01a2c49d-7167-79`, edge `ve-01a2c49d-7168-77`, marked receipt
`01a2c49d-709e-7b21-9ec6-aba10c6c5176`, clean receipt
`01a2c49d-712d-74d9-afe6-5e989f96be34`, and dossier artifact
`01a2c49d-717c-7041-b80c-6707e87809fd`. The applied list was
`[fb-e0ec61ab0163d758]`; handovers and unresolved were empty; all six
quality checks passed (`opinion_coverage`, `suggestion_correspondence`,
`edit_scope`, `evidence_complete`, `response_table_consistency`,
`report_binding`). The UI showed the output version, four deliverable cards
and six passed quality checks.

`GET /review/deliverables` answered `200` with the same output version,
receipts, edge and dossier, and a manifest digest
`70612b3675d5c52ce3826f9e3e98a1b94502ea997585327fb6322051a7a63f1d`. All four
downloaded files matched the wire deliverables and the preview/apply receipts
in both size and SHA-256:

| Deliverable | Size (bytes) | SHA-256 | Downloaded file |
|---|---:|---|---|
| marked | 2318 | `f0e6586554ccbb057972e5f346e3eb4ce0620d326eff701e5ffbaff1d6b95ed3` | `marked.bin` |
| clean | 2227 | `bf024677a067173aa18a34523541dce4632c20be19bc51d6ab7d0768cc95f42f` | `clean.bin` |
| response_table | 763 | `e9b8fcfacff33848c3b19a188ed85c436339da6517d0b8a6fe3b183d7b452d98` | `response_table.md` |
| quality_report | 1255 | `fbd67ddb285d1a096573182d3a74b36c616f02536ec657b525b9114cb81ea4ad` | `quality_report.md` |

Each deliverable card moved to its exported state after download and offered
the re-export label.

## 8. Narrow viewport, collapse/restore and desktop geometry

At 768 x 1024 the apply screen stacked its two columns (side panel below the
main panel), drew four deliverables, had no horizontal overflow, and its
document width was 768/768. Its work area reported 753 scrollWidth / 753
clientWidth because the vertical scrollbar took 15px.

The review desk at 768 x 1024, all three columns open, measured:

| 768 x 1024 reading | Value |
|---|---|
| Document scrollWidth / clientWidth | 768 / 768 |
| Work area scrollWidth / clientWidth | 768 / 768 |
| Review desk scrollWidth / clientWidth | 768 / 768 |
| Review desk width / height | 768 / 968 |
| Left column | width 196, x 8-204 |
| Manuscript column | width 294, x 212-507 |
| Decision column | width 245, x 515-760 |
| Column toggles / opinions / paragraphs | 2 / 2 / 3 |

Hiding the left column applied `review-desk--left-hidden`, set the left
column to `display: none` and width 0, and kept the manuscript (354px) and
decision (390px) columns inside a 768/768 work area; restoring it returned the
three columns to 196 / 294 / 245. Hiding the right column applied
`review-desk--right-hidden`, set the decision column to `display: none` and
width 0, and kept the left (372px) and manuscript (372px) columns inside a
768/768 work area; restoring it returned the three columns to 196 / 294 / 245.
The manuscript stayed non-blank in every state.

Additional viewport readings on the same review desk:

| Viewport | Work area / desk scrollWidth vs clientWidth | Left / manuscript / decision widths | Decision right edge |
|---|---|---|---:|
| 700 x 900 | 700 / 700 | 178 / 267 / 223 | 692 |
| 768 x 1024 | 768 / 768 | 196 / 294 / 245 | 760 |
| 1024 x 900 | 1024 / 1024 | 265 / 397 / 331 | 1016 |
| 1440 x 900 | 1440 / 1440 | 298 / 789 / 353 | 1440 |

At 1440 x 900 the desktop layout is unchanged: left 298, manuscript 789,
decision 353, review desk height 844, scrollTop 0, and no horizontal overflow.
The 768 x 1024 home after the walk drew one card with document and work area
both 768/768 and no empty state.

## 9. Console, exceptions and failed requests

The walk observed 164 responses: 159 `200`, two `201` (the import and the
suggestion run), one `401` (the signed-out `GET /accounts/me` before
sign-in) and two `404` (`GET /favicon.ico`). There were zero uncaught
JavaScript exceptions. The three console entries were the expected signed-out
`401` and the two favicon `404` resource messages. No other request failed.

## 10. Checks and witnesses

- `web/src/app/importHomeRefresh.test.tsx`: 1 test, red when the
  `onChanged` call was removed.
- `web/src/app/reviewDeskStyles.test.ts`: 3 tests, red (3/3) when the narrow
  grid fix was reverted, with the old minimums computing 832px.
- Web checks on the final tree: `pnpm --dir web lint` 0 errors (13
  pre-existing warnings), `format:check` clean, `typecheck` clean,
  `test` 69 files / 658 tests passed, `build` succeeded and rebuilt
  `web/dist`.
- Full `scripts/preflight.py`: 10 steps passed, including Python lint,
  format, strict typing, Python witnesses, all web steps and the shell test
  suite (221 passed).
- `scripts/witness_ledger.py 190959e1 HEAD`: `LOST -- none`; every test
  function that existed before still exists.

## 11. What is not verified

- No real model or provider request was made; the suggestion run used the
  local substitute source, spent no approval, and used no credential.
- No hosted deployment, hosted store, real material, real account, external
  network or packaged Electron installer was exercised.
- The 768 x 1024 and 700 x 900 checks used headless Edge viewport emulation;
  the shell's minimum window width is 960px, so no physical 768px desktop
  window was opened.
- The walk used a synthetic three-paragraph DOCX with two comments; large
  manuscripts, many-opinion rounds and long-running scroll performance were
  not measured.
- Clicks and input were driven through the page's own DOM and events over
  CDP; no separate real mouse or keyboard input device was used.
- The raw observation JSON and screenshots live outside the repository and
  carry only ids, counts, hashes, synthetic-material metadata and synthetic UI
  state; they are not committed.

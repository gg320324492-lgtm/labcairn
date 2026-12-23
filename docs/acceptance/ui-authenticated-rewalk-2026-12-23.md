# Authenticated UI re-walk on release 7f214d2d: the D1 witness and the remaining read-only items

**Date:** 2026-12-23.
**Type:** a dated acceptance record. It is the witness named in
[`hosted-workbench-reads-carry-session-2026-12-22.md`](hosted-workbench-reads-carry-session-2026-12-22.md)
("against the hosted origin in which the revision frame renders the
organization's own round with zero 401 responses and no sample-data banner").
It also covers, read-only, the items of
[`ui-authenticated-walk-2026-12-22.md`](ui-authenticated-walk-2026-12-22.md) §6
that D1 had blocked.
**Site:** `https://labcairn.mnb-lab.cn`, release `7f214d2d`, ECS `MNBS`.
**Organization:** `org_33b81fc37be7034a0d3478b3` (confirmed from `GET /accounts/me`
while signed in; the role read `owner`; display name and account details are
deliberately not reproduced here).
**Method:** headless Edge over CDP, `1200 x 800` (then `768 x 1024` and
`1440 x 900` by device-metrics override), direct connection with
`--no-proxy-server`, signing in through the page's own form so the browser
received the `HttpOnly` session cookie. Every action was a page load, a hash
navigation, a read-only opinion selection, a record-sheet tab, or a settings
control. No verdict, no suggestion run, no apply, no upload, no account change
and no sign-out were exercised. Credentials were read from a file outside the
repository and are not printed, stored or quoted here. Raw CDP observations,
follow-up probe outputs and screenshots live outside the repository under
`E:/labcairn-local/ui-walk-20261223/`; no material prose appears in this record.

## 1. Result in one line

**The D1 witness holds.** Signed in as the organization's owner and entering the
`yangci` project from the home workbench, the revision frame rendered the
organization's own round `proj-pilot-2 / ver-pilot2-yangci` — 25 opinions, 130
manuscript paragraphs — with **zero `401` responses after sign-in**, **no
sample-data banner**, and the desk's live-data note naming that round. Two new
observations are recorded in §5: the event stream answers `200` and delivers no
events (the service journal shows `database is locked` in the stream
generator), and one `GET /sources` answered `500` once during the walk.

## 2. D1 witness — readings and status codes

The screen list is from
[`ui-spec-2026-12-05.md`](../design/ui-spec-2026-12-05.md) §3–§4 and
`web/src/app/router.ts`. All reads below were made from the page context while
signed in, with `credentials: 'same-origin'`, so the request carried the same
`HttpOnly` cookie the page's own reads carry. Counts are the readings the
endpoint returned; no text from the workspace is reproduced.

| Reading | Status | Reading |
|---|---:|---|
| `GET /tasks` | 200 | 2 tasks |
| `GET /task` | 200 | one task object; 1206 runs, 1206 stages, 0 artefacts, 1206 approvals, `last_event_seq` 10232 |
| `GET /plan` | 200 | 4 steps; skill `labcairn.manuscript-revision-round.v1` |
| `GET /steps` | 200 | 1206 step rows |
| `GET /sources` | 200 | 196 bound sources, all under `materials/`; readability: 157 `readable`, 39 `unparseable` |
| `GET /artifacts` | 200 | 0 artefacts |
| `GET /review/rounds` | 200 | 106 rounds |
| `GET /review/round?project_id=proj-pilot-2&version_id=ver-pilot2-yangci` | 200 | `project_id` `proj-pilot-2`, `version_id` `ver-pilot2-yangci`, `source_root_id` `source:0`, `applied` false, `skill_id` null |
| `GET /review/authorisation` | 200 | `authorised` true |
| `GET /review/opinions?project_id=proj-pilot-2&version_id=ver-pilot2-yangci` | 200 | 25 opinions (all pending) |
| `GET /review/manuscript?project_id=proj-pilot-2&version_id=ver-pilot2-yangci` | 200 | 130 paragraphs; `sha256` present |
| `GET /records` | 200 | 2 records |
| `GET /events?after_seq=0&limit=5` | 200 | 5 events, `next_after_seq` 5 |
| `GET /events/stream?after_seq=0&follow=true` | 200 | `text/event-stream`; **no frame delivered** — see N1 |
| `GET /health` | 200 | `status` ok, port 8100 |

The review load itself (`#/review`, right after the `yangci` card was pressed)
made 21 requests, every one `200`: `/health`, `/session`, `/review/opinions`,
`/review/manuscript`, `/sources`, `/tasks`, `/task`, `/plan`,
`/review/authorisation`, `/steps`, `/artifacts`, `/review/round`, and their
re-reads.

**The witness, checked against its definition.**

- **The organization's own round is rendered.** The desk's live-data note names
  `proj-pilot-2 / ver-pilot2-yangci`; the sample round ids
  (`proj-lc-p4-cap`, `ver-baseline-04`) do not occur in the rendered text, and
  the sample-data banner is absent. Reading: 25 opinion rows, a manuscript pane
  with 130 paragraphs (17,236 characters of rendered text), and a decision pane
  with a suggestion trigger and four verdict controls.
- **Zero `401` after sign-in.** Of the 250 responses observed from the moment
  the sign-in request was answered to the end of the walk, 248 were `200`, 1
  was `500` (`/sources`, once; §5 N2) and 1 was `403` (`POST /review/preview`,
  expected; §4). None was `401`, and no `session_missing` was seen.
- **No sample-data banner.** The banner check was false on the review desk and
  on every other screen except `#/apply` (§4), where the text is the service's
  preview refusal, not the D1 fallback.

The only `401` of the whole walk was the signed-out page's `GET /accounts/me`
before sign-in — the probe the sign-in screen itself makes.

## 3. Screens walked

| Screen / surface | How in | Result | Key readings |
|---|---|---|---|
| Sign-in screen | `/`, signed out | Pass | 0 console errors beyond the expected 401/404 below |
| Home workbench | after sign-in, `#/` | Pass | 10 project cards; 0 console errors |
| Review desk | `yangci` card → `#/review` | Pass (D1 witness) | 25 opinions, 130 manuscript paragraphs; live-data note names `proj-pilot-2 / ver-pilot2-yangci`; 0 console errors |
| Opinion decision pane | select the first opinion (read-only) | Pass | suggestion trigger, four verdict controls, 2 form controls; no verdict clicked |
| Record sheet — plan tab | top bar record button → first tab | Pass | declared plan and 1,206 runtime steps rendered; 0 console errors |
| Record sheet — artefacts tab | tab | Pass | source anchors and evidence panels rendered; 0 console errors |
| Record sheet — approvals tab | tab | **1 failure** | one `GET /sources` `500` (N2); 1 console error |
| Record sheet — events tab | tab | **see N1** | stream `200`, connected state, no events shown |
| Apply and export | `#/apply` | Refused (expected) | `POST /review/preview` `403` `arguments_invalid`: the project holds no review decision, so there is no approved set to preview; the screen draws the refusal and falls back to the sample round for panels the service did not answer; the four deliverables all read "to generate"; no export button and 0 download links |
| Manuscript list hash | `#/manuscripts` | Pass | draws the home body under the revision frame, as `home-own-frame-2026-12-14.md` records |
| Import | `#/import` | Pass | form rendered; the page notes that the file chooser needs the desktop shell; no upload attempted |
| Multi-source learning | `#/learning` | Pass | workspace with its five views rendered; 0 console errors |
| Settings popover | home settings row | Pass | five select controls: theme (system / light / dark), motion (system / reduced), English (off / on), source (substitute / real), model (`deepseek-chat`) |
| Theme rendering | theme select | Pass | see §6 |
| Viewports | device metrics override | Pass | see §6 |

The apply screen's refusal is the service's own answer to `POST /review/preview`
because this round holds no review decision (all 25 opinions are pending; the
walk recorded no verdicts). It is the designed refusal path, not a D1 fallback,
and it was not worked around.

## 4. Console error counting

Counts are from CDP `Runtime.consoleAPICalled` (`error` / `warning`),
`Log.entryAdded`, and `Runtime.exceptionThrown`; each failed HTTP response
produces one console `Failed to load resource` error, so the two tallies match.

| Walk segment | Console errors | Uncaught exceptions | Failed requests |
|---|---:|---:|---:|
| Signed-out sign-in screen | 2 | 0 | 2 (1 × 401 `/accounts/me`, 1 × 404 `/favicon.ico`) |
| Sign-in → home workbench | 0 | 0 | 0 |
| Enter the `yangci` project → review desk | 0 | 0 | 0 (21 responses, all 200) |
| In-page endpoint probe (13 GETs) | 0 | 0 | 0 |
| Select first opinion | 0 | 0 | 0 |
| Record sheet: open, plan tab, artefacts tab | 0 | 0 | 0 |
| Record sheet: approvals tab | 1 | 0 | 1 (500 `/sources`, N2) |
| Record sheet: events tab, artefact links, close | 0 | 0 | 0 |
| Apply and export `#/apply` | 1 | 0 | 1 (403 `POST /review/preview`, expected refusal) |
| `#/manuscripts`, `#/import`, `#/learning`, `#/` | 0 | 0 | 0 |
| Settings popover, theme choices, close | 0 | 0 | 0 |
| Viewports `768 x 1024` and `1440 x 900` | 0 | 0 | 0 |

No uncaught JavaScript exception appeared in any step. The `/favicon.ico` 404
is a missing icon, not a functional failure.

## 5. New observations (reported, not fixed)

### N1 — the event stream answers 200 and delivers no events on the hosted site

- The record sheet's events tab opened the stream
  (`GET /events/stream?after_seq=0&follow=true`, `200`,
  `text/event-stream; charset=utf-8`) and showed the connected state with the
  sentence that the service has sent no events for this task. It stayed empty.
- In contrast, `GET /events?after_seq=0&limit=5` answers `200` with 5 events
  (`next_after_seq` 5) for task `01a18ff1-eb04-770d-acaa-3ffe59e17a60`; limit 3
  gives 3 events. The events exist; the stream does not deliver them.
- A raw HTTPS probe with the browser's cookie: both
  `/events/stream?after_seq=0&follow=false` and `...&follow=true` returned the
  `200` headers at 0.14 s and an empty chunked body (`0\r\n\r\n`) at 10.1 s,
  with zero event bytes (257 bytes total, headers only).
- The service journal (`journalctl -u labcairn`) for release `7f214d2d` records
  `sqlite3.OperationalError: database is locked` raised at
  `src/labcairn/api/routes.py` line 1166 in `frames` — the `source.page(...)`
  call inside the stream generator — 23 times between 15:26 and 15:46 local on
  2026-12-23. The same line appears twice on 2026-12-22 13:05 under release
  `70d1a47a`. The service journal is the only evidence gathered; the cause was
  not investigated further in this read-only walk.

**Impact:** on the hosted site the events panel is effectively empty, although
the events are readable at `GET /events`.

### N2 — one `GET /sources` returned 500 during the walk

- During the record-sheet walk, one `GET /sources` answered `500` (one console
  error). The service journal at the same second (15:26:18 local) shows
  `sqlite3.OperationalError: database is locked` raised at
  `src/labcairn/api/request_context.py` line 95 in `context`
  (`stores.ensure_organization`).
- Not reproduced: 36 sequential repeats (12 each before entry, on the desk, and
  after the approvals tab opened) and 14 concurrent requests (2, 4, 8 in
  flight) all answered `200` with the same 90,561-byte body.
- Between 15:25 and 15:46 local the journal holds 31 ASGI exceptions that end
  in `database is locked`: 23 at `routes.py:1166` in `frames` and 8 at
  `request_context.py:95` in `context`.

## 6. The read-only items §6 of 2026-12-22 left open

- **Authenticated revision-frame content** — verified. The review desk and its
  manuscript pane, the apply/export screen, the record sheet (four tabs) and
  the opinion decision pane all rendered from the organization's own round
  (§2, §3).
- **Original-byte surfaces.** The review desk's manuscript pane reads
  `GET /review/manuscript`, which reads the stored DOCX and hash-checks it
  against the version; it answered `200` with 130 paragraphs and the pane
  rendered them (17,236 characters). `GET /sources` lists 196 bound sources
  with paths under `materials/`, 157 `readable` and 39 `unparseable`. No web
  control for re-extracting a source or for exporting an input was found in
  `web/src`; no artefact exists (`GET /artifacts` returned 0), so the record
  sheet had 0 `/artifacts/{id}/content` links to probe.
- **Theme menu and dark-mode rendering** — verified. The theme select offers
  `system` / `light` / `dark`; choosing `light` set `data-theme="light"` and
  body background `rgb(248, 249, 252)`; choosing `dark` set
  `data-theme="dark"` and background `rgb(30, 42, 58)`; `system` followed the
  headless browser's dark system preference. The choice is written to
  `localStorage` under the key `labcairn.theme` (a browser-local preference; no
  service call), and the key was removed again after the probe.
- **Viewports** — verified. `768 x 1024` and `1440 x 900` on both the home and
  the review desk: `scrollWidth == clientWidth` at each (`768` and `1440`
  respectively), no horizontal overflow, 0 console errors, 0 failed requests.
- **Electron shell** — not verified. No packaged Electron shell is present on
  this machine (no builder output under `shell/`; only the Electron dev
  dependency and the frozen backend directory exist).
- **File download and deliverable bytes** — skipped: export needs an applied
  round, which is a write; the preview was refused (§3) and no download link
  existed.
- **Any writing action** — skipped: verdicts, suggestion runs, apply, upload,
  password or display-name change, sign-out.

## 7. Hand-off

D1 is fixed on the deployed release and its witness holds. N1 and N2 are
recorded here and belong to a code/operations card; they were not modified in
this walk. The service journal evidence was read through the deployment's own
`journalctl` (read-only).

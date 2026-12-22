# Authenticated UI walk against the adopted organization

**Date:** 2026-12-22.
**Type:** a dated acceptance record. This closes the third open item of
[`hosted-deployment-g6-adopted-2026-12-17.md`](hosted-deployment-g6-adopted-2026-12-17.md)
§6 ("No authenticated UI walk was made against the adopted organization").
**Site:** `https://labcairn.mnb-lab.cn`, release `70d1a47a`, ECS `MNBS`.
**Organization:** `org_33b81fc37be7034a0d3478b3` (confirmed from `GET /accounts/me`
while signed in as the organization's owner; display name and account details
are deliberately not reproduced here).
**Method:** headless Edge over CDP, `1200 x 800`, direct connection with
`--no-proxy-server`, signing in through the page's own form so the browser
received the `HttpOnly` session cookie. Every action was a page load, a hash
navigation, or a read-only tab/menu click. No data was modified, no file was
uploaded, and no `POST` was issued by the walk beyond the sign-in the owner
authorized. Credentials were read from a file outside the repository and are
not printed, stored or quoted here. Screenshots and raw CDP observations live
outside the repository under `E:/labcairn-local/ui-walk-20261222/`; no
material prose appears in this record.

## 1. Result in one line

**Defect found (D1).** The signed-in home workbench and the account surfaces
render correctly, but the revision frame's authenticated reads return
`401 session_missing` and fall back to sample fixture data. A direct read of
the same routes with the account cookie returns `200`, so the service and the
organization's data are sound; the failure is in the page's credential handling
on the hosted origin.

Before the walk started, the site returned `502 Bad Gateway` from nginx on
three consecutive probes; the owner restored the service and the walk then
ran against `200` responses.

## 2. Screens walked

The screen list is from
[`ui-spec-2026-12-05.md`](../design/ui-spec-2026-12-05.md) §3–§4 and
`web/src/app/router.ts` (`SCREEN_HASHES`), plus the account screen in
`web/src/accounts/AccountScreen.tsx`.

| Screen / surface | Address or way in | Result | Key readings |
|---|---|---|---|
| Sign-in | `/` signed out | Pass | Heading 登录, 5 controls, Chinese copy consistent, 0 console errors |
| Home workbench (`#/`) | after sign-in, and `#/` | Pass | 10 project cards, 1 workspace group, workspace count 10, model `DeepSeek 轻量`; 0 console errors after sign-in |
| Settings popover | 设置 button on home and on the revision frame | Pass | 主题 (跟随系统 / 浅色 / 深色), 动态效果, 英文对照, 建议来源, 模型 `DeepSeek 轻量`, 词汇表; all Chinese copy consistent |
| Model picker | `DeepSeek 轻量` button | Pass | One model listed (`DeepSeek 轻量`); `GET /models` returned one available entry |
| Account screen | Account chip → 账号设置 | Pass | Four tabs 身份 / 组织 / 密码 / 登录; identity, organization and password panels rendered; 0 console errors |
| Multi-source learning (`#/learning`) | hash navigation | Pass | Five tabs 轨迹 / 多来源搜索 / 指导 / 问题 / 提案; empty-state explanations rendered, no horizontal overflow |
| Import (`#/import`) | hash navigation | Pass | Heading 导入文稿, 选择文件… button; upload not exercised (would write data) |
| Manuscript list (`#/manuscripts`) | `#/manuscripts` | **Defect D1** | Frame rendered with top bar and 6-stage rail, but workbench reads returned 401 and the body fell back to the home workbench |
| Review desk (`#/review`) | entering `yangci` (25 opinions) from a project card | **Defect D1** | Frame and opinion list rendered, but the banner read `样例数据：服务给出了轮次 proj-pilot-2 / ver-pilot2-yangci，但它的 /review 路由没有应答，本页取自样例轮次 proj-lc-p4-cap / ver-baseline-04。`; manuscript and suggestion text were fixture text, not the organization's |
| Apply and export (`#/apply`) | `#/apply` | **Defect D1** | Sample-data banner stating that the service's `/review` route did not answer and naming `proj-lc-p4-cap / ver-baseline-04`; 3 proposed edits and 4 deliverable placeholders were fixture data |
| Records sheet (事件 / 计划 / 产物 / 审批) | 记录 button in the revision frame | **Defect D1** | Four tabs rendered; event panel stuck at `正在连接事件流…` and `服务尚未报告本任务的任何事件。`; `/events/stream` returned 401 |
| Theme control | 主题 button in the revision frame | Pass (menu render not asserted) | Button present; menu did not stay open under the automated click, so theme switching was not verified |

## 3. Defect D1 — hosted revision-frame reads return `401 session_missing`

**Observed.** After signing in through the page's own form, `GET /accounts/me`
and `GET /projects/cards` and `GET /workspaces` (all using the `HttpOnly`
cookie) succeeded and rendered the organization's 10 project cards. Every
workbench read drawn by `useWorkbench` (`readEverything`) and `useReviewRound`
then returned `401` with `{"reason":"session_missing","detail":"no account
session was presented"}`: `/tasks`, `/task`, `/plan`, `/steps`, `/sources`,
`/artifacts`, `/review/authorisation`, `/review/rounds`, `/review/round`,
`/review/manuscript`, `/review/opinions`, `/records`, `/events/stream`. The UI
responded exactly as designed for an unanswered service: it drew the sample
banner naming `proj-lc-p4-cap / ver-baseline-04`, so the reader saw synthetic
English paragraphs and five sample opinions instead of the organization's
adopted rounds.

**Cause isolated (read-only).** Repeating the same `GET` routes with the
account cookie present returned `200` for all of them (`/tasks` 2 tasks,
`/review/rounds` 106 rounds, `/sources` 196 source rows, `/guidance/rules`
non-empty, `/models` 1, `/events/stream` 200). The difference is
`web/src/api/client.ts` `send()`: the workbench client sets `credentials:
'omit'` and sends `Authorization: Bearer <token>` only on `POST`, obtaining
the token from `GET /session`. On the hosted origin the token from `GET
/session` is the service token, while the account-scoped context requires
`labcairn_session` (the `HttpOnly` cookie, or `X-Labcairn-Session`), so the
GET reads carry neither credential and are refused with `session_missing`.
The account surfaces use `web/src/accounts/client.ts` `send()` with
`credentials: 'same-origin'`, which is why they worked.

**Impact.** Every read in the revision frame is unverified in the browser on
the hosted site, including the surfaces that need the 197 original material
files. The sample banner is visible and states the fallback, so the page does
not silently misrepresent the data as live, but no authenticated revision
walk can be completed until D1 is fixed. This is a code defect, not a data or
deployment-content defect; no source file was changed by this card.

## 4. Console error counting

Counts are from CDP `Runtime.consoleAPICalled` (`error` / `warning`),
`Log.entryAdded`, and `Runtime.exceptionThrown`; each failed HTTP response
produces one console `Failed to load resource` error, so the two tallies match.

| Walk | Console errors | Uncaught exceptions | Failed requests |
|---|---:|---:|---:|
| Signed-out sign-in screen | 0 | 0 | 0 |
| After sign-in, home workbench | 0 | 0 | 0 |
| Home settings + model picker + account screen (read-only clicks) | 0 | 0 | 0 |
| Enter project → review desk (D1) | 34 | 0 | 34 (all 401) |
| Direct hash routes `#/manuscripts`, `#/review`, `#/apply`, `#/import`, `#/learning` | 72 | 0 | 72 (all 401) |
| Records sheet opened (D1) | 9 | 0 | 9 (all 401) |
| Sign-in load + one full reload of `#/` | 52 | 0 | 52 (51 x 401 including `/accounts/me`, 1 x 404 `/favicon.ico`) |

The 401s are all D1; `/favicon.ico` 404 is a missing icon, not a functional
failure. No uncaught JavaScript exception appeared in any step.

## 5. Consistency and layout

- Interface copy is Chinese throughout; the settings, account, import,
  learning and sign-in screens use consistent terms (工作区, 项目, 设置, 主题,
  建议来源, 账号设置). Service-returned prose (advisor comments, manuscript
  text) is shown verbatim as specified.
- No horizontal overflow at `1200 x 800`: `scrollWidth == clientWidth == 1200`
  on every screen measured.
- No visible layout break was observed in the screens that rendered live data.

## 6. Not verified

- **Authenticated revision-frame content**, including the review desk,
  manuscript pane, apply/export screen, records sheet and opinion actions,
  against the organization's real rounds: blocked by D1. In particular, the
  original-byte surfaces named in G6 §6 (opening a manuscript, re-extracting,
  exporting the input) could not be exercised through the UI; a read-only API
  check confirmed `/review/manuscript` answers `200` with the organization's
  paragraphs, so the server side holds the data.
- Any writing action: file import, suggestion generation, accepting or
  rejecting an opinion, applying a round, changing a password or display
  name, signing out, theme persistence. All were skipped by design.
- File download and truthfulness of the deliverable bytes.
- Theme menu selection and dark-mode rendering.
- Rendering on viewports other than `1200 x 800`, and on the packaged
  Electron shell.

## 7. Hand-off

D1 is a product defect in the hosted web client's credential handling; it
belongs to a code-development card and was not modified here. The witness
for its fix is an authenticated browser walk against the hosted origin in
which the revision frame renders the organization's own round with zero 401
responses and no sample-data banner.

// The shell's preload: the only renderer-side code the shell itself owns,
// and it is deliberately tiny (plan §2: "No framework inside the renderer").
// It shows the connection status, and it carries the one action the page has
// on the shell: `importManuscript()`, which asks the main process to open the
// system dialog and copy the chosen files into the workspace's source root
// (design §4.2 and §7.4 — the service has no route that accepts bytes).
//
// **The surface (§5.4).** An enumerable, argument-validated surface that
// carries no session token, no raw `ipcRenderer`, and no general-purpose
// fetch proxy. The import action takes no arguments and names no path: the
// destination comes from the workspace config in the main process, and the
// page receives a closed summary of names and codes. The token stays in the
// page's own module state; this script neither reads the token file nor
// relays requests.
//
// **What it displays.** A fixed status strip in the loaded page's DOM, kept
// out of the workbench's own `#root`, updated only by the main process's
// `shell:status` events — `starting` / `connected` / `disconnected` /
// `failed` — each validated against a closed vocabulary before it is shown.
// The strip is how a dead service still has a visible diagnosis: the page's
// own scripts stopped with it, but the preload ran at document start and the
// strip it injected keeps updating from the main process.
//
// This file is CommonJS because a sandboxed preload is: Electron gives a
// sandboxed preload `require('electron')` and nothing else, and ESM imports
// are not available in it.

const { contextBridge, ipcRenderer } = require('electron')

const STATUS_CHANNEL = 'shell:status'
const GUARD_REQUEST_CHANNEL = 'shell:guard-request'
const GUARD_REPORT_CHANNEL = 'shell:guard-report'
const THEME_CHANNEL = 'shell:theme'
// The synchronous request the preload makes at document start. Kept as a
// literal because a sandboxed preload cannot import a sibling module;
// `test/theme.test.mjs` holds the literal and `theme.mjs`'s export to the
// same name.
const THEME_REQUEST_CHANNEL = 'shell:theme:request'
const IMPORT_MANUSCRIPT_CHANNEL = 'shell:import-manuscript'
const ALLOWED_STATUSES = new Set(['starting', 'connected', 'disconnected', 'failed'])
const IMPORT_STATUSES = new Set(['imported', 'partial', 'refused', 'canceled'])
// Kept as literals because a sandboxed preload cannot import a sibling module.
// `test/manuscript-import.test.mjs` reads both sides back and fails when these
// and `manuscript-import.mjs`'s exported vocabulary stop agreeing — a copy
// nobody watches is a copy that drifts (the lesson `live-guard.mjs` records).
const IMPORT_REFUSAL_REASONS = new Set([
  'arguments',
  'origin',
  'workspace-unavailable',
  'workspace-config-unreadable',
  'source-root-missing',
  'source-root-outside-workspace',
  'dialog-failed',
  'hosted-mode',
  'invalid-response',
  'ipc-failed',
])
const FILE_REFUSAL_REASONS = new Set([
  'unsupported-extension',
  'source-missing',
  'not-a-file',
  'too-large',
  'outside-source-root',
  'name-exhausted',
  'copy-failed',
  'unknown',
])
const DETAIL_CAP = 400
const LIVE_GUARD_TASK_SELECT = '/task/select'
const LIVE_GUARD_TASK_ID = '00000000-0000-7000-8000-000000000000'

let currentStatus = 'starting'
let currentDetail = ''
let currentGuard = 'not-run'
let currentDev = false
let mountScheduled = false

/**
 * The strip's mount host, and the one rule about when it may be mounted.
 *
 * **The rule.** The strip is mounted into `document.body`, and only once the
 * parser has finished with the document. Both halves are load-bearing, and
 * the AC-6 drill of 2026-11-20 is what measures them:
 *
 * - Mounting into `document.documentElement` *while the parser is running*
 *   replaces the html element's first child before the parser can place head
 *   and body; Chromium discards the rest of the document, `#root` never
 *   exists, and the workbench never mounts — while the strip, rebuilt
 *   idempotently, keeps reading `connected`. That is the blank body of the
 *   drill, reproduced and measured on 2026-12-02 (`hasBody` false,
 *   `hasDoctype` false, `hasRoot` false, `documentElement` a `DIV`).
 * - `about:blank` has a body too (measured on 2026-12-02: `document.body`
 *   present, and the strip mounts into it), so the `documentElement`
 *   fallback is never needed — and it was the defect's own mechanism,
 *   reachable by any path that mounted while the parser was running.
 *
 * **Why the rule lives here.** Every path that wants the strip goes through
 * `renderStrip`: the first mount, a status event, a guard verdict. So the
 * discipline is in one place and a new caller cannot forget it. The fix of
 * 2026-11-21 applied it to the first mount only, which left an event
 * arriving mid-parse still mounting into `documentElement` — measured, and
 * the reason the witness in `shell/test/preload-mount.test.mjs` exists.
 */
function ensureStrip() {
  // The strip lives outside React's `#root` subtree, so a body mount is not
  // something a workbench re-render removes.
  let strip = document.getElementById('labcairn-shell-status')
  if (strip === null) {
    // No body yet means the parser has not finished with the document, and
    // `renderStrip` is the caller that knows when to come back.
    const host = document.body
    if (host === null) return null
    strip = document.createElement('div')
    strip.id = 'labcairn-shell-status'
    strip.setAttribute('data-shell-status', '')
    // **A quiet bar, not a debug strip.** The owner's rule of 2026-12-12: a
    // delivered product does not print its local URL or a guard verdict, and
    // this strip is what used to print them over the top bar. In a product
    // build it carries the paper's own ink on the paper's own surface, at the
    // bottom-left edge, and it is hidden whenever the workbench's top bar is
    // the thing saying the state. The dark engineering band stays for the dev
    // build, where the address and the guard are what the reader is there
    // for.
    strip.setAttribute(
      'style',
      'position:fixed;left:12px;bottom:8px;z-index:2147483647;padding:3px 10px;' +
        'font:12px/1.4 system-ui,sans-serif;background:#fbf7ee;color:#4a453c;' +
        'border:1px solid #e3dbc9;border-radius:6px;' +
        'display:flex;gap:10px;align-items:center;',
    )
    const label = document.createElement('span')
    label.setAttribute('data-shell-label', '')
    const detail = document.createElement('span')
    detail.setAttribute('data-shell-detail', '')
    detail.setAttribute('style', 'opacity:0.75;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;')
    const guard = document.createElement('span')
    guard.setAttribute('data-shell-guard', 'not-run')
    guard.setAttribute('style', 'margin-left:auto;opacity:0.9;font-variant-numeric:tabular-nums;')
    strip.append(label, detail, guard)
    host.append(strip)
  }
  return strip
}

/**
 * The guard verdict, in the interface's language.
 *
 * **The state stays machine-readable; the words are Chinese.** The verdict
 * itself is written to `data-shell-guard` unchanged, so a rehearsal reads
 * `not-run` / `401 session_required` rather than a sentence. What a reader
 * sees is this: the two verdicts the shell mints itself (`not-run`, and the
 * `refused:` / `failed` prefixes on a reason) are Chinese, and the service's
 * own status code and reason (`401 session_required`, `failed 500 …`) are
 * drawn as it spells them, which is ui-spec §8's rule for the service's own
 * names. Measured on the installed build 2026-12-08, the strip drew
 * `会话守卫：401 session_required` — mixed, and the mixed part was the shell's.
 */
function guardWords(verdict) {
  if (verdict === 'not-run') return '未运行'
  if (verdict.startsWith('refused: ')) return `已拒绝：${verdict.slice('refused: '.length)}`
  if (verdict.startsWith('failed ')) return `失败 ${verdict.slice('failed '.length)}`
  return verdict
}

function renderStrip() {
  const strip = ensureStrip()
  if (strip === null) {
    // The parser has not built a body yet, so the strip is not mounted now.
    // A caller that arrives early does not mount it early: it schedules the
    // one mount that will happen when the parser is done.
    //
    // **Only while the parser is running.** A document that has been parsed
    // and still has no body is a document with no body to mount into, and
    // scheduling again would ask for an event that has already fired — the
    // schedule would repeat itself for ever.
    if (document.readyState === 'loading') scheduleMount()
    return
  }
  // The interface is Chinese-primary (the owner's 2026-12-05 ruling); the
  // machine-readable state stays on `data-shell-status` and `data-shell-guard`
  // so a rehearsal reads the state, not a sentence.
  //
  // **What a delivered product prints.** The owner's rule of 2026-12-12: a
  // product does not print its local URL, and it does not print a session
  // guard's verdict. So the strip shows the product-level state only — a
  // short word, and the one sentence a reader can act on when the service is
  // gone. The address in `detail` and the guard's verdict are the
  // development build's: `currentDev` is the shell's dev switch, published
  // with the guard grant. A product strip keeps the three elements in the
  // DOM (the state stays machine-readable) and never shows the address.
  //
  // **A failed start is the exception.** The detail of a `failed` status is
  // the shell's diagnostic — the service's own refusal, such as a migration
  // that could not run or a port that was taken — and a product reader needs
  // it to know why the service did not start. It is shown in the product
  // strip; the address and the guard verdict stay the dev build's.
  //
  // **A connected product shows no strip at all.** Once the service is up,
  // the workbench's own top bar says the state, and a second bar over the
  // window is the scaffold the owner asked to be removed. The strip is shown
  // while the page is on its way (`starting`), and it stays for the two
  // states a reader must be told about (`failed`, `disconnected`). A dev
  // build shows it always, because there the address is the point.
  //
  // **The guard band is the dev build's.** `dev` is written on the strip so
  // the reader can see which build drew it.
  const words = {
    starting: '正在启动服务…',
    connected: '已连接',
    disconnected: '服务已停止',
    failed: '服务未能启动',
  }
  const label = strip.querySelector('[data-shell-label]')
  const detail = strip.querySelector('[data-shell-detail]')
  const guard = strip.querySelector('[data-shell-guard]')
  label.textContent = words[currentStatus] ?? words.starting
  // A failed start is the one product state whose detail the reader needs:
  // the shell's diagnostic carries the service's own refusal (a migration
  // that could not run, a port that was taken), and hiding it behind the dev
  // switch left the reader with a bare "服务未能启动". The address and the
  // guard verdict stay the dev build's.
  const showDetail = currentDev || currentStatus === 'failed'
  detail.textContent = showDetail ? currentDetail : ''
  guard.textContent = `会话守卫：${guardWords(currentGuard)}`
  guard.setAttribute('data-shell-guard', currentGuard)
  strip.setAttribute('data-shell-status', currentStatus)
  strip.setAttribute('data-shell-dev', currentDev ? 'true' : 'false')
  detail.hidden = !showDetail
  guard.hidden = !currentDev
  const quiet = currentStatus === 'connected'
  const hidden = !currentDev && quiet
  // **`hidden` must mean hidden.** The attribute alone is not enough: the
  // inline `display:flex` that lays the strip out outranks the user agent's
  // `[hidden] { display: none }`, and the 2026-12-14 window walk measured the
  // connected product's strip still on screen because of exactly that
  // (`docs/acceptance/real-window-2026-12-14.md` §4). So the inline
  // declaration carries the verdict too: `display:none` when the strip is
  // hidden, `display:flex` whenever it is shown.
  strip.hidden = hidden
  const display = hidden ? 'display:none;' : 'display:flex;'
  strip.setAttribute(
    'style',
    currentDev
      ? 'position:fixed;top:0;left:0;right:0;z-index:2147483647;padding:4px 12px;' +
          'font:12px/1.4 system-ui,sans-serif;background:#1f2430;color:#f4f6fa;' +
          display + 'gap:12px;align-items:center;'
      : 'position:fixed;left:12px;bottom:8px;z-index:2147483647;padding:3px 10px;' +
          'font:12px/1.4 system-ui,sans-serif;background:#fbf7ee;color:#4a453c;' +
          'border:1px solid #e3dbc9;border-radius:6px;' +
          display + 'gap:10px;align-items:center;',
  )
}

/**
 * The one deferred mount.
 *
 * A status or a guard verdict can arrive while the document is still being
 * parsed. The strip is not mounted then — `ensureStrip` refuses, because
 * `document.body` is null — and this schedules the mount for the moment the
 * parser is done with the document.
 *
 * **`DOMContentLoaded` and not `load`.** The workbench's own module script
 * runs before `DOMContentLoaded` fires, so the strip is in the body by the
 * time the workbench mounts, and the page's own `#root` is never disturbed.
 *
 * **Why the schedule is remembered.** `DOMContentLoaded` fires once per
 * document, so a caller that arrives after it has fired must not wait for an
 * event that will never come again: the flag is what tells that caller to
 * mount immediately. That is the case the first mount of a page that has
 * already loaded — the `about:blank` diagnostic, and every page whose load
 * finished before the preload's listener ran.
 */
function scheduleMount() {
  if (mountScheduled) return
  mountScheduled = true
  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      () => {
        mountScheduled = false
        renderStrip()
      },
      { once: true },
    )
    return
  }
  // The document is already parsed: mount now, and clear the flag so a later
  // document can schedule its own mount.
  mountScheduled = false
  renderStrip()
}

function applyStatus(payload) {
  // Argument-validated: a payload whose status is not in the closed
  // vocabulary is ignored, not displayed. `typeof` checks rather than a
  // schema because this is the boundary — the validated thing is what reaches
  // the DOM.
  if (payload === null || typeof payload !== 'object') return
  if (!ALLOWED_STATUSES.has(payload.status)) return
  currentStatus = payload.status
  const detail = typeof payload.detail === 'string' ? payload.detail.slice(0, DETAIL_CAP) : ''
  currentDetail = detail
  renderStrip()
}

ipcRenderer.on(STATUS_CHANNEL, (_event, payload) => {
  applyStatus(payload)
})

// T05's live mutation half-loop, as a request the main process grants.
//
// **Why request-and-grant rather than fetch-and-report.** A sender-origin
// check the witness cannot exercise is a check it cannot watch. With the grant
// step, the guard's *own* decision is observable: on a page the shell loaded,
// the main process grants; on `about:blank` — the startup-refusal page, whose
// frame carries no origin — it refuses, and the witness reads that refusal from
// the main process's own output. Removing the check is a visible difference,
// which is what a counter-mutation needs.
//
// **What the renderer does.** Ask (one nullary message, carrying nothing),
// fetch on the grant with the one fixed relative mutation the page itself
// makes — no Authorization header, no caller-supplied URL, method, body or
// header — and report only what the service answered. The page's own origin is
// what the service's guard sees; no main-process fetch is involved (ADR-0023's
// out-of-shape list), and no token crosses this boundary in either direction.
function requestGuardProbe() {
  ipcRenderer.send(GUARD_REQUEST_CHANNEL)
}

function reportGuard(result) {
  ipcRenderer.send(GUARD_REPORT_CHANNEL, result)
  return result
}

function probeSessionGuard(dev) {
  const prefix = dev === true ? '/api' : ''
  return fetch(`${prefix}${LIVE_GUARD_TASK_SELECT}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ task_id: LIVE_GUARD_TASK_ID }),
  })
    .then(async (response) => {
      let payload = null
      try {
        payload = await response.json()
      } catch {
        // A non-JSON answer is a failed measurement, not a guard refusal.
      }
      return reportGuard({
        status: response.status,
        reason: payload !== null && typeof payload === 'object' ? payload.reason : null,
      })
    })
    .catch((error) => reportGuard({ status: 0, reason: String(error) }))
}

// The main process may ask for the probe (the automatic half-loop after the
// service is ready); the renderer may ask for it itself. Either way the ask
// travels the same channel, and the main process decides by sender origin.
ipcRenderer.on('shell:run-guard', () => requestGuardProbe())

ipcRenderer.on('shell:guard-grant', (_event, payload) => {
  if (payload === null || typeof payload !== 'object' || typeof payload.dev !== 'boolean') return
  currentDev = payload.dev
  renderStrip()
  void probeSessionGuard(payload.dev)
})

ipcRenderer.on('shell:guard-denied', (_event, payload) => {
  if (payload === null || typeof payload !== 'object' || typeof payload.reason !== 'string') return
  currentGuard = `refused: ${payload.reason}`
  renderStrip()
})

ipcRenderer.on('shell:guard-verdict', (_event, payload) => {
  if (payload === null || typeof payload !== 'object' || typeof payload.guard !== 'string') return
  currentGuard = payload.guard
  renderStrip()
})

// The system theme, published by the main process. The shell marks the root
// element so the workbench's own stylesheet can answer `[data-shell-theme]`;
// the shell does not restyle the page itself.
function themeOf(payload) {
  if (payload === null || typeof payload !== 'object') return null
  if (payload.theme !== 'dark' && payload.theme !== 'light') return null
  return payload.theme
}

/** @returns {boolean} whether the root existed and was marked. */
function markRootTheme(theme) {
  const root = document.documentElement
  if (root === null || typeof root.setAttribute !== 'function') return false
  root.setAttribute('data-shell-theme', theme)
  return true
}

// Ask now, synchronously, so the answer is in hand before the page parses.
// The main process's own publication is sent before the page exists, and its
// re-send on `did-finish-load` arrives after the first stylesheet has run.
let firstTheme = null
try {
  firstTheme = themeOf(ipcRenderer.sendSync(THEME_REQUEST_CHANNEL))
} catch {
  // No handler (a preload run outside the shell): the async path still works.
}

// At document start the root element does not exist yet — measured on
// 2026-12-06 on Windows: `documentElement` is null in the preload and the
// parser inserts `<html>` one task later. Mark it as soon as it appears; the
// observer's callback runs before the parser's next script and before its
// first stylesheet, so the page applies its dark styles on the first pass.
if (firstTheme !== null && !markRootTheme(firstTheme)) {
  const observer = new MutationObserver(() => {
    if (markRootTheme(firstTheme)) observer.disconnect()
  })
  observer.observe(document, { childList: true })
}

ipcRenderer.on(THEME_CHANNEL, (_event, payload) => {
  const theme = themeOf(payload)
  if (theme !== null) markRootTheme(theme)
})

/**
 * The import action: ask the main process to open the system file dialog and
 * copy the chosen files into the workspace's source root (design §7.4).
 *
 * **One nullary function is the whole surface.** It takes no arguments — the
 * dialog is the input — so a call that carries any is refused here, before the
 * main process is asked. The reply is rebuilt rather than relayed: the page
 * receives a closed shape of names and codes, an unknown status is a refusal,
 * and an unknown per-file reason becomes `unknown`. What the page can do with
 * this bridge is exactly one thing: bring manuscripts in.
 */
function importManuscript() {
  if (arguments.length !== 0) return Promise.resolve(importRefusal('arguments'))
  return Promise.resolve()
    .then(() => ipcRenderer.invoke(IMPORT_MANUSCRIPT_CHANNEL))
    .then(readImportSummary, () => importRefusal('ipc-failed'))
}

/** The refusal shape every failed import answers with. */
function importRefusal(reason) {
  return { status: 'refused', refusal: reason, imported: [], refused: [] }
}

/**
 * Validate and rebuild the main process's summary.
 *
 * A summary is trusted only for its shape: the closed status vocabulary, an
 * optional refusal code from the closed set, and two arrays rebuilt entry by
 * entry. Extra fields the main process might carry do not reach the page.
 */
function readImportSummary(payload) {
  if (payload === null || typeof payload !== 'object') return importRefusal('invalid-response')
  if (!IMPORT_STATUSES.has(payload.status)) return importRefusal('invalid-response')
  let refusal
  if (payload.refusal !== undefined) {
    if (!IMPORT_REFUSAL_REASONS.has(payload.refusal)) return importRefusal('invalid-response')
    refusal = payload.refusal
  }
  const imported = Array.isArray(payload.imported)
    ? payload.imported
        .filter((entry) => entry !== null && typeof entry === 'object' && typeof entry.name === 'string')
        .map((entry) => ({
          name: entry.name,
          targetName: typeof entry.targetName === 'string' ? entry.targetName : entry.name,
          renamed: entry.renamed === true,
        }))
    : []
  const refused = Array.isArray(payload.refused)
    ? payload.refused
        .filter((entry) => entry !== null && typeof entry === 'object' && typeof entry.name === 'string')
        .map((entry) => ({
          name: entry.name,
          reason: FILE_REFUSAL_REASONS.has(entry.reason) ? entry.reason : 'unknown',
        }))
    : []
  const summary = { status: payload.status, imported, refused }
  if (refusal !== undefined) summary.refusal = refusal
  return summary
}

// The strip is mounted through the one rule, whatever page loads — including
// about:blank on a startup refusal, which is the page that must show the
// diagnostic rather than an empty workbench.
//
// **One entry point, one rule.** `scheduleMount` is what decides *when*, and
// `ensureStrip` is what decides *where*. The entry point below adds no
// policy of its own: it asks for a mount and the rule decides whether that
// happens now or when the parser is done. The fix of 2026-11-21 spelled the
// timing out here as well, and an event arriving mid-parse then mounted into
// `documentElement` — the blank-workbench mechanism itself. Keeping the
// timing in one function is what stops a second caller from re-introducing
// it.
if (typeof document !== 'undefined') {
  scheduleMount()
}

contextBridge.exposeInMainWorld('labcairnShell', {
  status: () => currentStatus,
  guard: () => currentGuard,
  // Whether this is the development build. The page does not draw the
  // address with it; the page uses it to keep developer detail behind the
  // dev build (owner, 2026-12-12). A boolean, not a URL: the surface stays
  // the same closed shape.
  dev: () => currentDev,
  importManuscript,
})

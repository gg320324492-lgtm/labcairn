/**
 * The shell's main process: one window, one child service, no product logic.
 *
 * The shape is the plan's §2 verbatim: spawn `labcairn serve` through the
 * service supervisor (which owns the drain), wait for readiness (the
 * `ServiceStarting` line *and* a `GET /health` 200 — a port answering is not
 * a service that is ready), load the served origin, and stop the child before
 * the shell exits.
 *
 * **What this file does not do.** No network calls on the workbench's behalf
 * (ADR-0023's contracts entry 4), no `shell.openExternal`, no `--origin`
 * widening (the supervisor passes no `--origin`; AC-1's witness reads
 * `ServiceStarting.origins` back from the service), no reading of the session
 * token — the `token_path` field names a file the page reads; the shell never
 * opens it.
 *
 * **The lifecycle arms (§4.3), as far as this skeleton takes them:**
 * - normal close: `before-quit` → the supervisor stops the child (graceful
 *   signal, bounded wait, forced group kill) → the app exits only after the
 *   child's `exit` is seen;
 * - uncaught error: the same stop runs, the window shows the diagnostic, the
 *   app exits — the child is never left behind on an error path;
 * - the child dies after readiness: the window shows the disconnected state;
 *   the shell does not respawn (a silent respawn would take a second
 *   workspace lock);
 * - a startup refusal: the window loads `about:blank` and the preload strip
 *   carries the diagnostic — no blank workbench, no foreign page;
 * - a second instance: the single-instance lock focuses the first window and
 *   starts no second service.
 * Port re-selection on a foreign listener is AC-2's occupancy arm and stays a
 * named gap (see the acceptance record); what this file guarantees is that a
 * port the service did not report is never loaded.
 */

import path from 'node:path'
import { app, Menu, dialog, ipcMain, nativeTheme, screen } from 'electron'

import { aboutInfo, showAbout } from './about.mjs'
import { classifyLaunchArguments, classifySecondInstanceArguments, refusalLine } from './command-line.mjs'
import { resolveLoadTarget, resolveRunConfig } from './config.mjs'
import { createGuardIpc } from './live-guard.mjs'
import {
  IMPORT_MANUSCRIPT_CHANNEL,
  createImportIpcHandler,
  importDialogOptions,
} from './manuscript-import.mjs'
import { buildMenuTemplate } from './menu.mjs'
import { ServiceSupervisor, defaultLogPath } from './service-supervisor.mjs'
import { THEME_CHANNEL, THEME_REQUEST_CHANNEL, attachThemeSync, themeOf, windowBackgroundFor } from './theme.mjs'
import { WINDOW_STATE_FILE, attachWindowStateTracking, readWindowState } from './window-state.mjs'
import { createShellWindow } from './window.mjs'

const state = {
  window: null,
  supervisor: null,
  workspace: null,
  allowedOrigins: new Set(),
  childExitSeen: false,
  stopping: false,
  status: 'starting',
  detail: '',
  refusals: [],
  dev: false,
  serviceUrl: null,
  guard: 'not-run',
  theme: 'light',
  detachTheme: null,
  windowTracker: null,
  windowStatePath: null,
}

/**
 * The displays' work areas, for the remembered window's reachability check.
 *
 * A window remembered on a monitor that is no longer attached is a window the
 * user cannot find; `readWindowState` drops a position that intersects none
 * of these and keeps the size.
 */
function workAreas() {
  try {
    return screen.getAllDisplays().map((display) => display.workArea)
  } catch {
    // A display query that fails is a shell that keeps its default window.
    return null
  }
}

/**
 * The About dialog's facts: the build's own versions, read from Electron and
 * the packaged manifest rather than written down here.
 */
function currentAboutInfo() {
  return aboutInfo({
    version: app.getVersion(),
    electron: process.versions.electron ?? 'unknown',
    chromium: process.versions.chrome ?? 'unknown',
    node: process.versions.node ?? 'unknown',
    platform: process.platform,
    arch: process.arch,
  })
}

function openAbout() {
  const win = state.window !== null && !state.window.isDestroyed() ? state.window : null
  void showAbout({ dialog, window: win, info: currentAboutInfo() })
}

/**
 * The theme, published to the window and the renderer.
 *
 * The renderer learns the theme on `shell:theme`; the preload marks
 * `documentElement` with it, and the workbench's palette (web tree) decides
 * what that means. The window's own background is set here so a dark desktop
 * does not flash white before the page paints.
 */
function publishTheme(theme) {
  state.theme = theme
  if (state.window === null || state.window.isDestroyed()) return
  state.window.setBackgroundColor(windowBackgroundFor(theme))
  state.window.webContents.send(THEME_CHANNEL, { theme })
}

/**
 * Answer the preload's synchronous request for the current theme.
 *
 * The preload asks at document start, before the page's own stylesheets run,
 * so the synchronously delivered `shell:theme` publication is not enough: it
 * was sent before the page existed, and its re-send on `did-finish-load`
 * arrives after the first stylesheet. The answer here is `state.theme`, which
 * `publishTheme` keeps current — a reload after a live system change gets the
 * live value, not the one the window was opened with.
 */
function installThemeIpc() {
  ipcMain.on(THEME_REQUEST_CHANNEL, (event) => {
    event.returnValue = { theme: state.theme }
  })
}

/**
 * Install the menu bar. The labels are Chinese (owner's 2026-12-05 ruling);
 * the template lives in `menu.mjs` so a witness can read it. The dev switch
 * is passed through so a packaged build never offers the inspector
 * (owner, 2026-12-12: the default Electron bar reads as a scaffold).
 */
function installMenu() {
  const menu = Menu.buildFromTemplate(buildMenuTemplate({ onAbout: openAbout, dev: state.dev }))
  Menu.setApplicationMenu(menu)
}

function sendStatus(status, detail = '') {
  state.status = status
  state.detail = detail
  process.stdout.write(`status ${status}${detail ? `: ${detail}` : ''}\n`)
  if (state.window !== null && !state.window.isDestroyed()) {
    state.window.webContents.send('shell:status', { status, detail })
  }
}

/**
 * The main process's half of T05: the Electron adapter.
 *
 * The decisions themselves live in `createGuardIpc` (`live-guard.mjs`) so that
 * a test can drive them with a fake sender — `main.mjs` cannot be imported by a
 * test, and a decision that only exists here is a decision whose removal no
 * witness can see, which is how the report-side origin check survived its
 * counter-mutation on 2026-11-10.
 *
 * `senderFrame` can be null after a navigation or when the frame is gone; a
 * frame the shell cannot name is refused rather than guessed at. `about:blank` —
 * the page the startup refusal shows — serialises its origin to `"null"`, so the
 * diagnostic page is a refused sender: it cannot ask the service for anything,
 * which is the property the refusal arm's witness reads.
 */
function installGuardIpc() {
  const { handleGuardRequest, handleGuardReport } = createGuardIpc({
    allowedOrigins: () => state.allowedOrigins,
    isDev: () => state.dev,
    log: (line) => process.stdout.write(`${line}\n`),
    senderOf: (event) => ({
      origin: event.senderFrame?.origin ?? null,
      send: (channel, payload) => event.sender.send(channel, payload),
      isDestroyed: () => event.sender.isDestroyed(),
    }),
    onVerdict: (guard) => { state.guard = guard },
  })
  ipcMain.on('shell:guard-request', handleGuardRequest)
  ipcMain.on('shell:guard-report', handleGuardReport)
}

/**
 * The import bridge's Electron adapter (design §7.4).
 *
 * The decision — origin, extension, size, containment, the non-overwriting
 * name — lives in `manuscript-import.mjs`, which a witness drives with a fake
 * dialog. This function only supplies the window, the dialog and the workspace
 * the supervisor was given. The dialog is attached to the window when one
 * exists; before the window is created no page can be calling this, and the
 * no-window branch keeps the handler total rather than throwing.
 */
function installImportIpc() {
  const handle = createImportIpcHandler({
    allowedOrigins: () => state.allowedOrigins,
    senderOf: (event) => ({ origin: event.senderFrame?.origin ?? null }),
    chooseFiles: () => {
      const options = importDialogOptions()
      const win = state.window !== null && !state.window.isDestroyed() ? state.window : null
      return win === null ? dialog.showOpenDialog(options) : dialog.showOpenDialog(win, options)
    },
    workspace: () => state.workspace,
    hosted: () => state.serviceUrl !== null,
    log: (line) => process.stdout.write(`${line}\n`),
  })
  ipcMain.handle(IMPORT_MANUSCRIPT_CHANNEL, handle)
}

async function boot() {
  const config = resolveRunConfig(process.env, {
    packaged: app.isPackaged,
    // A packaged build carries its own web bundle beside the asar; the
    // service serves that bundle, so the shell has to name it. Measured on
    // 2026-11-11: the package shipped the bundle and named no reader for it.
    resourcesDir: app.isPackaged ? process.resourcesPath : null,
  })
  state.dev = config.dev
  state.workspace = config.workspace
  state.serviceUrl = config.serviceUrl
  installGuardIpc()
  installImportIpc()
  installThemeIpc()
  installMenu()

  // The hosted client loads the online service directly and starts no local
  // child; the local-service mode keeps the supervisor it always had.
  let supervisor = null
  if (config.serviceUrl === null) {
    supervisor = new ServiceSupervisor({
      command: config.cliPath,
      cwd: path.dirname(config.workspace),
      logPath: defaultLogPath(process.env),
    })
    state.supervisor = supervisor
  }

  const windowStatePath = path.join(app.getPath('userData'), WINDOW_STATE_FILE)
  const remembered = readWindowState(windowStatePath, { workAreas: workAreas() })
  const { win, refusals } = createShellWindow({
    allowedOrigins: { get current() { return state.allowedOrigins } },
    // A refusal is printed, not only recorded: §5.2's "external navigation is
    // refused" is a claim a witness has to be able to see from outside.
    report: (entry) => process.stdout.write(`refused ${entry.kind} ${entry.url}\n`),
    state: remembered,
    theme: themeOf(nativeTheme),
  })
  state.window = win
  state.refusals = refusals
  state.windowStatePath = windowStatePath
  state.windowTracker = attachWindowStateTracking(win, { file: windowStatePath })
  state.detachTheme = attachThemeSync({ nativeTheme, publish: publishTheme })

  // The preload registers its listener at document start, so a status sent
  // before the page existed never reached it. After every load finishes, the
  // current state is re-sent — this is how the diagnostic strip on
  // about:blank and the strip in a freshly loaded workbench both show the
  // truth rather than the 'starting' they began with.
  win.webContents.on('did-finish-load', () => {
    sendStatus(state.status, state.detail)
    // The theme is re-sent for the same reason the status is: a publish made
    // before the page existed never reached the preload.
    win.webContents.send(THEME_CHANNEL, { theme: state.theme })
    // T05's half-loop nudges the page on every load, connected or refused.
    // The nudge is not a permission: the page asks, and this process decides
    // by the sender's origin — which is how the diagnostic page on about:blank
    // ends up as a *refused* sender rather than a page that can talk to the
    // service. The token is never read here. The hosted client has no local
    // service to probe, so the nudge is the local-service mode's.
    if (state.serviceUrl === null) {
      win.webContents.send('shell:run-guard')
    }
    if (state.window !== null && !state.window.isDestroyed() && state.guard !== 'not-run') {
      state.window.webContents.send('shell:guard-verdict', { guard: state.guard })
    }
  })

  const showDiagnostic = (detail) => {
    // The diagnostic page is the one page the shell loads that is not an
    // origin: about:blank, which carries no origin at all. It is a refusal
    // surface, not a workbench.
    sendStatus('failed', detail)
    void win.loadURL('about:blank')
    win.show()
  }

  if (config.serviceUrl !== null) {
    // The hosted client: the window loads the online service's own origin,
    // where the accounts, organizations, projects and material live. No
    // local child is started and no local workspace is named.
    const target = resolveLoadTarget(config)
    state.allowedOrigins = new Set([target.origin])
    sendStatus('connected', '')
    process.stdout.write(`service origin=${target.origin}\n`)
    await win.loadURL(target.pageUrl)
    win.show()
    process.stdout.write(`loaded ${target.pageUrl}\n`)
    return
  }

  if (supervisor === null) {
    showDiagnostic('the local service supervisor was not created')
    return
  }
  let started
  try {
    started = await supervisor.start({
      port: config.port,
      staticDir: config.staticDir,
      workspace: config.workspace,
    })
  } catch (error) {
    showDiagnostic(String(error.message ?? error))
    return
  }
  const { starting, child } = started

  // The allow-list is what the service reported, read back from the service
  // (§5.3). In dev the page's own origin joins it — the one difference the
  // dev switch makes (§4.2). Nothing here widens the service's own list:
  // this set is the shell's navigation guard, and the service's guard is
  // the service's.
  const target = resolveLoadTarget(config, starting)
  state.allowedOrigins = new Set([target.origin])
  if (config.dev) {
    state.allowedOrigins.add(new URL(config.pageUrl).origin)
  }

  const pageUrl = target.pageUrl

  // The child dying — after readiness or at any point — is a visible
  // disconnected state, never a silent respawn (§4.3's crash-after-ready row:
  // a restart is a user action, and a skeleton has no restart button yet).
  child.once('exit', (code, signal) => {
    state.childExitSeen = true
    if (state.stopping) return
    sendStatus(
      'disconnected',
      `the service child exited (code ${code}${signal ? `, signal ${signal}` : ''})`,
    )
  })

  // The strip is read by the user (the owner's 2026-12-05 ruling: the
  // interface is Chinese-primary). The address itself is the service's own
  // name for where it is, so it is drawn as it is; the words around it are
  // Chinese. Measured on the installed build 2026-12-08, the strip drew
  // `service at http://…` in English on every screen.
  // The detail is the dev build's address (owner, 2026-12-12: a delivered
  // product does not print its local URL). The preload shows it only when
  // the shell's dev switch is on; the product strip carries the word alone.
  sendStatus('connected', `本地服务：${starting.origin}`)
  process.stdout.write(`service origin=${starting.origin}\nchild pid=${child.pid}\n`)
  await win.loadURL(pageUrl)
  win.show()
  process.stdout.write(`loaded ${pageUrl}\n`)
}

async function shutdown() {
  if (state.stopping) return
  state.stopping = true
  if (state.detachTheme !== null) state.detachTheme()
  // A quit begun from the menu runs `before-quit` before the window's `close`
  // event, `app.exit` skips the close event entirely, and a renderer's
  // `window.close()` was measured on 2026-12-05 to destroy the contents
  // without delivering the window's `close` at all. So the tracker keeps the
  // last geometry it saw and this path writes that snapshot; the `close`
  // listener stays for the real window-close path.
  if (state.windowTracker !== null) {
    state.windowTracker.save()
    state.windowTracker.detach()
  }
  if (state.supervisor !== null) {
    try {
      await state.supervisor.stop()
    } catch (error) {
      process.stderr.write(`the service child survived the shell's stop: ${error.message}\n`)
      process.exitCode = 1
    }
  }
}

// §4.3's crash arm: the supervisor hooks cover the error paths, and the
// child is stopped on every one of them. `exit` is the last resort the main
// process still has.
app.on('before-quit', (event) => {
  if (state.stopping) return
  event.preventDefault()
  shutdown().then(() => app.exit(process.exitCode ?? 0))
})

process.on('uncaughtException', (error) => {
  process.stderr.write(`uncaught: ${error?.stack ?? error}\n`)
  shutdown().finally(() => process.exit(1))
})

process.on('unhandledRejection', (reason) => {
  process.stderr.write(`unhandled rejection: ${reason}\n`)
  shutdown().finally(() => process.exit(1))
})

// §4.3's second-instance row: the lock is taken before anything starts.
const gotTheLock = app.requestSingleInstanceLock()

// T08's input policy: the shell accepts no command-line input. On Windows a
// path dragged onto the shortcut or a URL handed to the process arrives in
// argv, and the second-instance event forwards it to the running shell. Both
// are refused and printed — never interpreted, never loaded, never guessed at
// (plan §5: no `file://` and no custom scheme is ever a page; §4.1: no path
// is guessed from where the process was started).
for (const argument of classifyLaunchArguments(process.argv, {
  executableCount: app.isPackaged ? 1 : 2,
}).refused) {
  process.stdout.write(`${refusalLine('argv', argument)}\n`)
}

if (!gotTheLock) {
  app.quit()
} else {
  app.on('second-instance', (_event, argv) => {
    for (const argument of classifySecondInstanceArguments(argv).refused) {
      process.stdout.write(`${refusalLine('second-instance', argument)}\n`)
    }
    if (state.window !== null && !state.window.isDestroyed()) {
      if (state.window.isMinimized()) state.window.restore()
      state.window.focus()
    }
  })

  app.whenReady().then(() => {
    boot().catch((error) => {
      process.stderr.write(`the shell failed: ${error?.stack ?? error}\n`)
      if (state.window !== null && !state.window.isDestroyed()) {
        sendStatus('failed', String(error?.message ?? error))
        void state.window.loadURL('about:blank')
        state.window.show()
      } else {
        process.exit(1)
      }
    })
  })

  app.on('window-all-closed', () => {
    app.quit()
  })
}

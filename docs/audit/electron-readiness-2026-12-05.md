# Electron shell readiness audit — 2026-12-05

**Type:** read-only audit. No file was modified, no build was run, nothing was pushed.
**Scope:** `shell/` — the Electron main process, its packaging configuration, and the
two build products the installer carries. The Python backend and the web app are
audited elsewhere; this report only asks whether the shell can carry them into an
installable Windows desktop application.

**Method.** Every claim below is anchored to a file:line or to a measured run. The
shell's own test suite was run in this worktree with Node 24 (`node --test`), all
16 test files green: 134 tests, 0 failures (`drain-witness.test.mjs` alone takes
42 s; `installer-binaries.test.mjs` reads the real NSIS bundles from the pinned
electron-builder cache). Where something could not be verified locally it is
marked **needs verification**.

---

## 1. Startup chain and its failure paths

`shell/src/` holds nine files. The chain:

```
main.mjs boot()
  ├─ resolveRunConfig(env, {packaged, resourcesDir})        config.mjs
  │    packaged: page = the service's own origin;
  │    staticDir = <resources>/web-dist; cliPath/workspace
  │    from resources/shell-env.json (shell-env.mjs) or env
  │    dev (opt-in): page = http://127.0.0.1:5173
  ├─ new ServiceSupervisor({command: cliPath, ...})        service-supervisor.mjs
  │    spawns `labcairn serve`; drains both pipes into a
  │    bounded log (E:\labcairn-local\shell-logs\service.log)
  ├─ createShellWindow({allowedOrigins})                    window.mjs
  │    BrowserWindow 1200x800, show:false, webPreferences
  │    from window-security.mjs (nodeIntegration:false,
  │    contextIsolation:true, sandbox:true)
  ├─ await supervisor.start({port, staticDir, workspace})
  │    readiness = the ServiceStarting line AND a
  │    GET /health 200 — a port answering is not a service
  │    that is ready
  └─ win.loadURL(pageUrl); on did-finish-load re-send status
     and nudge the live-guard probe (live-guard.mjs)
```

Failure paths, all of which end in the window showing a diagnostic strip on
`about:blank` (the one page the shell loads that is not an origin — it is a
refused sender and cannot talk to the service):

| Failure | What the shell does |
|---|---|
| Service refuses to start | `showDiagnostic` → `loadURL('about:blank')`, preload strip carries the message (`main.mjs:142-149`) |
| Service dies after readiness | Window shows the disconnected state; **no respawn** — a silent respawn would take a second workspace lock (`main.mjs:22-26` doc) |
| Uncaught error | Same supervisor stop runs; child is never left behind (`main.mjs:19-22` doc) |
| Normal close | `before-quit` → graceful stop signal (`SIGBREAK` on Windows), bounded wait, forced group kill; app exits only after the child's `exit` is seen (`service-supervisor.mjs:73-76`) |
| Second instance | Single-instance lock focuses the first window, starts no second service (`main.mjs:28-29` doc) |
| User-supplied argv | Every argument is refused and reported, never interpreted (`command-line.mjs:32-35`) |
| Foreign navigation / new window | Refused unless origin is in the allow-list built from `ServiceStarting`; refusals logged to stdout (`window-security.mjs`, witnessed) |

**Named gap carried forward:** port re-selection on a foreign listener is
AC-2's occupancy arm and stays open (`main.mjs:30-32` doc). What is guaranteed is
that a port the service did not report is never loaded.

---

## 2. Native capability table

A grep over `shell/src/` for `Menu`, `Tray`, `setApplicationMenu`, `nativeTheme`,
`globalShortcut`, `autoUpdater`, `zoomFactor`, `screen.` returns **nothing** —
not because one was removed, but because none was ever built. The shell is a
window-plus-service skeleton; the plan it implements (`docs/plans/
LC-P3-05-shell-implementation-plan.md`) scopes it that way on purpose.

| Capability | Present? | Evidence | What is missing |
|---|---|---|---|
| Application menu (`Menu.setApplicationMenu`) | **No** | No reference in `shell/src/`; `window.mjs:16-22` passes only width/height/show/title/webPreferences | A menu bar entirely: File/Edit/View/Window/Help scaffolding, `Cmd/Ctrl+Q`, `Ctrl+R` reload, devtools entry. On Windows the OS supplies a default close/minimize/ maximize menu, so the app is not *broken* without one — it is just not native-feeling | 
| System tray | **No** | No reference in `shell/src/` | `Tray` + `Menu.buildFromTemplate` for a tray icon; also the pattern that would carry "quit from tray" |
| About dialog | **No** (by design) | `main.mjs` doc block: diagnostics go to the preload strip, not a dialog | A native About window (`shell/about.html` + `dialog.showMessageBox` with app name/version) — cheap, and the place version + licence notices would live |
| Global / accelerator shortcuts | **No** | No reference; `command-line.mjs` refuses all argv | `globalShortcut` or `Menu` accelerators for app-level keys |
| Window state memory | **No** | `window.mjs:16-22`: fixed 1200×800, `show:false`, no `setBounds` persistence | Persisting size/position/maximized across launches (`electron-window-state` pattern or a small JSON store). Currently every launch opens the same fixed window |
| Single instance | **Yes** | `main.mjs:28-29` doc; second instance focuses the first window and starts no second service | — (witnessed) |
| Dark mode | **Shell: no** | No `nativeTheme` reference; the shell never syncs OS theme to the renderer | The web app renders its own theme (web side, out of this audit's scope); the shell does not forward `nativeTheme.shouldUseDarkColors` — on Windows this is mostly cosmetic, but a native menu/tray added later would need it |
| DPI / HiDPI | **Implicit only** | No `zoomFactor`, no `setAutoResize`, no `webContents.setZoomFactor` handling | Electron scales automatically, but nothing handles per-display DPI changes mid-run or a user zoom need. **Needs verification** on a high-DPI display; nothing in the tree asserts it |
| Crash recovery | **Partial** | Child death → disconnected state, no respawn (`main.mjs:22-26` doc). Renderer crash → Electron reloads the page by default; main-process crash → nothing | No renderer-crash handler (`render-process-gone`), no main-process restart wrapper. The deliberate no-respawn is correct for the *service* (workspace lock); the *window* has no recovery story beyond Electron's default |
| Auto-update | **No — and that is witnessed** | `update-path.test.mjs`: "an updater reaching for the network is a red tree"; `packaging-config.test.mjs` asserts no publish target, fixed `appId`/`userData` identity, no data wipe | An update path at all. The documented upgrade is *reinstall over the old install* (T09 rows D12–D18), which NSIS supports with `oneClick: false` — but no user-facing "check for update" exists, and no feed is configured |

**Reading.** Of the ten items, one is present (single instance), one is
present-but-deliberately-partial (crash recovery), one is absent-by-design with
a witness holding the absence (auto-update), and the rest are genuinely unbuilt.
None of the missing ones blocks installation or first launch; they block
"feels like a desktop application".

---

## 3. Packaging chain table

| Link | State | Evidence |
|---|---|---|
| `electron-builder.yml` — target | NSIS, `oneClick: false`, `allowToChangeInstallationDirectory: true`, `perMachine: false` (per-user) | `shell/electron-builder.yml` `nsis:` block |
| `appId` / `productName` | `org.labcairn.shell` / `LabCairn` — fixed identity so a reinstall lands in the same `userData` | same file; witnessed by `update-path.test.mjs` |
| `files` | `src/**/*` + `package.json` (the asar content) | same file |
| `extraResources` — web bundle | `../web/dist` → `web-dist` | same file |
| `extraResources` — frozen backend | `build/backend-freeze/labcairn` → `backend/labcairn` (onedir tree, O3's 2026-11-14 decision) | same file |
| `extraResources` — supply templates | `shell-env.template.json` and `labcairn-shell.cmd` travel in the package; neither is read until it exists under its live name | same file; `shell-env.mjs` doc |
| Missing-input guard | `beforeBuild: scripts/require-package-inputs.mjs` refuses the build when `web/dist` (needs `index.html`) or the freeze (needs `labcairn.exe` **and** `migrations/`) is absent or empty — measured 2026-11-11: without it, electron-builder warns and exits 0 with a frontend-less installer | guard script + `packaging-config.test.mjs` |
| NSIS includes | `nsis/includes.nsh` carries licence texts into `$PLUGINSDIR` (LGPL-2.1 §1) and `materialize-shell-env.nsh` turns the shipped template into the live `resources/shell-env.json` **at install time** — the build ships no default | `shell/nsis/`; witnessed |
| Uninstall safety | Uninstall macro deletes nothing outside the installation; `deleteAppDataOnUninstall` unset — user data survives upgrade/uninstall | `update-path.test.mjs` |
| Distribution directory | `directories.output: ${env.LABCAIRN_SHELL_DIST_DIR}` — **the caller must set it**; products never land in the tracked tree | same file |
| Signing | Deliberately absent (W28) — an unsigned per-user NSIS installer; SmartScreen will warn on first run. **Needs verification** what the owner accepts for distribution | `electron-builder.yml` header comment |

**Self-consistency check.** The chain is coherent: the installer carries the web
bundle and the frozen backend; the packaged shell reads `resources/web-dist` as
its `staticDir` (`config.mjs:49-53`) and `resources/shell-env.json` for
`cliPath: backend/labcairn` (`shell-env.mjs`); the NSIS include materializes that
file at install time, so an installed shell starts instead of refusing its first
launch. The one environment the config *cannot* guess is the workspace — the
template ships a placeholder and the owner/installer fills it (O3's mixed supply).

**Build products — measured where they exist.** This worktree carries none of
them (all three paths are gitignored); the **main checkout** `E:\LabCairn` does:

- `web/dist/` — present: `index.html`, `assets/`, `THIRD-PARTY-NOTICES`. Built by
  `web/package.json`'s `build` script (`tsc -b && vite build &&
  third-party-notices --check dist`). **Whether it is current against HEAD is
  needs verification** — it is a build product, and the repo's own rule is that a
  value that can change is re-measured.
- `shell/build/backend-freeze/labcairn/` — present: `labcairn.exe`, `_internal/`,
  `migrations/` (the onedir PyInstaller tree the guard requires). Produced by
  `node shell/scripts/build-backend-freeze.mjs` (fixed entry
  `labcairn.cli:main`, `PYDANTIC_DISABLE_PLUGINS=1` measured not assumed). Same
  staleness caveat.
- `shell/node_modules/` — present in the main checkout (`electron`,
  `electron-builder` and their `.bin` launchers). **Needs verification** in a
  fresh clone; `dist` is `electron-builder --win` and needs this tree installed.

**Test suite — run 2026-12-05, all green.** 16 test files, 134 tests, 0
failures, run with `node --test` in this worktree. Notable witnesses:
`packaging-config.test.mjs` (the input guard, the NSIS includes, the supply
templates), `update-path.test.mjs` (identity, no updater, no data wipe),
`installer-binaries.test.mjs` (the eight NSIS plug-ins' real bytes against the
pinned electron-builder checksums), `native-surface.test.mjs` (no COM/ProgID
route to a DOCX host), `drain-witness.test.mjs` (the O6 pipe-drain rule, Arm A
vs Arm B).

---

## 4. Shortest path to an installable `.exe`

Dependency order — each step needs the one before it; none needs anything not
already in the tree.

1. **Build the web bundle.** From the main checkout: `npm run build` in `web/`
   (needs `web/node_modules` — **needs verification** it is installed). This
   regenerates `web/dist`, which step 4 carries.
2. **Build the frozen backend.** `node shell/scripts/build-backend-freeze.mjs`
   from the repo root (needs Python + PyInstaller; the script fixes the entry
   point and the plugin flag). Re-run even though `shell/build/backend-freeze/`
   already exists — it is a build product against an older tree, and step 4's
   guard would pass on a stale one.
3. **Point the dist directory outside the checkout.** `LABCAIRN_SHELL_DIST_DIR`
   to a fresh directory (the config refuses to put products in the tracked tree;
   set it in the environment of step 4).
4. **Package.** In `shell/`: `npm run dist` (`electron-builder --win`). The
   `beforeBuild` guard fails loudly if either input from steps 1–2 is missing —
   that failure is a correct failure, not an obstacle. Output: a per-user NSIS
   installer, unsigned.
5. **Drill it.** Install → launch → upgrade (newer installer over the old) →
   uninstall, on a clean Windows machine, per the T09 rows D12–D18: the
   materialized `shell-env.json` names a workspace, the frozen service starts,
   the window loads the served bundle, the user's data survives the upgrade and
   the uninstall. This is the step that has never been measured end to end in
   this audit — every witness so far reads the *configuration*, not a real
   install.

**What the path does not include.** No signing (W28 stands), no auto-update
(by design), no native menu/tray/about-window (unbuilt, §2). Steps 1–4 are
mechanical; step 5 is where the real unknowns live.

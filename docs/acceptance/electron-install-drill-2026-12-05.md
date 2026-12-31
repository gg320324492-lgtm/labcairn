# The Electron shell's native surface and the five-step install drill

**Date:** 2026-12-05.
**Type:** a dated acceptance record. Every number below is a measurement taken on
this machine, labelled with the command that produced it; every claim that is a
configuration reading rather than a measurement says so.
**Scope:** `shell/` — the Electron main process, its menu, About dialog, theme
sync, window-state memory and preload theme marker, plus the packaging chain the
audit's §4 lists. The visual design of the workbench is another session's work and
is not touched here.

**Where this record comes from.** `docs/audit/electron-readiness-2026-12-05.md`
§2 named ten native capabilities, of which one was present. The owner's Phase 4
priority correction of 2026-12-05 makes the desktop application the main line, and
the interface-language ruling of the same day makes the user-facing surface
Chinese-primary while the repository stays English. This record measures the
native surface that was added and the install path that carries it.

---

## 1. What was added, and how each is witnessed

Five modules, each a pure function or an injected-dependency factory, so the
property is a Node case rather than a running app. `node --test` over
`shell/test/` ran **169 cases, 0 failures** at the tree this record describes
(the run is quoted in §6).

| Capability | Module | What the witness holds |
|---|---|---|
| Application menu (Chinese labels) | `shell/src/menu.mjs` | The five Windows menus in order, every user-visible label carrying Han characters, the audit's missing chords (`Ctrl+Q`, `Ctrl+R`, `Ctrl+Shift+I`, `F1`, `Ctrl+W`) all declared and unique, every leaf a role or a click — no dead button, and `main.mjs` installs the template it was handed. |
| About dialog | `shell/src/about.mjs` | The product name and the build's own versions, no URL in the text (the shell names no host but loopback), a missing fact refused rather than shown blank, and the dialog modal to the window when there is one. |
| System theme | `shell/src/theme.mjs` | The reported theme, the window background per theme, the current theme published at attach time and again on every system change, and a detach that stops the publications. |
| Window-state memory | `shell/src/window-state.mjs` | A first run opens the default; a remembered rectangle on a monitor that is gone loses its position but keeps its size; a sub-minimum size is refused; a missing, corrupt or unreadable file is a first run, never an error; the write is a temp file plus a rename; a save that throws does not stop the window closing. |
| Window construction | `shell/src/window-options.mjs` | The default 1200x800 first launch, a remembered size and position, the minimum size, `show: false` and the theme's background colour. |
| Single instance | `shell/src/main.mjs` | Pre-existing (`main.mjs`'s `requestSingleInstanceLock`, second-instance focus); the audit's §2 table records it present and it is unchanged. |

The preload gained one listener: `shell:theme` marks
`document.documentElement[data-shell-theme]`, validated against the two values so
an unknown theme is dropped rather than written (`shell/test/preload-mount.test.mjs`
holds it). The status strip's labels became Chinese; the machine-readable state
stays on `data-shell-status` and `data-shell-guard`, so the rehearsals read the
state and not a sentence.

**What the menu does not do.** It carries no placeholder item: every leaf is a
role Electron handles or the About click. There is no tray icon (the audit listed
one; it is not part of this batch — a tray needs an icon asset and a
close-to-tray policy, and neither is decided), and no global-shortcut registration
beyond the menu accelerators, which are app-scoped by construction.

---

## 2. Step 1 — the web bundle (measured)

```
web$ pnpm install --frozen-lockfile
web$ pnpm run build
```

Output, printed live:

```
dist/index.html                   0.60 kB │ gzip:   0.38 kB
dist/assets/index-Bxr0IuIA.css   23.99 kB │ gzip:   3.88 kB
dist/assets/index-CRCK5bmB.js   346.74 kB │ gzip: 100.84 kB
third-party-notices: THIRD-PARTY-NOTICES is in order
```

Exit **0**. The bundle is `web/dist/` with `index.html`, `assets/` and
`THIRD-PARTY-NOTICES` — the three entries `shell/scripts/require-package-inputs.mjs`
requires.

## 3. Step 2 — the frozen backend (measured)

```
repo$ node shell/scripts/build-backend-freeze.mjs
```

Printed by the script:

```
freeze: ok
  pyinstaller 6.22.3
  entry labcairn.cli:main
  bundle ...\shell\build\backend-freeze\labcairn
  exe    ...\shell\build\backend-freeze\labcairn\labcairn.exe
  bytes  225791940
  seconds 160.4
```

Measured over the produced tree:

| what | value |
|---|---|
| files in the bundle | 2,851 |
| bytes in the bundle | 225,791,940 |
| `labcairn.exe` bytes | 44,666,346 |
| `labcairn.exe` sha256 | `06e138bfaf71054af0d308bcf1c2862c8cb0cf83e5a14f98dca213d4cb0a08c8` |
| `migrations/` present | yes (`alembic.ini`, `env.py`, `script.py.mako`, …) |

PyInstaller is a freeze-time tool and stays out of `pyproject.toml`; it was
installed into the checkout's own `.venv` (`uv pip install pyinstaller`, version
printed above) before this run.

## 4. Step 3 — the dist directory (measured)

The caller names it, outside the checkout:

```
LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/native-surface-20261205
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Created empty before the build. `electron-builder.yml`'s `directories.output`
reads this variable, so no packaging product lands in the tracked tree.

## 5. Step 4 — electron-builder (measured)

```
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/native-surface-20261205 \
       pnpm exec electron-builder --win
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Exit **0**. The `beforeBuild` guard (`scripts/require-package-inputs.mjs`)
accepted both inputs (steps 1–2 above). Products, printed by the tool and
measured afterwards:

| what | value |
|---|---|
| installer | `E:/labcairn-local/dist/native-surface-20261205/LabCairn Setup 0.1.0.exe` (removed in the owner-approved 2026-12-31 cleanup) |
| installer bytes | 233,658,482 |
| installer sha256 | `a021ca3957828af24191ab3f94e14cd05f029feb071a1ff47d8438a550e0a6a6` |
| `win-unpacked` bytes | 609,867,082 |
| `resources/app.asar` bytes | 1,957,206 |
| `resources/web-dist/` | `index.html`, `assets/`, `THIRD-PARTY-NOTICES` |
| `resources/backend/labcairn/` | `labcairn.exe`, `_internal/`, `migrations/` |
| `LabCairn.exe` version resource | `ProductVersion 0.1.0.0`, `FileVersion 0.1.0`, `ProductName LabCairn` |
| signing | skipped — "no code signing certificate configured" (W28) |
| icon | default Electron icon ("application icon is not set") |

The `web-dist` bundle the installer carries is byte-identical to the one step 1
built (`sha256 9977048754d05cb9baa450cc994844a7ff39aebc3ecf282a0c6cc54687515f2f`
for `assets/index-CRCK5bmB.js`, both sides printed).

---

## 6. The witness runs this record quotes

- `shell$ node --test test/*.test.mjs` → **171 tests, 0 failures** (Node v24.16.0), 21 test files.
- `pytest tests/test_no_reference_leakage.py tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py` → **128 passed**. The shell's Chinese strings are pinned as `product-vocabulary` in `tests/cjk_run_classes.json`, and the longest-run and whole-load pins in the two companion files carry the new files.
- `pytest tests/test_ci_shard_coverage.py tests/test_shell_ci.py` → **72 passed, 2 skipped** (the two skips are the case-floor anchor checks, which cannot be asked until this record's commit exists; see §9). No Python test file changed, so no cost re-measurement was triggered.
- `pytest tests/test_record_citations.py` → **17 passed**.

---

## 7. Step 5 — the install drill (measured)

Driven as plain commands against this development machine, not a clean VM. The
T09 checklist's D-rows target a clean machine; what is measured here is the
install/launch/upgrade/uninstall chain on a machine that already had the product
installed and uninstalled once.

### 7.1 Install

```
> LabCairn Setup 0.1.0.exe /S
installer exit 0
```

No UAC prompt (per-user, `perMachine: false`). Installed to
`%LOCALAPPDATA%\Programs\LabCairn`. HKCU uninstall entry:
`DisplayName: LabCairn 0.1.0`, `DisplayVersion: 0.1.0`.

**The installer materializes `resources/shell-env.json`** — read live after
install:

```json
{
  "cliPath": "backend/labcairn/labcairn.exe",
  "workspace": "%APPDATA%\\@labcairn\\workspace"
}
```

The build ships only the template; the NSIS include
(`nsis/materialize-shell-env.nsh`) turns it into the live file at install time.
This is the difference from the 2026-11-14 drill, where the live file was absent
and the installed shell refused its first launch.

### 7.2 Launch

The installed `LabCairn.exe` was started with a remote-debugging port and a
private `--user-data-dir`, and the page it loaded was read over CDP. Printed:

```
TARGET "http://127.0.0.1:49517/"
stripStatus "connected"
stripLabel  "LabCairn — 已连接"
stripDetail "service at http://127.0.0.1:49517"
bridgeStatus "connected"
stripGuard  "401 session_required"
dom { hasBody: true, hasDoctype: true, hasRoot: true, rootChildren: 1 }
THEME "dark"
TITLE "LabCairn — local research workbench"
```

The frozen backend started, the service bound a free loopback port, the window
loaded the served bundle, the preload strip reads **connected in Chinese**, and
the system theme (dark on this machine) reached the renderer as
`document.documentElement[data-shell-theme] = "dark"`.

**The native menu bar is present on the installed build.** Read through Windows
UI Automation, the window's menu bar exposes five items, in order:
`文件 | 编辑 | 视图 | 窗口 | 帮助`. A screenshot of the installed window
(`installed-window.png`, kept outside the repository) shows the same bar above
the Chinese status strip.

**What was not triggered by automation: the About dialog.** Both the `F1`
accelerator and the standard Alt-menu keyboard navigation were sent to the
foreground window, and neither opened `dialog.showMessageBox`. The About item's
click handler and its text are witnessed by `shell/test/about.test.mjs` (four
cases: the versions, no URL, a missing fact refused, modal-to-window), but **the
dialog opening in the installed build was not observed**. It is listed as a
configuration-complete capability, not a measured one, in §9.

### 7.3 Window geometry memory

Three runs against the installed build, each with a private user-data directory:

| run | how the window was closed | state file written | contents |
|---|---|---|---|
| A | real window close (WM_CLOSE, what the ✕ sends) | yes | `{width:1201, height:802, x:497, y:193, maximized:false}` |
| B | renderer `window.close()` | yes | the same rectangle |
| C | B, then relaunch | — | the second launch opened at `497,193 1201x802`, the stored rectangle |

Run B is the reason `attachWindowStateTracking` keeps the geometry in memory and
the quit path writes the snapshot: the first build measured on 2026-12-05 wrote
**no** state file on `window.close()` — the renderer's close destroyed the
contents without delivering the `BrowserWindow`'s `close` event. The fix and its
witness (`window-state.test.mjs`, 14 cases, including "the last geometry is kept
in memory and written by the quit path") landed before the installer in this
record was rebuilt.

### 7.4 Single instance

A second `LabCairn.exe` with the same `--user-data-dir` exited **0** within the
bounded wait, and the first instance's page-target count stayed at **1** — no
second window, no second service.

### 7.5 Upgrade (reinstall over the old install) and uninstall

```
> LabCairn Setup 0.1.0.exe /S          # over the existing installation
reinstall exit 0
```

User data before and after the reinstall: `6 files, 670,249 bytes` under
`%APPDATA%\@labcairn\workspace`, identical. The HKCU entry still read
`LabCairn 0.1.0`.

```
> "Uninstall LabCairn.exe" /S /currentuser
uninstall exit 0
```

After uninstall: the installation directory is gone, the HKCU uninstall entry
count is **0**, and `%APPDATA%\@labcairn\workspace` still holds the same
`6 files, 670,249 bytes`. User data survives the uninstall, as
`shell/test/update-path.test.mjs` asserts for the configuration.

The product was then reinstalled (`install exit 0`) so the machine is left in the
installed state.

---

## 8. What this record does not claim

- **No signing.** W28 stands; the installer is unsigned and SmartScreen warns on
  first run. The build printed "no code signing certificate configured" at each
  signable step.
- **No auto-update.** The update path is a reinstall over the old install; no feed
  is configured and `shell/test/update-path.test.mjs` refuses one.
- **No tray icon.** The audit listed one; it is not in this batch. A tray needs an
  icon asset and a close-to-tray policy, and neither is decided.
- **No custom application icon.** The installer and the exe carry Electron's
  default icon ("application icon is not set"); an icon asset is design work.
- **No clean-machine drill.** This is the development machine. The T09 clean-VM
  rows D12–D18 are still the place where a first-install-on-a-fresh-OS result
  would be measured.
- **The web page's body is not this task's.** The loaded bundle is the web tree's;
  the page rendered whatever task the existing workspace holds. Only the shell's
  own surfaces — menu bar, status strip, theme marker — are measured here.

---

## 9. What is measured, and what is only configured

| capability | status |
|---|---|
| Native menu bar with Chinese labels, installed build | **measured** (UI Automation: five menus in order; screenshot) |
| Status strip in Chinese, installed build | **measured** (CDP: `LabCairn — 已连接`) |
| System theme reaching the renderer, installed build | **measured** (`data-shell-theme = "dark"`) |
| Window geometry saved and restored, installed build | **measured** (runs A, B, C above) |
| Single instance, installed build | **measured** (second process exits, one window) |
| Install / reinstall / uninstall, user data preserved | **measured** (§7.1, §7.5) |
| About dialog opening from the menu | **configuration only** — text and click handler witnessed in Node; the dialog did not open under automated key/mouse input |
| Menu accelerators (`Ctrl+Q`, `Ctrl+R`, `Ctrl+Shift+I`) | **configuration only** — declared and witnessed as template entries; not pressed in the installed build |
| Minimize / maximize / restore, window-state under them | **configuration only** — `maximized` is stored and re-applied; not exercised interactively |
| Tray icon | **absent** (not in this batch) |
| DPI handling | **implicit** — Electron's own; the drill machine runs at 168 dpi and the window rendered correctly, but no per-display DPI change was exercised |

---

## 10. The commit this record travels with

The case-floor anchor in `tests/test_shell_ci.py` names this record's commit, and
the two anchor checks skip until that commit exists. They are re-run after the
commit and the table is the one the tree holds.

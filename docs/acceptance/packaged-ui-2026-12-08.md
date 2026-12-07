# The workbench UI in a Windows installer — build, identity, and a five-step walk

**Date:** 2026-12-08.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-08 with the command quoted beside it; configuration
readings say so where they are readings rather than measurements.
**Scope:** packaging the tree's current `web/dist` and a freshly frozen
backend into an unsigned NSIS installer, installing it, launching it, and
checking that the window shows the interface the tree carries.

**Why this record exists.** `docs/handoff/CURRENT.md` (2026-12-08) records
that the UI plan's nine steps are in `web/src` while the newest installer,
`native-surface-20261205`, carries a `resources/web-dist` with **no Han
characters at all** and no top bar, settings surface or manuscript route.
The checkout's own `web/dist` was older than the outline, multi-source
workspace and suggestion-grounds commits. This record replaces that reading
with a build from the current tree and measures the result.

---

## 1. Build inputs and toolchain

Commands, in order, from `E:\LabCairn` with the working tree clean at
`012cae0b` (`git status --short` printed nothing before the first command):

```
web$ pnpm run build
repo$ node shell/scripts/build-backend-freeze.mjs
repo$ node shell/scripts/require-package-inputs.mjs          # exits 0
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261208 \
       pnpm exec electron-builder --win
```

`web/package.json`'s `build` script is `tsc -b && vite build && node
scripts/third-party-notices.ts --check dist`. Its output:

```
dist/index.html                   0.60 kB
dist/assets/index-DWxAYHlU.css   57.19 kB
dist/assets/index-NqC-V9GY.js   430.42 kB
third-party-notices: THIRD-PARTY-NOTICES is in order
```

**PyInstaller is a freeze-time tool and stays out of `pyproject.toml`.** The
project venv did not carry it at the start of this run; it was installed with
`uv pip install --python .venv/Scripts/python.exe pyinstaller` (version
6.22.3). The freeze took **134.4 s** and printed:

```
freeze: ok
  pyinstaller 6.22.3
  entry labcairn.cli:main
  bundle E:\LabCairn\shell\build\backend-freeze\labcairn
  exe E:\LabCairn\shell\build\backend-freeze\labcairn\labcairn.exe
  bytes 226167763
```

The build-input guard was run both as its own script and as the
`beforeBuild` hook; it printed:

```
the web bundle is present: E:\LabCairn\web\dist
the frozen backend is present: E:\LabCairn\shell\build\backend-freeze\labcairn
```

Toolchain read from the commands themselves:

| tool | version |
|---|---|
| Node | v24.16.0 |
| pnpm | 9.15.9 |
| electron-builder | 26.18.0 |
| Electron | 45.2.3 (printed by the build) |
| Vite | 8.3.4 |
| TypeScript | 5.9.3 |
| Python | 3.12.13 |
| PyInstaller | 6.22.3 |

`node --test test/packaging-config.test.mjs` in `shell/` ran **19 tests, 0
failures**, including the guard's own cases and the install-time
`shell-env.json` materialization.

---

## 2. The installer's identity

Fields follow `docs/releases/phase-4-baseline-record-2026-12-06.md` §1/§2.

- **Version and source commit:** version `0.1.0` (`shell/package.json`);
  source tree `012cae0b` with `git status --short` empty when the web
  bundle was built at 01:37. **The checkout's `HEAD` moved during the run**:
  `cbb8bb1e` landed at 01:38:17 and touches only
  `docs/ci/external-paths.json` (`git show --stat cbb8bb1e`), so the bytes
  packaged are the tree at `012cae0b` plus that unrelated documentation
  commit.
- **Installer identity:** `E:/labcairn-local/dist/packaged-ui-20261208/LabCairn Setup 0.1.0.exe`,
  sha256 `39156c7d832e4c9883dd80d0ae6b5c28ea051781bfd6d67b4bf3dbed65cb1d84`,
  **354,578,387 bytes** (`sha256sum`, `stat -c '%n %s'`). Unsigned — the
  build printed "no code signing certificate configured" for the installer,
  the unpacked exe and the frozen backend; the default Electron icon is used.
- **Data and API compatibility:** the packaged migration chain ends at
  **`0037_review_suggestion_grounds.py`**
  (`down_revision = "0036"`), read from
  `shell/build/backend-freeze/labcairn/migrations/versions/`.
- **Routes:** **five** — `#/import`, `#/manuscripts`, `#/review`, `#/apply`,
  `#/learning` (measured in the bundle JS, §3).
- **New capabilities:** the current tree's interface — top bar, settings
  surface, manuscript list, review screen with per-item preview, outline,
  multi-source workspace — inside the installer, which no earlier installer
  on this machine carries.
- **Fixes:** none; this is a packaging run, not a product change.
- **Open limits:** no code signing, default icon, and the gaps listed in §6.
- **Rollback:** uninstall through the per-user NSIS uninstaller; data under
  `%APPDATA%\@labcairn` is outside the installation (the uninstaller is not
  exercised in this run).

Other measured products:

| what | value |
|---|---|
| `win-unpacked` bytes | 984,542,980 |
| `resources/app.asar` bytes | 1,990,433 |
| `resources/backend/labcairn/labcairn.exe` bytes | 44,701,457 |
| installer block map | `LabCairn Setup 0.1.0.exe.blockmap` (same directory) |

---

## 3. Three copies of the bundle, measured against each other

The same six measurements were taken on the checkout's `web/dist`, the
packager's `win-unpacked/resources/web-dist`, and the installed
`E:/labcairn-local/install/packaged-ui-20261208/resources/web-dist`. The
marker counts are `grep -o -- "<marker>" assets/*.js | wc -l` summed over the
JS assets; the Han count is the number of characters in the CJK Unified
Ideographs block (U+4E00–U+9FFF) over the same text.

| measurement | `web/dist` | packaged `web-dist` | installed `web-dist` |
|---|---|---|---|
| `index.html` sha256 | `7f6292b0…c1a99a` | `7f6292b0…c1a99a` | `7f6292b0…c1a99a` |
| `index-DWxAYHlU.css` sha256 | `767f2390…345af3` | `767f2390…345af3` | `767f2390…345af3` |
| `index-NqC-V9GY.js` sha256 | `af2fd988…37a1cc` | `af2fd988…37a1cc` | `af2fd988…37a1cc` |
| JS bytes | 430,426 | 430,426 | 430,426 |
| Han characters in JS | **5,925** | **5,925** | **5,925** |
| `top-bar` | 7 | 7 | 7 |
| `settings` | 32 | 32 | 32 |
| `#/import` | 1 | 1 | 1 |
| `#/manuscripts` | 1 | 1 | 1 |
| `#/review` | 1 | 1 | 1 |
| `#/apply` | 1 | 1 | 1 |
| `#/learning` | 1 | 1 | 1 |
| `outline` | 10 | 10 | 10 |
| `manuscript` | 69 | 69 | 69 |
| `record__` | 177 | 177 | 177 |
| files in `web-dist` | 5 | 5 | 5 |

All three copies are **byte-identical**; the installer carries the bundle
the tree builds. Files present on all three: `index.html`,
`THIRD-PARTY-NOTICES`, `assets/index-DWxAYHlU.css`,
`assets/index-NqC-V9GY.js`.

For contrast, the earlier reading stands: `native-surface-20261205`'s
`resources/web-dist` carried **0 Han characters** and no structural marker
of the interface.

---

## 4. Install

Silent per-user NSIS install into a directory of its own, so no earlier
installation is mixed into the measurement:

```
powershell> Start-Process -FilePath "E:\labcairn-local\dist\packaged-ui-20261208\LabCairn Setup 0.1.0.exe" `
              -ArgumentList "/S","/D=E:\labcairn-local\install\packaged-ui-20261208" -Wait
```

Exit **0**. The install materialized its own configuration, as the NSIS
include intends (a template is not a default):

```
E:/labcairn-local/install/packaged-ui-20261208/resources/shell-env.json
{
  "cliPath": "backend/labcairn/labcairn.exe",
  "workspace": "%APPDATA%\\@labcairn\\workspace"
}
```

`resources/` after install: `app.asar`, `app.asar.unpacked`, `backend`,
`elevate.exe`, `labcairn-shell.cmd`, `shell-env.json`,
`shell-env.template.json`, `web-dist`.

---

## 5. Launch and the window

Launched with Chromium's debugging port so the rendered DOM could be read:

```
powershell> Start-Process "E:\labcairn-local\install\packaged-ui-20261208\LabCairn.exe" `
              -ArgumentList "--remote-debugging-port=9333","--user-data-dir=E:\labcairn-local\install\uprofile-20261208"
```

The shell's own argv classifier **refused both switches** in its log
(`refused argv --remote-debugging-port=9333`, `refused argv
--user-data-dir=…`) — they are not shell options — but Chromium honored the
port anyway; that is a side effect of Electron's pass-through, not a
supported launch mode, and the shipped app never receives them. Its stdout:

```
status connected: service at http://127.0.0.1:55873
service origin=http://127.0.0.1:55873
child pid=14580
loaded http://127.0.0.1:55873/
guard-request granted origin http://127.0.0.1:55873
mutation refused: 401 session_required (sender origin http://127.0.0.1:55873)
```

The debugging target, read from `http://127.0.0.1:9333/json/list`:

```
title: "LabCairn — local research workbench"
url:   "http://127.0.0.1:55873/#/import"
```

The rendered DOM, read through `Runtime.evaluate` at three hashes:

| hash | `document.title` | top bar present | headings (English rendering) | Han chars in `innerText` |
|---|---|---|---|---|
| `#/import` (initial) | `LabCairn — local research workbench` | yes (`.top-bar`) | "Import manuscripts" | 256 |
| `#/manuscripts` (navigated) | same | yes | "Your manuscripts", the workspace title, "Other manuscripts" | 133 |
| `#/review` (navigated) | same | yes | "5 remarks", "Manuscript", "Remark 1 / 5" | 304 |

The window reported the connected service in its own status line (the
Chinese for "connected" beside the product name). Each route change is one
hash change and each route rendered its own screen: the import steps, the
manuscript list with a count of pending remarks, and the per-item review
screen.

The manuscripts page showed a sample-data banner — Chinese text saying the
local service answered but returned no rounds, so the page's numbers and
quoted remarks come from the sample round — because the pre-existing
`%APPDATA%\@labcairn\workspace` carries sample rounds from earlier drills.
The installer did not create a fresh workspace, and this run did not clear
that data.

The window was closed with `Stop-Process`, not through the menu or
`Ctrl+Q`; the child service survived that kill (`labcairn` pid 14580 was
still listed) and was stopped separately.

---

## 6. What this run did not verify

- **No screenshot.** `Page.captureScreenshot` did not return within 60 s and
  the attempt was abandoned; the evidence above is DOM text, not pixels.
- **Graceful quit was not exercised.** The main process was killed, and the
  child service outlived it; whether `app.quit()` stops the child cleanly
  (the supervisor's own unit cases say so, but this packaged run did not
  show it) is unverified here.
- **Uninstall and upgrade were not exercised.** The installer was installed
  into a fresh directory; the uninstaller, the per-user data preservation
  rule and installing over an existing version were not run.
- **Only three of the five routes were opened.** `#/apply` and `#/learning`
  are present in the bundle (counted in §3) but no navigation to them was
  performed in the packaged window.
- **The remote-debugging switches are not a supported launch mode** and were
  refused by the shell; the normal launch path (no arguments) was not
  separately timed or observed.
- **No signing and no icon.** Both are known limits (W28), unchanged by
  this run.
- **The installer is not on the protected delivery path.** It was built
  locally; no CI run, push or pull request was made.

---

## 7. Reproduction

```
cd /e/LabCairn
git status --short                      # expect empty
cd web && pnpm run build
cd ..
node shell/scripts/build-backend-freeze.mjs
node shell/scripts/require-package-inputs.mjs
cd shell
LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261208 \
  pnpm exec electron-builder --win
sha256sum "E:/labcairn-local/dist/packaged-ui-20261208/LabCairn Setup 0.1.0.exe"
```

The numbers above are 2026-12-08's. A later tree builds a different bundle,
and a different digest is a different installer.

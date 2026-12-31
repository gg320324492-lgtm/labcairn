# The workbench UI in a Windows installer — build, identity, and a five-step walk

**Date:** 2026-12-08.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-08 with the command quoted beside it; configuration
readings say so where they are readings rather than measurements.
**Scope:** packaging the tree's current `web/dist` and a freshly frozen
backend into an unsigned NSIS installer, installing it, launching it, and
checking that the window shows the interface the tree carries. **A second
pass the same day (§5a) measured the four steps §6 named, found English
sentences on two screens, repaired them, rebuilt the installer and
re-measured it.**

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
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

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
  the unpacked exe and the frozen backend; the default Electron icon is used. This path was removed in the owner-approved 2026-12-31 cleanup.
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
**Pointer (2026-12-09):** this install directory is **not on disk**; the 2026-12-09 rebuild replaced it in place ([packaged-ui-2026-12-09.md](packaged-ui-2026-12-09.md)).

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
**Pointer (2026-12-09):** this install directory is **not on disk**; the 2026-12-09 rebuild replaced it in place ([packaged-ui-2026-12-09.md](packaged-ui-2026-12-09.md)).
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Exit **0**. The install materialized its own configuration, as the NSIS
include intends (a template is not a default):

```
E:/labcairn-local/install/packaged-ui-20261208/resources/shell-env.json
{
  "cliPath": "backend/labcairn/labcairn.exe",
  "workspace": "%APPDATA%\\@labcairn\\workspace"
}
```
**Pointer (2026-12-09):** this path is **not on disk**; the 2026-12-09 rebuild replaced the installation in place ([packaged-ui-2026-12-09.md](packaged-ui-2026-12-09.md)).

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
**Pointer (2026-12-09):** this path is **not on disk**; the 2026-12-09 rebuild replaced the installation in place ([packaged-ui-2026-12-09.md](packaged-ui-2026-12-09.md)).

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

## 5a. The second pass — the English the first pass drew, and the four unverified steps

**This section was written the same day, after the first pass's §6 was
read.** §6 named four things the first run did not do. Doing them found a
real interface defect the first pass had drawn but not judged, so this
section carries both: the defect and its repair, and the four steps.

### 5a.1 The defect: English sentences on two mounted screens

The first pass read `document.body.innerText` at three hashes and wrote the
Han count beside it. It did not read the sentences. On the installed
build the delivery centre (`#/apply`) drew, in English:

> The service refused the preview for the round `proj-lc-p4-cap /
> ver-baseline-04`, so this centre draws no measurement for it. The panels
> the service did not answer are drawn from the sample fixture (…), and
> exports clicked there save fixture bytes.

and the review desk (`#/review`) drew `Live data — read from the service's
/review routes …` and `Fixture data — …` in the same way. **The interface
is Chinese-primary** (`docs/ROADMAP.md`, the owner's ruling of 2026-12-05;
ui-spec §8: "every label, button, panel title, status and message a reader
sees is Chinese"). These are messages a reader acts on — they say whether
the numbers on the screen are the workspace's or a sample's.

**Why the tree was green over it.** `web/src/app/strings.test.ts` holds
"the interface words are Chinese, every one of them" by walking `TEXT` and
`PHASE_STATES`. The sentences were written straight into the two screens'
JSX, in no table, so the rule could not see them. That is the project's own
shape: *a rule about the words a reader sees cannot be held by a test that
only reads the file the words were supposed to live in.*

The same pass found two more of the kind on every screen: the status strip
read `service at http://127.0.0.1:…` and `会话守卫：401 session_required`,
and the window title was `LabCairn — local research workbench`.

### 5a.2 The repair

| what | where | now |
|---|---|---|
| the delivery centre's four notes | `TEXT.apply.dataSource` (`web/src/app/strings.ts`) | Chinese, and in the table |
| the review desk's three notes | `TEXT.review.dataSource` | Chinese, and in the table |
| the status strip's detail | `shell/src/main.mjs:321` | `本地服务：<origin>` |
| the guard verdict's shell-minted words | `shell/src/preload.cjs` `guardWords()` | `未运行` / `已拒绝：…` / `失败 …`; `401 session_required` stays as the service spells it (ui-spec §8) |
| the window title | `web/index.html:9` | `LabCairn — 本地研究工作台` |

**A new witness holds the property the old one could not.**
`web/src/app/screenWords.test.ts` parses every shipped `.ts`/`.tsx` with
the TypeScript compiler the build already uses and reads two places a
reader's words can be: a `JsxText` node, and a string literal in a spoken
attribute (`aria-label`, `aria-description`, `title`, `alt`,
`placeholder`). Four or more ASCII words and no Han is a sentence; ids,
hashes, route names, reason codes and class names are below that bar or
outside the attributes it reads. **Its own case is a witness of the
witness** — a detector that reads nothing reports nothing. The mutation
check: putting `Live data — read from the service's /review routes` back
into `ReviewDeskView.tsx` reddened this file and nothing else; restoring it
returned the file to green.

**The test's first two shapes were wrong, and the failures are recorded
here because they are what the tree taught.** A regular expression matching
`>text<` matched comparison operators, generics and arrow returns across
the whole tree; an attribute scan without the spoken-attribute set called
`className="panel__note review-desk__fixture-note"` an English sentence.
Neither was the property. The AST parse with a named attribute set is.

### 5a.3 The rebuilt installer, measured

| measurement | first pass | second pass |
|---|---|---|
| installer sha256 | `39156c7d…65cb1d84` | `4dd0ccd0895b593e4b63fe395d6ee7599085b096c0c3850d2038497ffa919a0b` |
| installer bytes | 354,578,387 | **354,578,951** |
| bundle JS sha256 | `af2fd988…37a1cc` | `cead4b17…b5255d02` |
| bundle JS bytes | 430,426 | **429,940** |
| Han characters in the bundle | 5,925 | **6,149** |
| `Live data` / `Fixture data` in the bundle | present | **absent** |
| `实时数据` / `样例数据` in the bundle | absent | **present** |
| installed `document.title` | `LabCairn — local research workbench` | `LabCairn — 本地研究工作台` (7 Han) |
| the strip's detail | `service at http://…` | `本地服务：http://…` |

The bundle got **smaller** as it gained Han, because the inline JSX (tags,
whitespace and `<code>` elements) was replaced by one string per case.

### 5a.4 The four steps §6 said were not taken

**A screenshot.** `Page.captureScreenshot` returned this time (the first
pass's attempt timed out at 60 s). One PNG of the installed window at
`#/apply`: **179,979 bytes, 2099 × 1322**, sha256
`910f80cebab5afd835f9fb84a5285663a22a6fed2c61eee5c49c85574978a9c2`, kept
outside the repository at
`E:/labcairn-local/install/packaged-window-20261208c.png`. It shows the
Chinese notes, the top bar, the phase rail and the delivery centre's four
deliverable cards. **The screenshot is a pixel record of one window; it is
not a usability measurement, and G1-2 stays PENDING.**

**A graceful quit.** The first pass killed the main process and the child
survived. This pass sent `WM_CLOSE` to the window (the close a menu quit
or the title bar's X sends), and then:

```
shell alive: False
child 25688 alive: False
labcairn.exe count: 0
LabCairn.exe count: 0
service port: 000 (curl exit 7, connection refused)
```

Measured on the freshly reinstalled build with no debugging switches, so
this is the shipped launch path: **the quit stops the child service**, and
the port stops answering. The first pass's reading was a property of
`Stop-Process`, not of the shell.

**An upgrade (install over an existing installation).** The same installer
run again over the existing install, silently: **exit 0**, and the file
count before and after was **3,065 → 3,065**. The uninstall entry kept
`DisplayName = LabCairn 0.1.0` and its uninstall string unchanged. No
second entry appeared.

**An uninstall, and the data rule.** The uninstaller run silently:
**exit 0**, the installation directory **gone**, and the per-user data
**preserved** — `%APPDATA%\@labcairn\workspace\labcairn.db` still there
with its digest **unchanged** (`b7298b8658bb0a9f…cb39212`, measured
before and after). The uninstall entry disappeared from
`HKCU\…\Uninstall`.

**One thing the silent install does that a person would notice.** A silent
install with **no `/D=`** went to
`%LOCALAPPDATA%\Programs\LabCairn` rather than the previous directory, and
the uninstall entry then pointed at the new path. That is NSIS's
per-user default, and the interactive installer shows the directory page;
but a scripted install that omits `/D=` and expects the old directory is
wrong about where the app landed. Recorded because it was found by doing
it, and because the record's own paths would have gone stale without it.

**The two unopened routes.** `#/apply` and `#/learning` were both opened
in the packaged window. `#/apply` drew its four deliverable cards and its
Chinese note; `#/learning` drew the multi-source workspace's own frame —
and, as §5a.1's first screenshot shows, **that frame has no top bar**, which
is by design (`Workbench.tsx:227`: the learning workspace has its own frame
and the revision frame's top bar belongs to a round). The learning screen
read 410 Han characters and no English sentence.

---

## 6. What this run did not verify

**This list is the first pass's, as it was written.** The second pass
(§5a.4) took the first four items and measured them; each carries the
outcome here, and the item is kept rather than deleted so a reader can see
what the first pass could not say.

- **No screenshot** — **taken in the second pass**: 179,979 bytes,
  2099 × 1322, §5a.4. The first pass's attempt timed out at 60 s.
- **Graceful quit was not exercised** — **exercised in the second pass** on
  the shipped launch path: the child service stopped and the port stopped
  answering (§5a.4).
- **Uninstall and upgrade were not exercised** — **both exercised in the
  second pass**: upgrade exit 0 with the file count unchanged; uninstall
  exit 0 with the per-user workspace and its digest preserved (§5a.4).
- **Only three of the five routes were opened** — **the other two were
  opened in the second pass**: `#/apply` and `#/learning` (§5a.4). Between
  the two passes all five have been opened in a packaged window;
  `#/learning` has no top bar by design.
- **The remote-debugging switches are not a supported launch mode** and were
  refused by the shell; the second pass's graceful-quit case ran on the
  **normal launch path** (no arguments), so that path was observed — but
  its startup time was not measured.
- **No signing and no icon.** Both are known limits (W28), unchanged by
  this run.
- **The installer is not on the protected delivery path.** It was built
  locally; no CI run, push or pull request was made.
- **The interface was read as text, not judged as a design.** The second
  pass found and repaired English sentences on two screens (§5a.1), which
  is a defect a text reading can catch. It cannot say whether the screens
  are *good*: spacing, hierarchy, focus order and the feel of the workbench
  are not measured here, and **G1-2 (a person's usability judgement) stays
  PENDING.**
- **The window was closed by a window message, not by the menu's Quit or
  the keyboard shortcut.** `WM_CLOSE` is the same close the title bar's X
  sends and it goes through `before-quit`; the menu item and `Ctrl+Q` were
  not separately pressed.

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
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The numbers above are 2026-12-08's. A later tree builds a different bundle,
and a different digest is a different installer. **The second pass's build
(§5a) is a different installer from the first pass's** — the interface
sentences moved into the string table, so the bundle and the installer
digest both changed. Its commands are the same, with
`packaged-ui-20261208c` as the output directory.

**The uninstall drill needs the install put back.** The second pass
uninstalled the app to measure the uninstaller, and the record's own paths
under `E:/labcairn-local/install/` are read by
`tests/test_external_path_references.py`; the original installer was run
back into the same directory afterwards, so the ledger and the disk agree.

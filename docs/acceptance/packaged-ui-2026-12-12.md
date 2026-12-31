# The packaged workbench: upgrade, uninstall, graceful quit and the light applied state

**Date:** 2026-12-12.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-12 with the command quoted beside it.
**Tree:** branch `claude/stoic-hopper-7925db`, a worktree over `e759f056`
(current `main`). The installer was built from that tree; this record is its
only repository change.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request. The installer is unsigned, as every previous
one is.

This record closes the four gaps the 2026-12-11 packaged walk left open:
upgrade, uninstall, a graceful quit, and the applied delivery state captured
in the light theme. It follows `docs/acceptance/packaged-ui-2026-12-11.md`
for the build chain and `docs/acceptance/skills-ui-2026-12-11.md` for the
surfaces it expects.

## 1. The build

Commands, in order, from the worktree:

```
web$ pnpm install --frozen-lockfile --prefer-offline           exit 0 (2.9 s)
web$ pnpm build                                                exit 0
shell$ pnpm install --frozen-lockfile --prefer-offline         exit 0 (2.0 s)
repo$ uv pip install pyinstaller --python ../../../.venv/Scripts/python.exe
                                                               exit 0
repo$ node shell/scripts/build-backend-freeze.mjs              exit 0 (156.1 s)
repo$ node shell/scripts/require-package-inputs.mjs            exit 0
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261212 \
       pnpm exec electron-builder --win                        exit 0
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The web, shell and freeze build products and the installer:

| what | value |
|---|---|
| frozen backend `labcairn.exe` | **44,846,486 B** |
| freeze bundle (onedir) | **226,022,876 B**, 156.1 s, PyInstaller 6.22.3 |
| web JS | `assets/index-IzXJA-DQ.js`, **522,662 B**, sha256 `742f4487...1570baa83` |
| web CSS | `assets/index-C0DzH8Cp.css`, **109,304 B**, sha256 `8e26c03b...94788d2c` |
| `index.html` | 595 B, sha256 `6dc89cc5...b641da91` |
| `THIRD-PARTY-NOTICES` | 124,241 B |
| `win-unpacked` files | **2,949** (610,385,174 B) |
| installer | `LabCairn Setup 0.1.0.exe`, **233,906,519 B**, sha256 `f5847a0a25928bbfcd55f65cfafc6fdb83742ed4678689053bed71e44b319dbd` |

The installer's identity is `org.labcairn.shell` / product name `LabCairn` /
version `0.1.0`, per-user NSIS, unsigned.

**The package carries the tree's bytes.** Under
`win-unpacked/resources/web-dist`, `index.html`, the JS asset and the CSS
asset are byte-identical to `web/dist` (sha256 compared file by file), and
`resources/backend/labcairn/labcairn.exe` is the freeze above
(sha256 `fcf6a244...01a99c18`).

## 2. The upgrade

The previous install at
`E:/labcairn-local/install/packaged-ui-20261211` was the 2026-12-11 package.
The new installer was run over it, silently, with the backslash destination
form NSIS accepts:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S '/D=E:\labcairn-local\install\packaged-ui-20261211'
# exit 0 after 69 s; resources/web-dist/assets/index-IzXJA-DQ.js present
```

What the installer did with the previous version, measured by hashing the
install before and after:

| file | before (2026-12-11 package) | after (this build) |
|---|---|---|
| `resources/backend/labcairn/labcairn.exe` | 44,806,372 B, sha256 `98e29092...97fe8e718` | 44,846,486 B, sha256 `fcf6a244...01a99c18` |
| `resources/web-dist/assets/*.js` | `index-Cgv_18bz.js`, `40ad6dc1...ed5ed7b59` | `index-IzXJA-DQ.js`, `742f4487...1570baa83` |
| `resources/web-dist/assets/*.css` | `index-DDiSIUe6.css`, `704d4780...98678dea5` | `index-C0DzH8Cp.css`, `8e26c03b...94788d2c` |
| `LabCairn.exe` | `4be9b8f8...af00d391c` | `4be9b8f8...af00d391c` (same Electron 45.2.3) |
| installed files / bytes | 2,964 / 610,753,610 B | 2,951 / 610,556,610 B |

**The upgrade replaced in place.** The destination directory is the same one,
there is no second `packaged-ui-*` directory under
`E:/labcairn-local/install`, and the uninstall registry key is the same
identity as before:

```
KEY=<uninstall-key-guid>
NAME=LabCairn 0.1.0
VER=0.1.0
UNINST="E:\labcairn-local\install\packaged-ui-20261211\Uninstall LabCairn.exe" /currentuser
```

Both shortcuts were rewritten by the upgrade (1,343 B each, timestamp
20:32): `%APPDATA%\Microsoft\Windows\Start Menu\Programs\LabCairn.lnk` and
the desktop's `LabCairn.lnk`. The installer also launched the new version
once it finished; that instance was closed through its window-close path
before the walk's own launch, as in the 2026-12-11 record.

## 3. The upgraded app

The measured launch used a fresh copy of the previous walk's scratch
workspace, never the live store:

```
cp -a E:/labcairn-local/tmp/packaged-walk-20261211 E:/labcairn-local/tmp/packaged-walk-20261212
# PRAGMA integrity_check = ok
# Note: this path was removed in the owner-approved 2026-12-31 cleanup.

LABCAIRN_SHELL_WORKSPACE=E:/labcairn-local/tmp/packaged-walk-20261212/ws \
  "E:/labcairn-local/install/packaged-ui-20261211/LabCairn.exe" \
  --remote-debugging-port=9445
```

The shell refused the debugging switch in argv and Chromium opened the port
anyway, exactly as the 2026-12-08 and 2026-12-11 records measured. The
shell's status lines named the local service at `http://127.0.0.1:50604`,
the child's pid (22856) and `loaded http://127.0.0.1:50604/`. The page was
driven at 1440x900 through CDP; the state below is read from the DOM and the
service, not from the pictures.

**The Skills surfaces were present after the upgrade.** The sign-in sheet
was shown, the form signed in, and the rail listed three styles:
`advisor-2` (archived), `advisor-3` (archived), and `advisor-4` (1 paper,
6 revisions). The active style's detail sheet drew `advisor-2` v1 with the
archived badge, six stat tiles, the three vocabulary panels and the prompt
lines, in both themes.

**The delivery and export flow still works.** The apply screen measured the
round `proj-1` / `ver-2` and reported a preview of 0 changes (the copied
round's approved edits had already been applied in its source workspace).
The apply button ran to completion and the page reported the outcome:

```
0 changes written, output version pv-01a26a3f-1316-7c.
```

(The sentence is drawn in the product's Chinese UI; it is paraphrased here
so this file holds no Han character.)

Four deliverable rows then stood in the applied state, each with its path,
byte size and sha256 prefix, and the six quality checks all passed
(`opinion_coverage`, `suggestion_correspondence`, `edit_scope`,
`evidence_complete`, `response_table_consistency`, `report_binding`). The
four export buttons were clicked and the Blobs the page produced were
hashed in the renderer:

| deliverable | bytes | sha256 |
|---|---|---|
| annotated draft | 2,323 | `aede64c33c5da56ffe6223080a93b794846368f703e97ae1e3fb069c58cb5a63` |
| clean draft | 2,323 | `aede64c33c5da56ffe6223080a93b794846368f703e97ae1e3fb069c58cb5a63` |
| response table | 723 | `c4228aeb6342e21c6e1d9d33acb7c5113a4f421995b69ab28071d98155b65059` |
| quality report | 1,281 | `dee91a24ab5bb1eb825dd95983bdf7611c601fe23b039ff9b7d7583a7149d1cc` |

The annotated and clean drafts hash the same because this round's output
version had no written edits; the published bytes are the input manuscript.

**The missing screenshot is captured.** The theme was set to `light` and the
page reloaded *before* the apply, so the outcome state itself was drawn in
the light palette; `document.documentElement.dataset.theme` read `light` at
the moment of capture (`05-upgrade-light-applied.png` below). The 2026-12-11
walk's light delivery screenshot was taken after a reload, which redraws the
pre-apply preview; this one is the applied state.

## 4. A graceful quit

The measured quit used the page's own window-close path
(`window.close()` in the packaged renderer, which reaches the shell's
`window-all-closed` -> `app.quit` -> `before-quit` -> supervisor stop), not
a process kill.

| step | measurement |
|---|---|
| processes before | 4 `LabCairn.exe` + 1 `labcairn.exe` (the frozen service) |
| close | `window.close()` returned `close-requested` |
| processes after | **0**, one second after the request |
| store after | `PRAGMA integrity_check` = `ok`; 12 artifacts, 4 paper versions |
| SQLite side files | `labcairn.db-wal` 4,148,872 B, `-shm` 32,768 B (left in place) |

The service child exited with the shell, which is the observable proof that
the supervisor's stop ran; a killed main process would have left the child
behind, as the 2026-12-08 walk recorded.

## 5. Uninstall, and a reinstall

The uninstaller from the installed app was run silently:

```
"E:/labcairn-local/install/packaged-ui-20261211/Uninstall LabCairn.exe" /S
# exit 0; the install directory was gone 57 s later
```

**Removed:** the whole install directory (588 MB), both shortcuts
(`...\Start Menu\Programs\LabCairn.lnk`, desktop `LabCairn.lnk`), and the
per-user uninstall registry key `<uninstall-key-guid>`
(absent after the run).

**Kept:** `%APPDATA%\@labcairn` (40 MB: the Electron profile's caches and
the default workspace at `%APPDATA%\@labcairn\workspace`, whose
`labcairn.db` is 634,880 B), and every path outside `%APPDATA%`, including
the scratch workspace used here. The uninstaller has no
`deleteAppDataOnUninstall`, so user data is kept by design.

**A reinstall starts clean.** The same installer was run again, silently,
with the same destination:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S '/D=E:\labcairn-local\install\packaged-ui-20261211'
# exit 0; install files present after 25 s; 2,951 files
```

The reinstall carried the same bytes as the upgrade (backend
`fcf6a244...`, JS `742f4487...`, 2,951 files), recreated both shortcuts and
the registry key, and auto-launched the app. That instance was closed by its
window path; a fresh launch against the same scratch workspace then showed
the sign-in sheet, signed in, and listed the same three styles. It was
closed the same way, and the process count returned to **0** within one
second.

## 6. Screenshots

The screenshots are outside the repository, in
`E:/labcairn-local/acceptance-shots-20261212/packaged/`. The tree carries no
binary files. The page's state was verified from the DOM; the images
themselves were not read by this model.

| file | bytes | state |
|---|---|---|
| `01-upgrade-signed-out.png` | 32,731 | the sign-in sheet after the upgrade |
| `02-upgrade-light-list.png` | 64,938 | the Skills rail, light, three styles |
| `02-upgrade-light-detail.png` | 125,977 | the detail sheet, light |
| `03-upgrade-dark-list.png` | 64,312 | the Skills rail, dark |
| `03-upgrade-dark-detail.png` | 122,879 | the detail sheet, dark |
| `04-upgrade-light-preview.png` | 57,751 | the apply screen before the apply, light |
| `05-upgrade-light-applied.png` | 100,330 | **the applied state, light**: the outcome sentence, four deliverable rows all exported, six passing checks, `dataset.theme` = `light` |

## 7. What was not verified

- **The applied round wrote 0 changes.** The scratch workspace's round had
  already been applied by the 2026-12-11 walk, so this apply produced a new
  output version and four deliverables from an already-applied set. The
  upgrade's delivery/export flow is proven; a non-zero applied set in the
  light theme would need a fresh unapplied round.
- **The screenshots were not inspected as images.** Every claim about what
  the page showed rests on DOM text, element counts and hashes read over
  CDP. The light applied-state screenshot's theme was asserted from
  `document.documentElement.dataset.theme` at capture time.
- **The installer is unsigned**, so SmartScreen and signature checks were
  not part of this walk.
- **One machine, one user, one Windows build.** No elevated (per-machine)
  install was tried; the package is per-user NSIS.

No product defect was found, so there is no product-code change and no
witness to add.

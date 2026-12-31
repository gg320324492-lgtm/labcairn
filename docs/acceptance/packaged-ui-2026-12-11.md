# The packaged workbench, rebuilt with the Skills library and walked in both themes

**Date:** 2026-12-11.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-11 with the command quoted beside it.
**Tree:** branch `claude/agitated-allen-ba348b`, a worktree over `11e8328c`.
The installer was built from that tree; the records and screenshots are its
only repository changes.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request. The installer is unsigned, as every previous
one is.

## 1. The build

Commands, in order, from the worktree:

```
web$ pnpm install --frozen-lockfile --prefer-offline          exit 0
web$ pnpm build                                               exit 0
shell$ pnpm install --frozen-lockfile --prefer-offline        exit 0
repo$ node shell/scripts/build-backend-freeze.mjs             exit 0
repo$ node shell/scripts/require-package-inputs.mjs           exit 0
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261211 \
       pnpm exec electron-builder --win                       exit 0
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Measured products:

| what | value |
|---|---|
| frozen backend `labcairn.exe` | **44,806,372 B** |
| freeze bundle (onedir) | **226,224,196 B**, 134.4 s, PyInstaller 6.22.3 |
| web JS | `assets/index-Cgv_18bz.js`, **518,396 B** |
| web CSS | `assets/index-DDiSIUe6.css`, **109,250 B** |
| `THIRD-PARTY-NOTICES` | 124,241 B |
| `win-unpacked` files | **2,962** |
| installer | `LabCairn Setup 0.1.0.exe`, **233,970,828 B**, sha256 `6070ea6778999e8992caf3362baae340bcb6a6a1179b46ce8e1aa0979c1380a9` |

The installer's identity is `org.labcairn.shell` / product name `LabCairn` /
version `0.1.0`, per-user NSIS, unsigned.

**The bundle in the package is the tree's.** The four files under
`resources/web-dist` are byte-identical to `web/dist`: `index.html` (595 B,
sha256 `1b2280f6...`), the JS asset, the CSS asset and the notices file.
`resources/backend/labcairn/labcairn.exe` is 44,806,372 B, the freeze above.

## 2. The install

First install, the same installer, with a forward-slash destination:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S /D=E:/labcairn-local/install/packaged-ui-20261211
```

It exited 0 but wrote nothing to that path: NSIS ignored the forward-slash
form, upgraded the previous install at
`E:/labcairn-local/install/packaged-ui-20261209c`, which is **not on disk**
now, instead, and launched it.
The measured install is the backslash form, which is the one NSIS accepts:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S '/D=E:\labcairn-local\install\packaged-ui-20261211'
# exit 0; LabCairn.exe and resources/ appear under that path
```

The installer also launched the app once it finished; that launch was
stopped before the walk, and the walk's launch is the one measured.

## 3. The walk's workspace

The package was pointed at **a copy** of the real-service walk's scratch
workspace, not at the live pilot store:

```
cp -a E:/labcairn-local/tmp/skills-e2e E:/labcairn-local/tmp/packaged-walk-20261211
# PRAGMA integrity_check = ok
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Two conditions were needed before the delivery flow would run, and both are
properties of the scratch workspace rather than of the package:

1. **The material had to sit in the workspace's source directory.** The seed
   built its chain under the task's own area
   (`ws/task-area/materials/`), while the service resolves the round's
   `source_key` against the workspace's configured source root
   (`ws/materials/`). Without the copy the preview answered 500 and the
   apply answered 403 `permission_denied` for `source.read`.
2. **The policy had to allow what the binding does.** The workspace's
   policy was `labcairn init`'s default, which denies `source.read`,
   `fs.write` on `revisions/**` and `artifact.write` on
   `revisions/**`; the binding needs all three. The scratch workspace's
   policy gained allow rules for `source.read`/`source.write` on `**` and
   `fs.read`/`fs.write`/`fs.list`/`artifact.read`/`artifact.write` on
   `revisions/**`. **This is a scratch workspace's policy, widened for the
   walk; it is not a change to the product and not a recommendation for the
   pilot store**, whose policy is the owner's.

## 4. The launch

```
LABCAIRN_SHELL_WORKSPACE=E:/labcairn-local/tmp/packaged-walk-20261211/ws \
  "E:/labcairn-local/install/packaged-ui-20261211/LabCairn.exe" \
  --remote-debugging-port=9444
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The shell printed `refused argv --remote-debugging-port=9444` — the argv
classifier refuses the switch and Chromium opens the port anyway, exactly as
the 2026-12-08 record measured. The shell's status lines named the local
service at `http://127.0.0.1:59891`, the child's pid, and
`loaded http://127.0.0.1:59891/`. The page was driven through that
DevTools port at 1440x900.

## 5. The Skills surfaces, in both themes

The reader-facing copy is Chinese; this record describes it in English and
reproduces no string, so the file holds no Han character. The screenshots
are outside the repository, in
`E:/labcairn-local/acceptance-shots-20261211/packaged/` — the tree carries no
binary files.

| file | state | what the package showed |
|------|-------|-------------------------|
| `01-signed-out.png` | the accounts gate | the sign-in sheet in the package, before a session |
| `02-light-list.png` | the library, light | `document.documentElement.dataset.theme` = `light`; the rail's styles group with `advisor-2`, `advisor-3` (archived tag) and `advisor-4` (1 paper, 6 tracked changes); the composer's style chip reads `advisor-4` |
| `03-light-detail.png` | the detail sheet, light | `advisor-4` v1, the active badge, six stat tiles, the three vocabulary panels, the provenance chips and the prompt lines, in the light palette |
| `04-dark-list.png` | the library, dark | the same list with `dataset.theme` = `dark` |
| `05-dark-detail.png` | the detail sheet, dark | the same detail sheet in the dark palette |
| `06-dark-delivery-preview.png` | the delivery screen before the apply | the round `proj-1` / `ver-2`, the preview's digest line, and the four deliverable kinds it says the apply will produce |
| `07-dark-delivery-applied.png` | after the apply and the four exports | the output version `pv-01a263f0-1b41-79`, four deliverable rows each with its path, bytes and sha256 prefix, each marked exported, and the six quality checks all passing |
| `08-light-delivery.png` | the delivery screen, light | the page after the theme change and a reload: the same round and the same four kinds, in the light palette |

The theme was chosen through the page's own stored preference
(`localStorage['labcairn.theme'] = 'light' | 'dark'`) and a reload; the
`data-theme` attribute read back after each reload is recorded above.

## 6. The export

The apply action was pressed in the page, the four rows appeared, and
`URL.createObjectURL` was wrapped so the Blob each export hands the browser
could be read and hashed; the OS save dialog never opens.
Four export buttons were pressed and four Blobs were read:

| deliverable | bytes | sha256 |
|---|---|---|
| marked draft | 2,323 | `aede64c33c5da56ffe6223080a93b794846368f703e97ae1e3fb069c58cb5a63` |
| clean draft | 2,323 | `aede64c33c5da56ffe6223080a93b794846368f703e97ae1e3fb069c58cb5a63` |
| response table | 723 | `285a7719c6bafe8645bfdfb6e5667a4d86f48caf454d77e17bf091b15dd2eaf5` |
| quality report | 1,281 | `14bf62d001862feef52c5f89dc09055dec94305836d824f90f9c07347eb2b583` |

**The first two hashes are the preview's own digests**: the preview answered
`marked_sha256` and `clean_sha256` both
`aede64c33c5da56ffe6223080a93b794846368f703e97ae1e3fb069c58cb5a63`
with `marked_size_bytes` and `clean_size_bytes` both 2,323, so the bytes the
page exports are the bytes the service said it would publish.

The apply's own answer carried `output_version_id`
`pv-01a263f0-1b41-79`, the edge, both receipts and the dossier id, and the
quality panel drew its six checks as passed: `opinion_coverage`,
`suggestion_correspondence`, `edit_scope`, `evidence_complete`,
`response_table_consistency`, `report_binding`.

## 7. What was not exercised, and why

- **Uninstall and upgrade.** The walk stops at the installed, launched app;
  the uninstaller and the upgrade path are not part of this task's two
  gaps.
- **A graceful quit.** The app was stopped by terminating its processes
  after the walk; the shell's own quit path is not measured here. The
  processes were then counted and the count is zero (below).
- **The applied state in light.** The light delivery screenshot is the
  page after a reload, which re-reads the round and draws its pre-apply
  view; the applied state with the four exported rows is photographed in
  dark (`07-...`).
- **The package's skills with a model-backed conversation**: no provider is
  configured in this scratch workspace.

## 8. Processes after the walk

The app and its child service were stopped with
`Stop-Process -Force` on the processes whose path is under
`E:/labcairn-local/install/packaged-ui-20261211`; the count afterwards was
**0**. The installer-launched first install under the 2026-12-09 path was
stopped the same way before the measured launch.

## 9. Commands, with exit statuses

```
pnpm install (web, shell)                     exit 0
pnpm build (web)                              exit 0
node shell/scripts/build-backend-freeze.mjs   exit 0
node shell/scripts/require-package-inputs.mjs exit 0
electron-builder --win                        exit 0
installer /S /D=<path>                        exit 0
LabCairn.exe (walk launch)                    ran until stopped
python packaged_walk.py                       exit 0
python packaged_themes.py                     exit 0
Stop-Process (app and service)                count 0 after
```

Not run: no test suite, no CI, no push, no pull request. The worktree's
branch is committed and reported; nothing was merged.

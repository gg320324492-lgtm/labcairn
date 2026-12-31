# The workbench in a Windows installer, rebuilt with the G1-3/G1-4 fixes and re-walked

**Ticket:** LC-P4-PILOT (the packaged build, rebuilt after the fix round).
**Date:** 2026-12-09.
**Tree:** `c06e98e7` (`main`), clean before the first build command; the code
tree is `a82778b9` (PR #258) plus this tree's records-only commit.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request.

## 1. The build

Commands, in order, from `E:\LabCairn`:

```
web$ pnpm run build
repo$ node shell/scripts/build-backend-freeze.mjs
repo$ node shell/scripts/require-package-inputs.mjs          # exits 0
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261209 \
       pnpm exec electron-builder --win
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

PyInstaller was installed into the project venv for the freeze
(`uv pip install --python .venv/Scripts/python.exe pyinstaller`, 6.22.3).
Measured products:

| what | value |
|---|---|
| frozen backend `labcairn.exe` | **44,711,066 B** |
| freeze duration | **169.4 s** |
| web JS | `index-DNxh7oXX.js`, **430,953 B**, **6,149 Han** |
| web CSS | `index-DWxAYHlU.css`, 57,190 B, 0 Han |
| `win-unpacked` bytes | 984,837,307 |
| `resources/app.asar` bytes | 1,992,279 |
| installer | `LabCairn Setup 0.1.0.exe`, **354,706,518 B**, sha256 `c0a5bda504735be6d68fdbb22eaeffc616a4412bc7ee2864c8c13c80c405ee05` |

**The bundle in the package is the tree's.** `index.html`,
`THIRD-PARTY-NOTICES`, the JS asset and the CSS asset are byte-identical
between `web/dist` and the packaged `resources/web-dist`.

## 2. The walk

The installed package was launched against a **copy** of the G1-4 fix
walk's workspace (`E:/labcairn-local/packaged-walk-20261209/ws`, copied with
`cp -a`; `PRAGMA integrity_check` = `ok`; the original was not written),
named through `LABCAIRN_SHELL_WORKSPACE`. The window served
`http://127.0.0.1:59706/`; its title is the product's Chinese one.

| step | reading |
|---|---|
| install (`/S /D=…`, silent) | exit **0**, **3,082 files**; the installer **replaced the previous installation in place** (the 2026-12-08 install directory is gone; the ledger records it as absent) |
| `#/review` rail | `import=completed`, `locate=completed`, `suggest=completed`, `review=completed`, `apply=completed`, `deliver=completed` — the applied round's own state |
| `#/apply` summary | **3 changes written, 10 opinions rejected** — the round's own account, not the sample's |
| `#/apply` deliverable cards | four, drawn |
| `path_refused` on the screen | **absent** |
| screenshot | `E:/labcairn-local/install/packaged-window-20261209.png`, **415,750 B**, one window at `#/apply` |
| graceful quit (WM_CLOSE) | 1 window, then **0** `LabCairn.exe` / `labcairn.exe` processes; the service port stops answering |
| install over the existing install (`/S`, same directory) | exit **0**, file count **3,082 → 3,082** |
| uninstall (silent) | exit **0**, the install directory is gone, `%APPDATA%\@labcairn` is kept |

## 3. One residual note, measured and not interpreted

The apply screen still prints the sample-data banner: it names the round the
service answered (`proj-agent-trial-2026-12-09 / ver-g1fix-walk2-2026-12-09`)
and says panels the service has not answered are taken from the sample
round (`proj-lc-p4-cap / ver-baseline-04`), with a sentence that files
exported there are the sample's bytes. **This walk did not click an
export**, so that sentence was not exercised; the round's own summary and
its four deliverable cards were drawn. The banner's wording predates the
G1-4 fix; whether it is stale is the owner's judgement, and this record
does not decide it.

## 4. The note's export sentence: fixed and re-read

The note section 3 measured was fixed in the tree. `apply.dataSource.namedButSample`
no longer says the exported files are the sample's bytes; it says the
unanswered panels are the sample round's and that **the export is requested
for this round's material address**. The `refused` note drops the same
claim; the `sample` note keeps it, because there the apply body really is
the sample round's.

A witness holds it: `DeliveryCenterView.test.tsx`'s "does not claim the
sample's bytes when the round is the service's" builds the named-but-sample
state (the round list answers, the preview does not) and requires the note
to carry the round-address sentence and not the sample-bytes one.
Mutation-checked: restoring the old sentence reddens that test alone (one
failure, twenty green).

Re-read twice:

| read | note |
|---|---|
| the tree's bundle served by the service on the walk workspace, `#/apply` | the round (`proj-agent-trial-2026-12-09 / ver-g1fix-walk2-2026-12-09`), the sample round (`proj-lc-p4-cap / ver-baseline-04`), **"exports are requested for this round's address"** |
| the packaged app, rebuilt and installed from `E:/labcairn-local/dist/packaged-ui-20261209b` (354,706,638 B, sha256 `16f74153d7f2175dc1f04d7fcc03c00c3362eb5c1952d4d0262c457b1f974298`; **3,082 files**) | the same sentence, verbatim; graceful quit leaves 0 processes and the service port closed (removed in the owner-approved 2026-12-31 cleanup) |

The rebuilt installation is left installed at
`E:/labcairn-local/install/packaged-ui-20261209b` — **not on disk** after the
2026-12-09c rebuild replaced it in place; the ledger records it as absent.

## 5. The export re-tested in the packaged app

The apply screen drew the round's summary and four deliverable cards; this
walk applied the round again (the apply button pressed, the four export
controls appeared as the export control) and clicked all four. The page builds a Blob
and clicks a download anchor; the probe replaced `URL.createObjectURL` and
the anchor's click, read each Blob and computed its SHA-256 — the OS save
dialog never opens, and the bytes the page would hand the browser are what
is measured.

| deliverable | bytes | sha256 |
|---|---|---|
| marked draft | 12,433,956 | `13bf32eb0489470f4527cdc3387972f683be44440f3c047e8ca2dab661dfd3f5` |
| clean draft | 12,433,252 | `38eb1186986805773ed0c0c500966eb1e2438c7dbaf5d17ffdb30f9311d86e3e` |
| response table | 2,671 | `ac949c19ee83c4e854e41d5929004537aa996a7ad96ebb9548e3ab266859ab3f` |
| quality report | 3,449 | `56716e4e5d6ba0370e7aca7470f87a058903e77f5096c4a89b723db373af9de0` |

The two drafts are **byte-identical** to the digests the 2026-12-09 fix
record measured for the same round; the two markdown deliverables have the
same sizes but different digests because this walk re-applied the round (a
new output version), and those documents are the round's current output.
The four sizes are the round's, not the sample's. After the clicks each
control read as the export-again control — the row's exported state.

**One measured detail, not fixed here.** The two drafts' download names are
both `published.bin` — the tail of their `relative_path` — so a browser
save would keep them apart by renaming the second. The screen distinguishes
the two by their own labels.

## 6. What this does not claim

- **Not a usability judgement.** The screenshot is one window; G1-2..G1-4
  were signed on their own record and this walk does not re-judge them.
- **Not a fresh-workspace walk.** The workspace was a copy of the fix
  walk's; import was not exercised.
- **The saved file on disk was not written.** The export bytes were captured at the page's Blob (the four digests in section 5); the OS save path, its file names and the browser's rename of the second `published.bin` were not exercised.
- **No code signing.** The build printed "no code signing certificate
  configured".
- **The installer is not published.** The previous installation was
  replaced in place by this build, so its directory is gone and the
  ledger's entries for it now read `absent` with the reason.

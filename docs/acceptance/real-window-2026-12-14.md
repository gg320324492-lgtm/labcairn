# The real window and the packaged app: menus, rehearsals, strip visibility and a light applied state

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14, with the command or the read beside it.
**Tree:** branch `claude/friendly-jackson-608e52`, a worktree over `7414a63f`
(current `origin/main`). The tracked changes are five files under
`shell/scripts/`, the two Han registries under `tests/` that the changed
labels move, the external-path ledger and this record.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request. The installer is unsigned, as every previous
one is.

This record closes what the 2026-12-12 records left open: the real Electron
window was never launched, the menu was never read, the rehearsals were
never run against the moved design, and the packaged applied state was
captured with zero changes written. It follows
`docs/acceptance/product-polish-2026-12-12.md` §5 and
`docs/acceptance/packaged-ui-2026-12-12.md` §7 for the open list, and
`docs/acceptance/packaged-ui-2026-12-12.md` for the build chain.

## 1. What was measured

1. The dev window's menu, opened and read as a picture, and the
   product-shaped menu read from the main process at runtime.
2. The five rehearsals under `shell/scripts/`, which asserted a strip that
   the design had since changed.
3. A build of the installer from this tree, run over the previous install.
4. The packaged app's menu, its signed-in workbench, and one apply round
   carried from a fresh, unapplied round to a light-theme applied state with
   one change written.
5. The screenshots, read back as images rather than assumed from a file
   name.

The one design defect the measurements found is written down in §4 and
**not fixed here**: this card changes no product code.

## 2. The real window

The shell's own start script launched Electron 45.2.3 from the worktree with
`--remote-debugging-port` and `--inspect`; the shell refuses those switches
in its argv classifier and Chromium and Node open the ports anyway, exactly
as the 2026-12-08, 2026-12-11 and 2026-12-12 records measured.

**The dev menu has three top-level menus:** the app menu, View and Window.
The app menu holds About LabCairn (F1) and Quit (Ctrl+Q). View holds Reload
(Ctrl+R), Force Reload (Ctrl+Shift+R), Actual Size, Zoom In, Zoom Out, Toggle
Full Screen (F11) and Toggle Developer Tools (Ctrl+Shift+I). Window holds
Minimize (Ctrl+M) and Close Window (Ctrl+W). Each menu was opened and its
dropdown captured; the three pictures were read back and the items above are
what they show.

**The product-shaped menu drops the two dev-only items.** Built with
`dev: false`, the same template carries no Force Reload and no Developer
Tools, and it has no File, Edit or Help menu. The packaged app's runtime
menu, read from the main process through the inspector, is the same product
shape: app menu, View (Reload, Actual Size, Zoom In, Zoom Out, Toggle Full
Screen), Window (Minimize, Close Window). `About LabCairn` is present in the
app menu in both shapes.

## 3. The rehearsals, and the ruling they needed

The design moved under the rehearsals: the status strip used to keep its
label and detail visible while connected, and it now hides itself when the
connection is healthy. The rehearsals still asserted the old words (the
disconnected label, a detail line naming the local service) and a two-key
`labcairnShell` bridge.

The ruling: **the design is the new one, and the assertions moved to it.**
A rehearsal is a witness of the design, so when the design moves the witness
is what changes. The shared reader `shell/scripts/lib/rehearsal-support.mjs`
now reads the strip's `hidden` property and its computed `display` as well
as its label and detail; the four rehearsals that assert the connected and
disconnected states use those readings:

| rehearsal | what it now asserts |
|---|---|
| `rehearse-loop.mjs` | connected: the connected label, an empty detail, no exception; disconnected: the stopped label, `hidden` is false |
| `rehearse-dev-vite.mjs` | dev connected: the dev label and detail, `hidden` is false; disconnected: the stopped label; the packaged-shaped arm records `{hidden, display}` without pinning the defect |
| `rehearse-lifecycle.mjs` | a refused start: the failed-to-start label, an empty detail, `hidden` is false, and the refusal token is still on stdout |
| `rehearse-live-guard.mjs` | the bridge's exposed keys are `dev`, `guard`, `importManuscript`, `status` |

(The labels above are the product's Chinese UI strings; they are paraphrased
here so this file holds no Han character.)

Results, all on this tree:

```
shell$ node scripts/rehearse-loop.mjs          exit 0
shell$ node scripts/rehearse-dev-vite.mjs      exit 0
shell$ node scripts/rehearse-lifecycle.mjs     exit 0
shell$ node scripts/rehearse-live-guard.mjs    exit 0
shell$ node scripts/rehearse-packaged-shell-env.mjs   exit 0, 7 scenarios passed
shell$ pnpm test                               exit 0, 205 passed, 0 failed (38.0 s)
```

## 4. Finding: the connected strip is drawn anyway

The design says the strip hides when the connection is healthy. In the
product build it does not.

Read from the packaged window after sign-in and again after the apply:

```
{"hidden": true, "display": "flex", "box": true, "label": <the connected label>}
```

`strip.hidden` is true, and the element is still visible: its computed
`display` is `flex`, because `renderStrip()` in `shell/src/preload.cjs`
writes `display:flex` into the element's inline style on every render, and
an inline declaration beats the user agent's `[hidden] { display: none }`.
The light chip is visible in the bottom-left corner of all three packaged
screenshots, including the applied state. The dev build's strip is up by
design (it carries the dev detail line), so the defect is the product
shape's.

**This card does not fix it.** It is a product-code change, and the card is
a measurement card. The fix is a later card: the product style should let
`hidden` mean hidden (a class toggle, or `display:none` when hidden), and a
witness should read the computed style, not the attribute alone. The
rehearsal's packaged-shaped arm records the defect without pinning it, which
is why the five rehearsal files are the only tracked changes here.

**Fixed on 2026-12-14**, by the card after this one; §9 says what changed
and what was measured afterwards. The text above is kept as the record of
what this card measured.

## 5. The build and the overwrite install

Built from this tree with the shell's own chain:

```
web$ pnpm install --frozen-lockfile --prefer-offline    exit 0
web$ pnpm build                                         exit 0
shell$ pnpm install --frozen-lockfile --prefer-offline  exit 0
repo$ node shell/scripts/build-backend-freeze.mjs       exit 0 (154.7 s)
shell$ LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/dist/packaged-ui-20261214 \
       pnpm exec electron-builder --win                 exit 0
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

| what | value |
|---|---|
| frozen backend `labcairn.exe` | 44,848,378 B, sha256 `a6a054ea...d0b2dbc1d9` |
| freeze bundle (onedir) | 226,024,768 B, 154.7 s, PyInstaller 6.22.3 |
| web JS | `assets/index-CfOmkiE8.js`, 525,447 B, sha256 `f11166ef...` |
| web CSS | `assets/index-BW80FIRN.css`, 115,996 B, sha256 `a481080f...` |
| `win-unpacked` files | 2,949 (610,400,249 B) |
| installer | `LabCairn Setup 0.1.0.exe`, 233,910,107 B, sha256 `e2b0344f53baa81ac426e227d13740a00ee5c6f79d804dc074c9dfc54543b15d` |

`resources/web-dist` is byte-identical to this tree's `web/dist` (sha256
compared file by file). The installer is per-user NSIS, unsigned.

The new installer was run over the 2026-12-11 install, silently:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S '/D=E:\labcairn-local\install\packaged-ui-20261211'
# exit 0 after 26.3 s
```

| file | before | after |
|---|---|---|
| `resources/backend/labcairn/labcairn.exe` | sha256 `fcf6a244...` | sha256 `a6a054ea...`, 44,848,378 B |
| `resources/web-dist/assets/*.js` | `index-IzXJA-DQ.js` | `index-CfOmkiE8.js` |
| installed files | — | 2,951 |

The destination directory is the same one; no second `packaged-ui-*`
directory appeared under `E:/labcairn-local/install`.

## 6. The packaged app

Launched on the upgraded install with CDP on 9444 and the main-process
inspector on 9229, a scratch user-data directory under
`E:/labcairn-local/tmp/verify-20261214`, and
`LABCAIRN_SHELL_WORKSPACE` pointing at the scratch workspace. The shell's
status lines named the local service, the child's pid and `loaded`; the page
was driven at 1440x900 through CDP.

**The menu is the product menu** (read in §2): no Force Reload, no Developer
Tools, no File/Edit/Help.

**The signed-in workbench drew in the light theme**, with the sign-in sheet
first, the workbench after it, and the strip's light chip in the corner
throughout.

**A fresh, unapplied round was needed, and the first copy could not provide
one.** The 2026-12-11 scratch workspace's round was already applied (its
version edge `ver-2 -> pv-...` was present) and its second-version comment's
range was unreadable by the reader (`the comment's range ends but never
starts`), so no opinion was located and the preview offered zero changes.
Editing the feedback row by hand to force a located anchor made the apply
refuse with `chain_anchor_stale`: the product re-reads the manuscript's
comment and compares the anchor's digest, which is exactly what that check
is for. So the round was rebuilt through the product's own application
layer in a new scratch workspace: a comment anchored on `a single
observation` (a passage the revisions do not split), both anchors `resolved`,
one suggestion on the whole run ` from a single observation.`, the decision
`accepted`, and **no version edge from the round to any output**.

What the app then measured, in the light theme:

```
preview   one change would be written, one paragraph affected
apply     one change written, output version pv-01a2727d-a524-71
```

| deliverable | size | sha256 |
|---|---|---|
| marked copy | 2,392 B | `2a48195b6223...` |
| clean copy | 2,343 B | `e08464be480d...` |
| response table | 608 B | `7cbbfa7778c4...` |
| quality report | 1,252 B | `7d9635c2d72f...` |

The quality panel lists six checks, all passed: `opinion_coverage`,
`suggestion_correspondence`, `edit_scope`, `evidence_complete`,
`response_table_consistency`, `report_binding`. The store confirms the
round: `paper_versions` gained `pv-01a2727d-a524-71`, `version_edges` gained
`ve-01a2727d-a524-71` from `ver-2`, and the workspace holds six artifacts.

**The preview page said some panels came from the sample round.** Its
banner names the round `proj-1` / `ver-2` and says the panels the service
has not answered are drawn from the sample round; the numbers and the
versions above are the service's, as the apply result and the store rows
show. This is the same fallback the 2026-12-12 record measured, and it is
reported rather than hidden.

**The strip is visible in the applied state too** — `hidden: true`,
`display: flex` — which is §4's defect, not a second one.

### The screenshots, read back

| file | what the picture shows |
|---|---|
| `E:/labcairn-local/acceptance-shots-20261214/applied-round/01-packaged-signed-out.png` | the dark sign-in sheet; the light chip in the bottom-left corner reads connected |
| `E:/labcairn-local/acceptance-shots-20261214/applied-round/02-fresh-light-preview.png` | the light apply screen: one change to be written in paragraph 1, the approved suggestion's new text, the two digests, and the four deliverables still to be generated |
| `E:/labcairn-local/acceptance-shots-20261214/applied-round/03-fresh-light-applied.png` | the light applied screen: one change written, output version `pv-01a2727d-a524-71`, the applied badge, the four deliverables with their export buttons, the first quality check showing passed |

The three were opened with the image reader in this session and described
from the picture, not from their file names.

**A second set of the same three sits in `rejected-round/`.** That take
applied an earlier round and reported output version
`pv-01a2727b-b580-75`; the applied round this record reports is
`pv-01a2727d-a524-71`, whose applied screen carries that version. The
reconciled paths above are the `applied-round` copies, and the pictures in
them were re-read on 2026-12-14 to check that they show what this table
says.

## 7. What was not verified

- **Code signing and SmartScreen.** The installer is unsigned; Windows
  treats it as an unknown publisher. Not measured here.
- **An elevated install.** Only the per-user silent install was measured, on
  one machine and one user.
- **The exported files in Word.** The four exports' sizes and sha256 were
  read from the page and match the preview's digests, but no office
  application was used to open them. **Answered 2026-12-14**, by §11 and
  `docs/acceptance/word-open-2026-12-14.md`: the four files were recovered,
  identified by SHA-256 against §6's walk log and opened in Microsoft Word,
  which drew the marked draft's tracked changes and comment.
- **A second monitor and display scaling.** The window was driven at
  1440x900 on this machine's display only.
- **The sample-round banner's cause.** §6 reports what the banner says; why
  the service did not answer every panel on the preview page was not
  diagnosed.

## 8. External paths named here

`E:/labcairn-local/install/packaged-ui-20261211`,
`E:/labcairn-local/dist/packaged-ui-20261214`,
`E:/labcairn-local/tmp/verify-20261214` and
`E:/labcairn-local/acceptance-shots-20261214` are outside the repository and
enter the external-path ledger with this record.
Note: `E:/labcairn-local/dist/packaged-ui-20261214` was removed in the owner-approved 2026-12-31 cleanup.

## 9. Fix note: the connected strip is hidden now (2026-12-14)

**The finding in §4 is fixed by the card after this one, on the same day.**
The text of §4 is kept as the record of what was measured; this section says
what changed and what was measured afterwards. The tree is branch
`claude/intelligent-sammet-063ff7`, a worktree over `3ae0bb7f` (current
`main`).

**The fix.** `renderStrip()` in `shell/src/preload.cjs` wrote `display:flex`
into the strip's inline style on every render, after setting `strip.hidden`.
The inline declaration outranks the user agent's `[hidden] { display: none }`,
so the connected product's strip stayed on screen. The function now computes
the hidden verdict first and writes that verdict into the inline declaration
as well: `display:none` when the strip is hidden, `display:flex` whenever it
is shown. The other states (`starting`, `disconnected`, `failed`) are
unchanged and visible, and the dev build keeps the strip up in the connected
state, because there the address and the guard are the point.

**The witness.** `shell/test/preload-mount.test.mjs` now reads the inline
`display` declaration (`inlineDisplay`) as well as the `hidden` attribute.
`a connected product shows no strip at all` asserts `display:none` after the
connected event, and the new `the hidden strip and its inline display agree
in every state` sweeps `starting` / `disconnected` / `failed` / `connected`
and the dev build's connected state. Measured on this machine on 2026-12-14:
with the fix, 206 passed and 0 failed (39.3 s); with a mutation that restores
the unconditional `display:flex`, 23 passed and 2 failed, and the two red
cases are exactly those two witnesses.

**The rehearsals now pin the screen reading.** The packaged-shaped arm of
`rehearse-dev-vite.mjs` and act 1 of `rehearse-loop.mjs` used to log the
strip reading; both now assert `hidden === true` and a computed
`display === 'none'` for the connected product. Measured in the real Electron
window on this machine on 2026-12-14:

```
rehearse-loop act 1:                  {"hidden":true,"display":"none"}
rehearse-dev-vite, packaged-shaped:   {"hidden":true,"display":"none"}
```

All five rehearsals under `shell/scripts/` exit 0 with this tree:
`rehearse-loop.mjs`, `rehearse-dev-vite.mjs`, `rehearse-lifecycle.mjs`,
`rehearse-live-guard.mjs` and `rehearse-packaged-shell-env.mjs` (7 passed,
0 failed).

**What was not measured here.** The installer was not rebuilt: this note
measures the source tree's Electron window, its shell suite and its
rehearsals. The packaged build measured in §5–§6 carries the old strip; the
next packaged measurement is what reads the fix from an installed app.

## 10. The screenshot paths, reconciled with the disk (2026-12-14)

An external-path witness run on the development machine found that the
three files §6 named directly under
`E:/labcairn-local/acceptance-shots-20261214` were not on disk, while the
ledger (built from this record) said they were. The disk holds that
directory and its two round subdirectories; no file was written directly
into it.

**What was done.** The table in §6 now names the copies that exist — the
`applied-round/` subdirectory of
`E:/labcairn-local/acceptance-shots-20261214` — and the ledger was rebuilt
against them. The three images were re-read as pictures before the paths
were changed, and the applied screen's output version is
`pv-01a2727d-a524-71`, as §6 says; the `rejected-round/` copies show an
earlier round and are not the ones this record describes.

No claim about what was measured changed: the filenames were wrong, the
measurement was not. `E:/labcairn-local/tmp/verify-20261214/shots/`
holds the intermediate captures behind the same walk under their own
names, and is unchanged.

## 11. The Word-open question is answered (2026-12-14)

**§7's third bullet is closed by the record
`docs/acceptance/word-open-2026-12-14.md`.** The four exported bytes were
recovered from the browser's in-progress download names, identified by
SHA-256 against §6's walk log, and opened in the Microsoft Word installed on
this machine (16.0.17932). Both drafts opened read-only with no error and
with Word leaving them unmodified — no repair — and the marked draft drew
its 9 tracked changes and its one comment, together with the round's own
insertion and deletion. The clean draft drew the round's edit as accepted
text and still carries the source manuscript's own 7 revisions and comment,
which the seam did not touch.

**The surviving export is the take after the one §6 reports.** The response
table and quality report saved to disk name output version
`pv-01a27281-b580-75`; the drafts are byte-identical across both takes
(`2a48195b...` and `e08464be...`), so the drafts' reading covers both. The
earlier take's two text deliverables survive only as the hashes in its own
log, and its files were not on disk to open. §6's numbers are unchanged.

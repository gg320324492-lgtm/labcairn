# The real window and the packaged build: menu, rehearsals, and the light applied state

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14 with the command quoted beside it.
**Tree:** worktree `eloquent-volhard-7eb45f`, branch
`claude/eloquent-volhard-7eb45f`, over `e8b721ab` (current `main`). The
real-window and packaged measurements were taken from `2bf9335f` in worktree
`friendly-jackson-608e52`; `git diff --stat 2bf9335f e8b721ab -- shell/`
is empty, so the shell surfaces this record measures did not move between
the two commits. The packaged backend, web bundle and installer were built
from `2bf9335f`.
**Status:** measured, local evidence only. No push, no pull request, no CI
run. The installer is unsigned, as every previous one is.

This record closes the open items of
`docs/acceptance/product-polish-2026-12-12.md` §5 (the menu's appearance in
a real window, the rehearsals, screenshots) and
`docs/acceptance/packaged-ui-2026-12-12.md` §7 (screenshots read back as
images, a fresh unapplied round applied in the light theme). Signing and the
elevated install remain out of reach and are re-stated in §6.

## 1. The real window: the menu bar on screen

A real Electron 45.2.3 window was launched from this tree in both shapes
(dev: `electron . --remote-debugging-port=…`; product-shaped: the same
window with the product switch), restored and raised from the main process
over `--inspect` (`win.restore(); win.show(); win.setAlwaysOnTop(true,
'screen-saver'); win.focus(); win.moveTop()`) — the same BrowserWindow, not
a test double. The application menu was read from the running main process
(`require('electron').Menu.getApplicationMenu()`) and the native window was
photographed with and without each menu open.

```
node window-probe.mjs dev     dev-menu     <workspace> <shots>   exit 0
node window-probe.mjs product product-window <workspace> <shots> exit 0
```

| menu | items (accelerator) |
|---|---|
| LabCairn | 关于 LabCairn (F1), separator, 退出 (Ctrl+Q) |
| 视图 | 重新加载 (Ctrl+R), 实际大小 (Ctrl+0), 放大 (Ctrl+=), 缩小 (Ctrl+-), 全屏 (F11) |
| 窗口 | 最小化, 关闭窗口 |

The dev run additionally carries **强制重新加载 (Ctrl+Shift+R)** and
**开发者工具 (Ctrl+Shift+I)** in 视图; the product-shaped run's menu JSON
does not contain either, and the photographs agree
(`dev-menu-menu-view.png` shows both, `product-window-menu-view.png` shows
neither). The menu's appearance — labels, separators, accelerators, and the
native bar above the page — is carried by the read-back images, not only by
the JSON.

## 2. The rehearsals

The five rehearsals were run against real Electron windows from the tree
(`node scripts/<rehearsal>.mjs`). Four went red on the 2026-12-12 design
moves — the strip's connected label is 已连接 (was LabCairn — 已连接), the
refusal label is 服务未能启动, the bridge gained two members, and the
product strip withholds its detail — and were settled by editing the shell
tests only (product code is out of this card's scope):

| rehearsal | before | after |
|---|---|---|
| `rehearse-loop.mjs` | exit 1 (strip said 服务已停止; `bridgeKeys` was `[guard,status]` against a four-member bridge) | exit 0 |
| `rehearse-lifecycle.mjs` | exit 1 (refusal strip label 服务未能启动; detail withheld in product) | exit 0, 3 arms |
| `rehearse-live-guard.mjs` | exit 1 (`bridgeKeys`) | exit 0 |
| `rehearse-dev-vite.mjs` | exit 1 (strip said 服务已停止) | exit 0 |
| `rehearse-packaged-shell-env.mjs` | exit 0, 7 passed | exit 0, 7 passed |

`shell/scripts/lib/rehearsal-support.mjs`'s `pageState()` now reads the
strip's `hidden` attribute **and its computed `display`**: the attribute is
not the appearance (§3), and a rehearsal that asserts only the attribute
would stay green over a strip that is on screen.

**The connected-visibility assertion is deliberately not pinned on the
current (defective) appearance.** The loop and dev-vite rehearsals log
`hidden`/`display` on the connected product strip and assert only that the
address is withheld; the disconnected and refused states assert
`hidden === false`. When §3's defect is fixed, the connected state's
assertion becomes `hidden === true && display === 'none'` and the witnesses
above are the place to add it.

```
shell$ node --test test/*.test.mjs
ℹ tests 205   ℹ pass 205   ℹ fail 0   exit 0 (40.4 s)
```

## 3. Finding: the connected product strip is visible

**Measured, not fixed by this card.** In the product-shaped dev window and
in the packaged window, the strip reads
`{"hidden": true, "display": "flex", "box": true, "label": "已连接"}` —
the `hidden` attribute is set, the inline `display:flex` wins, and the strip
occupies the bottom-left of the page. `shell/src/preload.cjs`
`renderStrip()` writes the inline `display:flex` style and later sets
`strip.hidden = !currentDev && quiet`; an inline declaration outranks the
user-agent `[hidden] { display:none }` rule, so the attribute has no
effect.

The 2026-12-12 record's sentence "A connected product shows no strip at
all" is therefore **not held by a launch**: the template and preload
witnesses assert the attribute, not the appearance. The one-line fix is a
follow-up card — product style `display:none` while connected,
`display:flex` otherwise, plus a shell test on the computed display — and it
is not made here (this card is measurement only). The photographs show the
已连接 pill in both the product-shaped window and the packaged applied
state (`applied-round/03-fresh-light-applied.png`, bottom-left).

## 4. The packaged build, the install-over, and the packaged window

Build, in order, from the worktree:

```
web$   pnpm install --frozen-lockfile --prefer-offline      exit 0
web$   pnpm build                                           exit 0
shell$ pnpm install --frozen-lockfile --prefer-offline      exit 0
repo$  uv pip install pyinstaller --python ../../../.venv/Scripts/python.exe  exit 0
repo$  node shell/scripts/build-backend-freeze.mjs          exit 0
```

| what | value |
|---|---|
| frozen backend `labcairn.exe` | **226,024,768 B**, 154.7 s, PyInstaller 6.22.3 |
| installer | **233,910,107 B**, `LabCairn Setup 0.1.0.exe`, built 10:26 |
| packaged `LabCairn.exe` | 249,831,936 B |

**The installer is unsigned.** The builder log says, three times, "no code
signing certificate configured, signing is skipped" — for
`elevate-staging-2/resources/elevate.exe`, the uninstaller and the
installer.

The installer was run over the previous install, silently, with the
backslash destination form NSIS accepts:

```
"<dist>/LabCairn Setup 0.1.0.exe" /S '/D=E:\labcairn-local\install\packaged-ui-20261211'
# exit 0 (Start-Process -Wait). NSIS exits 1 or 2 with no install when a
# LabCairn process, or an earlier install run, still holds the directory,
# which is why the measurement waits for both to drain before it starts.
```

The uninstall registry key is the same single identity as before —
`DisplayName = LabCairn 0.1.0`, `DisplayVersion = 0.1.0` — and there is one
`packaged-ui-*` directory under `E:/labcairn-local/install`.

**The install-over replaced the same bytes the build produced.** The
installed `resources/backend/labcairn/labcairn.exe` and the
`win-unpacked` copy hash identically —
`a6a054ea24d1e70fdf0e…` — and both carry `web-dist/assets/index-CfOmkiE8.js`.
There is one `packaged-ui-*` directory under `E:/labcairn-local/install`.

The packaged app was launched against the scratch workspace:

```
LABCAIRN_SHELL_WORKSPACE=E:\labcairn-local\tmp\verify-20261214\ws-round\ws \
  E:\labcairn-local\install\packaged-ui-20261211\LabCairn.exe \
  --remote-debugging-port=9444 \
  --user-data-dir=E:\labcairn-local\tmp\verify-20261214\userdata\packaged-round
```

The shell refuses the command line (it prints `refused argv …` for each
argument) while Chromium opens the debugging port — the two behaviours are
independent, and the refusal is the shell's policy working. The page loaded
from the packaged backend's own origin (`http://127.0.0.1:64383/` on the
second launch; `http://127.0.0.1:49879/` on the first). The menu read over
CDP is the product menu: 关于 LabCairn / 退出; 重新加载, 实际大小, 放大,
缩小, 全屏; 窗口 items — **no 强制重新加载 and no 开发者工具**. The
predecessor launch's photographs, read back as images, show the same menu
with 视图 open (`shots/packaged-menu-view.png`) and the 已连接 pill
(`shots/packaged-window.png`).

## 5. A fresh unapplied round, applied in light

The scratch workspace
`E:/labcairn-local/tmp/verify-20261214/ws-round/ws` was built through the
product's own application layer (the test fixtures' `build_chain`, then
`record_review_suggestion` and `record_review_decision`; the seeding scripts
live outside the repository): two versions, two comments, one suggestion on
paragraph 1 — `old_text` " from a single observation." → `new_text`
" from a single observation (see Equation 1).", verdict `accepted` — and no
version edge from the round to an output. The comment's anchor resolved to
text hashing to `06a73dd984f4…`.

**The refused walk is kept as evidence of the refusal.** An earlier walk
copied the 2026-12-11 workspace, whose manuscript had already been rewritten
by the 2026-12-12 apply; the apply refused with `chain_anchor_stale` — "the
feedback 'fb-e992960ac4ef4f90' was recorded against text hashing to
b921605ba3c03379c08eea60bacd0b53c0cef0c9eb2e106e533a64e1d1a3b34e, and the
manuscript now reads differently" — which is the product's correct
behaviour (a stale anchor is reported as stale, not silently re-pointed).
Those screenshots are under
`E:/labcairn-local/acceptance-shots-20261214/rejected-round/`.

The applied walk, attached to the packaged page over CDP:

```
PREVIEW SENTENCE: 将写入 1 处修改，涉及 1 个段落。
OUTCOME:          已写入 1 处修改，输出版本 pv-01a27281-b580-75。
```

| deliverable | bytes | sha256 |
|---|---|---|
| 带批注稿 | 2,392 | `2a48195b6223…b420331` |
| 清洁稿 | 2,343 | `e08464be480d…1497008c6` |
| 意见回复表 | 608 | `addde04505dc…5d1451f0` |
| 质量报告 | 1,252 | `58aa27844fce…3e81fa681` |

Six quality checks all 通过: `opinion_coverage`,
`suggestion_correspondence`, `edit_scope`, `evidence_complete`,
`response_table_consistency`, `report_binding`. The four export blobs were
read over CDP and carry the same sizes and SHA-256 values as the
deliverables' descriptions above.

**The screenshots were read back as images.** The theme at capture time was
`document.documentElement.dataset.theme === 'light'`. In
`applied-round/02-fresh-light-preview.png` the preview panel says
将写入 1 处修改 and shows the accepted suggestion on 第 1 段; in
`applied-round/03-fresh-light-applied.png` the button reads 已应用, the
version `pv-01a27281-b580-75` is on screen, the four deliverables show
待导出 with 导出 buttons, and the quality-check panel lists the checks
passing. `applied-round/01-packaged-signed-out.png` shows the same page
before the apply, signed in. In all three the 已连接 pill is visible at the
bottom-left — the §3 defect, on screen.

## 6. What was not verified

- **The installer is unsigned**, so SmartScreen and signature checks were
  not part of this walk; the builder log records the skip.
- **One machine, one user, one Windows build.** No elevated (per-machine)
  install was tried; the package is per-user NSIS.
- **The connected-strip defect (§3) is not fixed here** — this card is
  measurement only, and the fix is a follow-up card.
- The redesign prototype's exact easing numbers were not sampled; the
  prototype declares no transitions, as the 2026-12-12 record says.

## 7. External paths

The paths this record names outside the repository are:

- `E:/labcairn-local/tmp/verify-20261214/` — logs, userdata, `ws-round`,
  and the measurement scripts (`packaged-apply-walk-round.py`,
  `seed-round.py`, `update-round-suggestion.py`)
- `E:/labcairn-local/acceptance-shots-20261214/` — `applied-round/` and
  `rejected-round/`
- `E:/labcairn-local/dist/packaged-ui-20261214/` — installer and
  `win-unpacked`
- `E:/labcairn-local/install/packaged-ui-20261211/` — the installed app

They are in `docs/ci/external-paths.json` after
`python scripts/build_external_path_ledger.py --write`.

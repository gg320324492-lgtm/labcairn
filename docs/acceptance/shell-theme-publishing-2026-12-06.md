# The shell's theme publishing, measured

**Date:** 2026-12-06. **Measured on:** Windows 11, Electron 45.2.3 (the pin in
`shell/package.json`), a real window driven by a script. **Not measured:** a
human toggling Settings › Personalisation › Colours — the script drives
`nativeTheme.themeSource`, which is the same switch Electron reports through
`nativeTheme.shouldUseDarkColors` and the `updated` event.

The question was the one design §7.5 leaves open
(`docs/design/ui-spec-2026-12-05.md:772` — `**What is left for the
implementing session:** read \`data-shell-theme\` as the`): does the attribute
the shell publishes tell the truth, does it arrive early enough to style the
first paint, and is the menu still only window commands?

## How it was measured

A harness outside the checkout (`E:\labcairn-local\tmp\theme-measure-2026-12-06`,
removed in the owner-approved 2026-12-31 cleanup) launched Electron with the
shell's real `src/preload.cjs` and imported the real
`themeOf` / `attachThemeSync` / `windowBackgroundFor` from `src/theme.mjs`. It
mirrored `main.mjs`'s two publications — the immediate one from
`attachThemeSync` (`shell/src/main.mjs:248` — `  state.detachTheme =
attachThemeSync({ nativeTheme, publish: publishTheme })`) and the re-send on
`did-finish-load` (`shell/src/main.mjs:259` — `    win.webContents.send(THEME_CHANNEL,
{ theme: state.theme })`) — and loaded a local page that records
`performance.now()` marks in `<head>`:

- a script before any stylesheet, recording `documentElement`'s
  `data-shell-theme`;
- a `<style>` that answers `html[data-shell-theme="dark"]`;
- a script after the stylesheet, recording the attribute again;
- a `MutationObserver` on the root for the moment the attribute first appears.

The harness output is in the two runs below. The live-switch latency is an
**upper bound**: it includes the 5 ms poll and the `executeJavaScript` round
trip, so the attribute may move sooner than the number says.

## 1. Does the attribute follow a live OS theme change?

**Holds, before and after the change.** With the window open, setting
`nativeTheme.themeSource = 'light'` and then `'dark'` moved
`data-shell-theme` both times:

| run | dark → light | light → dark |
| --- | --- | --- |
| before the change | 13 ms (2 polls, 17 ms wall) | 13 ms (2 polls, 32 ms wall) |
| after the change | 9 ms (2 polls, 15 ms wall) | 11 ms (2 polls, 15 ms wall) |

The mechanism was already right: `attachThemeSync` listens for `updated`
(`shell/src/theme.mjs:62` — `export function attachThemeSync({ nativeTheme,
publish }) {`) and `publishTheme` sends the new value (`shell/src/main.mjs:119`
— `  state.window.webContents.send(THEME_CHANNEL, { theme })`). The existing
fake-`nativeTheme` cases in `shell/test/theme.test.mjs` already held this; the
live run confirms the fake and the real event agree.

## 2. Does the first paint carry it?

**Did not hold; fixed.** Before the change, the page's first script and the
script after its stylesheet both read `null`:

```
firstLoad: attrAtHeadStart: null, attrAfterStyle: null,
           styleApplied: 71.6 ms, load: 73.3 ms,
           first attribute write: 87.7 ms
```

The attribute arrived **14 ms after the load event** — from the
`did-finish-load` re-send
(`shell/src/main.mjs:259` — `    win.webContents.send(THEME_CHANNEL, {
theme: state.theme })`). The main process's earlier publication is sent before
the page exists, so the page's first stylesheet ran with no attribute and a
dark desktop got a light page until the re-send landed. The window's
background colour stops the *frame* from flashing white
(`shell/src/window-options.mjs:33` — `    backgroundColor:
windowBackgroundFor(theme),`), but it does not style the page.

Why the preload could not simply write the attribute when it loaded: at
document start `document.documentElement` is **null**. Measured on the same
machine: the preload ran at 78.6 ms with `root: null`, the parser inserted
`<html>` at 81.7 ms, and the page's first script ran at 82.4 ms. A write at
preload time writes into nothing.

The fix, in three parts:

1. **The preload asks, synchronously, before the page parses.** `sendSync`
   returns the current theme while the preload is still the only code running
   (`shell/src/preload.cjs:315` — `  firstTheme =
   themeOf(ipcRenderer.sendSync(THEME_REQUEST_CHANNEL))`). On the channel both
   sides name (`shell/src/theme.mjs:31` — `export const THEME_REQUEST_CHANNEL =
   'shell:theme:request'`).
2. **The main process answers with the live value**, not the value the window
   was opened with (`shell/src/main.mjs:133` — `  ipcMain.on(THEME_REQUEST_CHANNEL,
   (event) => {`), installed before the window is created
   (`shell/src/main.mjs:224` — `  installThemeIpc()`). A reload after a live
   system change therefore gets the live theme.
3. **The write waits for the root, and runs before the next page script.**
   When `documentElement` is not there yet, a `MutationObserver` on `document`
   writes the theme the moment the parser inserts `<html>`
   (`shell/src/preload.cjs:326` — `  const observer = new
   MutationObserver(() => {`). Measured, the callback runs before the page's
   first stylesheet. The write itself is the same validated one the live
   channel uses (`shell/src/preload.cjs:306` — `  root.setAttribute('data-shell-theme',
   theme)`).

After the change, the same page:

```
firstLoad: attrAtHeadStart: "dark", attrAfterStyle: "dark",
           styleApplied: 98.9 ms, load: 100.5 ms
```

## 3. Is the menu still only window commands?

**Holds.** Every leaf was walked; each is an Electron `role` or the About
dialog, and none reaches the service, a network resource or product state:

| menu | leaf | role or handler | line |
| --- | --- | --- | --- |
| 文件 | 关闭窗口 | `close` | `shell/src/menu.mjs:70` — `{ label: '关闭窗口', role: 'close', accelerator: 'Ctrl+W' },` |
| 文件 | 退出 | `quit` | `shell/src/menu.mjs:72` — `{ label: '退出', role: 'quit', accelerator: 'Ctrl+Q' },` |
| 编辑 | 撤销 / 重做 | `undo` / `redo` | `shell/src/menu.mjs:78` — `{ label: '撤销', role: 'undo', accelerator: 'Ctrl+Z' },` |
| 编辑 | 剪切 / 复制 / 粘贴 / 全选 | `cut` / `copy` / `paste` / `selectAll` | `shell/src/menu.mjs:81` — `{ label: '剪切', role: 'cut', accelerator: 'Ctrl+X' },` |
| 视图 | 重新加载 / 强制重新加载 | `reload` / `forceReload` | `shell/src/menu.mjs:90` — `{ label: '重新加载', role: 'reload', accelerator: 'Ctrl+R' },` |
| 视图 | 实际大小 / 放大 / 缩小 | `resetZoom` / `zoomIn` / `zoomOut` | `shell/src/menu.mjs:93` — `{ label: '实际大小', role: 'resetZoom', accelerator: 'Ctrl+0' },` |
| 视图 | 全屏 / 开发者工具 | `togglefullscreen` / `toggleDevTools` | `shell/src/menu.mjs:97` — `{ label: '全屏', role: 'togglefullscreen', accelerator: 'F11' },` |
| 窗口 | 最小化 | `minimize` | `shell/src/menu.mjs:103` — `submenu: [{ label: '最小化', role: 'minimize', accelerator: 'Ctrl+M' }],` |
| 帮助 | 关于 LabCairn | `click: onAbout` (local dialog) | `shell/src/menu.mjs:107` — `submenu: [{ label: ABOUT_ITEM_LABEL, accelerator: 'F1', click: onAbout }],` |

`reload` re-fetches the page from the service the shell already loaded, but
the menu item itself makes no request and changes no product state; it is a
window command. The About handler is
`shell/src/main.mjs:104` — `  void showAbout({ dialog, window: win, info:
currentAboutInfo() })`, an Electron `dialog`, not a network resource.

## What was added as a witness

- `shell/test/preload-mount.test.mjs` — the synchronous request marks the root
  before any page script (red without the `sendSync`), the observer marks the
  root when it appears at document start (red without the observer — checked by
  mutation: removing the observer fails exactly this case), and a failed
  request leaves the live update working.
- `shell/test/theme.test.mjs` — the request channel and the preload's literal
  agree, and `main.mjs` registers the answer and installs it (red with
  `installThemeIpc()` removed — checked by mutation).
- `shell/test/menu.test.mjs` — every role is in the measured window/editing
  set, and About is the only `click`.

## What this measurement cannot say

- **A human's OS toggle.** The script drives `nativeTheme.themeSource`; the
  real Settings switch is reported through the same property, but that
  equivalence is Electron's documentation, not a reading taken here.
- **A visible flash.** `main.mjs` shows the window only after the page loads
  (`shell/src/main.mjs:320` — `  win.show()`), so the pre-fix gap was not
  observed on screen; what was measured is the page's own timing, which is the
  one the next implementing session needs. A slow page could still show the
  pre-fix ordering; the synchronous answer removes it.
- **The page actually reading the attribute.** This record's scope is the
  shell side. The page's own theme switch and `data-theme` are the settings
  popover's work.

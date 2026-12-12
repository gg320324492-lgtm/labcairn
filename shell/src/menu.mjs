/**
 * The application menu: a product menu, not the Windows scaffold.
 *
 * **Why a template module.** `Menu.buildFromTemplate` and
 * `Menu.setApplicationMenu` need a running Electron app, so a menu built
 * inline in `main.mjs` would be a menu no witness can read. The template is
 * a pure function of its inputs, so the cases in `test/menu.test.mjs` assert
 * the labels, the roles and the accelerators without a display — and a menu
 * item deleted from this file is a case that reddens.
 *
 * **What the owner asked for, 2026-12-12.** The packaged app showed the
 * default Electron bar — 文件 / 编辑 / 视图 / 窗口 / 帮助 — and it read as an
 * engineering build rather than a product. The replacement is three menus:
 * the application's own (about, quit), 视图 (reload, zoom, full screen), and
 * 窗口 (minimise, close). The edit commands are not listed because the page
 * handles them itself — cut, copy, paste, undo and redo are Chromium's own
 * accelerators and work without a menu item — and a menu that lists them
 * only to delegate adds five entries a reader never needs.
 *
 * **Developer tools are for development builds only.** `Ctrl+Shift+I` opens
 * the inspector, and an inspector in a shipped product is a lever nothing
 * is meant to pull. `main.mjs` passes `dev`, and the item exists only when
 * it is true; the witness asserts both halves.
 *
 * **The labels are Chinese by the owner's 2026-12-05 ruling.** The
 * interface is Chinese-primary; the repository (this comment, the
 * identifiers, the tests) stays English. The labels are the product
 * vocabulary, not prose, and `tests/test_no_reference_leakage.py` pins them
 * as such.
 *
 * **Every item does something the shell can already do.** `role` items are
 * handled by Electron itself, and the one `click` item opens the About
 * dialog `main.mjs` supplies. A menu of dead buttons would be a worse first
 * impression than no menu.
 */

/** The application menu's About item, and the dialog it opens. */
export const ABOUT_ITEM_LABEL = '关于 LabCairn'

/**
 * The accelerators the app menu owns, with motion on. Exported so a witness
 * can hold the template to them, and so `main.mjs` does not need a second
 * list. The dev-only pair (`Ctrl+Shift+R`, `Ctrl+Shift+I`) is listed
 * separately below.
 *
 * `Ctrl+Q` is the quit key Windows users expect from a desktop app; `Ctrl+W`
 * closes the window (and, through `window-all-closed`, the app); `F1` is
 * the About key.
 */
export const APP_ACCELERATORS = Object.freeze([
  'Ctrl+W',
  'Ctrl+Q',
  'Ctrl+R',
  'Ctrl+0',
  'Ctrl+=',
  'Ctrl+-',
  'F11',
  'Ctrl+M',
  'F1',
])

/** The accelerators only a development build declares. */
export const DEV_ACCELERATORS = Object.freeze(['Ctrl+Shift+R', 'Ctrl+Shift+I'])

/**
 * Build the menu template.
 *
 * @param {object} options
 * @param {() => void} options.onAbout opens the About dialog
 * @param {boolean} [options.dev] whether this build may open the inspector
 * @returns {Array<object>} an Electron menu template.
 */
export function buildMenuTemplate({ onAbout, dev = false }) {
  if (typeof onAbout !== 'function') {
    throw new TypeError('buildMenuTemplate needs an onAbout handler; the About item must open a dialog')
  }
  const viewSubmenu = [
    { label: '重新加载', role: 'reload', accelerator: 'Ctrl+R' },
    ...(dev
      ? [{ label: '强制重新加载', role: 'forceReload', accelerator: 'Ctrl+Shift+R' }]
      : []),
    { type: 'separator' },
    { label: '实际大小', role: 'resetZoom', accelerator: 'Ctrl+0' },
    { label: '放大', role: 'zoomIn', accelerator: 'Ctrl+=' },
    { label: '缩小', role: 'zoomOut', accelerator: 'Ctrl+-' },
    { type: 'separator' },
    { label: '全屏', role: 'togglefullscreen', accelerator: 'F11' },
    ...(dev
      ? [
          { type: 'separator' },
          { label: '开发者工具', role: 'toggleDevTools', accelerator: 'Ctrl+Shift+I' },
        ]
      : []),
  ]
  return [
    {
      label: 'LabCairn',
      submenu: [
        { label: ABOUT_ITEM_LABEL, accelerator: 'F1', click: onAbout },
        { type: 'separator' },
        { label: '退出', role: 'quit', accelerator: 'Ctrl+Q' },
      ],
    },
    { label: '视图', submenu: viewSubmenu },
    {
      label: '窗口',
      submenu: [
        { label: '最小化', role: 'minimize', accelerator: 'Ctrl+M' },
        { label: '关闭窗口', role: 'close', accelerator: 'Ctrl+W' },
      ],
    },
  ]
}

/**
 * Every non-separator item in a template, depth first.
 *
 * @param {Array<object>} template
 * @returns {Array<object>}
 */
export function menuItems(template) {
  const items = []
  const walk = (entries) => {
    for (const entry of entries) {
      if (entry.type === 'separator') continue
      items.push(entry)
      if (Array.isArray(entry.submenu)) walk(entry.submenu)
    }
  }
  walk(template)
  return items
}

/** The accelerators a template declares, in template order. */
export function declaredAccelerators(template) {
  return menuItems(template)
    .map((item) => item.accelerator)
    .filter((accelerator) => typeof accelerator === 'string')
}

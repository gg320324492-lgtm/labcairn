/**
 * The application menu: the Windows menu bar as a template, and nothing else.
 *
 * **Why a template module.** `Menu.buildFromTemplate` and
 * `Menu.setApplicationMenu` need a running Electron app, so a menu built
 * inline in `main.mjs` would be a menu no witness can read. The template is
 * a pure function of its inputs, so the cases in `test/menu.test.mjs` assert
 * the labels, the roles and the accelerators without a display — and a menu
 * item deleted from this file is a case that reddens.
 *
 * **The labels are Chinese by the owner's 2026-12-05 ruling.** The interface
 * is Chinese-primary; the repository (this comment, the identifiers, the
 * tests) stays English. The labels are the product vocabulary, not prose, and
 * `tests/test_no_reference_leakage.py` pins them as such.
 *
 * **Every item does something the shell can already do.** The menu carries no
 * placeholder entry: `role` items are handled by Electron itself, and the one
 * `click` item opens the About dialog `main.mjs` supplies. A menu of dead
 * buttons would be a worse first impression than no menu.
 */

/** The Help menu's About item, and the dialog it opens. */
export const ABOUT_ITEM_LABEL = '关于 LabCairn'

/**
 * The accelerators the app menu owns. Exported so a witness can hold the
 * template to them, and so `main.mjs` does not need a second list.
 *
 * `Ctrl+Q` is the quit key Windows users expect from a desktop app; `Ctrl+W`
 * closes the window (and, through `window-all-closed`, the app);
 * `Ctrl+Shift+I` is Electron's inspector chord; `F1` is the About key.
 */
export const APP_ACCELERATORS = Object.freeze([
  'Ctrl+W',
  'Ctrl+Q',
  'Ctrl+Z',
  'Ctrl+Y',
  'Ctrl+X',
  'Ctrl+C',
  'Ctrl+V',
  'Ctrl+A',
  'Ctrl+R',
  'Ctrl+Shift+R',
  'Ctrl+0',
  'Ctrl+=',
  'Ctrl+-',
  'F11',
  'Ctrl+Shift+I',
  'Ctrl+M',
  'F1',
])

/**
 * Build the menu template.
 *
 * @param {object} options
 * @param {() => void} options.onAbout  opens the About dialog. Required: a
 *   Help menu whose About item does nothing is the dead button this module's
 *   header refuses.
 * @returns {Array<object>} an Electron menu template.
 */
export function buildMenuTemplate({ onAbout }) {
  if (typeof onAbout !== 'function') {
    throw new TypeError('buildMenuTemplate needs an onAbout handler; the About item must open a dialog')
  }
  return [
    {
      label: '文件',
      submenu: [
        { label: '关闭窗口', role: 'close', accelerator: 'Ctrl+W' },
        { type: 'separator' },
        { label: '退出', role: 'quit', accelerator: 'Ctrl+Q' },
      ],
    },
    {
      label: '编辑',
      submenu: [
        { label: '撤销', role: 'undo', accelerator: 'Ctrl+Z' },
        { label: '重做', role: 'redo', accelerator: 'Ctrl+Y' },
        { type: 'separator' },
        { label: '剪切', role: 'cut', accelerator: 'Ctrl+X' },
        { label: '复制', role: 'copy', accelerator: 'Ctrl+C' },
        { label: '粘贴', role: 'paste', accelerator: 'Ctrl+V' },
        { label: '全选', role: 'selectAll', accelerator: 'Ctrl+A' },
      ],
    },
    {
      label: '视图',
      submenu: [
        { label: '重新加载', role: 'reload', accelerator: 'Ctrl+R' },
        { label: '强制重新加载', role: 'forceReload', accelerator: 'Ctrl+Shift+R' },
        { type: 'separator' },
        { label: '实际大小', role: 'resetZoom', accelerator: 'Ctrl+0' },
        { label: '放大', role: 'zoomIn', accelerator: 'Ctrl+=' },
        { label: '缩小', role: 'zoomOut', accelerator: 'Ctrl+-' },
        { type: 'separator' },
        { label: '全屏', role: 'togglefullscreen', accelerator: 'F11' },
        { label: '开发者工具', role: 'toggleDevTools', accelerator: 'Ctrl+Shift+I' },
      ],
    },
    {
      label: '窗口',
      submenu: [{ label: '最小化', role: 'minimize', accelerator: 'Ctrl+M' }],
    },
    {
      label: '帮助',
      submenu: [{ label: ABOUT_ITEM_LABEL, accelerator: 'F1', click: onAbout }],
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

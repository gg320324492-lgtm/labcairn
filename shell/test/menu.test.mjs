/**
 * The application menu: a product menu, witnessed without a display.
 *
 * **Why a pure template.** `Menu.buildFromTemplate` needs a running app, so a
 * menu built inline in `main.mjs` would be a menu no witness can read. The
 * template is a function of its inputs; the cases below hold it to the
 * shape the owner asked for on 2026-12-12 — the application's own menu,
 * 视图 and 窗口, no 编辑 scaffold — to the shortcuts a desktop user keeps,
 * and to the one rule the owner added on 2026-12-05: the labels the user
 * reads are Chinese.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

import {
  ABOUT_ITEM_LABEL,
  APP_ACCELERATORS,
  DEV_ACCELERATORS,
  buildMenuTemplate,
  declaredAccelerators,
  menuItems,
} from '../src/menu.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SHELL_ROOT = path.resolve(HERE, '..')

/** The Han runs a string carries, in order. */
function hanRuns(text) {
  return text.match(/\p{Script=Han}+/gu) ?? []
}

const noopAbout = () => {}

/** The application's own name is not a label to translate. */
const APP_NAME_LABEL = 'LabCairn'

test('the bar is the product menu — the app, 视图 and 窗口 — and no editing scaffold', () => {
  const template = buildMenuTemplate({ onAbout: noopAbout })
  assert.deepEqual(
    template.map((menu) => menu.label),
    [APP_NAME_LABEL, '视图', '窗口'],
  )
  for (const menu of template) {
    assert.ok(Array.isArray(menu.submenu), `${menu.label} has no submenu`)
    assert.ok(menu.submenu.length > 0, `${menu.label} is empty`)
  }
  const labels = menuItems(template).map((item) => item.label)
  for (const removed of ['文件', '编辑', '帮助', '剪切', '粘贴']) {
    assert.equal(labels.includes(removed), false, `${removed} is still in the product menu`)
  }
})

test('every item the user reads carries a Chinese label', () => {
  const items = menuItems(buildMenuTemplate({ onAbout: noopAbout, dev: true }))
  for (const item of items) {
    assert.equal(typeof item.label, 'string', 'an item carries no label')
    if (item.label === APP_NAME_LABEL) continue
    assert.ok(
      hanRuns(item.label).length > 0,
      `the item labelled ${JSON.stringify(item.label)} is not Chinese; the interface is Chinese-primary (owner, 2026-12-05)`,
    )
  }
})

test('the shortcuts a desktop user keeps are declared, and no two share a chord', () => {
  const declared = declaredAccelerators(buildMenuTemplate({ onAbout: noopAbout, dev: true }))
  for (const required of ['Ctrl+Q', 'Ctrl+R', 'F1', 'Ctrl+W', 'Ctrl+Shift+I']) {
    assert.ok(declared.includes(required), `${required} is not in the menu`)
  }
  assert.equal(new Set(declared).size, declared.length, `two items share an accelerator: ${declared.join(', ')}`)
  // The exported lists are the template's own list, so a witness elsewhere
  // can hold the two together rather than restating one of them.
  assert.deepEqual([...APP_ACCELERATORS, ...DEV_ACCELERATORS].sort(), [...declared].sort())
})

test('a release build offers no inspector, and a development build does', () => {
  const release = declaredAccelerators(buildMenuTemplate({ onAbout: noopAbout }))
  const dev = declaredAccelerators(buildMenuTemplate({ onAbout: noopAbout, dev: true }))
  for (const shortcut of DEV_ACCELERATORS) {
    assert.equal(release.includes(shortcut), false, `${shortcut} is offered by a release build`)
    assert.ok(dev.includes(shortcut), `${shortcut} is missing from a development build`)
  }
  const releaseItems = menuItems(buildMenuTemplate({ onAbout: noopAbout }))
  assert.equal(
    releaseItems.some((item) => item.role === 'toggleDevTools'),
    false,
    'a release build draws a developer-tools item',
  )
  // The default is the release shape: a caller that forgets `dev` gets the
  // build a user runs.
  assert.deepEqual(
    declaredAccelerators(buildMenuTemplate({ onAbout: noopAbout })),
    declaredAccelerators(buildMenuTemplate({ onAbout: noopAbout, dev: false })),
  )
})

test('the menu reaches no product state — every role is a window or editing command', () => {
  // Design §7.5 keeps the shell's menu to window commands. A `click` that
  // opened a URL, called the service or changed product state would be a
  // second way into the workbench, outside the page's own surface. The
  // roles below are the measured set; the only `click` is About, which opens
  // a dialog the main process supplies.
  const windowCommands = new Set([
    'close',
    'quit',
    'undo',
    'redo',
    'cut',
    'copy',
    'paste',
    'selectAll',
    'reload',
    'forceReload',
    'resetZoom',
    'zoomIn',
    'zoomOut',
    'togglefullscreen',
    'toggleDevTools',
    'minimize',
  ])
  const items = menuItems(buildMenuTemplate({ onAbout: noopAbout }))
  for (const item of items) {
    if (typeof item.role === 'string') {
      assert.ok(windowCommands.has(item.role), `${item.role} is not a window or editing command`)
    }
  }
  const clicks = items.filter((item) => typeof item.click === 'function')
  assert.equal(clicks.length, 1, 'a second click item is a second surface the shell owns')
  assert.equal(clicks[0].label, ABOUT_ITEM_LABEL)
})

test('every leaf item is a role Electron handles or a click the shell supplies', () => {
  const template = buildMenuTemplate({ onAbout: noopAbout })
  const leaves = []
  const walk = (entries) => {
    for (const entry of entries) {
      if (Array.isArray(entry.submenu)) walk(entry.submenu)
      else if (entry.type !== 'separator') leaves.push(entry)
    }
  }
  walk(template)
  assert.ok(leaves.length > 0, 'the menu has no leaf items')
  for (const item of leaves) {
    const handled = typeof item.role === 'string' || typeof item.click === 'function'
    assert.ok(handled, `the item ${JSON.stringify(item.label)} has neither a role nor a click — a dead button`)
  }
  const about = menuItems(template).find((item) => item.label === ABOUT_ITEM_LABEL)
  assert.ok(about, 'the Help menu carries no About item')
  assert.equal(typeof about.click, 'function', 'the About item does not open a dialog')
})

test('the About item calls the handler it was given, and only that', () => {
  const calls = []
  const template = buildMenuTemplate({ onAbout: () => calls.push('about') })
  const about = menuItems(template).find((item) => item.label === ABOUT_ITEM_LABEL)
  about.click()
  assert.deepEqual(calls, ['about'])
})

test('a template without an About handler is refused, not built with a dead item', () => {
  assert.throws(() => buildMenuTemplate({}), TypeError)
  assert.throws(() => buildMenuTemplate({ onAbout: 'later' }), TypeError)
})

test('the menu is installed by main.mjs, and the install is one named call', () => {
  const source = fs.readFileSync(path.join(SHELL_ROOT, 'src', 'main.mjs'), 'utf8')
  assert.match(source, /Menu\.setApplicationMenu\(/, 'main.mjs never installs the menu')
  assert.match(source, /buildMenuTemplate\(\{ onAbout:/, 'main.mjs builds a menu that is not the witnessed template')
})

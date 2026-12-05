/**
 * The window's construction options: what `new BrowserWindow` receives.
 *
 * `window-security.test.mjs` holds the `webPreferences` object; this file
 * holds the geometry and the paint around it — the remembered rectangle, the
 * minimum size, the theme's background colour, and `show: false`, which is
 * what keeps the user from seeing the blank frame the strip exists to
 * diagnose.
 */

import assert from 'node:assert/strict'
import test from 'node:test'

import { windowOptionsFor } from '../src/window-options.mjs'
import { DEFAULT_BOUNDS, MIN_HEIGHT, MIN_WIDTH } from '../src/window-state.mjs'
import { windowBackgroundFor } from '../src/theme.mjs'

const PREFS = Object.freeze({ nodeIntegration: false })

test('a first launch asks for the default 1200x800 window', () => {
  const options = windowOptionsFor({ state: null, theme: 'light', webPreferences: PREFS })
  assert.equal(options.width, DEFAULT_BOUNDS.width)
  assert.equal(options.height, DEFAULT_BOUNDS.height)
  assert.equal('x' in options, false, 'a first launch placed the window itself')
  assert.equal(options.webPreferences, PREFS, 'the webPreferences object was not passed through')
})

test('a remembered state sets the size and, when it has one, the position', () => {
  const options = windowOptionsFor({
    state: { x: 40, y: 60, width: 1400, height: 900, maximized: false },
    theme: 'light',
    webPreferences: PREFS,
  })
  assert.deepEqual(
    { x: options.x, y: options.y, width: options.width, height: options.height },
    { x: 40, y: 60, width: 1400, height: 900 },
  )
})

test('the minimum size is the workbench’s usable floor', () => {
  const options = windowOptionsFor({ state: null, theme: 'light', webPreferences: PREFS })
  assert.equal(options.minWidth, MIN_WIDTH)
  assert.equal(options.minHeight, MIN_HEIGHT)
})

test('the window is shown only after the page loads, and titled', () => {
  const options = windowOptionsFor({ state: null, theme: 'light', webPreferences: PREFS })
  assert.equal(options.show, false, 'the window is shown before the page loads')
  assert.equal(options.title, 'LabCairn')
})

test('the first paint is the system theme’s colour', () => {
  for (const theme of ['dark', 'light']) {
    const options = windowOptionsFor({ state: null, theme, webPreferences: PREFS })
    assert.equal(options.backgroundColor, windowBackgroundFor(theme))
  }
})

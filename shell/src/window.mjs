/** The window factory: builds the shell's one BrowserWindow with the §5 baseline.
 *
 * Lives apart from `main.mjs` so the construction is one named call the
 * witness can read: `createShellWindow` returns the window *and* the
 * `webPreferences` object it was constructed with, and attaches the
 * navigation guards with a refusal log the witness reads back.
 *
 * **The remembered geometry.** The window opens where it last closed
 * (`window-state.mjs`), within the screen it is opening on, and with the
 * background colour its system theme calls for (`theme.mjs`). A first launch
 * with no state opens the audit's 1200x800, centred by the OS.
 */

import path from 'node:path'
import { BrowserWindow } from 'electron'
import { shellWebPreferences, attachNavigationGuards } from './window-security.mjs'
import { windowOptionsFor } from './window-options.mjs'

export function createShellWindow({ allowedOrigins, report = null, state = null, theme = 'light' }) {
  const preloadPath = path.join(import.meta.dirname, 'preload.cjs')
  const webPreferences = shellWebPreferences({ preloadPath })
  const win = new BrowserWindow(windowOptionsFor({ state, theme, webPreferences }))
  if (state !== null && state.maximized === true) win.maximize()
  const refusals = []
  attachNavigationGuards(win.webContents, { allowedOrigins: () => allowedOrigins.current, refusals, report })
  return { win, webPreferences, refusals }
}

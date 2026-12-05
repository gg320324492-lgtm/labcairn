/**
 * The `BrowserWindow` options, as a pure function.
 *
 * `window.mjs` hands this object to `new BrowserWindow`; keeping the object
 * here means the remembered geometry, the minimum size, the background colour
 * and `show: false` are all readable by a witness without a display — the same
 * arrangement `window-security.mjs` uses for `webPreferences`.
 */

import { DEFAULT_BOUNDS, MIN_HEIGHT, MIN_WIDTH } from './window-state.mjs'

import { windowBackgroundFor } from './theme.mjs'

/**
 * @param {object} options
 * @param {{ width: number, height: number, x?: number, y?: number, maximized?: boolean } | null} options.state
 * @param {'dark' | 'light'} options.theme
 * @param {object} options.webPreferences
 * @returns {object} the options `new BrowserWindow` receives
 */
export function windowOptionsFor({ state, theme, webPreferences }) {
  const bounds = state ?? DEFAULT_BOUNDS
  return {
    width: bounds.width,
    height: bounds.height,
    ...(typeof bounds.x === 'number' && typeof bounds.y === 'number' ? { x: bounds.x, y: bounds.y } : {}),
    minWidth: MIN_WIDTH,
    minHeight: MIN_HEIGHT,
    // The window is shown only after the page loads, so the user never sees
    // the blank frame the preload's strip exists to diagnose.
    show: false,
    title: 'LabCairn',
    backgroundColor: windowBackgroundFor(theme),
    webPreferences,
  }
}

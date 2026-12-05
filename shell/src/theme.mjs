/**
 * The system theme, and how the shell follows it.
 *
 * **What is watched, and why here.** `nativeTheme` only exists in a running
 * Electron app, so the decision is a pure function over it and the listener
 * is attached through an injected object. `test/theme.test.mjs` drives a fake
 * `nativeTheme` through a dark/light switch and asserts what the shell
 * published — the same shape `window-security.mjs` uses for its guards.
 *
 * **The renderer is told, not styled.** The shell publishes the theme on
 * `shell:theme` and the preload marks `document.documentElement`; the
 * workbench's own palette is the web tree's business (out of this task's
 * scope). The shell does set the window's background colour so a dark desktop
 * does not flash white before the page paints.
 */

/** The channel the theme travels on, main process to preload. */
export const THEME_CHANNEL = 'shell:theme'

/**
 * The channel the preload asks the current theme on, synchronously, at
 * document start.
 *
 * The first `shell:theme` publication is made when the main process starts
 * following the system, which is before the page exists; the re-send on
 * `did-finish-load` arrives after the page's own stylesheets have applied.
 * So the preload asks directly, and the answer is on the root before the
 * first stylesheet runs. A synchronous request is the only one whose result
 * is available to a preload at document start.
 */
export const THEME_REQUEST_CHANNEL = 'shell:theme:request'

/**
 * The theme a `nativeTheme` object reports.
 *
 * @param {{ shouldUseDarkColors?: boolean } | null} nativeTheme
 * @returns {'dark' | 'light'}
 */
export function themeOf(nativeTheme) {
  return nativeTheme !== null && nativeTheme.shouldUseDarkColors === true ? 'dark' : 'light'
}

/**
 * The window's background colour for a theme, so the first paint does not
 * flash the wrong colour.
 *
 * @param {'dark' | 'light'} theme
 * @returns {string}
 */
export function windowBackgroundFor(theme) {
  return theme === 'dark' ? '#1f2430' : '#f7f8fa'
}

/**
 * Publish the current theme now, and again whenever the system theme changes.
 *
 * @param {object} options
 * @param {{ shouldUseDarkColors: boolean, on: Function, removeListener: Function }} options.nativeTheme
 * @param {(theme: 'dark' | 'light') => void} options.publish
 * @returns {() => void} detach the listener
 */
export function attachThemeSync({ nativeTheme, publish }) {
  const emit = () => publish(themeOf(nativeTheme))
  nativeTheme.on('updated', emit)
  emit()
  return () => nativeTheme.removeListener('updated', emit)
}

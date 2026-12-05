/**
 * The About dialog: what the product is and which build this is.
 *
 * **Why a module.** `dialog.showMessageBox` needs a running app and a window,
 * so a dialog assembled inline in `main.mjs` would be a dialog no witness can
 * read. The text is a pure function of the build's own facts, and the call is
 * one function over an injected `dialog`, so both are testable without a
 * display.
 *
 * **The text is Chinese by the owner's 2026-12-05 ruling; the versions are
 * the machine's own strings and stay as they are.** No URL appears in the
 * dialog: the shell names no host but loopback (`test/dependency-surface`),
 * and a support link would be a remote surface this product does not have.
 */

/** The dialog's title. */
export const ABOUT_TITLE = '关于 LabCairn'

/**
 * The dialog's message and detail.
 *
 * @param {object} facts
 * @param {string} facts.version       the application version
 * @param {string} facts.electron      Electron's version
 * @param {string} facts.chromium      Chromium's version
 * @param {string} facts.node          Node's version
 * @param {string} facts.platform      `process.platform`
 * @param {string} facts.arch          `process.arch`
 * @returns {{ title: string, message: string, detail: string }}
 */
export function aboutInfo({ version, electron, chromium, node, platform, arch }) {
  const required = { version, electron, chromium, node, platform, arch }
  for (const [name, value] of Object.entries(required)) {
    if (typeof value !== 'string' || value.length === 0) {
      throw new TypeError(`aboutInfo needs a non-empty ${name}`)
    }
  }
  return {
    title: ABOUT_TITLE,
    message: 'LabCairn 本地科研工作台',
    detail: [
      `版本 ${version}`,
      `Electron ${electron}`,
      `Chromium ${chromium}`,
      `Node ${node}`,
      `平台 ${platform} (${arch})`,
      '',
      '本程序在本机运行，服务与数据都不离开这台计算机。',
    ].join('\n'),
  }
}

/**
 * Show the About dialog.
 *
 * `window` is passed when the shell has one, so the dialog is modal to it;
 * `null` shows an app-modal dialog (the startup-refusal path has a window but
 * a crashed path may not).
 *
 * @param {object} options
 * @param {{ showMessageBox: Function }} options.dialog  Electron's `dialog`
 * @param {object | null} options.window                the parent window
 * @param {{ title: string, message: string, detail: string }} options.info
 * @returns {Promise<unknown>} whatever `showMessageBox` resolves to
 */
export function showAbout({ dialog, window = null, info }) {
  const options = {
    type: 'info',
    title: info.title,
    message: info.message,
    detail: info.detail,
    buttons: ['确定'],
    noLink: true,
  }
  return window === null ? dialog.showMessageBox(options) : dialog.showMessageBox(window, options)
}

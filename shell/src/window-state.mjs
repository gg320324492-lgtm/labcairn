/**
 * Window position, size and maximized state, remembered across launches.
 *
 * **Why a module and not three lines in `main.mjs`.** The rule that matters
 * is not "write a file on close" — it is *what a stored state is allowed to
 * do on the next launch*. A monitor unplugged between sessions leaves a
 * stored rectangle on a screen that no longer exists, and a window restored
 * there is a window the user cannot reach. So the state is normalised against
 * the displays that exist now, and the normalisation is a pure function a
 * witness drives through the cases that actually happen: first run, monitor
 * gone, absurd size, corrupt file.
 *
 * **The file is a preference, not data.** A missing or unparseable file is a
 * first run, not an error: the shell starts with its default window. Nothing
 * in this module throws on the read path.
 */

import fs from 'node:fs'
import path from 'node:path'

/** The window a first launch opens: the audit's 1200x800, unchanged. */
export const DEFAULT_BOUNDS = Object.freeze({ width: 1200, height: 800 })

/** The smallest window the workbench can be used in. */
export const MIN_WIDTH = 960
export const MIN_HEIGHT = 640

/** The file name, under the app's own `userData` directory. */
export const WINDOW_STATE_FILE = 'window-state.json'

function isFiniteNumber(value) {
  return typeof value === 'number' && Number.isFinite(value)
}

/** Whether two rectangles share any point. */
function intersects(a, b) {
  return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height
}

/**
 * Turn whatever was stored into a state the shell can open a window with.
 *
 * @param {unknown} raw  the parsed file, or null
 * @param {object} [options]
 * @param {{ width: number, height: number }} [options.defaultBounds]
 * @param {Array<{ x: number, y: number, width: number, height: number }>} [options.workAreas]
 *   the displays' work areas, as Electron's `screen` reports them. When given,
 *   a stored rectangle that intersects none of them loses its position (the
 *   size is kept, the window is centred by the OS).
 * @returns {{ width: number, height: number, x?: number, y?: number, maximized: boolean }}
 */
export function normalizeWindowState(raw, { defaultBounds = DEFAULT_BOUNDS, workAreas = null } = {}) {
  const source = raw !== null && typeof raw === 'object' ? raw : {}
  const width = isFiniteNumber(source.width) && source.width >= MIN_WIDTH ? Math.round(source.width) : defaultBounds.width
  const height =
    isFiniteNumber(source.height) && source.height >= MIN_HEIGHT ? Math.round(source.height) : defaultBounds.height
  const state = { width, height, maximized: source.maximized === true }

  const hasPosition = isFiniteNumber(source.x) && isFiniteNumber(source.y)
  if (hasPosition) {
    const rectangle = { x: Math.round(source.x), y: Math.round(source.y), width, height }
    const reachable =
      workAreas === null || workAreas.some((area) => intersects(rectangle, area))
    if (reachable) {
      state.x = rectangle.x
      state.y = rectangle.y
    }
  }
  return state
}

/**
 * Read and normalise the stored state. A first run, a corrupt file and an
 * unreadable file are all the same answer: the defaults.
 *
 * @param {string} file
 * @param {object} [options]  forwarded to `normalizeWindowState`
 * @returns {{ width: number, height: number, x?: number, y?: number, maximized: boolean }}
 */
export function readWindowState(file, options = {}) {
  let raw = null
  try {
    raw = JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch {
    // A missing file, a permission error and malformed JSON all mean "no
    // remembered window"; the shell opens its default one.
    raw = null
  }
  return normalizeWindowState(raw, options)
}

/**
 * Write the state, creating the directory if it is not there yet.
 *
 * The write is a temp file plus a rename, so a crash mid-write leaves the old
 * state rather than half of a new one.
 *
 * @param {string} file
 * @param {object} state
 */
export function writeWindowState(file, state) {
  fs.mkdirSync(path.dirname(file), { recursive: true })
  const temporary = `${file}.tmp`
  fs.writeFileSync(temporary, `${JSON.stringify(state, null, 2)}\n`, 'utf8')
  fs.renameSync(temporary, file)
}

/**
 * The state a live window reports.
 *
 * `getNormalBounds` is the rectangle the window would have when restored, so
 * a maximized window remembers its restored size rather than the screen's.
 *
 * @param {object} win  a BrowserWindow
 * @returns {{ width: number, height: number, x: number, y: number, maximized: boolean }}
 */
export function stateFromWindow(win) {
  const bounds = typeof win.getNormalBounds === 'function' ? win.getNormalBounds() : win.getBounds()
  return {
    width: bounds.width,
    height: bounds.height,
    x: bounds.x,
    y: bounds.y,
    maximized: typeof win.isMaximized === 'function' ? win.isMaximized() : false,
  }
}

/**
 * Persist a live window's state.
 *
 * @param {object} win
 * @param {string} file
 */
export function saveWindowState(win, file) {
  writeWindowState(file, stateFromWindow(win))
}

/**
 * Track the window's geometry and save it when the window goes away.
 *
 * **Why more than a `close` listener.** A renderer's `window.close()` goes
 * through `webContents.close()`, which destroys the contents; on this build it
 * did **not** deliver the `BrowserWindow`'s `close` event, measured 2026-12-05
 * — the app exited and no state file was written, while a real window close
 * (WM_CLOSE, what the user's ✕ sends) wrote it. So the geometry is kept in
 * memory as the window moves and resizes, and the last snapshot is what the
 * quit path saves when the window no longer answers.
 *
 * **The snapshot is cheap.** `resize` and `move` fire while the user drags;
 * the handler only copies four numbers, never touches the disk. The disk is
 * written on `close` and, through `snapshot`, on the app's quit path.
 *
 * @param {object} win
 * @param {object} options
 * @param {string} options.file
 * @param {(win: object, file: string) => void} [options.save]
 * @returns {{ detach: () => void, snapshot: () => object | null, save: () => void }}
 */
export function attachWindowStateTracking(win, { file, save = saveWindowState }) {
  let last = null
  const remember = () => {
    if (win.isDestroyed()) return
    last = stateFromWindow(win)
  }
  const persist = () => {
    remember()
    if (last === null) return
    try {
      writeWindowState(file, last)
    } catch (error) {
      // A window that cannot remember itself is still a window that closes.
      process.stderr.write(`window state was not saved: ${error?.message ?? error}\n`)
    }
  }
  remember()
  win.on('resize', remember)
  win.on('move', remember)
  win.on('close', persist)
  return {
    /** The last geometry seen, or null if none was ever read. */
    snapshot: () => last,
    /** Save the snapshot now (the quit path, when `close` may not fire). */
    save: () => {
      if (last === null) return
      try {
        writeWindowState(file, last)
      } catch (error) {
        process.stderr.write(`window state was not saved: ${error?.message ?? error}\n`)
      }
    },
    detach() {
      win.removeListener('resize', remember)
      win.removeListener('move', remember)
      win.removeListener('close', persist)
    },
  }
}

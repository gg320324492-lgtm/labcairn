/**
 * The remembered window: what a stored state is allowed to do on the next
 * launch.
 *
 * **The cases are the accidents.** A first run has no file; a corrupt file is
 * a first run too. A monitor unplugged between sessions leaves a rectangle on
 * a screen that no longer exists, and a window restored there is a window the
 * user cannot reach. A stored size of 20x20 is not a window. Each of those is
 * a case below, and each asserts what the shell opens rather than what the
 * file holds — the file is a preference, and a preference that cannot be
 * honoured must not be obeyed.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import {
  DEFAULT_BOUNDS,
  MIN_HEIGHT,
  MIN_WIDTH,
  WINDOW_STATE_FILE,
  attachWindowStateTracking,
  normalizeWindowState,
  readWindowState,
  saveWindowState,
  stateFromWindow,
  writeWindowState,
} from '../src/window-state.mjs'

/** A scratch directory of this test's own, outside the repository. */
function scratchDir() {
  return fs.mkdtempSync(path.join(os.tmpdir(), 'labcairn-window-state-'))
}

const DISPLAY_A = { x: 0, y: 0, width: 1920, height: 1080 }
const DISPLAY_B = { x: 1920, y: 0, width: 2560, height: 1440 }

/** A BrowserWindow stub whose geometry the case can move. */
function fakeWindow(bounds, listeners) {
  return {
    bounds,
    isDestroyed: () => false,
    getNormalBounds() {
      return this.bounds
    },
    isMaximized: () => false,
    on(event, handler) {
      listeners[event] = handler
    },
    removeListener(event) {
      delete listeners[event]
    },
  }
}

test('a first run opens the default window', () => {
  const state = normalizeWindowState(null)
  assert.deepEqual(state, { width: DEFAULT_BOUNDS.width, height: DEFAULT_BOUNDS.height, maximized: false })
})

test('a remembered rectangle is kept when a display still reaches it', () => {
  const state = normalizeWindowState({ x: 100, y: 80, width: 1400, height: 900, maximized: false })
  assert.deepEqual(state, { x: 100, y: 80, width: 1400, height: 900, maximized: false })
})

test('a rectangle on a monitor that is gone loses its position, not its size', () => {
  // Remembered on DISPLAY_B, reopened with only DISPLAY_A attached.
  const state = normalizeWindowState(
    { x: 2200, y: 200, width: 1400, height: 900 },
    { workAreas: [DISPLAY_A] },
  )
  assert.equal(state.width, 1400, 'the size was dropped with the position')
  assert.equal(state.height, 900)
  assert.equal('x' in state, false, 'the window was placed on a monitor that is not there')
  assert.equal('y' in state, false)
})

test('a rectangle that still overlaps a display keeps its position', () => {
  // Straddling the two displays: still reachable, so still honoured.
  const state = normalizeWindowState(
    { x: 1800, y: 100, width: 1400, height: 900 },
    { workAreas: [DISPLAY_A, DISPLAY_B] },
  )
  assert.equal(state.x, 1800)
  assert.equal(state.y, 100)
})

test('a size below the minimum is refused, in each direction', () => {
  assert.equal(normalizeWindowState({ width: MIN_WIDTH - 1, height: 900 }).width, DEFAULT_BOUNDS.width)
  assert.equal(normalizeWindowState({ width: 1400, height: MIN_HEIGHT - 1 }).height, DEFAULT_BOUNDS.height)
  assert.equal(normalizeWindowState({ width: 'wide', height: 900 }).width, DEFAULT_BOUNDS.width)
  assert.equal(normalizeWindowState({ width: Number.NaN, height: 900 }).width, DEFAULT_BOUNDS.width)
})

test('the maximized flag survives, and only `true` counts', () => {
  assert.equal(normalizeWindowState({ maximized: true }).maximized, true)
  assert.equal(normalizeWindowState({ maximized: 'yes' }).maximized, false)
  assert.equal(normalizeWindowState({ maximized: 1 }).maximized, false)
})

test('a missing, corrupt or unreadable file is a first run, never an error', () => {
  const dir = scratchDir()
  const missing = path.join(dir, 'nope.json')
  assert.deepEqual(readWindowState(missing), {
    width: DEFAULT_BOUNDS.width,
    height: DEFAULT_BOUNDS.height,
    maximized: false,
  })

  const corrupt = path.join(dir, 'corrupt.json')
  fs.writeFileSync(corrupt, '{ not json', 'utf8')
  assert.equal(readWindowState(corrupt).width, DEFAULT_BOUNDS.width)

  const notAnObject = path.join(dir, 'array.json')
  fs.writeFileSync(notAnObject, '[1, 2, 3]', 'utf8')
  assert.equal(readWindowState(notAnObject).width, DEFAULT_BOUNDS.width)
})

test('writing then reading round-trips, and the directory is created', () => {
  const dir = scratchDir()
  const file = path.join(dir, 'nested', WINDOW_STATE_FILE)
  writeWindowState(file, { x: 40, y: 50, width: 1280, height: 860, maximized: true })
  assert.ok(fs.existsSync(file))
  assert.equal(fs.existsSync(`${file}.tmp`), false, 'the temporary file outlived the write')
  assert.deepEqual(readWindowState(file), { x: 40, y: 50, width: 1280, height: 860, maximized: true })
})

test('a live window reports its restored bounds, not the maximized screen', () => {
  const win = {
    getNormalBounds: () => ({ x: 10, y: 20, width: 1300, height: 850 }),
    getBounds: () => ({ x: 0, y: 0, width: 1920, height: 1040 }),
    isMaximized: () => true,
  }
  assert.deepEqual(stateFromWindow(win), { x: 10, y: 20, width: 1300, height: 850, maximized: true })
})

test('closing the window saves its state through the same file', () => {
  const dir = scratchDir()
  const file = path.join(dir, WINDOW_STATE_FILE)
  const listeners = {}
  const win = fakeWindow({ x: 5, y: 6, width: 1200, height: 800 }, listeners)
  const tracker = attachWindowStateTracking(win, { file })
  listeners.close()
  assert.deepEqual(readWindowState(file), { x: 5, y: 6, width: 1200, height: 800, maximized: false })
  tracker.detach()
  assert.equal('close' in listeners, false, 'the close listener outlived its detach')
})

test('the last geometry is kept in memory and written by the quit path', () => {
  // The renderer's `window.close()` was measured on 2026-12-05 to destroy the
  // contents without delivering the window's `close`; the snapshot the quit
  // path writes is what survives that.
  const dir = scratchDir()
  const file = path.join(dir, WINDOW_STATE_FILE)
  const listeners = {}
  const win = fakeWindow({ x: 1, y: 2, width: 1200, height: 800 }, listeners)
  const tracker = attachWindowStateTracking(win, { file })
  assert.deepEqual(tracker.snapshot(), { x: 1, y: 2, width: 1200, height: 800, maximized: false })

  // The user drags and resizes; the handlers update the snapshot, not the disk.
  win.bounds = { x: 300, y: 200, width: 1400, height: 900 }
  listeners.move()
  listeners.resize()
  assert.deepEqual(tracker.snapshot(), { x: 300, y: 200, width: 1400, height: 900, maximized: false })
  assert.equal(fs.existsSync(file), false, 'a move wrote the file; the snapshot is supposed to be in memory')

  tracker.save()
  assert.deepEqual(readWindowState(file), { x: 300, y: 200, width: 1400, height: 900, maximized: false })
  tracker.detach()
})

test('a save that throws does not stop the window closing', () => {
  const listeners = {}
  const win = fakeWindow({ x: 0, y: 0, width: 1200, height: 800 }, listeners)
  // The tracker writes through `writeWindowState` itself, not the `save`
  // override (the override is for callers with their own writer), so this
  // case drives the real write path against a directory it cannot write.
  const unwritable = path.join(scratchDir(), 'a-file-not-a-dir')
  fs.writeFileSync(unwritable, 'x', 'utf8')
  const tracker = attachWindowStateTracking(win, { file: path.join(unwritable, 'state.json') })
  assert.doesNotThrow(() => listeners.close())
  tracker.detach()
})

test('a destroyed window is not asked for its geometry', () => {
  const listeners = {}
  let destroyed = false
  const win = {
    ...fakeWindow({ x: 0, y: 0, width: 1200, height: 800 }, listeners),
    isDestroyed: () => destroyed,
  }
  const tracker = attachWindowStateTracking(win, { file: path.join(scratchDir(), WINDOW_STATE_FILE) })
  const before = tracker.snapshot()
  destroyed = true
  listeners.move()
  assert.deepEqual(tracker.snapshot(), before, 'a destroyed window overwrote the snapshot')
})

test('saveWindowState writes what stateFromWindow reads', () => {
  const dir = scratchDir()
  const file = path.join(dir, WINDOW_STATE_FILE)
  const win = {
    getNormalBounds: () => ({ x: 0, y: 0, width: 1100, height: 700 }),
    isMaximized: () => false,
  }
  saveWindowState(win, file)
  assert.deepEqual(readWindowState(file), { x: 0, y: 0, width: 1100, height: 700, maximized: false })
})

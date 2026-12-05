/**
 * The system theme: the shell follows it, publishes it once now and once per
 * change, and stops when it is told to.
 *
 * `nativeTheme` exists only inside a running Electron app, so the cases below
 * drive a fake one through the states that matter — a dark desktop, a light
 * one, a switch while the app is open, and a detach — and read what the shell
 * published.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import test from 'node:test'

import {
  THEME_CHANNEL,
  THEME_REQUEST_CHANNEL,
  attachThemeSync,
  themeOf,
  windowBackgroundFor,
} from '../src/theme.mjs'

/** A `nativeTheme` whose `updated` event the case fires itself. */
function fakeNativeTheme({ dark = false } = {}) {
  const listeners = new Set()
  return {
    shouldUseDarkColors: dark,
    on(event, handler) {
      assert.equal(event, 'updated')
      listeners.add(handler)
    },
    removeListener(event, handler) {
      assert.equal(event, 'updated')
      listeners.delete(handler)
    },
    /** Flip the system theme and fire the event Electron would fire. */
    switchTo(darkNext) {
      this.shouldUseDarkColors = darkNext
      for (const handler of [...listeners]) handler()
    },
    listeners,
  }
}

test('the reported theme is dark only when the system says dark', () => {
  assert.equal(themeOf({ shouldUseDarkColors: true }), 'dark')
  assert.equal(themeOf({ shouldUseDarkColors: false }), 'light')
  assert.equal(themeOf(null), 'light')
  assert.equal(themeOf({}), 'light')
})

test('the window background follows the theme, and the two differ', () => {
  assert.notEqual(windowBackgroundFor('dark'), windowBackgroundFor('light'))
  assert.match(windowBackgroundFor('dark'), /^#[0-9a-f]{6}$/i)
  assert.match(windowBackgroundFor('light'), /^#[0-9a-f]{6}$/i)
})

test('attaching publishes the current theme at once, before any change', () => {
  const published = []
  attachThemeSync({ nativeTheme: fakeNativeTheme({ dark: true }), publish: (theme) => published.push(theme) })
  assert.deepEqual(published, ['dark'])
})

test('a system theme change is published every time it happens', () => {
  const nativeTheme = fakeNativeTheme({ dark: false })
  const published = []
  attachThemeSync({ nativeTheme, publish: (theme) => published.push(theme) })
  nativeTheme.switchTo(true)
  nativeTheme.switchTo(false)
  nativeTheme.switchTo(true)
  assert.deepEqual(published, ['light', 'dark', 'light', 'dark'])
})

test('detaching stops the publications, so a closed window is not sent to', () => {
  const nativeTheme = fakeNativeTheme({ dark: false })
  const published = []
  const detach = attachThemeSync({ nativeTheme, publish: (theme) => published.push(theme) })
  detach()
  nativeTheme.switchTo(true)
  assert.deepEqual(published, ['light'])
  assert.equal(nativeTheme.listeners.size, 0, 'the listener outlived its detach')
})

test('the theme travels on the channel the preload listens to', () => {
  // The preload reads `shell:theme`; a main process publishing on a different
  // name would be a theme nobody receives. Both sides are read here.
  assert.equal(THEME_CHANNEL, 'shell:theme')
})

test('the first-paint request travels on the channel both sides name', () => {
  // The preload asks synchronously at document start, and the main process
  // answers. The preload cannot import this module (a sandboxed preload
  // requires only `electron`), so the literal in `preload.cjs` is read here
  // against the export, and `main.mjs` is read for the handler registration.
  assert.equal(THEME_REQUEST_CHANNEL, 'shell:theme:request')

  const preload = fs.readFileSync(new URL('../src/preload.cjs', import.meta.url), 'utf8')
  assert.match(
    preload,
    /const THEME_REQUEST_CHANNEL = 'shell:theme:request'/,
    'the preload asks on a name `theme.mjs` does not export',
  )
  assert.match(preload, /sendSync\(THEME_REQUEST_CHANNEL\)/, 'the preload never asks for the theme')

  const main = fs.readFileSync(new URL('../src/main.mjs', import.meta.url), 'utf8')
  assert.match(
    main,
    /ipcMain\.on\(THEME_REQUEST_CHANNEL,/,
    'the main process never answers the preload, so the first paint waits for did-finish-load',
  )
  assert.match(
    main,
    /^ {2}installThemeIpc\(\)$/m,
    'the answer is defined but not installed before the window loads',
  )
})

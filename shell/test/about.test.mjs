/**
 * The About dialog: the product's name, the build's own versions, and nothing
 * that reaches the network.
 *
 * `dialog.showMessageBox` needs an app, so the text is a pure function of the
 * facts and the call is one function over an injected dialog — the cases
 * below read both without a display.
 */

import assert from 'node:assert/strict'
import test from 'node:test'

import { ABOUT_TITLE, aboutInfo, showAbout } from '../src/about.mjs'

const FACTS = Object.freeze({
  version: '0.1.0',
  electron: '45.2.3',
  chromium: '140.0.0.0',
  node: '24.16.0',
  platform: 'win32',
  arch: 'x64',
})

test('the dialog names the product and the build’s own versions', () => {
  const info = aboutInfo(FACTS)
  assert.equal(info.title, ABOUT_TITLE)
  assert.match(info.message, /LabCairn/)
  for (const value of ['0.1.0', '45.2.3', '140.0.0.0', '24.16.0', 'win32', 'x64']) {
    assert.ok(info.detail.includes(value), `the About detail omits ${value}`)
  }
})

test('the dialog carries no URL — the shell names no host but loopback', () => {
  const info = aboutInfo(FACTS)
  const text = `${info.title}\n${info.message}\n${info.detail}`
  assert.doesNotMatch(text, /https?:\/\//, 'the About dialog carries a URL')
  assert.doesNotMatch(text, /www\./, 'the About dialog carries a URL')
})

test('a missing fact is a refusal, not a dialog with a blank line', () => {
  for (const field of Object.keys(FACTS)) {
    const broken = { ...FACTS, [field]: '' }
    assert.throws(() => aboutInfo(broken), TypeError, `${field} was accepted empty`)
  }
  assert.throws(() => aboutInfo({ ...FACTS, version: undefined }), TypeError)
})

test('the dialog is shown modal to the window when there is one, app-modal otherwise', async () => {
  const calls = []
  const dialog = {
    showMessageBox: (...args) => {
      calls.push(args)
      return Promise.resolve({ response: 0 })
    },
  }
  const info = aboutInfo(FACTS)
  const window = { isDestroyed: () => false }

  await showAbout({ dialog, window, info })
  assert.equal(calls.length, 1)
  assert.equal(calls[0].length, 2, 'the window was not passed as the dialog parent')
  assert.equal(calls[0][0], window)
  assert.equal(calls[0][1].title, ABOUT_TITLE)
  assert.deepEqual(calls[0][1].buttons, ['确定'])

  await showAbout({ dialog, window: null, info })
  assert.equal(calls[1].length, 1, 'a dialog with no window was still given a parent')
  assert.equal(calls[1][0].type, 'info')
})

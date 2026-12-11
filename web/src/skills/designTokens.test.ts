// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The Skills surfaces' own tokens are the approved prototype's measurements.
 *
 * **What this watches.** The Skills design is drawn on sizes the frame's
 * scales do not hold: a ten-and-a-half pixel prompt, an eleven-and-a-half
 * pixel label, a two-pixel row gap. Those values live in `styles/tokens.css`
 * under `--skills-*` names and the surfaces refer to them by name, so the
 * size is a token somebody can edit without touching a rule. This file holds
 * every one of them to the table read off
 * `E:/labcairn-local/design-review-20261209/skills-library/index.html` and
 * measured against the built app on 2026-12-11, so that a value edited in the
 * stylesheet is an act someone re-measures against the prototype rather than
 * a drift. The colours are not here: they are the accounts palette's, which
 * `accounts/designTokens.test.ts` holds.
 *
 * **What it cannot watch.** Whether the prototype itself changed. The table
 * here is a reading of the prototype of 2026-12-10, and a new prototype is a
 * new reading.
 */

const source = readFileSync(resolve(packageRoot, 'src', 'styles', 'tokens.css'), 'utf8')

/** Every `--skills-*` declaration in the stylesheet, by name, whitespace folded. */
function declared(): Map<string, string> {
  const found = new Map<string, string>()
  for (const match of source.matchAll(/(--skills-[a-z0-9-]+):\s*([^;]+);/g)) {
    const name = match[1]
    const value = match[2]
    if (name !== undefined && value !== undefined) {
      found.set(name, value.replace(/\s+/g, ' ').trim())
    }
  }
  return found
}

/** The prototype's own values, as the stylesheet writes them. */
const VALUES: Readonly<Record<string, string>> = {
  '--skills-text-prompt': '0.65625rem',
  '--skills-text-fine': '0.78125rem',
  '--skills-text-step': '0.84375rem',
  '--skills-text-micro': '0.71875rem',
  '--skills-text-figure': '1.125rem',
  '--skills-text-screen': '1.75rem',
  '--skills-radius-add': '0.3125rem',
  '--skills-radius-mark': '0.25rem',
  '--skills-space-2': '0.125rem',
  '--skills-space-7': '0.4375rem',
  '--skills-space-9': '0.5625rem',
  '--skills-space-screen': '1.875rem',
  '--skills-scrim': 'rgb(27 26 23 / 30%)',
  '--skills-font-ui':
    "'Segoe UI Variable Text', 'Segoe UI', 'Microsoft YaHei UI', 'Microsoft YaHei', 'PingFang SC', " +
    "'Hiragino Sans GB', 'Noto Sans CJK SC', system-ui, sans-serif",
  '--skills-font-mono':
    "ui-monospace, 'Cascadia Mono', 'SFMono-Regular', Menlo, Consolas, monospace",
}

/** The same sizes as the prototype's pixels, at the root font size of sixteen. */
const PIXELS: Readonly<Record<string, number>> = {
  '--skills-text-prompt': 10.5,
  '--skills-text-fine': 12.5,
  '--skills-text-step': 13.5,
  '--skills-text-micro': 11.5,
  '--skills-text-figure': 18,
  '--skills-text-screen': 28,
  '--skills-radius-add': 5,
  '--skills-radius-mark': 4,
  '--skills-space-2': 2,
  '--skills-space-7': 7,
  '--skills-space-9': 9,
  '--skills-space-screen': 30,
}

describe('the Skills tokens', () => {
  it('are exactly the ones the prototype’s measurements name', () => {
    expect([...declared().keys()].sort()).toEqual(Object.keys(VALUES).sort())
  })

  it('hold the prototype’s own value', () => {
    const found = declared()
    for (const [name, value] of Object.entries(VALUES)) {
      expect(found.get(name), name).toBe(value)
    }
  })

  it('are the prototype’s pixels at the root font size', () => {
    const found = declared()
    for (const [name, pixels] of Object.entries(PIXELS)) {
      const value = found.get(name) ?? ''
      expect(value.endsWith('rem'), name).toBe(true)
      expect(Number.parseFloat(value) * 16, name).toBe(pixels)
    }
  })
})

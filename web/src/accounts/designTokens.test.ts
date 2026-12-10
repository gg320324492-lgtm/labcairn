// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The accounts surfaces' tokens are the approved prototype's own values.
 *
 * **What this watches.** The accounts design is drawn in a palette the frame
 * does not carry, and on spacing, type and radius steps the frame's scales do
 * not hold. Those values live in `styles/tokens.css` under `--accounts-*`
 * names, beside six type steps, and the surfaces refer to them by name. A
 * token is a value somebody chose, and the choice here was the prototype's
 * measurement: this file holds every one of those values to the table read
 * off `E:/labcairn-local/design-review-20261209/accounts/index.html`, so that
 * a value edited in the stylesheet is an act someone re-measures against the
 * prototype rather than a drift.
 *
 * **The dark scheme is stated twice**, once under the media query and once
 * under the page's own `data-theme`, and the two lists are held identical.
 *
 * **What it cannot watch.** Whether the prototype itself changed. The table
 * here is a reading of the prototype of 2026-12-10, and a new prototype is a
 * new reading.
 */

const source = readFileSync(resolve(packageRoot, 'src', 'styles', 'tokens.css'), 'utf8')

/** The prototype's light scheme: twenty-seven colours and three shadows. */
const LIGHT: Readonly<Record<string, string>> = {
  '--accounts-canvas': '#f1efe9',
  '--accounts-surface': '#fffefa',
  '--accounts-fill': '#f6f4ee',
  '--accounts-fill-2': '#ebe8e0',
  '--accounts-ink': '#1b1a17',
  '--accounts-ink-2': '#48453e',
  '--accounts-ink-3': '#6d695f',
  '--accounts-on-ink': '#ffffff',
  '--accounts-line': '#e1ddd3',
  '--accounts-line-2': '#cbc6b9',
  '--accounts-control': '#8b8679',
  '--accounts-accent': '#2a55c4',
  '--accounts-accent-ink': '#1f45a8',
  '--accounts-accent-wash': '#e8eefb',
  '--accounts-accent-line': '#b3c4ee',
  '--accounts-on-accent': '#ffffff',
  '--accounts-ok': '#1b7a4b',
  '--accounts-ok-wash': '#e2f3e9',
  '--accounts-ok-line': '#a6d4b9',
  '--accounts-warn': '#8f5d0b',
  '--accounts-warn-wash': '#fbefd8',
  '--accounts-warn-line': '#e5c588',
  '--accounts-danger': '#ad382b',
  '--accounts-danger-wash': '#fbe9e5',
  '--accounts-danger-line': '#ebb7af',
  '--accounts-glass': 'rgb(255 254 250 / 86%)',
  '--accounts-scrim': 'rgb(27 26 23 / 38%)',
  '--accounts-shadow-card': '0 1px 2px rgb(27 26 23 / 6%), 0 1px 1px rgb(27 26 23 / 4%)',
  '--accounts-shadow-popover':
    '0 12px 32px -10px rgb(27 26 23 / 22%), 0 2px 6px -1px rgb(27 26 23 / 10%)',
  '--accounts-shadow-sheet':
    '0 28px 60px -16px rgb(27 26 23 / 28%), 0 6px 16px -4px rgb(27 26 23 / 12%)',
}

/** The prototype's dark scheme: the same roles, the same count. */
const DARK: Readonly<Record<string, string>> = {
  '--accounts-canvas': '#141311',
  '--accounts-surface': '#1c1b18',
  '--accounts-fill': '#23221e',
  '--accounts-fill-2': '#2d2b26',
  '--accounts-ink': '#efede7',
  '--accounts-ink-2': '#c3c0b7',
  '--accounts-ink-3': '#9c988e',
  '--accounts-on-ink': '#141311',
  '--accounts-line': '#33312c',
  '--accounts-line-2': '#47443d',
  '--accounts-control': '#77736a',
  '--accounts-accent': '#8fb0ff',
  '--accounts-accent-ink': '#a9c3ff',
  '--accounts-accent-wash': '#1b2542',
  '--accounts-accent-line': '#33467d',
  '--accounts-on-accent': '#0e1630',
  '--accounts-ok': '#6fc996',
  '--accounts-ok-wash': '#14281d',
  '--accounts-ok-line': '#27503a',
  '--accounts-warn': '#e2b463',
  '--accounts-warn-wash': '#2a2010',
  '--accounts-warn-line': '#58431d',
  '--accounts-danger': '#f09085',
  '--accounts-danger-wash': '#2f1917',
  '--accounts-danger-line': '#5e2d27',
  '--accounts-glass': 'rgb(28 27 24 / 86%)',
  '--accounts-scrim': 'rgb(0 0 0 / 58%)',
  '--accounts-shadow-card': '0 1px 2px rgb(0 0 0 / 45%), 0 1px 1px rgb(0 0 0 / 30%)',
  '--accounts-shadow-popover':
    '0 12px 32px -10px rgb(0 0 0 / 60%), 0 2px 6px -1px rgb(0 0 0 / 45%)',
  '--accounts-shadow-sheet': '0 28px 60px -16px rgb(0 0 0 / 75%), 0 6px 16px -4px rgb(0 0 0 / 55%)',
}

/** The steps the design uses that the frame's scales do not hold, in pixels at a 16px root. */
const SIZES: Readonly<Record<string, number>> = {
  '--accounts-space-5': 5,
  '--accounts-space-10': 10,
  '--accounts-space-14': 14,
  '--accounts-space-18': 18,
  '--accounts-space-22': 22,
  '--accounts-space-26': 26,
  '--accounts-space-28': 28,
  '--accounts-space-30': 30,
  '--accounts-space-42': 42,
  '--accounts-radius-control': 6,
  '--accounts-radius-choice': 8,
  '--accounts-radius-panel': 10,
  '--accounts-radius-popover': 12,
  '--accounts-radius-sheet': 14,
  '--labcairn-text-display': 26,
  '--labcairn-text-ui': 14,
  '--labcairn-text-fine': 12,
  '--labcairn-text-code': 17,
  '--labcairn-text-monogram-lg': 22,
  '--labcairn-text-monogram-sm': 10,
}

/** The block that starts at *startAt*, by matching its braces. */
function block(text: string, startAt: number): string {
  const open = text.indexOf('{', startAt)
  let depth = 0
  for (let index = open; index < text.length; index += 1) {
    if (text[index] === '{') depth += 1
    else if (text[index] === '}') {
      depth -= 1
      if (depth === 0) return text.slice(open + 1, index)
    }
  }
  throw new Error('the stylesheet has an unbalanced brace')
}

/** Every custom property a block declares, by name. */
function declarations(text: string): Map<string, string> {
  const found = new Map<string, string>()
  const withoutComments = text.replace(/\/\*[\s\S]*?\*\//g, '')
  for (const match of withoutComments.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) {
    found.set(match[1] ?? '', (match[2] ?? '').trim())
  }
  return found
}

const root = declarations(block(source, 0))
const mediaDark = declarations(block(source, source.indexOf('@media (prefers-color-scheme: dark)')))
const attributeDark = declarations(block(source, source.indexOf(":root[data-theme='dark']")))

function palette(
  declared: Map<string, string>,
  expected: Readonly<Record<string, string>>,
): unknown {
  const found: Record<string, string> = {}
  for (const name of Object.keys(expected)) found[name] = declared.get(name) ?? 'not declared'
  return found
}

describe('the accounts tokens', () => {
  it('are the prototype palette in the light scheme', () => {
    expect(palette(root, LIGHT)).toEqual(LIGHT)
  })

  it('are the prototype palette in the dark scheme, in both places it is stated', () => {
    expect(palette(mediaDark, DARK)).toEqual(DARK)
    expect(palette(attributeDark, DARK)).toEqual(DARK)
  })

  it('state the same dark values under the media query and under the page attribute', () => {
    const names = Object.keys(DARK)
    expect(names.map((name) => mediaDark.get(name))).toEqual(
      names.map((name) => attributeDark.get(name)),
    )
  })

  it('resolve to the sizes the prototype draws, at a sixteen-pixel root', () => {
    for (const [name, pixels] of Object.entries(SIZES)) {
      const value = root.get(name)
      expect(value, `${name} is declared`).toMatch(/^[\d.]+rem$/)
      expect(Number.parseFloat(value ?? '') * 16, name).toBe(pixels)
    }
  })

  it('compare exactly, so a value that is not the prototype reading is refused', () => {
    const sample = declarations('--accounts-canvas: #F1EFE9;')
    expect(palette(sample, LIGHT)).not.toEqual(LIGHT)
    expect(palette(root, { '--accounts-canvas': '#000000' })).not.toEqual({
      '--accounts-canvas': '#000000',
    })
  })
})

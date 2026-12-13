// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The accounts surfaces' tokens are the design direction's own values.
 *
 * **What this watches.** The accounts design is drawn in a palette and on
 * spacing, type and radius steps the frame's scales do not hold. Those values
 * live in `styles/tokens.css` under `--accounts-*` names, beside six type
 * steps, and the surfaces refer to them by name. A token is a value somebody
 * chose: this file holds every one of those values to a table, so that a value
 * edited in the stylesheet is an act someone re-measures rather than a drift.
 *
 * **The table is the ChatGPT direction's palette, read on 2026-12-13.** The
 * owner chose that direction for the product's surfaces
 * (`docs/acceptance/owner-decisions-2026-12-13.md`), and the home sits on the
 * same layer as the signed-out sheets, so both moved together: the table is
 * the direction's values with the four text colours deepened to the first
 * step that reaches 4.5:1 on every ground they are drawn on. The values, the
 * measurements and the deepening are in
 * `docs/design/home-workbench-2026-12-13.md` §3. Before this date the table
 * was the 2026-12-10 accounts prototype's, in the warm palette; that palette
 * is gone from the tree, not carried beside this one.
 *
 * **The dark scheme is stated twice**, once under the media query and once
 * under the page's own `data-theme`, and the two lists are held identical.
 *
 * **What it cannot watch.** Whether the direction itself changed. The table
 * here is a reading of 2026-12-13, and a new direction is a new reading.
 */

const source = readFileSync(resolve(packageRoot, 'src', 'styles', 'tokens.css'), 'utf8')

/** The light scheme: twenty-seven colours and three shadows. */
const LIGHT: Readonly<Record<string, string>> = {
  '--accounts-canvas': '#f4f6fa',
  '--accounts-surface': '#ffffff',
  '--accounts-fill': '#f8f9fc',
  '--accounts-fill-2': '#eef0f5',
  '--accounts-ink': '#172238',
  '--accounts-ink-2': '#3e4b63',
  '--accounts-ink-3': '#5f6d84',
  '--accounts-on-ink': '#ffffff',
  '--accounts-line': '#e3e8f0',
  '--accounts-line-2': '#d4dce8',
  '--accounts-control': '#7a869b',
  '--accounts-accent': '#5264d8',
  '--accounts-accent-ink': '#4453c4',
  '--accounts-accent-wash': '#eef0ff',
  '--accounts-accent-line': '#c3cbf6',
  '--accounts-on-accent': '#ffffff',
  '--accounts-ok': '#1e7654',
  '--accounts-ok-wash': '#e4f4ec',
  '--accounts-ok-line': '#a9d8bf',
  '--accounts-warn': '#8f5a0e',
  '--accounts-warn-wash': '#fbf0de',
  '--accounts-warn-line': '#e8c890',
  '--accounts-danger': '#b8444b',
  '--accounts-danger-wash': '#fbe9ea',
  '--accounts-danger-line': '#eeb6ba',
  '--accounts-glass': 'rgb(255 255 255 / 88%)',
  '--accounts-scrim': 'rgb(23 34 56 / 38%)',
  '--accounts-shadow-card': '0 1px 2px rgb(23 34 56 / 6%), 0 1px 1px rgb(23 34 56 / 4%)',
  '--accounts-shadow-popover':
    '0 12px 32px -10px rgb(23 34 56 / 22%), 0 2px 6px -1px rgb(23 34 56 / 10%)',
  '--accounts-shadow-sheet':
    '0 28px 60px -16px rgb(23 34 56 / 28%), 0 6px 16px -4px rgb(23 34 56 / 12%)',
}

/** The dark scheme: the same roles, the same count. */
const DARK: Readonly<Record<string, string>> = {
  '--accounts-canvas': '#101722',
  '--accounts-surface': '#182230',
  '--accounts-fill': '#1e2a3a',
  '--accounts-fill-2': '#253244',
  '--accounts-ink': '#edf2fb',
  '--accounts-ink-2': '#c7d1e0',
  '--accounts-ink-3': '#9aa9bc',
  '--accounts-on-ink': '#101722',
  '--accounts-line': '#2a394d',
  '--accounts-line-2': '#34445a',
  '--accounts-control': '#6f7c92',
  '--accounts-accent': '#8b9aff',
  '--accounts-accent-ink': '#a9b4ff',
  '--accounts-accent-wash': '#293354',
  '--accounts-accent-line': '#3d4a78',
  '--accounts-on-accent': '#101722',
  '--accounts-ok': '#70c79a',
  '--accounts-ok-wash': '#173226',
  '--accounts-ok-line': '#2a5741',
  '--accounts-warn': '#e0b36c',
  '--accounts-warn-wash': '#332716',
  '--accounts-warn-line': '#5c4726',
  '--accounts-danger': '#f08b92',
  '--accounts-danger-wash': '#3a1d22',
  '--accounts-danger-line': '#66313a',
  '--accounts-glass': 'rgb(24 34 48 / 88%)',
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
  it('are the direction palette in the light scheme', () => {
    expect(palette(root, LIGHT)).toEqual(LIGHT)
  })

  it('are the direction palette in the dark scheme, in both places it is stated', () => {
    expect(palette(mediaDark, DARK)).toEqual(DARK)
    expect(palette(attributeDark, DARK)).toEqual(DARK)
  })

  it('state the same dark values under the media query and under the page attribute', () => {
    const names = Object.keys(DARK)
    expect(names.map((name) => mediaDark.get(name))).toEqual(
      names.map((name) => attributeDark.get(name)),
    )
  })

  it('resolve to the sizes the sheets were laid out on, at a sixteen-pixel root', () => {
    for (const [name, pixels] of Object.entries(SIZES)) {
      const value = root.get(name)
      expect(value, `${name} is declared`).toMatch(/^[\d.]+rem$/)
      expect(Number.parseFloat(value ?? '') * 16, name).toBe(pixels)
    }
  })

  it('compare exactly, so a value that is not the table’s is refused', () => {
    const sample = declarations('--accounts-canvas: #F1EFE9;')
    expect(palette(sample, LIGHT)).not.toEqual(LIGHT)
    expect(palette(root, { '--accounts-canvas': '#000000' })).not.toEqual({
      '--accounts-canvas': '#000000',
    })
  })
})

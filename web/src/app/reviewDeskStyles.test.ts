// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The narrow review desk's three columns, read rather than rendered.
 *
 * **The property.** At 768px and below, the three-column review desk has to
 * fit the work area without horizontal scrolling. The narrow-screen rule
 * promises the three columns share what there is, so the sum of its minimum
 * track widths plus the gaps and horizontal padding must not exceed the
 * viewport. Fixed minimums that exceed 768px clip the decision column and
 * put a horizontal scrollbar inside the work area.
 *
 * **Why it reads the stylesheet rather than the screen.** jsdom computes no
 * grid layout. The minimum tracks, gaps and padding are declared in the
 * stylesheet, and the sum is the thing that must stay inside the viewport.
 */

const root = packageRoot

function withoutComments(text: string): string {
  return text.replace(/\/\*[\s\S]*?\*\//g, '')
}

const tokens = withoutComments(readFileSync(resolve(root, 'src', 'styles', 'tokens.css'), 'utf8'))
const reviewDesk = withoutComments(
  readFileSync(resolve(root, 'src', 'styles', 'views', 'review-desk.css'), 'utf8'),
)

/** The closing brace paired with an opening brace. */
function closingBrace(source: string, openBrace: number): number {
  let depth = 0
  for (let index = openBrace; index < source.length; index += 1) {
    if (source[index] === '{') {
      depth += 1
    } else if (source[index] === '}') {
      depth -= 1
      if (depth === 0) {
        return index
      }
    }
  }
  throw new Error(`the block opened at ${openBrace} is never closed`)
}

/** The body of the narrow-screen media query that holds the three-column rule. */
function narrowMediaBody(source: string): string {
  let index = 0
  for (;;) {
    const at = source.indexOf('@media', index)
    if (at === -1) {
      break
    }
    const open = source.indexOf('{', at)
    if (open === -1) {
      break
    }
    const close = closingBrace(source, open)
    if (/max-width\s*:\s*70rem/.test(source.slice(at, open))) {
      return source.slice(open + 1, close)
    }
    index = close + 1
  }
  throw new Error('no narrow-screen @media (max-width: 70rem) block')
}

/** The declarations of the first rule whose selector list names `selector`. */
function declarationsOf(body: string, selector: string): Map<string, string> {
  const declarations = new Map<string, string>()
  let index = 0
  while (index < body.length) {
    const open = body.indexOf('{', index)
    if (open === -1) {
      break
    }
    const close = closingBrace(body, open)
    const prelude = body.slice(index, open).trim()
    const selectors = prelude.split(',').map((part) => part.trim())
    if (!prelude.startsWith('@') && selectors.includes(selector)) {
      for (const pair of body.slice(open + 1, close).split(';')) {
        const colon = pair.indexOf(':')
        if (colon === -1) {
          continue
        }
        const property = pair.slice(0, colon).trim()
        const value = pair.slice(colon + 1).trim()
        if (property !== '') {
          declarations.set(property, value)
        }
      }
      return declarations
    }
    index = close + 1
  }
  throw new Error(`no ${selector} rule inside the narrow media block`)
}

/** Every custom property declared in the tokens stylesheet. */
function tokenValues(source: string): Map<string, string> {
  const values = new Map<string, string>()
  for (const match of source.matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/gi)) {
    const name = match[1]
    const value = match[2]
    if (name !== undefined && value !== undefined) {
      values.set(name, value.trim())
    }
  }
  return values
}

/** A value with its `var()` references resolved from the tokens stylesheet. */
function resolveTokens(value: string, values: ReadonlyMap<string, string>): string {
  let resolved = value
  for (let depth = 0; depth < 8 && resolved.includes('var('); depth += 1) {
    resolved = resolved.replace(/var\(\s*(--[a-z0-9-]+)\s*\)/gi, (_whole, name: string) => {
      const token = values.get(name)
      if (token === undefined) {
        throw new Error(`unknown token ${name}`)
      }
      return token
    })
  }
  return resolved
}

/** A CSS length as pixels, with the stylesheet's 16px rem base. */
function lengthPx(value: string, values: ReadonlyMap<string, string>): number {
  const resolved = resolveTokens(value, values).trim()
  if (resolved === '0') {
    return 0
  }
  const match = /^(-?\d+(?:\.\d+)?)(px|rem)$/.exec(resolved)
  if (match === null) {
    throw new Error(`unsupported length ${value}`)
  }
  const amount = Number(match[1] ?? 'NaN')
  if (Number.isNaN(amount)) {
    throw new Error(`unsupported length ${value}`)
  }
  return match[2] === 'rem' ? amount * 16 : amount
}

/** Whitespace-separated values, keeping a function such as `minmax(...)` whole. */
function splitValues(value: string): string[] {
  const parts: string[] = []
  let depth = 0
  let current = ''
  for (const character of value.trim()) {
    if (character === '(') {
      depth += 1
    } else if (character === ')') {
      depth -= 1
    }
    if (/\s/.test(character) && depth === 0) {
      if (current !== '') {
        parts.push(current)
      }
      current = ''
    } else {
      current += character
    }
  }
  if (current !== '') {
    parts.push(current)
  }
  return parts
}

/** The smallest width a grid track can take, in pixels. */
function trackMinimumPx(track: string, values: ReadonlyMap<string, string>): number {
  const resolved = resolveTokens(track, values)
  const minmax = /^minmax\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)$/.exec(resolved)
  if (minmax !== null) {
    return lengthPx(minmax[1] ?? '', values)
  }
  return lengthPx(resolved, values)
}

/** Horizontal padding from a CSS padding shorthand. */
function horizontalPaddingPx(value: string, values: ReadonlyMap<string, string>): number {
  const parts = splitValues(value)
  if (parts.length === 1) {
    return lengthPx(parts[0] ?? '', values) * 2
  }
  if (parts.length === 2 || parts.length === 3) {
    return lengthPx(parts[1] ?? '', values) * 2
  }
  if (parts.length === 4) {
    return lengthPx(parts[1] ?? '', values) + lengthPx(parts[3] ?? '', values)
  }
  throw new Error(`unsupported padding ${value}`)
}

/** Column gap from a CSS gap shorthand. */
function horizontalGapPx(value: string, values: ReadonlyMap<string, string>): number {
  const parts = splitValues(value)
  if (parts.length === 1) {
    return lengthPx(parts[0] ?? '', values)
  }
  if (parts.length === 2) {
    return lengthPx(parts[1] ?? '', values)
  }
  throw new Error(`unsupported gap ${value}`)
}

interface NarrowGrid {
  readonly tracks: readonly string[]
  readonly minimumWidthPx: number
}

/** The narrow rule's tracks and the smallest viewport that fits them. */
function narrowGrid(source: string, tokenSource: string): NarrowGrid {
  const values = tokenValues(tokenSource)
  const declarations = declarationsOf(narrowMediaBody(source), '.review-desk')
  const columns = declarations.get('grid-template-columns')
  const gap = declarations.get('gap')
  const padding = declarations.get('padding')
  if (columns === undefined || gap === undefined || padding === undefined) {
    throw new Error(
      'the narrow .review-desk rule must declare grid-template-columns, gap and padding',
    )
  }
  const tracks = splitValues(columns)
  const minimums = tracks.map((track) => trackMinimumPx(track, values))
  const sum = minimums.reduce((total, width) => total + width, 0)
  const gaps = horizontalGapPx(gap, values) * Math.max(0, tracks.length - 1)
  const paddingX = horizontalPaddingPx(padding, values)
  return { tracks, minimumWidthPx: sum + gaps + paddingX }
}

describe('the narrow review desk', () => {
  it('fits three columns inside a 768px viewport', () => {
    const grid = narrowGrid(reviewDesk, tokens)
    expect(grid.tracks).toHaveLength(3)
    expect(grid.minimumWidthPx).toBeLessThanOrEqual(768)
  })

  it('fits the same three columns inside a 700px viewport', () => {
    expect(narrowGrid(reviewDesk, tokens).minimumWidthPx).toBeLessThanOrEqual(700)
  })

  it('wraps the manuscript header controls as whole items instead of splitting their words', () => {
    const body = narrowMediaBody(reviewDesk)
    const head = declarationsOf(body, '.review-desk__manuscript-head')
    const title = declarationsOf(body, '.review-desk__title')
    const toggle = declarationsOf(body, '.review-desk__column-toggle')
    expect(head.get('flex-wrap')).toBe('wrap')
    expect(title.get('white-space')).toBe('nowrap')
    expect(toggle.get('white-space')).toBe('nowrap')
  })

  it('fits the collapsed opinion list and the decision column inside 700px', () => {
    const body = narrowMediaBody(reviewDesk)
    const values = tokenValues(tokens)
    const declarations = declarationsOf(body, '.review-desk--left-hidden')
    const columns = declarations.get('grid-template-columns')
    expect(columns).toBeDefined()
    const tracks = splitValues(columns ?? '')
    const minimums = tracks.map((track) => trackMinimumPx(track, values))
    const sum = minimums.reduce((total, width) => total + width, 0)
    const gap = declarationsOf(body, '.review-desk').get('gap') ?? '0'
    const padding = declarationsOf(body, '.review-desk').get('padding') ?? '0'
    const width =
      sum +
      horizontalGapPx(gap, values) * Math.max(0, tracks.length - 1) +
      horizontalPaddingPx(padding, values)
    expect(width).toBeLessThanOrEqual(700)
  })

  it('catches the fixed minimums that overflowed a 768px viewport', () => {
    const overflowing = reviewDesk.replace(
      'minmax(0, 1fr) minmax(0, 1.5fr) minmax(0, 1.25fr)',
      'minmax(13rem, 1fr) minmax(20rem, 1.5fr) minmax(17rem, 1.1fr)',
    )
    expect(overflowing).not.toBe(reviewDesk)
    expect(narrowGrid(overflowing, tokens).minimumWidthPx).toBeGreaterThan(768)
  })
})

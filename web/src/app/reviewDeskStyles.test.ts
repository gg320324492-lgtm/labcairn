// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The focus reading desk's layout, read from its stylesheet.
 *
 * **The property.** The desk is one column of reading surfaces: a top line,
 * a horizontal opinion timeline, the split between the manuscript and its
 * decision card, and the assertion tray at the foot. Above 73.75rem the
 * decision card sits beside the manuscript; at or below that width it folds
 * into a right-hand drawer so the manuscript keeps the whole width, and the
 * focus toggle hides the card entirely above the breakpoint.
 *
 * **Why it reads the stylesheet rather than the screen.** jsdom computes no
 * layout. The split tracks, the drawer breakpoint and the timeline's own
 * scroller are declared in the stylesheet, and those are the things that
 * must keep the desk inside 1440/1024/768 without a horizontal scrollbar.
 */

const root = packageRoot

function withoutComments(text: string): string {
  return text.replace(/\/\*[\s\S]*?\*\//g, '')
}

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

/** The body of a top-level media query whose condition matches `query`. */
function mediaBody(source: string, query: RegExp): string {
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
    if (query.test(source.slice(at, open))) {
      return source.slice(open + 1, close)
    }
    index = close + 1
  }
  throw new Error(`no @media block matching ${String(query)}`)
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
  throw new Error(`no ${selector} rule inside the block`)
}

describe('the focus reading desk layout', () => {
  it('is a full-height column that never scrolls sideways as a whole', () => {
    const desk = declarationsOf(reviewDesk, '.review-desk')
    expect(desk.get('display')).toBe('flex')
    expect(desk.get('flex-direction')).toBe('column')
    expect(desk.get('height')).toBe('100%')
    expect(desk.get('min-height')).toBe('0')
    expect(desk.get('overflow')).toBe('hidden')
    expect(desk.get('padding')).toBe('var(--labcairn-space-5) var(--labcairn-space-6)')
  })

  it('splits the manuscript and the decision card, and gives the manuscript the whole width in focus mode', () => {
    const split = declarationsOf(reviewDesk, '.review-desk__split')
    expect(split.get('display')).toBe('grid')
    expect(split.get('grid-template-columns')).toBe('minmax(0, 1fr) 22.25rem')
    expect(split.get('min-height')).toBe('0')
    const focused = declarationsOf(reviewDesk, '.review-desk--right-hidden .review-desk__split')
    expect(focused.get('grid-template-columns')).toBe('minmax(0, 1fr)')
    const empty = declarationsOf(reviewDesk, '.review-desk--empty .review-desk__split')
    expect(empty.get('grid-template-columns')).toBe('minmax(0, 1fr)')
  })

  it('keeps the opinion timeline in its own horizontal scroller', () => {
    const opinions = declarationsOf(reviewDesk, '.review-desk__opinions')
    expect(opinions.get('display')).toBe('flex')
    expect(opinions.get('overflow-x')).toBe('auto')
    expect(opinions.get('min-width')).toBe('0')
    expect(opinions.get('scrollbar-width')).toBe('thin')
    const list = declarationsOf(reviewDesk, '.review-desk__list')
    expect(list.get('display')).toBe('grid')
    expect(list.get('grid-template-columns')).toBe('minmax(0, 1fr) auto')
    expect(list.get('min-width')).toBe('0')
  })

  it('folds the decision card into a right-hand drawer below 73.75rem', () => {
    const narrow = mediaBody(reviewDesk, /max-width\s*:\s*73\.75rem/)
    const split = declarationsOf(narrow, '.review-desk__split')
    expect(split.get('grid-template-columns')).toBe('minmax(0, 1fr)')
    const inlineCard = declarationsOf(narrow, '.review-desk__split > .review-desk__decision')
    expect(inlineCard.get('display')).toBe('none')
    expect(declarationsOf(narrow, '.review-desk__focus-toggle').get('display')).toBe('none')
    expect(declarationsOf(narrow, '.review-desk__reading-bar').get('display')).toBe('none')
    const desk = declarationsOf(narrow, '.review-desk')
    expect(desk.get('padding')).toBe('var(--labcairn-space-4)')
    expect(desk.get('gap')).toBe('var(--labcairn-space-3)')

    const layer = declarationsOf(reviewDesk, '.review-desk__drawer-layer')
    expect(layer.get('position')).toBe('absolute')
    expect(layer.get('inset')).toBe('0')
    expect(layer.get('justify-content')).toBe('flex-end')
    const panel = declarationsOf(reviewDesk, '.review-desk__drawer-panel')
    expect(panel.get('width')).toBe('min(94%, 32.5rem)')
    expect(panel.get('height')).toBe('100%')
    const backdrop = declarationsOf(reviewDesk, '.review-desk__drawer-backdrop')
    expect(backdrop.get('position')).toBe('absolute')
    expect(backdrop.get('inset')).toBe('0')
  })

  it('compacts the timeline and wraps assertion claims below 53.75rem', () => {
    const narrow = mediaBody(reviewDesk, /max-width\s*:\s*53\.75rem/)
    expect(declarationsOf(narrow, '.review-desk').get('padding')).toBe('var(--labcairn-space-3)')
    expect(declarationsOf(narrow, '.review-desk__topline-summary').get('display')).toBe('none')
    expect(declarationsOf(narrow, '.review-desk__opinion').get('min-width')).toBe('4.25rem')
    expect(declarationsOf(narrow, '.review-desk__assertions-hint').get('display')).toBe('none')
    expect(declarationsOf(narrow, '.review-desk__assertion-link').get('flex-wrap')).toBe('wrap')
    expect(declarationsOf(narrow, '.review-desk__assertion-claim').get('flex')).toBe('1 1 100%')
    expect(declarationsOf(narrow, '.review-desk__assertion-claim').get('white-space')).toBe(
      'normal',
    )
    expect(reviewDesk).not.toMatch(/grid-template-columns:\s*minmax\([1-9][^)]*\)\s+minmax\([1-9]/)
  })

  it('draws the reading bar and focus toggle as the focus-mode pair', () => {
    const bar = declarationsOf(reviewDesk, '.review-desk__reading-bar')
    expect(bar.get('display')).toBe('flex')
    expect(bar.get('flex-wrap')).toBe('wrap')
    expect(bar.get('border-bottom')).toBe('1px solid var(--accounts-accent-line)')
    const toggle = declarationsOf(reviewDesk, ".review-desk__focus-toggle[aria-pressed='true']")
    expect(toggle.get('border-color')).toBe('var(--accounts-accent-line)')
    expect(toggle.get('background')).toBe('var(--accounts-accent-wash)')
  })
})

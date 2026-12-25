/**
 * The review desk's outline: the manuscript's headings, and what a click on one does.
 *
 * **What is checked here is the outline's own behaviour, and each property is
 * checked by exercising it**: a manuscript whose paragraphs carry heading
 * levels draws its headings in document order at their levels, above the
 * opinion list; a manuscript with no heading draws no outline at all — not an
 * empty frame, not a placeholder — and its left column is the opinion list
 * alone; and choosing a heading puts that heading's paragraph at the top of
 * the pane and marks it, without moving the opinion that is on the desk.
 *
 * **The service's answers are the fake's.** The fake answers `fetch`, so the
 * client, the paths and the session scheme are the real thing, and the
 * manuscript this file reads is the wire's own shape with a level on each
 * paragraph.
 */

import { fireEvent, render, screen, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import type { ReviewManuscript } from '../api/generated'
import { TEXT } from '../app/strings'
import { useReviewRound } from '../app/useReviewRound'
import { FakeApi } from '../test/fakeApi'
import { layoutManuscript } from '../test/reviewLayout'
import { ReviewDeskView } from './ReviewDeskView'
import type { ReviewDeskViewProps } from './ReviewDeskView'
import { fixtureManuscript, fixtureOpinions } from './reviewFixture'
import { opinionSummary, outlineEntries } from './reviewContract'
import type { ReviewBlock, ReviewOpinion } from './reviewContract'

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The desk under the frame: the frame reads the round, and hands it in. */
function Desk(props: Omit<ReviewDeskViewProps, 'round'> = {}): JSX.Element {
  return <ReviewDeskView round={useReviewRound()} {...props} />
}

/** The headings the sample manuscript is given here, by paragraph index. */
const HEADINGS: Readonly<Record<number, { readonly text: string; readonly level: number }>> = {
  1: { text: 'Introduction', level: 1 },
  3: { text: 'Methods', level: 1 },
  4: { text: 'Sediment chronology', level: 2 },
  6: { text: 'Results', level: 1 },
}

/** The contract's blocks, copied into the wire's mutable shape. */
function wireBlocks(blocks: readonly ReviewBlock[]): ReviewManuscript['blocks'] {
  return blocks.map((block) =>
    block.block_kind === 'paragraph'
      ? { block_kind: 'paragraph', paragraph: { ...block.paragraph } }
      : {
          block_kind: 'table',
          table: {
            ...block.table,
            rows: block.table.rows.map((row) => ({
              cells: row.cells.map((cell) => ({
                text: cell.text,
                paragraphs: [...cell.paragraphs],
              })),
            })),
            paragraphs: [...block.table.paragraphs],
          },
        },
  )
}

/** The sample manuscript with four of its paragraphs styled as headings. */
function headedManuscript(): ReviewManuscript {
  return {
    ...fixtureManuscript,
    blocks: wireBlocks(
      fixtureManuscript.blocks.map((block) => {
        if (block.block_kind !== 'paragraph') {
          return block
        }
        const paragraph = block.paragraph
        const heading = HEADINGS[paragraph.index]
        return heading === undefined
          ? {
              block_kind: 'paragraph' as const,
              paragraph: { ...paragraph, heading_level: null },
            }
          : {
              block_kind: 'paragraph' as const,
              paragraph: { ...paragraph, text: heading.text, heading_level: heading.level },
            }
      }),
    ),
  }
}

/** The round's manuscript, once the service's answer has landed. */
async function roundLanded(): Promise<void> {
  await screen.findByText(/实时数据/)
}

/** The outline, or null when the desk draws none. */
function outline(): HTMLElement | null {
  return screen.queryByRole('navigation', { name: TEXT.review.outline })
}

/** Unfold the outline, which the design draws folded. */
function openOutline(drawn: HTMLElement): void {
  fireEvent.click(within(drawn).getByRole('button', { name: TEXT.review.outline }))
}

/** The opinion list the left column holds. */
function opinionList(): HTMLElement {
  return screen.getByRole('navigation', { name: TEXT.review.opinionList })
}

/** An opinion by its position, asserted present — the fixture is fixed. */
function opinionAt(position: number): ReviewOpinion {
  const opinion = fixtureOpinions.opinions[position]
  if (opinion === undefined) {
    throw new Error(`the fixture holds no opinion at position ${position}`)
  }
  return opinion
}

/** The row of the opinion at a position in the sample round. */
function rowAt(position: number): HTMLElement {
  const button = within(opinionList())
    .getByText(opinionSummary(opinionAt(position)))
    .closest('button')
  if (button === null) {
    throw new Error(`the list draws no row for the opinion at position ${position}`)
  }
  return button
}

/** The manuscript column. */
function manuscriptColumn(): HTMLElement {
  return screen.getByRole('article', { name: TEXT.review.manuscript })
}

describe('the outline entries', () => {
  it('are the headings in document order, at the levels the file gave them', () => {
    /**
     * **What makes it red:** an entry built from anything but the paragraph's
     * own `heading_level` — a paragraph with no level counted as a heading, a
     * level read from the text, or the order coming from anywhere but the
     * document's.
     */
    expect(outlineEntries(headedManuscript().blocks)).toEqual([
      { index: 1, level: 1, text: 'Introduction' },
      { index: 3, level: 1, text: 'Methods' },
      { index: 4, level: 2, text: 'Sediment chronology' },
      { index: 6, level: 1, text: 'Results' },
    ])
  })

  it('are none at all for a manuscript with no heading in it', () => {
    /**
     * **What makes it red:** a level fabricated where the wire gives none —
     * a default of 1, or body text promoted to a heading. The desk draws its
     * outline from this list, so a non-empty list here is the column of
     * numbers the design refused.
     */
    expect(
      fixtureManuscript.blocks.every(
        (block) => block.block_kind !== 'paragraph' || block.paragraph.heading_level === null,
      ),
    ).toBe(true)
    expect(outlineEntries(fixtureManuscript.blocks)).toEqual([])
  })

  it('leave out a heading whose text is empty', () => {
    /**
     * **What makes it red:** an entry for a heading that names nothing, which
     * draws a button with no words on it — an entry a reader cannot tell from
     * any other.
     */
    expect(
      outlineEntries([
        {
          block_kind: 'paragraph',
          paragraph: {
            index: 1,
            number: 1,
            text: 'Introduction',
            heading_level: 1,
            caption: false,
          },
        },
        {
          block_kind: 'paragraph',
          paragraph: { index: 2, number: 2, text: '   ', heading_level: 2, caption: false },
        },
        {
          block_kind: 'paragraph',
          paragraph: { index: 3, number: 3, text: 'Methods', heading_level: 2, caption: false },
        },
      ]),
    ).toEqual([
      { index: 1, level: 1, text: 'Introduction' },
      { index: 3, level: 2, text: 'Methods' },
    ])
  })
})

describe('the review desk’s outline', () => {
  it('draws the headings above the opinion list, and keeps the opinion list', async () => {
    /**
     * **What makes it red:** the outline not being drawn from the manuscript
     * the service answered with, an entry drawn for a paragraph with no level,
     * an entry drawn at the wrong level, or the opinion list being replaced
     * rather than kept.
     */
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = headedManuscript()
    render(<Desk />)
    await roundLanded()

    const drawn = outline()
    expect(drawn).not.toBeNull()
    openOutline(drawn as HTMLElement)
    const entries = within(drawn as HTMLElement).getAllByRole('listitem')
    expect(entries.map((entry) => entry.textContent)).toEqual([
      'Introduction',
      'Methods',
      'Sediment chronology',
      'Results',
    ])
    expect(entries.map((entry) => entry.closest('li')?.className)).toEqual([
      'review-desk__outline-item review-desk__outline-item--level-1',
      'review-desk__outline-item review-desk__outline-item--level-1',
      'review-desk__outline-item review-desk__outline-item--level-2',
      'review-desk__outline-item review-desk__outline-item--level-1',
    ])
    // The opinion list is under the outline, and holds every opinion.
    const list = opinionList()
    expect(drawn?.nextElementSibling).toBe(list)
    fixtureOpinions.opinions.forEach((opinion) => {
      expect(within(list).getByText(opinionSummary(opinion))).toBeInTheDocument()
    })
  })

  it('is not drawn at all when the manuscript has no heading', async () => {
    /**
     * **What makes it red:** an outline frame drawn for a manuscript with no
     * headings — an empty list, or a placeholder saying there are none. The
     * left column must then hold the opinion list and nothing else, which is
     * what it held before the wire carried a level.
     */
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = {
      ...fixtureManuscript,
      blocks: wireBlocks(
        fixtureManuscript.blocks.map((block) =>
          block.block_kind === 'paragraph'
            ? {
                block_kind: 'paragraph' as const,
                paragraph: { ...block.paragraph, heading_level: null },
              }
            : block,
        ),
      ),
    }
    render(<Desk />)
    await roundLanded()

    expect(outline()).toBeNull()
    const left = document.querySelector('.review-desk__left')
    expect(left?.children).toHaveLength(1)
    expect(left?.firstElementChild).toBe(opinionList())
    expect(within(opinionList()).getAllByRole('button').length).toBeGreaterThan(0)
  })

  it('puts the chosen heading’s paragraph in the middle of the pane, and marks it', async () => {
    /**
     * **What makes it red:** a click that does not scroll the manuscript to
     * the heading's own paragraph (a scroll to the wrong paragraph, or none at
     * all), a scroll that leaves the paragraph at the top edge instead of
     * centring it, an entry or a paragraph that is not marked as the one
     * chosen, or a click that moves the opinion on the desk — a heading is not
     * an opinion.
     */
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = headedManuscript()
    const layout = layoutManuscript()
    try {
      render(<Desk />)
      await roundLanded()

      const drawn = outline() as HTMLElement
      openOutline(drawn)
      const pane = manuscriptColumn().querySelector('.review-desk__pane')
      fireEvent.click(within(drawn).getByRole('button', { name: 'Sediment chronology' }))

      // The heading is the fourth block (top 300 in a 600-tall pane), so
      // centring it leaves 50px of scroll above it.
      expect(pane?.scrollTop).toBe(50)
      expect(within(drawn).getByRole('button', { name: 'Sediment chronology' })).toHaveAttribute(
        'aria-current',
        'true',
      )
      expect(within(drawn).getAllByRole('button', { current: true })).toHaveLength(1)
      const located = manuscriptColumn().querySelectorAll('.review-desk__paragraph--located')
      expect(located).toHaveLength(1)
      expect(located[0]).toHaveAttribute('data-paragraph-index', '4')
      // The opinion on the desk is the one it was, and its own mark is unmoved.
      const current = opinionList().querySelector('[aria-current="true"]')
      expect(current).toHaveTextContent(opinionSummary(opinionAt(0)))
      expect(manuscriptColumn().querySelector('.review-desk__paragraph--active')).toHaveAttribute(
        'data-paragraph-index',
        '2',
      )
    } finally {
      layout.restore()
    }
  })

  it('takes the mark off again when an opinion is chosen', async () => {
    /**
     * **What makes it red:** a stale mark. Where the outline went is not
     * where the desk is once an opinion is chosen, so the paragraph the
     * outline named is no longer the one marked.
     */
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = headedManuscript()
    render(<Desk />)
    await roundLanded()

    const drawn = outline() as HTMLElement
    openOutline(drawn)
    fireEvent.click(within(drawn).getByRole('button', { name: 'Results' }))
    expect(manuscriptColumn().querySelectorAll('.review-desk__paragraph--located')).toHaveLength(1)

    fireEvent.click(rowAt(2))

    expect(manuscriptColumn().querySelectorAll('.review-desk__paragraph--located')).toHaveLength(0)
    expect(within(drawn).queryAllByRole('button', { current: true })).toHaveLength(0)
  })
})

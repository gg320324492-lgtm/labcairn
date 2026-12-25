import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import type { ReviewSuggestRun, SuggestionRequestEntry } from '../api/generated'
import { TEXT } from '../app/strings'
import { useReviewRound } from '../app/useReviewRound'
import { FakeApi } from '../test/fakeApi'
import { ReviewDeskView, SuggestionLoopPanel } from './ReviewDeskView'
import type { ReviewDeskViewProps } from './ReviewDeskView'
import { fixtureManuscript, fixtureOpinions } from './reviewFixture'
import type { ReviewOpinion } from './reviewContract'
import {
  opinionAnchoredAt,
  opinionParagraphInView,
  opinionSummary,
  paragraphInView,
} from './reviewContract'

/**
 * The review desk, drawn from the round the frame reads.
 *
 * **What is checked here is the desk's own behaviour, and each property is
 * checked by exercising it**: the three columns draw; a click selects the
 * opinion and marks its paragraph and its anchored text, and nothing else;
 * scrolling the manuscript moves the current opinion by the
 * paragraph-equality the contract promises; each of the four verdicts is
 * posted with the body the service's own shape names; and a decision can be
 * taken back, from the strip and from the U key.
 *
 * **The service's answers are the fake's.** The fake answers `fetch`, so
 * the client, the paths and the session scheme are the real thing. Where
 * the round's routes do not answer — which is what the fake does until a
 * test asks — the desk stands on the sample round and says so, and a verdict
 * lives on this page only.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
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

/** Render the desk and wait for the service's round to land. */
async function openDesk(props: Omit<ReviewDeskViewProps, 'round'> = {}): Promise<void> {
  render(<Desk {...props} />)
  // Flush the queued reads without waiting on a clock, so a test that turns
  // fake timers on can still land the round.
  for (let turn = 0; turn < 8; turn += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

/** The opinion list, as the left column shows it. */
function opinionList(): HTMLElement {
  return screen.getByRole('navigation', { name: TEXT.review.opinionList })
}

/** The manuscript column. */
function manuscriptColumn(): HTMLElement {
  return screen.getByRole('article', { name: TEXT.review.manuscript })
}

/** The decision column. */
function verdictColumn(): HTMLElement {
  return screen.getByRole('complementary', { name: TEXT.review.decision })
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

/** The paragraph the desk marks, by its index attribute. */
function markedParagraph(): HTMLElement | null {
  return manuscriptColumn().querySelector('.review-desk__paragraph--active')
}

/** The anchored text the desk marks, and only that. */
function markedAnchors(): Element[] {
  return [...manuscriptColumn().querySelectorAll('mark.review-desk__anchor')]
}

/** The undo strip. */
function undoStrip(): HTMLElement {
  return within(verdictColumn()).getByRole('status')
}

/** The inline trigger the row at a position carries — one per opinion. */
function inlineTrigger(position: number): HTMLElement {
  return within(opinionList()).getByRole('button', { name: TEXT.review.inlineFor(position + 1) })
}

/** The inline menu the row at a position has opened. */
function inlineMenu(position: number): HTMLElement {
  return within(opinionList()).getByRole('menu', { name: TEXT.review.inlineMenu(position + 1) })
}

/** The inline menu's item for one verdict, named for the row it acts on. */
function inlineItem(position: number, label: string): HTMLElement {
  return within(inlineMenu(position)).getByRole('menuitemradio', {
    name: TEXT.review.inlineVerdict(position + 1, label),
  })
}

/**
 * The elements of a region a Tab press would visit, in order.
 *
 * **Why this is here.** jsdom does not move focus on Tab, so what a Tab
 * press would reach is read off the markup: a button that is enabled, is
 * not taken out of the tab order with `tabindex="-1"`, and is not inside
 * anything hidden.
 */
function tabbable(root: HTMLElement): HTMLElement[] {
  return [
    ...root.querySelectorAll<HTMLElement>('button:not(:disabled):not([tabindex="-1"])'),
  ].filter((element) => element.closest('[hidden], [aria-hidden="true"]') === null)
}

/**
 * Wait for the desk's last request to settle.
 *
 * The buttons stand down while a verdict is on its way to the service, so a
 * second press made before the first has landed is not a press the desk takes.
 */
async function settled(): Promise<void> {
  await waitFor(() => {
    expect(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject })).toBeEnabled()
  })
}

/** The bodies the client sent to `/review/decision`, in the order sent. */
function decisionBodies(): Array<Record<string, unknown>> {
  return fake.requests
    .filter((request) => request.method === 'POST' && request.url.includes('/review/decision'))
    .map((request) => JSON.parse(request.body ?? '{}') as Record<string, unknown>)
}

/**
 * Lay the manuscript out for a test, and say how to put it back.
 *
 * jsdom lays nothing out, so a paragraph's box is given here: every
 * paragraph is 100 tall, and the reader has scrolled to the paragraph
 * `topIndex` — the paragraphs before it are above the pane's top edge.
 */
function scrolledTo(topIndex: number): () => void {
  const reader = readerScroll()
  reader.to(topIndex)
  return reader.restore
}

/**
 * The same layout, for a reader who scrolls more than once.
 *
 * `to` moves the pane's top edge to a paragraph without redrawing anything,
 * so a test can scroll, read the current opinion, and scroll again.
 */
function readerScroll(): {
  readonly to: (topIndex: number) => void
  readonly restore: () => void
} {
  const original = Object.getOwnPropertyDescriptor(Element.prototype, 'getBoundingClientRect')
  let topIndex = 1
  Object.defineProperty(Element.prototype, 'getBoundingClientRect', {
    configurable: true,
    value: function (this: Element): DOMRect {
      const index = this instanceof HTMLElement ? this.dataset.paragraphIndex : undefined
      const top = index === undefined ? 0 : (Number(index) - topIndex) * 100
      return {
        top,
        bottom: top + 100,
        left: 0,
        right: 0,
        width: 0,
        height: 100,
        x: 0,
        y: top,
        toJSON: () => ({}),
      }
    },
  })
  return {
    to: (next: number): void => {
      topIndex = next
    },
    restore: (): void => {
      if (original !== undefined) {
        Object.defineProperty(Element.prototype, 'getBoundingClientRect', original)
      }
    },
  }
}

/** An opinion by its position, asserted present — the fixture is fixed. */
function opinionAt(position: number): ReviewOpinion {
  const opinion = fixtureOpinions.opinions[position]
  if (opinion === undefined) {
    throw new Error(`the fixture holds no opinion at position ${position}`)
  }
  return opinion
}

/** The ids the sample round's opinions carry, in order. */
const IDS = fixtureOpinions.opinions.map((opinion) => opinion.feedback_id)

describe('the review desk', () => {
  it('draws the three columns, and names the service round it draws', async () => {
    await openDesk()

    expect(opinionList()).toBeInTheDocument()
    expect(manuscriptColumn()).toBeInTheDocument()
    expect(verdictColumn()).toBeInTheDocument()
    expect(await screen.findByText(/实时数据/)).toBeInTheDocument()
  })

  it('gives the list and the decision column distinct titles', async () => {
    // Red when both columns are called "意见": on a narrow window the reader
    // sees the same heading twice and cannot tell the list from the panel.
    await openDesk()
    expect(
      within(opinionList()).getByRole('heading', { name: new RegExp(TEXT.review.opinionList) }),
    ).toBeInTheDocument()
    const column = within(verdictColumn())
    expect(column.queryByRole('heading', { name: new RegExp(TEXT.review.opinionList) })).toBeNull()
    expect(
      column.getByRole('heading', { name: new RegExp(TEXT.review.opinionAt(1, 5)) }),
    ).toBeInTheDocument()
  })

  it('says to pick an opinion, not “意见”, when the decision column is empty', async () => {
    fake.reviewOpinions = { ...fake.reviewOpinions, opinions: [] }
    await openDesk()
    expect(
      within(verdictColumn()).getByRole('heading', { name: TEXT.review.opinionDetailEmpty }),
    ).toBeInTheDocument()
  })

  it('draws every opinion with its number, its summary, its verdict and its place', async () => {
    await openDesk()

    const list = within(opinionList())
    fixtureOpinions.opinions.forEach((opinion, position) => {
      expect(list.getByText(String(position + 1))).toBeInTheDocument()
      expect(list.getByText(opinionSummary(opinion))).toBeInTheDocument()
    })
    // The first opinion's anchor is placed; the fourth is explicitly not.
    expect(list.getByText('¶2')).toBeInTheDocument()
    expect(list.getByText(TEXT.review.unplaced)).toBeInTheDocument()
    // Two opinions are waiting; the other three carry the service's verdicts.
    expect(list.getAllByText(TEXT.review.chips.open)).toHaveLength(2)
    expect(list.getByText(TEXT.review.chips.partly_accepted)).toBeInTheDocument()
    expect(list.getByText(TEXT.review.chips.accepted)).toBeInTheDocument()
    expect(list.getByText(TEXT.review.chips.rejected)).toBeInTheDocument()
  })

  it('draws the manuscript in document order, 1-based', async () => {
    await openDesk()

    for (const paragraph of fixtureManuscript.paragraphs) {
      const row = manuscriptColumn().querySelector(`[data-paragraph-index="${paragraph.index}"]`)
      expect(row).not.toBeNull()
      expect(row).toHaveTextContent(paragraph.text)
    }
  })

  it('starts with the first opinion on the desk, and marks only its paragraph and its anchored text', async () => {
    await openDesk()

    const active = opinionList().querySelector('[aria-current="true"]')
    expect(active).not.toBeNull()
    expect(active).toHaveTextContent(opinionSummary(opinionAt(0)))
    expect(markedParagraph()?.getAttribute('data-paragraph-index')).toBe('2')
    // One mark, and it is the first opinion's own anchored text.
    expect(markedAnchors()).toHaveLength(1)
    expect(markedAnchors()[0]).toHaveTextContent(opinionAt(0).anchor_text ?? '')
  })

  it('moves the mark to the opinion that is chosen, and takes it off every other', async () => {
    await openDesk()

    fireEvent.click(rowAt(2))

    const active = opinionList().querySelector('[aria-current="true"]')
    expect(active).toHaveTextContent(opinionSummary(opinionAt(2)))
    expect(markedParagraph()?.getAttribute('data-paragraph-index')).toBe('7')
    expect(markedAnchors()).toHaveLength(1)
    expect(markedAnchors()[0]).toHaveTextContent(opinionAt(2).anchor_text ?? '')
  })

  it('puts the chosen opinion’s paragraph at the top of the pane', async () => {
    // jsdom lays nothing out, so the paragraphs' offsets are given here: a
    // paragraph's offset from the top of the document is its index times 100.
    const original = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetTop')
    Object.defineProperty(HTMLElement.prototype, 'offsetTop', {
      configurable: true,
      get(this: HTMLElement): number {
        const index = this.dataset.paragraphIndex
        return index === undefined ? 0 : Number(index) * 100
      },
    })
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane')

      fireEvent.click(rowAt(2))

      expect(pane?.scrollTop).toBe(700)
    } finally {
      if (original !== undefined) {
        Object.defineProperty(HTMLElement.prototype, 'offsetTop', original)
      }
    }
  })

  it('follows the reader’s eye: scrolling to a paragraph makes its opinion the current one', async () => {
    // The reader has scrolled to paragraph 4: paragraphs 1 to 3 are above
    // the pane's top edge and paragraph 4 is the first one on screen.
    const restore = scrolledTo(4)
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      fireEvent.scroll(pane)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(1)))
    } finally {
      restore()
    }
  })

  it('walks forward when the paragraph under the eye carries no opinion', async () => {
    // Paragraph 5 has no opinion anchored to it, and the hand goes to the
    // opinion at paragraph 7 — the next paragraph that carries one. The
    // shipped rule left the current opinion where it was; ui-spec §7.3
    // replaces it with the walk, so this is red on the shipped rule.
    const restore = scrolledTo(5)
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      fireEvent.scroll(pane)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(2)))
    } finally {
      restore()
    }
  })

  it('walks forward from the end of the manuscript back to its top', async () => {
    // The measured defect of ui-spec §7.3. The reader has scrolled to the
    // end, so the opinion at paragraph 9 is the current one, and then
    // scrolls back to the top, where paragraph 1 carries no opinion. This is
    // red on the shipped rule because `onScroll` handed the top-of-pane
    // paragraph alone to `opinionAnchoredAt` and returned when that
    // paragraph carried none, so the current opinion stayed on the last one.
    const reader = readerScroll()
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.to(9)
      fireEvent.scroll(pane)
      expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
        opinionSummary(opinionAt(4)),
      )

      reader.to(1)
      fireEvent.scroll(pane)

      expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
        opinionSummary(opinionAt(0)),
      )
    } finally {
      reader.restore()
    }
  })

  it('leaves the current opinion alone when no paragraph from the eye to the end carries one', async () => {
    // Paragraph 10 is the last one, and nothing anchored to it or after it
    // can be found: the hand stays where it was, as it does for a pane that
    // shows no paragraph at all.
    const restore = scrolledTo(10)
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      fireEvent.scroll(pane)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(0)))
    } finally {
      restore()
    }
  })

  it('leaves the current opinion alone when the pane shows no paragraph', async () => {
    // The reader has scrolled past the end: every paragraph's bottom edge is
    // above the pane's top edge, and an empty pane is not an answer.
    const restore = scrolledTo(11)
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      fireEvent.scroll(pane)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(0)))
    } finally {
      restore()
    }
  })

  it('leaves the current opinion alone when the opinion the walk reaches is filtered out', async () => {
    // The open filter hides the opinion at paragraph 4, and shows the one at
    // paragraph 7. The walk stops at the first paragraph that carries an
    // opinion, and an opinion the filtered list does not show leaves the
    // current one alone — it does not reach past it to the one at
    // paragraph 7.
    fake.reviewReadsAnswer = true
    fake.reviewOpinions.opinions = fake.reviewOpinions.opinions.map((opinion, position) =>
      position === 2 ? { ...opinion, decision: null } : opinion,
    )
    const restore = scrolledTo(3)
    try {
      await openDesk()
      await screen.findByText(/实时数据/)
      fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(3) }))

      fireEvent.scroll(manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(0)))
      expect(active).not.toHaveTextContent(opinionSummary(opinionAt(2)))
    } finally {
      restore()
    }
  })

  it('shows the rewrite as what it removes and what it adds, and says who wrote it', async () => {
    await openDesk()

    const column = within(verdictColumn())
    const removed = column.getAllByText((_content, element) => element?.tagName === 'DEL')
    const added = column.getAllByText((_content, element) => element?.tagName === 'INS')
    // The sample's first opinion: the word "reconstructed" moves from before
    // "well below" into a new clause naming the core and the table.
    expect(removed.map((element) => element.textContent).join('')).toContain('reconstructed')
    expect(added.map((element) => element.textContent).join('')).toContain('(core 04, table 3)')
    expect(column.getByText(TEXT.review.legendRemoved)).toBeInTheDocument()
    expect(column.getByText(TEXT.review.legendAdded)).toBeInTheDocument()
    // The suggestion's author is the wire's own: `model:…` is the authorised
    // model.
    expect(column.getByText(TEXT.review.sourceExternal)).toBeInTheDocument()
  })

  it('draws the model’s own reason under the suggestion, and nothing when it gave none', async () => {
    fake.reviewReadsAnswer = true
    const first = fake.reviewOpinions.opinions[0]
    if (first === undefined || first.suggestion === null) {
      throw new Error('the sample round’s first opinion carries a suggestion')
    }
    // The sample predates the grounds field: an absent reason is not an
    // empty claim, and the desk draws no line at all.
    await openDesk()
    expect(within(verdictColumn()).queryByText(TEXT.review.suggestionGrounds)).toBeNull()
    cleanup()

    // A model-given reason is drawn under the rewrite it belongs to.
    first.suggestion.grounds = '补上了引文出处，回应审稿意见的要求。'
    await openDesk()
    const column = within(verdictColumn())
    expect(await column.findByText(TEXT.review.suggestionGrounds)).toBeInTheDocument()
    expect(column.getByText('补上了引文出处，回应审稿意见的要求。')).toBeInTheDocument()
  })

  it('never lets the placeholder’s text pass for the model’s', async () => {
    fake.reviewReadsAnswer = true
    const first = fake.reviewOpinions.opinions[0]
    if (first === undefined || first.suggestion === null) {
      throw new Error('the sample round’s first opinion carries a suggestion')
    }
    first.suggestion.author = 'substitute-model'
    await openDesk()

    const column = within(verdictColumn())
    expect((await column.findAllByText(TEXT.review.sourcePlaceholder)).length).toBeGreaterThan(0)
    expect(column.queryByText(TEXT.review.sourceExternal)).toBeNull()
    // A stand-in cites nothing, and the block says so rather than leaving a
    // blank where a citation would have been.
    expect(column.getByText(TEXT.review.citesPlaceholder)).toBeInTheDocument()
  })

  it('says when an opinion carries no suggested rewrite', async () => {
    await openDesk()

    fireEvent.click(rowAt(3))

    expect(within(verdictColumn()).getByText(TEXT.review.rewriteUnplaced)).toBeInTheDocument()
  })

  it('shows where an opinion is anchored, and the material a suggestion cites', async () => {
    await openDesk()

    const column = within(verdictColumn())
    expect(column.getByText(TEXT.review.anchorLocated(2))).toBeInTheDocument()
    expect(column.getByText(TEXT.review.cites(1))).toBeInTheDocument()
    expect(column.getByText('ev-dossier-04')).toBeInTheDocument()
  })

  it('says a model’s suggestion cites nothing when it cites nothing', async () => {
    await openDesk()

    fireEvent.click(rowAt(1))

    expect(within(verdictColumn()).getByText(TEXT.review.citesNone)).toBeInTheDocument()
  })
})

describe('the filter', () => {
  it('answers what is left without scrolling', async () => {
    await openDesk()

    const filters = within(opinionList()).getByRole('group', { name: TEXT.review.filter })
    expect(within(filters).getByRole('button', { name: TEXT.review.all })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    expect(
      within(filters).getByRole('button', { name: TEXT.review.openCount(2) }),
    ).toBeInTheDocument()

    fireEvent.click(within(filters).getByRole('button', { name: TEXT.review.openCount(2) }))

    expect(within(opinionList()).getAllByRole('listitem')).toHaveLength(2)
    expect(rowAt(0)).toBeInTheDocument()
    expect(rowAt(3)).toBeInTheDocument()
  })

  it('drops an opinion as soon as it is decided', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(2) }))

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))

    await waitFor(() => {
      expect(within(opinionList()).getAllByRole('listitem')).toHaveLength(1)
    })
    expect(
      within(opinionList()).getByRole('button', { name: TEXT.review.openCount(1) }),
    ).toBeInTheDocument()
  })

  it('says so when nothing is left, and offers no live verdict buttons', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(
        within(opinionList()).getByRole('button', { name: TEXT.review.openCount(1) }),
      ).toBeInTheDocument()
    })
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))
    await waitFor(() => {
      expect(
        within(opinionList()).getByRole('button', { name: TEXT.review.openCount(0) }),
      ).toBeInTheDocument()
    })

    fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(0) }))

    expect(within(opinionList()).getByText(TEXT.review.noneOpen)).toBeInTheDocument()
    expect(within(opinionList()).getByText(TEXT.review.noneOpenWhy(5))).toBeInTheDocument()
    expect(
      within(opinionList()).getByRole('button', { name: TEXT.review.applyAndExport }),
    ).toBeInTheDocument()
    expect(
      within(opinionList()).getByRole('button', { name: TEXT.review.showAll }),
    ).toBeInTheDocument()
    // No opinion is on screen, so nothing is live to be decided.
    for (const name of [
      TEXT.review.accept,
      TEXT.review.reject,
      TEXT.review.partly,
      TEXT.review.needsEvidence,
    ]) {
      expect(within(verdictColumn()).getByRole('button', { name })).toBeDisabled()
    }
  })
})

describe('the keyboard', () => {
  it('walks the rows the list shows, and only those', async () => {
    await openDesk()
    fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(2) }))
    const rows = within(opinionList()).getAllByRole('listitem')

    fireEvent.keyDown(rows[0] as HTMLElement, { key: 'j' })
    expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
      opinionSummary(opinionAt(3)),
    )
    expect(document.activeElement).toBe(rowAt(3))

    fireEvent.keyDown(rows[1] as HTMLElement, { key: 'k' })
    expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
      opinionSummary(opinionAt(0)),
    )
    // The decided opinions are not in the filtered list, and J does not walk
    // onto them: a decision cannot be taken on an opinion the reader cannot
    // see.
    fireEvent.keyDown(rows[0] as HTMLElement, { key: 'k' })
    expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
      opinionSummary(opinionAt(0)),
    )
  })
})

describe('the quiet inline control', () => {
  it('gives every row one trigger, and the four verdicts only while its menu is open', async () => {
    await openDesk()

    // At rest the list carries one small control per row and no verdict
    // buttons at all. This goes red if the control becomes a second row of
    // four buttons, if a trigger is drawn as anything but a button, or if it
    // is disabled or taken out of the tab order at rest.
    expect(within(opinionList()).queryAllByRole('menuitemradio')).toHaveLength(0)
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)
    fixtureOpinions.opinions.forEach((_, position) => {
      const trigger = inlineTrigger(position)
      expect(trigger.tagName).toBe('BUTTON')
      expect(trigger).toHaveAttribute('aria-expanded', 'false')
      expect(trigger).toBeEnabled()
      expect(trigger.tabIndex).toBe(0)
      expect(trigger).not.toHaveAttribute('aria-hidden')
    })

    fireEvent.click(inlineTrigger(1))

    // All four verdicts are offered, and the row that already carries one
    // opens on it. This goes red if an item is dropped from the menu, if the
    // items lose their verdict labels, or if the standing one is not marked.
    expect(
      within(inlineMenu(1))
        .getAllByRole('menuitemradio')
        .map((item) => item.textContent),
    ).toEqual([
      TEXT.review.accept,
      TEXT.review.partly,
      TEXT.review.reject,
      TEXT.review.needsEvidence,
    ])
    expect(inlineItem(1, TEXT.review.partly)).toBeChecked()
    expect(inlineItem(1, TEXT.review.accept)).not.toBeChecked()
    expect(inlineItem(1, TEXT.review.reject)).not.toBeChecked()
    expect(inlineItem(1, TEXT.review.needsEvidence)).not.toBeChecked()

    // Opening another row's menu closes this one, so the list never carries
    // two sets of verdict buttons. This goes red if the open row is kept
    // per row rather than held by the desk.
    fireEvent.click(inlineTrigger(0))
    expect(within(opinionList()).getAllByRole('menu')).toHaveLength(1)
    expect(inlineMenu(0)).toBeInTheDocument()
    expect(inlineItem(0, TEXT.review.accept)).not.toBeChecked()

    // Pressing the same trigger again closes it.
    fireEvent.click(inlineTrigger(0))
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)
  })

  it('closes on a press outside, and on Tab', async () => {
    await openDesk()

    fireEvent.click(inlineTrigger(1))
    fireEvent.mouseDown(manuscriptColumn())
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)

    fireEvent.click(inlineTrigger(1))
    fireEvent.keyDown(inlineMenu(1), { key: 'Tab' })
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)
  })

  it('records a verdict through the desk’s own decide, and the row’s chip says so', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    fireEvent.click(inlineTrigger(0))
    fireEvent.click(inlineItem(0, TEXT.review.reject))

    // The body is the right column's body, for the row the control is on.
    // This goes red if the inline control writes somewhere else, posts a
    // body of its own, or records for the opinion on the desk instead.
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(decisionBodies()[0]).toEqual({
      project_id: 'proj-lc-p4-cap',
      feedback_id: IDS[0],
      verdict: 'rejected',
      operator: 'user',
      needs_evidence: false,
    })
    // The round is read again and the chip is the service's row.
    await waitFor(() => {
      expect(within(rowAt(0)).getByText(TEXT.review.chips.rejected)).toBeInTheDocument()
    })
    // The undo stack and the move to the next opinion waiting are the right
    // column's as well: this goes red if the inline path skips either.
    expect(undoStrip()).toHaveTextContent(TEXT.review.undoStrip(TEXT.review.chips.rejected, 1))
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(3))
  })

  it('lets a row that already carries a verdict change it', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    expect(within(rowAt(2)).getByText(TEXT.review.chips.accepted)).toBeInTheDocument()

    fireEvent.click(inlineTrigger(2))
    expect(inlineItem(2, TEXT.review.accept)).toBeChecked()
    fireEvent.click(inlineItem(2, TEXT.review.needsEvidence))

    // A decided row is not locked: the inline control offers the other three
    // and the change is posted the way the right column posts it. This goes
    // red if a decided row's control is disabled or offers fewer verdicts.
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(decisionBodies()[0]).toEqual({
      project_id: 'proj-lc-p4-cap',
      feedback_id: IDS[2],
      verdict: 'pending',
      operator: 'user',
      needs_evidence: true,
    })
    await waitFor(() => {
      expect(within(rowAt(2)).getByText(TEXT.review.chips.needs_evidence)).toBeInTheDocument()
    })
  })

  it('offers no accept where the right column offers none', async () => {
    await openDesk()

    fireEvent.click(inlineTrigger(3))

    // The opinion at position 3 has no suggested rewrite. This goes red if
    // the inline menu offers the two accepting verdicts the right column
    // withholds for it.
    expect(inlineItem(3, TEXT.review.accept)).toBeDisabled()
    expect(inlineItem(3, TEXT.review.partly)).toBeDisabled()
    expect(inlineItem(3, TEXT.review.reject)).toBeEnabled()
    expect(inlineItem(3, TEXT.review.needsEvidence)).toBeEnabled()
  })

  it('can be taken back from the U key, as the right column’s can', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    fireEvent.click(inlineTrigger(0))
    fireEvent.click(inlineItem(0, TEXT.review.reject))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })

    fireEvent.keyDown(screen.getByRole('region', { name: TEXT.review.label }), { key: 'u' })

    // The decision went onto the same undo stack, so the desk's own U takes
    // it back. This goes red if the inline path records a decision the undo
    // stack does not hold.
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(2)
    })
    expect(decisionBodies()[1]).toMatchObject({
      feedback_id: IDS[0],
      verdict: 'pending',
      needs_evidence: false,
    })
  })

  it('is reached and operated by keyboard alone', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    // What a Tab press does is the browser's; what is checked here is that
    // each row's trigger is in the tab order, right after its row's own
    // button. This goes red if a trigger is hidden, disabled, or given a
    // negative tab index, or if anything else in the list takes its place.
    const order = tabbable(opinionList())
    fixtureOpinions.opinions.forEach((_, position) => {
      expect(order[order.indexOf(rowAt(position)) + 1]).toBe(inlineTrigger(position))
    })
    expect(
      order.filter((element) => element.classList.contains('review-desk__inline-trigger')),
    ).toHaveLength(fixtureOpinions.opinions.length)

    // From the trigger the arrow keys open the menu and walk its items. The
    // row at position 1 carries a verdict, so the menu opens on it.
    const trigger = inlineTrigger(1)
    trigger.focus()
    fireEvent.keyDown(trigger, { key: 'ArrowDown' })
    expect(inlineMenu(1)).toBeInTheDocument()
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.partly))

    fireEvent.keyDown(inlineMenu(1), { key: 'ArrowDown' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.reject))
    fireEvent.keyDown(inlineMenu(1), { key: 'End' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.needsEvidence))
    fireEvent.keyDown(inlineMenu(1), { key: 'ArrowDown' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.accept))
    fireEvent.keyDown(inlineMenu(1), { key: 'ArrowUp' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.needsEvidence))
    fireEvent.keyDown(inlineMenu(1), { key: 'Home' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.accept))

    // Escape closes the menu and gives focus back to the trigger.
    fireEvent.keyDown(inlineMenu(1), { key: 'Escape' })
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)
    expect(document.activeElement).toBe(trigger)

    // Arrow Up opens on the last item.
    fireEvent.keyDown(trigger, { key: 'ArrowUp' })
    expect(document.activeElement).toBe(inlineItem(1, TEXT.review.needsEvidence))

    // Pressing an item is the browser's own: jsdom does not turn Enter into a
    // click, so the item the keys have reached is clicked here. The row at
    // position 1 carries a verdict the service answered with, so the round
    // on this page shows the service's row until it is read again; what is
    // checked here is that the item acts on its own row.
    fireEvent.click(inlineItem(1, TEXT.review.reject))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(decisionBodies()[0]).toMatchObject({ feedback_id: IDS[1], verdict: 'rejected' })
  })

  it('leaves the row’s own selection, focus and aria-current alone', async () => {
    await openDesk()

    fireEvent.click(rowAt(3))
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(3))

    fireEvent.click(inlineTrigger(3))

    // Opening a row's menu selects nothing, and the control itself is never
    // the current row. This goes red if the trigger is nested in the row's
    // button, takes `aria-current`, or selects the row it is on.
    expect(inlineTrigger(3)).toHaveAttribute('aria-expanded', 'true')
    expect(inlineTrigger(3)).not.toHaveAttribute('aria-current')
    expect(opinionList().querySelectorAll('[aria-current="true"]')).toHaveLength(1)
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(3))

    fireEvent.click(inlineItem(3, TEXT.review.reject))

    // The decision is recorded and the menu is gone. This goes red if the
    // menu outlives its choice, or if focus is left on a control that is no
    // longer there.
    expect(within(rowAt(3)).getByText(TEXT.review.chips.rejected)).toBeInTheDocument()
    expect(within(opinionList()).queryAllByRole('menu')).toHaveLength(0)
    // Focus is on the row the desk has moved to, and that is a row's own
    // selection button.
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(0))
    expect(document.activeElement).toBe(rowAt(0))

    // The row's button still selects the row, as it did before.
    fireEvent.click(rowAt(2))
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(2))
  })

  it('keeps the reader’s place when the open filter drops the decided row', async () => {
    await openDesk()
    fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(2) }))

    fireEvent.click(inlineTrigger(0))
    fireEvent.click(inlineItem(0, TEXT.review.reject))

    // The decided row has left the filtered list, and focus is on the row
    // that is now current rather than lost to the document. This goes red if
    // the focus move is left to the control's own trigger.
    expect(within(opinionList()).getAllByRole('listitem')).toHaveLength(1)
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(3))
    expect(document.activeElement).toBe(rowAt(3))
  })

  it('holds the keyboard while its menu is open', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    await settled()

    fireEvent.click(inlineTrigger(0))
    const current = opinionList().querySelector('[aria-current="true"]')

    // J walks the rows and U takes a decision back, and neither fires from
    // inside an open menu. This goes red if the menu's keys are left to
    // bubble to the desk's single-letter shortcuts.
    fireEvent.keyDown(inlineMenu(0), { key: 'j' })
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(current)
    expect(document.activeElement).toBe(inlineItem(0, TEXT.review.accept))
    fireEvent.keyDown(inlineMenu(0), { key: 'u' })
    await settled()
    expect(fake.reviewDecisions).toBe(1)

    // Outside the menu the desk's keys are the desk's again.
    fireEvent.keyDown(inlineMenu(0), { key: 'Escape' })
    fireEvent.keyDown(screen.getByRole('region', { name: TEXT.review.label }), { key: 'u' })
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(2)
    })
  })

  it('leaves the right column’s four buttons exactly where they were', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    const column = within(verdictColumn())
    for (const name of [
      TEXT.review.accept,
      TEXT.review.reject,
      TEXT.review.partly,
      TEXT.review.needsEvidence,
    ]) {
      expect(column.getByRole('button', { name })).toBeEnabled()
    }
    // The list stays quiet beside them.
    expect(within(opinionList()).queryAllByRole('menuitemradio')).toHaveLength(0)

    fireEvent.click(column.getByRole('button', { name: TEXT.review.partly }))

    // The right column posts what it posted before, the chip follows, and
    // the row's inline control shows the verdict the right column recorded.
    // This goes red if the right column's path changed, or if the two places
    // disagree about what stands.
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(decisionBodies()[0]).toEqual({
      project_id: 'proj-lc-p4-cap',
      feedback_id: IDS[0],
      verdict: 'partly_accepted',
      operator: 'user',
      needs_evidence: false,
    })
    await waitFor(() => {
      expect(within(rowAt(0)).getByText(TEXT.review.chips.partly_accepted)).toBeInTheDocument()
    })
    fireEvent.click(inlineTrigger(0))
    expect(inlineItem(0, TEXT.review.partly)).toBeChecked()
  })
})

describe('the four verdicts', () => {
  it('are posted with the body the service’s own shape names', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })

    expect(decisionBodies()[0]).toEqual({
      project_id: 'proj-lc-p4-cap',
      feedback_id: IDS[0],
      verdict: 'accepted',
      operator: 'user',
      needs_evidence: false,
    })
    // The round is read again, and the chip is the service's row rather than
    // this page's note of the click.
    await waitFor(() => {
      expect(within(rowAt(0)).getByText(TEXT.review.chips.accepted)).toBeInTheDocument()
    })
  })

  it('mark an opinion as waiting on evidence with the contract’s pending verdict', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    fireEvent.click(
      within(verdictColumn()).getByRole('button', { name: TEXT.review.needsEvidence }),
    )

    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(decisionBodies()[0]).toMatchObject({ verdict: 'pending', needs_evidence: true })
    await waitFor(() => {
      expect(within(rowAt(0)).getByText(TEXT.review.chips.needs_evidence)).toBeInTheDocument()
    })
  })

  it('do not offer to accept a rewrite nobody made', async () => {
    await openDesk()

    fireEvent.click(rowAt(3))

    const column = within(verdictColumn())
    expect(column.getByRole('button', { name: TEXT.review.accept })).toBeDisabled()
    expect(column.getByRole('button', { name: TEXT.review.partly })).toBeDisabled()
    expect(column.getByRole('button', { name: TEXT.review.reject })).toBeEnabled()
    expect(column.getByText(TEXT.review.meanNoSuggestion)).toBeInTheDocument()
  })

  it('hand the position to the next opinion still waiting', async () => {
    await openDesk()

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))

    expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
      opinionSummary(opinionAt(3)),
    )
  })

  it('are kept per opinion while the service holds none, and say where they live', async () => {
    fake.reviewDecisionRefuse = true
    await openDesk()

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await settled()
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))
    await settled()

    expect(within(rowAt(0)).getByText(TEXT.review.chips.accepted)).toBeInTheDocument()
    expect(within(rowAt(3)).getByText(TEXT.review.chips.rejected)).toBeInTheDocument()
    // The opinion on the desk now is the rejected one, and the tray says
    // what that means and where the record is.
    const column = within(verdictColumn())
    expect(column.getByText(TEXT.review.meanRejected)).toBeInTheDocument()
    expect(column.getByText(TEXT.review.heldHere)).toBeInTheDocument()
  })

  it('are withdrawn when the service refuses the verdict, and the refusal is shown', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    // The store no longer holds the opinion the row names.
    fake.reviewOpinions.opinions = fake.reviewOpinions.opinions.filter(
      (opinion) => opinion.feedback_id !== IDS[0],
    )

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))

    const alert = await within(verdictColumn()).findByRole('alert')
    expect(alert).toHaveTextContent('feedback_not_found')
    // The opinion's stored verdict stands: nothing, and the chip says so.
    expect(within(rowAt(0)).getByText(TEXT.review.chips.open)).toBeInTheDocument()
    // A verdict that was never made is not on offer to be taken back.
    expect(undoStrip()).toHaveTextContent('')
  })
})

describe('taking a decision back', () => {
  it('is offered under the buttons, and writes the previous verdict again', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })
    expect(undoStrip()).toHaveTextContent(TEXT.review.undoStrip(TEXT.review.chips.accepted, 1))
    expect(within(undoStrip()).getByRole('button', { name: TEXT.review.undo })).toBeInTheDocument()

    fireEvent.click(within(undoStrip()).getByRole('button', { name: TEXT.review.undo }))

    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(2)
    })
    // There was no verdict before, so the opinion goes back to waiting.
    expect(decisionBodies()[1]).toMatchObject({
      feedback_id: IDS[0],
      verdict: 'pending',
      needs_evidence: false,
    })
    await waitFor(() => {
      expect(within(rowAt(0)).getByText(TEXT.review.chips.open)).toBeInTheDocument()
    })
    expect(
      within(opinionList()).getByRole('button', { name: TEXT.review.openCount(2) }),
    ).toBeInTheDocument()
  })

  it('puts the opinion the decision was on back on the desk', async () => {
    await openDesk()
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))
    await settled()

    fireEvent.click(within(undoStrip()).getByRole('button', { name: TEXT.review.undo }))

    await waitFor(() => {
      expect(opinionList().querySelector('[aria-current="true"]')).toHaveTextContent(
        opinionSummary(opinionAt(0)),
      )
      expect(within(rowAt(0)).getByText(TEXT.review.chips.open)).toBeInTheDocument()
    })
  })

  it('answers the U key as well as the strip', async () => {
    fake.reviewReadsAnswer = true
    await openDesk()
    await screen.findByText(/实时数据/)
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })

    fireEvent.keyDown(screen.getByRole('region', { name: TEXT.review.label }), { key: 'u' })

    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(2)
    })
    expect(undoStrip()).toHaveTextContent('')
  })

  it('are not offered once the seconds have passed', async () => {
    vi.useFakeTimers()
    try {
      await openDesk()
      fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))
      expect(undoStrip()).toHaveTextContent(TEXT.review.undoStrip(TEXT.review.chips.rejected, 1))

      act(() => {
        vi.advanceTimersByTime(6000)
      })

      expect(undoStrip()).toHaveTextContent('')
    } finally {
      vi.useRealTimers()
    }
  })

  it('is not on offer while the verdict is still on its way to the service', async () => {
    // The strip is there, and its button stands down with the others until
    // the request has landed: a second write while the first is in flight
    // would be a second verdict.
    await openDesk()
    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))

    expect(within(undoStrip()).getByRole('button', { name: TEXT.review.undo })).toBeDisabled()
  })

  it('does not move the buttons: the strip keeps its place when there is nothing to take back', async () => {
    await openDesk()

    const accept = within(verdictColumn()).getByRole('button', { name: TEXT.review.accept })
    const before = accept.getBoundingClientRect()

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))

    const after = within(verdictColumn())
      .getByRole('button', { name: TEXT.review.reject })
      .getBoundingClientRect()
    expect(after.height).toBe(before.height)
  })
})

describe('the list keeps its place', () => {
  it('when a decision redraws it', async () => {
    await openDesk()
    const list = opinionList().querySelector('.review-desk__opinions') as HTMLElement
    list.scrollTop = 40

    fireEvent.click(within(verdictColumn()).getByRole('button', { name: TEXT.review.reject }))

    expect(list.scrollTop).toBe(40)
  })
})

describe('the contract’s join', () => {
  it('is the paragraph equality, so the two columns meet', () => {
    const opinion = opinionAt(0)
    expect(opinionAnchoredAt(fixtureOpinions.opinions, opinion.anchor_paragraph ?? 0)).toBe(opinion)
    expect(opinionAnchoredAt(fixtureOpinions.opinions, 5)).toBeNull()
  })

  it('reads the first paragraph still on screen, and nothing when none is', () => {
    const boxes = [
      { index: 1, top: -200, bottom: -100 },
      { index: 2, top: -100, bottom: 0 },
      { index: 3, top: 0, bottom: 100 },
      { index: 4, top: 100, bottom: 200 },
    ]
    expect(paragraphInView(boxes)).toBe(3)
    expect(
      paragraphInView([
        { index: 1, top: -200, bottom: -100 },
        { index: 2, top: -100, bottom: 0 },
      ]),
    ).toBeNull()
  })
})

describe('the walk forward to an opinion', () => {
  /** Paragraphs 100 tall each, the pane's top edge at `topIndex`. */
  function boxesAt(
    topIndex: number,
    count = 5,
  ): Array<{ index: number; top: number; bottom: number }> {
    return Array.from({ length: count }, (_, at) => {
      const index = at + 1
      const top = (index - topIndex) * 100
      return { index, top, bottom: top + 100 }
    })
  }

  /** An opinion anchored to `paragraph`, or to no paragraph at all. */
  function anchoredAt(paragraph: number | null): ReviewOpinion {
    return {
      ...opinionAt(0),
      feedback_id: `walk-${String(paragraph)}`,
      anchor_paragraph: paragraph,
    }
  }

  it('answers the paragraph under the eye when it carries an opinion', () => {
    const opinions = [anchoredAt(2), anchoredAt(4)]

    expect(opinionParagraphInView(boxesAt(2), opinions)).toBe(2)
  })

  it('answers the next paragraph when the one under the eye carries none', () => {
    const opinions = [anchoredAt(2), anchoredAt(4)]

    expect(opinionParagraphInView(boxesAt(1), opinions)).toBe(2)
  })

  it('walks past a run of paragraphs that carry none', () => {
    const opinions = [anchoredAt(5)]

    expect(opinionParagraphInView(boxesAt(1), opinions)).toBe(5)
  })

  it('answers nothing when no paragraph from the eye to the end carries one', () => {
    // The opinion at paragraph 2 is above the eye, and an opinion anchored
    // to no paragraph is carried by none: the walk goes forward only.
    const opinions = [anchoredAt(2), anchoredAt(null)]

    expect(opinionParagraphInView(boxesAt(3), opinions)).toBeNull()
  })

  it('answers nothing when the pane shows no paragraph', () => {
    const opinions = [anchoredAt(2), anchoredAt(4)]

    expect(opinionParagraphInView(boxesAt(6), opinions)).toBeNull()
    expect(opinionParagraphInView([], opinions)).toBeNull()
  })
})

describe('the run record’s per-request account', () => {
  /** One request entry, with only what the desk draws named. */
  function request(overrides: Partial<SuggestionRequestEntry> = {}): SuggestionRequestEntry {
    return {
      feedback_id: 'fb-0193f0a1-0000-7000-8000-00000000c101',
      source: 'substitute-model',
      outcome: 'answered',
      attempts: 1,
      elapsed_s: 2,
      tokens_estimated: 40,
      tokens_measured: 0,
      detail: '',
      retryable: null,
      user_action: null,
      approval_id: null,
      approval_spent: false,
      ...overrides,
    }
  }

  /** A run whose account carries the per-request entries. */
  function runWith(entries: SuggestionRequestEntry[]): ReviewSuggestRun {
    return {
      run_id: '0193f0a1-0000-7000-8000-00000000s001',
      project_id: 'proj-lc-p4-cap',
      version_id: 'ver-baseline-04',
      mode: 'substitute',
      model_id: 'substitute-model',
      requests_made: entries.length,
      tokens_estimated: entries.length * 40,
      stopped_reason: null,
      suggestions_recorded: 1,
      opinions_skipped: entries.length - 1,
      started_at: '2026-11-24T09:00:00+00:00',
      finished_at: '2026-11-24T09:00:01+00:00',
      duration_seconds: 1,
      requests: entries,
    }
  }

  it('draws a retryable and a non-retryable failure as two different words', () => {
    render(
      <SuggestionLoopPanel
        run={runWith([
          request({ outcome: 'failed', retryable: true, attempts: 3, elapsed_s: 9 }),
          request({
            feedback_id: 'fb-0193f0a1-0000-7000-8000-00000000c102',
            outcome: 'refused',
            retryable: false,
            attempts: 1,
            elapsed_s: 1,
          }),
        ])}
        failure={null}
        refusedReason={null}
        busy={false}
        mode="substitute"
        realAsked={false}
        onModeChange={() => {}}
        onRun={() => {}}
        onRetry={() => {}}
        onSwitchToSubstitute={() => {}}
      />,
    )

    const record = screen.getByLabelText(TEXT.review.loopRecord)
    expect(record).toHaveTextContent(TEXT.review.loopRequestsDetail)
    // The retryable failure is drawn as one it, and the non-retryable one as
    // the other — the words a reader acts on, not the wire's names.
    expect(record).toHaveTextContent(TEXT.review.loopRequestRetryable(3, 9))
    expect(record).toHaveTextContent(TEXT.review.loopRequestNotRetryable(1, 1))
    // The two rows are distinguished in the markup, so a reader and a
    // screen-reader user are told apart which is which.
    expect(record.querySelector('.review-desk__run-request-outcome--retryable')).not.toBeNull()
    expect(record.querySelector('.review-desk__run-request-outcome--not-retryable')).not.toBeNull()
    // Which opinion each request was: the row's own label, so a screen
    // reader names the opinion the row is about.
    const rows = record.querySelectorAll('.review-desk__run-request')
    expect(rows).toHaveLength(2)
    expect(rows[0]).toHaveAttribute(
      'aria-label',
      `${TEXT.review.loopRequestsDetail}：fb-0193f0a1-0000-7000-8000-00000000c101`,
    )
    expect(rows[1]).toHaveAttribute(
      'aria-label',
      `${TEXT.review.loopRequestsDetail}：fb-0193f0a1-0000-7000-8000-00000000c102`,
    )
    expect(record).toHaveTextContent(TEXT.review.loopRequestApprovalKept)
  })

  /** The loop panel, with the props that are not the run's account left neutral. */
  function panel(run: ReviewSuggestRun): JSX.Element {
    return (
      <SuggestionLoopPanel
        run={run}
        failure={null}
        refusedReason={null}
        busy={false}
        mode="substitute"
        realAsked={false}
        onModeChange={() => {}}
        onRun={() => {}}
        onRetry={() => {}}
        onSwitchToSubstitute={() => {}}
      />
    )
  }

  it('draws the remedy as a reader’s next step, not as the enum’s name', () => {
    // The wire carries the provider layer's class names. A reader has to be
    // able to tell "try again" from "change a setting" from "nothing to do"
    // without knowing what `retry` / `settings` / `none` mean.
    render(
      panel(
        runWith([
          request({
            outcome: 'failed',
            retryable: true,
            user_action: 'retry',
            attempts: 1,
            elapsed_s: 3,
          }),
          request({
            feedback_id: 'fb-0193f0a1-0000-7000-8000-00000000c102',
            outcome: 'failed',
            retryable: false,
            user_action: 'settings',
            attempts: 1,
            elapsed_s: 2,
          }),
          request({
            feedback_id: 'fb-0193f0a1-0000-7000-8000-00000000c103',
            outcome: 'failed',
            retryable: false,
            user_action: 'none',
            attempts: 1,
            elapsed_s: 1,
          }),
        ]),
      ),
    )
    const record = screen.getByLabelText(TEXT.review.loopRecord)
    const remedies = [...record.querySelectorAll('.review-desk__run-request-action')].map(
      (node) => node.textContent,
    )
    expect(remedies).toEqual([
      `${TEXT.review.loopRequestAction}：${TEXT.review.loopRequestActionRetry}`,
      `${TEXT.review.loopRequestAction}：${TEXT.review.loopRequestActionSettings}`,
      `${TEXT.review.loopRequestAction}：${TEXT.review.loopRequestActionNone}`,
    ])
    // The class names are the wire's vocabulary, not what a reader is shown.
    const shown = remedies.join(' ')
    expect(shown).not.toContain('retry')
    expect(shown).not.toContain('settings')
    expect(shown).not.toContain('none')
  })

  it('draws no remedy for an entry whose record predates the field', () => {
    // An absent field is not a claim about the remedy: a run written before
    // it was recorded says nothing, and the desk draws nothing rather than
    // an invented "nothing to do".
    render(panel(runWith([request({ outcome: 'failed', retryable: false })])))
    const record = screen.getByLabelText(TEXT.review.loopRecord)
    expect(record.querySelector('.review-desk__run-request-action')).toBeNull()
  })

  it('says the run recorded no per-request entries rather than drawing an empty list', () => {
    render(
      <SuggestionLoopPanel
        run={runWith([])}
        failure={null}
        refusedReason={null}
        busy={false}
        mode="substitute"
        realAsked={false}
        onModeChange={() => {}}
        onRun={() => {}}
        onRetry={() => {}}
        onSwitchToSubstitute={() => {}}
      />,
    )

    const record = screen.getByLabelText(TEXT.review.loopRecord)
    expect(record).toHaveTextContent(TEXT.review.loopRequestNotRecorded)
    expect(record.querySelector('.review-desk__run-request')).toBeNull()
  })
})

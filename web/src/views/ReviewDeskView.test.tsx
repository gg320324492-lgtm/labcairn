import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import type {
  ReviewManuscript as WireManuscript,
  ReviewOpinion as WireOpinion,
  ReviewSuggestRun,
  SuggestionRequestEntry,
} from '../api/generated'
import { TEXT } from '../app/strings'
import { useReviewRound } from '../app/useReviewRound'
import { FakeApi } from '../test/fakeApi'
import { layoutManuscript } from '../test/reviewLayout'
import { ReviewDeskView, SuggestionLoopPanel } from './ReviewDeskView'
import type { ReviewDeskViewProps } from './ReviewDeskView'
import { fixtureManuscript, fixtureOpinions } from './reviewFixture'
import type { ReviewBlock, ReviewOpinion, ReviewParagraphBlock } from './reviewContract'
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

/** The row whose summary is the given text. */
function rowWithSummary(summary: string): HTMLElement {
  const button = within(opinionList()).getByText(summary).closest('button')
  if (button === null) {
    throw new Error(`the list draws no row for the summary ${summary}`)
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
 * Lay the manuscript out for tests, for a reader who scrolls more than once.
 *
 * jsdom lays nothing out, so the pane's height, the blocks' boxes and the
 * scroll offset are given by `layoutManuscript`: every block is 100 tall,
 * the pane is 600 tall, and `to` moves the pane's top edge to a block
 * without redrawing anything, so a test can scroll, read the current
 * opinion, and scroll again.
 */
function readerScroll(options?: { readonly paneHeight?: number }): {
  readonly to: (topIndex: number) => void
  readonly toOffset: (offset: number) => void
  readonly restore: () => void
} {
  const layout = layoutManuscript(options)
  return {
    to: (topIndex: number): void => {
      layout.scrollTo(topIndex)
    },
    toOffset: (offset: number): void => {
      layout.scrollToOffset(offset)
    },
    restore: layout.restore,
  }
}

/** One paragraph block with the fields a test cares about. */
function paragraphBlock(
  index: number,
  number: number,
  text: string,
  extra?: { readonly heading_level?: number | null; readonly caption?: boolean },
): ReviewParagraphBlock {
  return {
    block_kind: 'paragraph',
    paragraph: {
      index,
      number,
      text,
      heading_level: extra?.heading_level ?? null,
      caption: extra?.caption ?? false,
    },
  }
}

/** A manuscript made of the given blocks, in the wire's mutable shape. */
function manuscriptOf(blocks: ReviewBlock[]): WireManuscript {
  return {
    project_id: fixtureManuscript.project_id,
    version_id: fixtureManuscript.version_id,
    sha256: fixtureManuscript.sha256,
    blocks: blocks.map((block) =>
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
    ),
  }
}

/** An opinion anchored to a canonical paragraph, with no suggestion. */
function opinionAtParagraph(anchor: number, position: number): WireOpinion {
  const base = opinionAt(0)
  return {
    feedback_id: `fb-test-${String(position)}`,
    issue_key: base.issue_key,
    version_id: base.version_id,
    comment_text: `opinion ${String(position)}`,
    author: base.author,
    anchor_status: 'resolved',
    anchor_reason: null,
    anchor_paragraph: anchor,
    anchor_start: 0,
    anchor_end: 0,
    anchor_text: null,
    comment_locator: null,
    location_state: 'located',
    suggestion: null,
    decision: null,
    response_states: [],
  }
}

/** The active row's summary, or null when the list has no current row. */
function activeSummary(): string | null {
  return opinionList().querySelector('[aria-current="true"]')?.textContent ?? null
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

  it('names a non-Word source and shows the gap the format cannot carry', async () => {
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      source_kind: 'markdown',
      notice: 'non_docx_no_comments',
    }
    await openDesk()

    expect(
      screen.getByText(TEXT.review.sourceKind(TEXT.review.sourceKinds.markdown)),
    ).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.notices.non_docx_no_comments)).toBeInTheDocument()
  })

  it('shows scientific assertion findings and jumps to their paragraph', async () => {
    await openDesk()
    const panel = screen.getByRole('region', { name: TEXT.review.assertions.title })
    const ruleLabel = TEXT.review.assertions.rules.statistical_threshold
    expect(within(panel).queryByText(ruleLabel)).toBeNull()
    expect(within(panel).getByText(TEXT.review.assertions.summary(1, 1, 0))).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.show }))
    expect(
      within(panel).getAllByText(TEXT.review.assertions.verdicts.flagged).length,
    ).toBeGreaterThan(0)
    expect(
      within(panel).getAllByText(TEXT.review.assertions.verdicts.unknown).length,
    ).toBeGreaterThan(0)
    expect(within(panel).getByText(TEXT.review.assertions.paragraph(1))).toBeInTheDocument()

    const rule = within(panel).getByText(ruleLabel)
    const row = rule.closest('li') as HTMLElement
    fireEvent.click(within(row).getByRole('button', { name: new RegExp(ruleLabel) }))
    expect(within(panel).getByText(TEXT.review.assertions.confidence(0.92))).toBeInTheDocument()

    const locate = within(row).getByRole('button', {
      name: TEXT.review.assertions.locate(TEXT.review.assertions.paragraph(1)),
    })
    fireEvent.click(locate)
    expect(manuscriptColumn().querySelector('[data-paragraph-index="1"]')).toHaveClass(
      'review-desk__paragraph--located',
    )

    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.hide }))
    expect(within(panel).queryByText(ruleLabel)).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.show }))
    expect(within(panel).getByText(ruleLabel)).toBeInTheDocument()
  })

  it('shows an unanchored assertion as unplaced without a confidence claim', async () => {
    fake.reviewAssertions = {
      ...fake.reviewAssertions,
      findings: [
        ...fake.reviewAssertions.findings,
        {
          finding_id: 'sci-fixture-3',
          rule_id: 'sample_size',
          question: 'Is the sample size reported?',
          pass_criterion: 'A sample size is reported.',
          category: 'design',
          verdict: 'unknown',
          severity: 'medium',
          paragraph_index: null,
          paragraph_number: null,
          anchor_excerpt: '',
          extraction_confidence: 0,
          detail: 'No sample size was reported.',
          evidence: [],
        },
      ],
      unknown_count: 2,
    }
    await openDesk()
    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.show }))
    const panel = screen.getByRole('region', { name: TEXT.review.assertions.title })
    const rule = within(panel).getByText(TEXT.review.assertions.rules.sample_size)
    const row = rule.closest('li')
    expect(row).not.toBeNull()
    const unplacedRow = row as HTMLElement
    fireEvent.click(
      within(unplacedRow).getByRole('button', {
        name: new RegExp(TEXT.review.assertions.rules.sample_size),
      }),
    )
    expect(within(unplacedRow).getAllByText(TEXT.review.unplaced).length).toBeGreaterThan(0)
    expect(unplacedRow).not.toHaveTextContent(TEXT.review.assertions.paragraph(1))
    expect(within(unplacedRow).getByText(TEXT.review.assertions.unplacedNote)).toBeInTheDocument()
    expect(within(unplacedRow).queryByText(TEXT.review.assertions.confidence(0))).toBeNull()
    expect(within(unplacedRow).queryByText(TEXT.review.assertions.confidence(0.92))).toBeNull()
    expect(
      within(unplacedRow).queryByRole('button', {
        name: new RegExp(TEXT.review.assertions.locate('')),
      }),
    ).toBeNull()
  })

  it('says scientific assertions are unavailable when their route does not answer', async () => {
    fake.reviewAssertions = { ...fake.reviewAssertions, project_id: 'another-project' }
    await openDesk()
    const panel = screen.getByRole('region', { name: TEXT.review.assertions.title })
    expect(within(panel).getByText(TEXT.review.assertions.unavailable)).toBeInTheDocument()
    expect(within(panel).queryByText(TEXT.review.assertions.rules.statistical_threshold)).toBeNull()
  })

  it('filters and groups assertion findings inside the tray', async () => {
    fake.reviewAssertions = {
      ...fake.reviewAssertions,
      findings: [
        ...fake.reviewAssertions.findings,
        {
          finding_id: 'sci-fixture-clear',
          rule_id: 'randomisation',
          question: 'Is randomisation described?',
          pass_criterion: 'Randomisation is described.',
          category: 'design',
          verdict: 'clear',
          severity: 'low',
          paragraph_index: 2,
          paragraph_number: 2,
          anchor_excerpt: 'The blocks were assigned at random.',
          extraction_confidence: 0.8,
          detail: 'Randomisation is described.',
          evidence: [],
        },
      ],
      clear_count: 1,
    }
    await openDesk()
    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.show }))
    const panel = screen.getByRole('region', { name: TEXT.review.assertions.title })
    const filters = within(panel).getByRole('group', { name: TEXT.review.assertions.filterLabel })
    const filterButton = (name: string): HTMLElement =>
      within(filters).getByRole('button', { name })

    expect(filterButton(TEXT.review.assertions.filterNonpass(2))).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    expect(within(panel).queryByText(TEXT.review.assertions.rules.randomisation)).toBeNull()
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.statistical_threshold),
    ).toBeInTheDocument()
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.confidence_interval),
    ).toBeInTheDocument()

    fireEvent.click(filterButton(TEXT.review.assertions.filterFlagged(1)))
    expect(filterButton(TEXT.review.assertions.filterFlagged(1))).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.statistical_threshold),
    ).toBeInTheDocument()
    expect(within(panel).queryByText(TEXT.review.assertions.rules.confidence_interval)).toBeNull()

    fireEvent.click(filterButton(TEXT.review.assertions.filterClear(1)))
    expect(within(panel).getByText(TEXT.review.assertions.rules.randomisation)).toBeInTheDocument()
    expect(
      within(panel).getAllByText(TEXT.review.assertions.verdicts.clear).length,
    ).toBeGreaterThan(0)

    fireEvent.click(filterButton(TEXT.review.assertions.filterAll(3)))
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.statistical_threshold),
    ).toBeInTheDocument()
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.confidence_interval),
    ).toBeInTheDocument()
    expect(within(panel).getByText(TEXT.review.assertions.rules.randomisation)).toBeInTheDocument()

    const flaggedGroup = within(panel)
      .getByText(TEXT.review.assertions.rules.statistical_threshold)
      .closest('details') as HTMLElement
    const flaggedSummary = flaggedGroup.querySelector('summary') as HTMLElement
    expect(flaggedGroup).toHaveAttribute('open')
    fireEvent.click(flaggedSummary)
    expect(flaggedGroup).not.toHaveAttribute('open')
    fireEvent.click(flaggedSummary)
    expect(flaggedGroup).toHaveAttribute('open')
    expect(
      within(panel).getByText(TEXT.review.assertions.rules.statistical_threshold),
    ).toBeInTheDocument()
  })

  it('says when the chosen assertion filter has no findings', async () => {
    await openDesk()
    fireEvent.click(screen.getByRole('button', { name: TEXT.review.assertions.show }))
    const panel = screen.getByRole('region', { name: TEXT.review.assertions.title })
    fireEvent.click(
      within(panel).getByRole('button', { name: TEXT.review.assertions.filterClear(0) }),
    )
    expect(within(panel).getByText(TEXT.review.assertions.emptyFilter)).toBeInTheDocument()
  })

  it('scrolls the default selection into view after mount', async () => {
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = manuscriptOf(
      Array.from({ length: 12 }, (_, at) =>
        paragraphBlock(at + 1, at + 1, `Paragraph ${String(at + 1)}`),
      ),
    )
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      opinions: [opinionAtParagraph(8, 0)],
    }
    const layout = layoutManuscript()
    try {
      await openDesk()
      await screen.findByText(/实时数据/)
      const pane = layout.pane()
      expect(pane.scrollTop).toBe(450)
      expect(activeSummary()).toContain('opinion 0')
    } finally {
      layout.restore()
    }
  })

  it('folds the decision card into focus mode and restores it with focus', async () => {
    await openDesk()
    const desk = manuscriptColumn().closest('.review-desk')
    expect(desk).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: TEXT.review.focusManuscript }))
    expect(desk).toHaveClass('review-desk--right-hidden')
    expect(screen.queryByRole('complementary', { name: TEXT.review.decision })).toBeNull()
    const readingBar = manuscriptColumn().querySelector('.review-desk__reading-bar') as HTMLElement
    expect(readingBar).not.toBeNull()
    expect(readingBar).toHaveTextContent(opinionSummary(opinionAt(0)).slice(0, 8))
    const expandButtons = screen.getAllByRole('button', { name: TEXT.review.expandDecision })
    expect(expandButtons).toHaveLength(2)
    expect(document.activeElement).toBe(expandButtons[0])

    const expandInBar = within(readingBar).getByRole('button', {
      name: TEXT.review.expandDecision,
    })
    expandInBar.focus()
    fireEvent.click(expandInBar)
    expect(desk).not.toHaveClass('review-desk--right-hidden')
    expect(verdictColumn()).toBeInTheDocument()
    expect(screen.queryByText(TEXT.review.expandDecision)).toBeNull()
    expect(document.activeElement).toBe(
      screen.getByRole('button', { name: TEXT.review.focusManuscript }),
    )

    const collapse = within(verdictColumn()).getByRole('button', {
      name: TEXT.review.collapseDecision,
    })
    collapse.focus()
    fireEvent.click(collapse)
    expect(desk).toHaveClass('review-desk--right-hidden')
    expect(document.activeElement).toBe(
      screen.getAllByRole('button', { name: TEXT.review.expandDecision })[0],
    )
  })

  it('opens the decision card in a right drawer on a narrow window and restores focus', async () => {
    const original = Object.getOwnPropertyDescriptor(window, 'matchMedia')
    Object.defineProperty(window, 'matchMedia', {
      configurable: true,
      value: (query: string) => ({
        matches: query.includes('73.75rem'),
        media: query,
        onchange: null,
        addListener: () => undefined,
        removeListener: () => undefined,
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
        dispatchEvent: () => false,
      }),
    })
    try {
      await openDesk()
      expect(screen.queryByRole('complementary', { name: TEXT.review.decision })).toBeNull()
      expect(screen.queryByRole('button', { name: TEXT.review.focusManuscript })).toBeNull()
      const trigger = screen.getByRole('button', { name: TEXT.review.processOpinion(1, 5) })
      expect(screen.queryByRole('dialog')).toBeNull()

      fireEvent.click(trigger)
      const dialog = screen.getByRole('dialog')
      expect(dialog).toHaveAttribute('aria-modal', 'true')
      const close = within(dialog).getByRole('button', { name: TEXT.review.closeDrawer })
      expect(document.activeElement).toBe(close)
      expect(within(dialog).getByRole('button', { name: TEXT.review.accept })).toBeEnabled()

      fireEvent.keyDown(dialog, { key: 'Escape' })
      expect(screen.queryByRole('dialog')).toBeNull()
      expect(document.activeElement).toBe(trigger)

      fireEvent.click(trigger)
      const backdrop = screen
        .getByRole('dialog')
        .querySelector('.review-desk__drawer-backdrop') as HTMLElement
      fireEvent.click(backdrop)
      expect(screen.queryByRole('dialog')).toBeNull()
      expect(document.activeElement).toBe(trigger)

      fireEvent.click(trigger)
      fireEvent.click(
        within(screen.getByRole('dialog')).getByRole('button', { name: TEXT.review.closeDrawer }),
      )
      expect(screen.queryByRole('dialog')).toBeNull()
      expect(document.activeElement).toBe(trigger)
    } finally {
      if (original === undefined) {
        delete (window as { matchMedia?: typeof window.matchMedia }).matchMedia
      } else {
        Object.defineProperty(window, 'matchMedia', original)
      }
    }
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

  it('names an empty round and hides the timeline and decision card', async () => {
    fake.reviewOpinions = { ...fake.reviewOpinions, opinions: [] }
    await openDesk()
    expect(screen.queryByRole('navigation', { name: TEXT.review.opinionList })).toBeNull()
    expect(screen.queryByRole('complementary', { name: TEXT.review.decision })).toBeNull()
    expect(
      within(manuscriptColumn()).getByRole('heading', { name: TEXT.review.noOpinions }),
    ).toBeInTheDocument()
  })

  it('explains a round with no opinions instead of drawing a dead verdict tray', async () => {
    fake.reviewOpinions = { ...fake.reviewOpinions, opinions: [] }
    await openDesk()
    const column = within(manuscriptColumn())
    expect(
      column.getByRole('heading', { name: TEXT.review.noOpinionsDetail.title }),
    ).toBeInTheDocument()
    expect(column.getByText(TEXT.review.noOpinionsDetail.body)).toBeInTheDocument()
    expect(column.getByRole('button', { name: TEXT.review.viewApplyResult })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.review.accept })).toBeNull()
    expect(screen.queryByText(TEXT.review.meanNoSuggestion)).toBeNull()
  })

  it('shows the PDF empty state in the manuscript and keeps assertions available', async () => {
    fake.reviewOpinions = { ...fake.reviewOpinions, opinions: [] }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      source_kind: 'pdf',
      notice: 'non_docx_no_comments',
    }
    await openDesk()
    expect(screen.getByText(TEXT.review.topline.pdfEmpty)).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: TEXT.review.opinionList })).toBeNull()
    expect(screen.queryByRole('complementary', { name: TEXT.review.decision })).toBeNull()
    expect(
      screen.getAllByRole('button', { name: TEXT.review.viewApplyResult }).length,
    ).toBeGreaterThan(0)
    expect(screen.getByRole('region', { name: TEXT.review.assertions.title })).toBeInTheDocument()
  })

  it('marks a zero-write mixed round without a placeholder confirmation note', async () => {
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      opinions: fake.reviewOpinions.opinions.map((opinion, index): WireOpinion => ({
        ...opinion,
        decision:
          index < 3
            ? {
                verdict: 'accepted',
                operator: 'agreed',
                decided_at: '2026-12-11T10:00:00+00:00',
                needs_evidence: false,
              }
            : index === 3
              ? {
                  verdict: 'rejected',
                  operator: 'agreed',
                  decided_at: '2026-12-11T10:00:00+00:00',
                  needs_evidence: false,
                }
              : {
                  verdict: 'pending',
                  operator: 'agreed',
                  decided_at: '2026-12-11T10:00:00+00:00',
                  needs_evidence: true,
                },
      })),
    }
    fake.reviewCurrentRound = { ...fake.reviewCurrentRound, applied: true, applied_count: 0 }
    await openDesk()

    expect(screen.getByText(TEXT.review.topline.zeroWriteMixed)).toBeInTheDocument()
    const column = within(verdictColumn())
    expect(column.getByText(TEXT.review.allDecided(5))).toBeInTheDocument()
    expect(column.getByText(TEXT.review.appliedZero.title)).toBeInTheDocument()
    expect(column.getByText(TEXT.review.appliedZero.body(3, 1, 1))).toBeInTheDocument()
    const placeholder = String.fromCodePoint(0x8bed, 0x4e49, 0x5f85, 0x4ea7, 0x54c1, 0x786e, 0x8ba4)
    expect(screen.queryByText(placeholder)).toBeNull()
    expect(screen.queryByRole('button', { name: new RegExp(TEXT.review.loopRun) })).toBeNull()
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

    for (const block of fixtureManuscript.blocks) {
      if (block.block_kind !== 'paragraph') {
        continue
      }
      const row = manuscriptColumn().querySelector(
        `[data-paragraph-index="${String(block.paragraph.index)}"]`,
      )
      expect(row).not.toBeNull()
      expect(row).toHaveTextContent(block.paragraph.text)
      expect(row).toHaveAttribute('data-paragraph-number', String(block.paragraph.number))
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

  it('puts the chosen opinion’s paragraph in the middle of the pane', async () => {
    const layout = layoutManuscript()
    try {
      await openDesk()
      const pane = layout.pane()

      fireEvent.click(rowAt(2))

      // Paragraph 7 is the seventh block (top 600 in a 600-tall pane), so
      // centring it leaves 350px of scroll above it: its box is 250..350,
      // whose centre is the pane's centre at 300.
      expect(pane.scrollTop).toBe(350)
      const row = manuscriptColumn().querySelector('[data-paragraph-index="7"]') as HTMLElement
      const box = row.getBoundingClientRect()
      expect((box.top + box.bottom) / 2).toBe(300)
      expect(activeSummary()).toContain(opinionSummary(opinionAt(2)))
    } finally {
      layout.restore()
    }
  })

  it('follows the reader’s eye at the middle of the pane', async () => {
    // The reader is at the top of the manuscript: the pane's middle is
    // paragraph 4 (top 300 in a 600-tall pane), and its opinion is current.
    const reader = readerScroll()
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.to(1)
      fireEvent.scroll(pane)

      expect(activeSummary()).toContain(opinionSummary(opinionAt(1)))
    } finally {
      reader.restore()
    }
  })

  it('walks forward when the paragraph under the eye carries no opinion', async () => {
    // The pane's middle is paragraph 6, which carries no opinion; the walk
    // goes forward to paragraph 7, the next visible paragraph that carries
    // one.
    const reader = readerScroll()
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.to(3)
      fireEvent.scroll(pane)

      expect(activeSummary()).toContain(opinionSummary(opinionAt(2)))
    } finally {
      reader.restore()
    }
  })

  it('follows the reading position from the end of the manuscript back to its top', async () => {
    // At the end the pane's middle is paragraph 8, and the walk reaches the
    // opinion at paragraph 9; back at the top the middle is paragraph 4,
    // whose opinion becomes current.
    const reader = readerScroll()
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.to(9)
      fireEvent.scroll(pane)
      expect(activeSummary()).toContain(opinionSummary(opinionAt(4)))

      reader.to(1)
      fireEvent.scroll(pane)

      expect(activeSummary()).toContain(opinionSummary(opinionAt(1)))
    } finally {
      reader.restore()
    }
  })

  it('clears the current opinion when no visible paragraph carries one', async () => {
    // A one-paragraph-tall pane at the last paragraph: paragraph 10 carries
    // no opinion, and nothing visible above or below it does either. The
    // desk shows no opinion rather than leaving the previous one selected.
    const reader = readerScroll({ paneHeight: 100 })
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.to(10)
      fireEvent.scroll(pane)

      expect(activeSummary()).toBeNull()
      expect(
        within(verdictColumn()).getByRole('heading', { name: TEXT.review.opinionDetailEmpty }),
      ).toBeInTheDocument()
    } finally {
      reader.restore()
    }
  })

  it('clears the current opinion when the pane shows no paragraph', async () => {
    // The reader has scrolled past the end: every paragraph's bottom edge is
    // above the pane's reading line, and there is no opinion to follow.
    const reader = readerScroll()
    try {
      await openDesk()
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      pane.scrollTop = 2000
      fireEvent.scroll(pane)

      expect(activeSummary()).toBeNull()
    } finally {
      reader.restore()
    }
  })

  it('leaves the current opinion alone when the opinion the walk reaches is filtered out', async () => {
    // The open filter hides the opinion at paragraph 4, which is at the
    // pane's middle. The walk stops at the first paragraph that carries an
    // opinion, and an opinion the filtered list does not show leaves the
    // current one alone — it does not reach past it to the one at
    // paragraph 7.
    fake.reviewReadsAnswer = true
    fake.reviewOpinions.opinions = fake.reviewOpinions.opinions.map((opinion, position) =>
      position === 2 ? { ...opinion, decision: null } : opinion,
    )
    const reader = readerScroll()
    try {
      await openDesk()
      await screen.findByText(/实时数据/)
      fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(3) }))

      reader.to(1)
      fireEvent.scroll(manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement)

      const active = opinionList().querySelector('[aria-current="true"]')
      expect(active).toHaveTextContent(opinionSummary(opinionAt(0)))
      expect(active).not.toHaveTextContent(opinionSummary(opinionAt(2)))
    } finally {
      reader.restore()
    }
  })

  it('follows the reading position, not a paragraph peeking over the top edge', async () => {
    // The reader has scrolled 150px: paragraph 2 peeks over the top edge
    // (its bottom is at 50), while the pane's middle is paragraph 5 and the
    // nearest visible opinion below it is paragraph 7. The old top-edge rule
    // selected the peeking paragraph's opinion; the desk must follow the
    // reading position instead.
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = manuscriptOf(
      Array.from({ length: 12 }, (_, at) =>
        paragraphBlock(at + 1, at + 1, `Paragraph ${String(at + 1)}`),
      ),
    )
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      opinions: [opinionAtParagraph(2, 0), opinionAtParagraph(7, 1)],
    }
    const reader = readerScroll()
    try {
      await openDesk()
      await screen.findByText(/实时数据/)
      const pane = manuscriptColumn().querySelector('.review-desk__pane') as HTMLElement

      reader.toOffset(150)
      fireEvent.scroll(pane)

      expect(activeSummary()).toContain('opinion 1')
      expect(activeSummary()).not.toContain('opinion 0')
    } finally {
      reader.restore()
    }
  })

  it('keeps an explicitly chosen opinion after the scroll it caused lands', async () => {
    // Clicking the opinion at paragraph 8 centres it and pins it. The DOM
    // scroll event that follows is the desk's own move, not the reader's
    // eye, so it must not re-derive the active opinion from the viewport and
    // overwrite the choice with the opinion near the top.
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = manuscriptOf(
      Array.from({ length: 12 }, (_, at) =>
        paragraphBlock(at + 1, at + 1, `Paragraph ${String(at + 1)}`),
      ),
    )
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      opinions: [opinionAtParagraph(3, 0), opinionAtParagraph(8, 1)],
    }
    const layout = layoutManuscript()
    try {
      await openDesk()
      await screen.findByText(/实时数据/)
      const pane = layout.pane()

      fireEvent.click(rowWithSummary('opinion 1'))
      expect(activeSummary()).toContain('opinion 1')
      expect(pane.scrollTop).toBe(450)

      fireEvent.scroll(pane)

      expect(activeSummary()).toContain('opinion 1')
      expect(activeSummary()).not.toContain('opinion 0')
      expect(manuscriptColumn().querySelector('.review-desk__paragraph--active')).toHaveAttribute(
        'data-paragraph-index',
        '8',
      )
    } finally {
      layout.restore()
    }
  })

  it('draws a table as a table, marks its caption, and numbers the visible blocks continuously', async () => {
    // Canonical paragraphs: 1 (heading), 2 (caption), 3..6 (table cells),
    // 7 (blank, omitted), 8 (body). Visible blocks are numbered 1..4: the
    // table is one block, the blank paragraph takes no number, and an
    // opinion anchored inside the table or after the blank shows the visible
    // number of the block it belongs to.
    fake.reviewReadsAnswer = true
    fake.reviewManuscript = manuscriptOf([
      paragraphBlock(1, 1, 'Introduction', { heading_level: 1 }),
      paragraphBlock(2, 2, '表1 餐厨沼渣的初始理化性质', { caption: true }),
      {
        block_kind: 'table',
        table: {
          index: 3,
          number: 3,
          paragraphs: [3, 4, 5, 6],
          rows: [
            {
              cells: [
                { text: '指标', paragraphs: [3] },
                { text: '检测值', paragraphs: [4] },
              ],
            },
            {
              cells: [
                { text: '全氮 (TN)', paragraphs: [5] },
                { text: '4.87%', paragraphs: [6] },
              ],
            },
          ],
        },
      },
      paragraphBlock(8, 4, 'After the table.'),
    ])
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      opinions: [
        {
          ...opinionAtParagraph(5, 0),
          anchor_text: '全氮',
          anchor_start: 0,
          anchor_end: 2,
          comment_text: '表格里的全氮',
        },
        {
          ...opinionAtParagraph(8, 1),
          anchor_text: 'After',
          anchor_start: 0,
          anchor_end: 5,
          comment_text: '表格之后的正文',
        },
      ],
    }
    await openDesk()
    await screen.findByText(/实时数据/)

    const column = manuscriptColumn()
    const table = column.querySelector('table.review-desk__table')
    expect(table).not.toBeNull()
    expect(table?.querySelectorAll('tr')).toHaveLength(2)
    expect(table?.querySelectorAll('td')).toHaveLength(4)
    expect([...(table?.querySelectorAll('td') ?? [])].map((cell) => cell.textContent)).toEqual([
      '指标',
      '检测值',
      '全氮 (TN)',
      '4.87%',
    ])
    // The cells are not numbered paragraphs of their own.
    expect(column.querySelectorAll('[data-paragraph-index="4"]')).toHaveLength(0)
    expect(column.querySelectorAll('[data-paragraph-index="5"]')).toHaveLength(0)
    const tableBlock = column.querySelector('.review-desk__table-block')
    expect(tableBlock).toHaveAttribute('data-paragraph-index', '3')
    expect(tableBlock).toHaveAttribute('data-paragraph-number', '3')
    // The caption is drawn as a caption, and the paragraph after the blank
    // paragraph carries the continuous number 4.
    expect(column.querySelector('[data-paragraph-index="2"]')).toHaveClass(
      'review-desk__paragraph--caption',
    )
    expect(column.querySelector('[data-paragraph-index="8"]')).toHaveAttribute(
      'data-paragraph-number',
      '4',
    )
    // The first opinion is anchored inside the table: its place is the
    // table block's number, the table block is active, and the anchored
    // text in the cell is marked.
    const list = within(opinionList())
    expect(list.getByText('¶3')).toBeInTheDocument()
    expect(tableBlock).toHaveClass('review-desk__table-block--active')
    expect(tableBlock?.querySelector('mark.review-desk__anchor')?.textContent).toBe('全氮')
    expect(within(verdictColumn()).getByText(TEXT.review.anchorLocated(3))).toBeInTheDocument()
    // The second opinion is anchored after the omitted blank paragraph: its
    // place is the visible number 4, not the canonical index 8.
    expect(list.getByText('¶4')).toBeInTheDocument()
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

  it('draws only the legend marks the rewrite actually uses', async () => {
    fake.reviewReadsAnswer = true
    const first = fake.reviewOpinions.opinions[0]
    if (first === undefined || first.suggestion === null) {
      throw new Error('the sample round’s first opinion carries a suggestion')
    }
    first.suggestion.old_text = 'alpha beta'
    first.suggestion.new_text = 'alpha beta gamma'
    await openDesk()
    let column = within(verdictColumn())
    expect(column.getByText(TEXT.review.legendAdded)).toBeInTheDocument()
    expect(column.queryByText(TEXT.review.legendRemoved)).toBeNull()
    cleanup()

    first.suggestion.old_text = 'alpha beta'
    first.suggestion.new_text = 'alpha'
    await openDesk()
    column = within(verdictColumn())
    expect(column.getByText(TEXT.review.legendRemoved)).toBeInTheDocument()
    expect(column.queryByText(TEXT.review.legendAdded)).toBeNull()
    cleanup()

    first.suggestion.old_text = 'alpha'
    first.suggestion.new_text = 'alpha'
    await openDesk()
    column = within(verdictColumn())
    expect(column.queryByText(TEXT.review.legendRemoved)).toBeNull()
    expect(column.queryByText(TEXT.review.legendAdded)).toBeNull()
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

  it('keeps the current opinion when the open filter still shows it', async () => {
    await openDesk()
    fireEvent.click(rowAt(3))
    expect(activeSummary()).toContain(opinionSummary(opinionAt(3)))

    fireEvent.click(within(opinionList()).getByRole('button', { name: TEXT.review.openCount(2) }))

    expect(activeSummary()).toContain(opinionSummary(opinionAt(3)))
    expect(opinionList().querySelector('[aria-current="true"]')).toBe(rowAt(3))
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
    const accept = column.getByRole('button', { name: TEXT.review.accept })
    const partly = column.getByRole('button', { name: TEXT.review.partly })
    const note = column.getByText(TEXT.review.meanNoSuggestion)
    expect(accept).toBeDisabled()
    expect(partly).toBeDisabled()
    expect(accept).toHaveAttribute('aria-describedby', note.id)
    expect(partly).toHaveAttribute('aria-describedby', note.id)
    expect(column.getByRole('button', { name: TEXT.review.reject })).toBeEnabled()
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
    // The opinion id is visible text too, not only an aria-label.
    expect(rows[0]).toHaveTextContent(
      TEXT.review.opinion('fb-0193f0a1-0000-7000-8000-00000000c101'),
    )
    expect(rows[1]).toHaveTextContent(
      TEXT.review.opinion('fb-0193f0a1-0000-7000-8000-00000000c102'),
    )
    expect(rows[0]?.querySelector('.review-desk__run-request-opinion')).not.toBeNull()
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

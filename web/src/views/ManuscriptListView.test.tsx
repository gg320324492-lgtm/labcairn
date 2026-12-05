import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import type { ReviewOpinion, Task } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { navigate } from '../app/router'
import { TEXT } from '../app/strings'
import { FakeApi, FAKE_TOKEN } from '../test/fakeApi'
import { fixtureOpinions } from './reviewFixture'

/**
 * 你的文稿, tested against a fake of the local API at the network
 * boundary and through the frame that reads the round.
 *
 * **What is checked here is where the numbers come from.** The card counts
 * the round the review screen reads — the opinions and the verdicts that
 * stand for them — so a decision recorded on the review screen moves the
 * count here, and the comment the card shows is the next opinion in that
 * same list that nobody has decided. A row for a manuscript the service is
 * not bound to carries what the task list said and nothing more.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

/** The open manuscript's card. */
function theCard(): HTMLElement {
  return screen.getByRole('article')
}

/** The rows of the other manuscripts, by the region they are drawn in. */
function theRows(): HTMLElement {
  return within(screen.getByRole('region', { name: TEXT.manuscripts.title })).getByRole('list')
}

/** The row of another manuscript, by its name. */
function theRow(title: string): HTMLElement {
  const row = within(theRows()).getByText(title).closest('li')
  if (row === null) {
    throw new Error(`the list draws no row for ${title}`)
  }
  return row
}

/** The sample round's opinion at a position, asserted present. */
function opinionAt(position: number): ReviewOpinion {
  const opinion = fixtureOpinions.opinions[position]
  if (opinion === undefined) {
    throw new Error(`the sample round holds no opinion at position ${position}`)
  }
  return opinion as ReviewOpinion
}

/** The fake with a second manuscript in the store and a state for it. */
const OTHER_TASK_ID = '0193f0a1-0000-7000-8000-000000002'

function withSecondManuscript(): void {
  const other: Task = {
    ...fake.state.task.task,
    task_id: OTHER_TASK_ID,
    title: 'The second manuscript',
    goal: {
      objective: 'Check the second observation.',
      success_criterion: 'An answer that names its records.',
    },
    updated_at: '2026-10-21T09:05:00+00:00',
  }
  fake.state.tasks = [...fake.state.tasks, other]
  fake.taskStates.set(OTHER_TASK_ID, { ...fake.state.task, task: other })
}

describe('the open manuscript', () => {
  it('is the one the top bar names, with the round’s own counts', async () => {
    render(<App />)

    expect(await screen.findByRole('heading', { name: TEXT.manuscripts.title })).toBeInTheDocument()
    const card = theCard()
    expect(
      within(card).getByRole('heading', { name: 'What the sediment record says about the winter' }),
    ).toBeInTheDocument()
    expect(card).toHaveTextContent(TEXT.manuscripts.opinions(5))
    expect(card).toHaveTextContent(TEXT.manuscripts.lastChanged('2026-10-20'))
    // Five opinions, two of them waiting: the sample round's own standing.
    expect(within(card).getByText(TEXT.manuscripts.remaining(2))).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.manuscripts.pending(2) })).toBeInTheDocument()
  })

  it('shows the advisor’s next undecided comment in the advisor’s own words', async () => {
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.manuscripts.title })

    const card = theCard()
    expect(within(card).getByText(TEXT.manuscripts.nextComment)).toBeInTheDocument()
    expect(within(card).getByText(opinionAt(0).comment_text)).toBeInTheDocument()
  })

  it('moves with the decisions the review screen records', async () => {
    fake.reviewReadsAnswer = true
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: TEXT.manuscripts.continue }))

    const desk = await screen.findByRole('region', { name: TEXT.review.label })
    fireEvent.click(within(desk).getByRole('button', { name: TEXT.review.accept }))
    await waitFor(() => {
      expect(fake.reviewDecisions).toBe(1)
    })

    navigate('manuscripts')

    // The count and the comment are the same list the review screen reads,
    // after the service's answer.
    expect(
      await screen.findByRole('button', { name: TEXT.manuscripts.pending(1) }),
    ).toBeInTheDocument()
    expect(within(theCard()).getByText(opinionAt(3).comment_text)).toBeInTheDocument()
  })

  it('draws no count of zero, and offers the way on when everything is decided', async () => {
    fake.reviewReadsAnswer = true
    fake.reviewOpinions.opinions = fake.reviewOpinions.opinions.map((opinion) =>
      opinion.decision === null
        ? {
            ...opinion,
            decision: {
              verdict: 'rejected',
              needs_evidence: false,
              operator: 'user',
              decided_at: '2026-12-06T09:00:00+00:00',
            },
          }
        : opinion,
    )
    render(<App />)

    const card = theCard()
    expect(await within(card).findByText(TEXT.manuscripts.allDecided(5))).toBeInTheDocument()
    expect(within(card).getByText(TEXT.manuscripts.allHandled)).toBeInTheDocument()
    // A row that asks a reader to look at nothing is noise, so it is not
    // drawn.
    expect(screen.queryByRole('button', { name: /条意见待处理/ })).toBeNull()

    fireEvent.click(within(card).getByRole('button', { name: TEXT.manuscripts.applyAndExport }))

    expect(await screen.findByRole('heading', { name: 'Delivery centre' })).toBeInTheDocument()
  })

  it('says a task failed in the service’s own words', async () => {
    fake.state.plan = {
      ...fake.state.plan,
      steps: [
        ...fake.state.plan.steps,
        {
          stage: 'propose',
          status: 'failed',
          blocked_reason: 'the provider refused every request.',
        },
      ],
    }
    render(<App />)

    const card = theCard()
    expect(await within(card).findByText(TEXT.manuscripts.failedSuggest)).toBeInTheDocument()
    expect(within(card).getByText('the provider refused every request.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.manuscripts.failed(1) })).toBeInTheDocument()
    // A failed task is not asked to go on as if nothing happened: its one
    // action is the way to the reason.
    expect(within(card).queryByRole('button', { name: TEXT.manuscripts.continue })).toBeNull()
    expect(
      within(card).getByRole('button', { name: TEXT.manuscripts.seeReason }),
    ).toBeInTheDocument()
  })

  it('opens the review screen from the count that needs attention', async () => {
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: TEXT.manuscripts.pending(2) }))

    expect(await screen.findByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
  })
})

describe('the other manuscripts', () => {
  it('are rows, which say what the task list said and nothing more', async () => {
    withSecondManuscript()
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.manuscripts.title })

    const row = theRow('The second manuscript')
    expect(within(row).getByText(TEXT.manuscripts.lastChanged('2026-10-21'))).toBeInTheDocument()
    // The service names no opinions for a manuscript it is not bound to, so
    // the row claims no count and no standing.
    expect(row).not.toHaveTextContent(TEXT.manuscripts.opinions(5))
    expect(row).not.toHaveTextContent(TEXT.manuscripts.remaining(2))
  })

  it('become the card when one is opened, by asking the service to bind itself', async () => {
    withSecondManuscript()
    render(<App />)

    fireEvent.click(
      within(await screen.findByRole('region', { name: TEXT.manuscripts.title })).getByRole(
        'button',
        { name: TEXT.manuscripts.open },
      ),
    )

    expect(
      await within(theCard()).findByRole('heading', { name: 'The second manuscript' }),
    ).toBeInTheDocument()
    expect(fake.state.health.task_id).toBe(OTHER_TASK_ID)
    const post = fake.requests.find(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === '/task/select',
    )
    expect(post?.body).toBe(JSON.stringify({ task_id: OTHER_TASK_ID }))
    expect(post?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
    // The opened manuscript has left the rows.
    expect(
      screen.queryByText('The second manuscript', { selector: '.manuscripts__row-name' }),
    ).toBeNull()
  })

  it('are said to be none when the workspace holds one manuscript', async () => {
    render(<App />)

    expect(await screen.findByText(TEXT.manuscripts.noneOthers)).toBeInTheDocument()
  })
})

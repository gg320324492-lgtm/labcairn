import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { TEXT } from '../app/strings'
import { useReviewRound } from '../app/useReviewRound'
import { DeliveryCenterView } from './DeliveryCenterView'
import { ReviewDeskView } from './ReviewDeskView'
import { fixturePreview } from './deliveryFixture'
import { fixtureManuscript, fixtureOpinions } from './reviewFixture'

/**
 * The workbench reads its round from the service.
 *
 * **The round used to be the fixture's, and the fixture said so.** The desk
 * and the delivery centre each took their project and version from a sample
 * fixture, so every condition the workbench was supposed to hold — the
 * opinions of the pilot paper, the preview before applying, the four
 * deliverables in one delivery centre — was exercised against a sample
 * round and never against the paper itself.
 *
 * **So the witness watches the question, not the answer.** The fake names a
 * round that is deliberately *not* the fixture's, and the assertion is on
 * the address the workbench asked with. A desk that drew the sample's
 * opinions under the service's round would be drawing a sample round and
 * calling it the workspace's — and that is the failure this file exists to
 * catch.
 *
 * **And the reader is told which round they are looking at**, because a
 * workbench that cannot say which round it is showing cannot be believed
 * about the pilot paper.
 */

/** The round the fake service names — deliberately not the fixture's. */
const SERVICE_PROJECT_ID = 'proj-pilot-2026'
const SERVICE_VERSION_ID = 'ver-pilot-07'

/** The paths the workbench asked for, in order. */
let asked: string[] = []

/** The bodies the workbench posted, beside the path it posted them to. */
let posted: { readonly path: string; readonly body: unknown }[] = []

/** Whether the fake service answers the rounds route at all. */
let roundsAnswer = true

/** Whether the rounds route fails outright (503) rather than answering. */
let roundsFail = false

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

beforeEach(() => {
  asked = []
  posted = []
  roundsAnswer = true
  roundsFail = false
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      await Promise.resolve()
      const url = (
        typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
      ).replace(/^\/api/, '')
      asked.push(url)
      if (typeof init?.body === 'string') {
        posted.push({ path: url, body: JSON.parse(init.body) })
      }
      if (url === '/review/rounds') {
        if (roundsFail) {
          return jsonResponse(503, {
            reason: 'service_unavailable',
            message: 'the round list did not answer',
          })
        }
        if (!roundsAnswer) {
          // An empty list is the workspace saying it holds no round.
          return jsonResponse(200, [])
        }
        return jsonResponse(200, [
          {
            project_id: SERVICE_PROJECT_ID,
            version_id: SERVICE_VERSION_ID,
            created_at: '2026-11-25T09:00:00+00:00',
          },
        ])
      }
      if (url === '/session') {
        // The session read the POST boundary asks for before a change.
        return jsonResponse(200, { token: 'test-token', path: '/tmp/token' })
      }
      if (url.startsWith('/review/opinions')) {
        return jsonResponse(200, fixtureOpinions)
      }
      if (url.startsWith('/review/manuscript')) {
        return jsonResponse(200, fixtureManuscript)
      }
      if (url.startsWith('/review/preview')) {
        return jsonResponse(200, {
          ...fixturePreview,
          project_id: SERVICE_PROJECT_ID,
          input_version_id: SERVICE_VERSION_ID,
        })
      }
      return jsonResponse(404, { reason: 'not_found', message: 'no such route' })
    }),
  )
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The desk under the frame: the frame reads the round, and hands it in. */
function Desk(): JSX.Element {
  return <ReviewDeskView round={useReviewRound()} />
}

/** The apply screen under the frame: the frame reads the round, and hands it in. */
function Centre(): JSX.Element {
  return (
    <DeliveryCenterView
      round={useReviewRound()}
      onOpenReview={() => {
        /* the tests here do not leave the screen */
      }}
    />
  )
}

describe('the round the workbench addresses', () => {
  it('asks the desk for the opinions of the round the service named', async () => {
    render(<Desk />)
    await waitFor(() => {
      expect(asked.some((path) => path.startsWith('/review/opinions'))).toBe(true)
    })
    const opinionsRead = asked.find((path) => path.startsWith('/review/opinions'))
    expect(opinionsRead).toContain(`project_id=${SERVICE_PROJECT_ID}`)
    expect(opinionsRead).toContain(`version_id=${SERVICE_VERSION_ID}`)
  })

  it('tells the reader which round the desk is looking at', async () => {
    render(<Desk />)
    const note = await screen.findByText(/实时数据/)
    expect(note.textContent).toContain(SERVICE_PROJECT_ID)
    expect(note.textContent).toContain(SERVICE_VERSION_ID)
  })

  it('addresses the delivery centre at the round the service named', async () => {
    render(<Centre />)
    await waitFor(() => {
      expect(posted.some((entry) => entry.path.startsWith('/review/preview'))).toBe(true)
    })
    const preview = posted.find((entry) => entry.path.startsWith('/review/preview'))
    expect(preview?.body).toMatchObject({
      project_id: SERVICE_PROJECT_ID,
      input_version_id: SERVICE_VERSION_ID,
    })
  })

  it('tells the reader which round the delivery centre is looking at', async () => {
    render(<Centre />)
    // The strip's bold lead is its own text node, so the note is found by its
    // role and the sentence is read whole.
    const note = await screen.findByRole('note', { name: TEXT.apply.label })
    expect(note.textContent).toContain(SERVICE_PROJECT_ID)
    expect(note.textContent).toContain(SERVICE_VERSION_ID)
  })
})

describe('the round while it is still being read', () => {
  it('draws a reading state and never the sample round', async () => {
    // Red when the screen starts on the fixture round: content a reader was
    // looking at flashes back to the sample before the read lands.
    render(<Desk />)
    expect(screen.getByText(TEXT.review.readPending.body)).toBeInTheDocument()
    expect(screen.queryByText(/取自样例轮次/)).toBeNull()
    expect(document.body).not.toHaveTextContent(fixtureOpinions.project_id)
    // Let the read land so the test ends with the desk settled.
    await screen.findByRole('navigation', { name: TEXT.review.opinionList })
  })
})

describe('the workspace holds no round', () => {
  beforeEach(() => {
    roundsAnswer = false
  })

  it('draws an empty state on the desk, and no sample round', async () => {
    // Red when an empty workspace is dressed in the fixture round: the
    // reader would see sample opinions and a sample project name.
    render(<Desk />)
    expect(
      await screen.findByRole('heading', { name: TEXT.review.readEmpty.title }),
    ).toBeInTheDocument()
    expect(screen.queryByText(/取自样例轮次/)).toBeNull()
    expect(document.body).not.toHaveTextContent(fixtureOpinions.project_id)
  })

  it('draws the same empty state at the delivery centre, and no sample round', async () => {
    render(<Centre />)
    expect(
      await screen.findByRole('heading', { name: TEXT.review.readEmpty.title }),
    ).toBeInTheDocument()
    expect(screen.queryByText(/取自样例轮次/)).toBeNull()
    expect(document.body).not.toHaveTextContent(fixtureOpinions.project_id)
  })
})

describe('the round the service failed to answer for', () => {
  beforeEach(() => {
    roundsFail = true
  })

  it('draws a failure with a retry on the review desk, not the sample', async () => {
    // Red when a failed read is drawn as the sample round: the reader would
    // see the sample opinions under a real workspace, and the retry would
    // be absent.
    render(<Desk />)
    expect(
      await screen.findByRole('heading', { name: TEXT.review.readFailed.title }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.review.readFailed.retry })).toBeInTheDocument()
    expect(screen.queryByText(/^样例数据：/)).toBeNull()
  })

  it('draws a failure with a retry at the delivery centre, not the sample', async () => {
    render(<Centre />)
    expect(
      await screen.findByRole('heading', { name: TEXT.review.readFailed.title }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.review.readFailed.retry })).toBeInTheDocument()
    expect(screen.queryByText(/^样例数据：/)).toBeNull()
  })

  it('reads the round again when the retry is pressed, and draws the service’s answer', async () => {
    // Red when the retry button is drawn but does nothing: the reader would
    // be stuck on the failure after the service came back.
    render(<Desk />)
    await screen.findByRole('heading', { name: TEXT.review.readFailed.title })
    roundsFail = false
    fireEvent.click(screen.getByRole('button', { name: TEXT.review.readFailed.retry }))

    expect(await screen.findByText(/实时数据/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: TEXT.review.readFailed.title })).toBeNull()
  })
})

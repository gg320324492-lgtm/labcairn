import type { JSX } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'
import { useReviewRound } from './useReviewRound'

/**
 * The round the frame reads, tested against a fake of the local API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so the client, the paths and the session
 * scheme are the real thing.** What is checked is the hook's own property:
 * what it holds is the service's answer, and when the service changes its
 * mind a read again shows the new answer rather than the old one.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The hook's answer, drawn as text. */
function RoundProbe(): JSX.Element {
  const round = useReviewRound()
  return (
    <div>
      <output data-testid="round">
        {round.failed || round.round === null
          ? 'none'
          : `${round.round.projectId} / ${round.round.versionId}`}
      </output>
      <output data-testid="source">
        {round.failed
          ? 'failed'
          : round.landed
            ? round.round === null
              ? 'empty'
              : 'service'
            : 'unread'}
      </output>
      <output data-testid="opinions">{round.opinions.opinions.length}</output>
      <output data-testid="paragraphs">{round.manuscript.paragraphs.length}</output>
      <button
        type="button"
        onClick={() => {
          round.readAgain()
        }}
      >
        read again
      </button>
    </div>
  )
}

describe('the round the frame reads', () => {
  it('is the one the service names, with the service’s own opinions', async () => {
    fake.reviewReadsAnswer = true
    fake.reviewRounds = [
      {
        project_id: 'proj-pilot',
        version_id: 'ver-07',
        created_at: '2026-12-01T08:00:00+00:00',
        skill_id: null,
      },
    ]
    fake.reviewOpinions = { ...fake.reviewOpinions, project_id: 'proj-pilot', version_id: 'ver-07' }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      project_id: 'proj-pilot',
      version_id: 'ver-07',
    }
    render(<RoundProbe />)

    expect(await screen.findByText('proj-pilot / ver-07')).toBeInTheDocument()
    expect(screen.getByTestId('source')).toHaveTextContent('service')
    expect(screen.getByTestId('opinions')).toHaveTextContent('5')
    expect(screen.getByTestId('paragraphs')).toHaveTextContent('10')
  })

  it('names no round and holds no sample when the workspace holds no round', async () => {
    // Red when the fixture round stands in for an empty answer: a real
    // workspace would be shown sample opinions and a sample project.
    render(<RoundProbe />)

    await waitFor(() => {
      expect(screen.getByTestId('source')).toHaveTextContent('empty')
    })
    expect(screen.getByTestId('round')).toHaveTextContent('none')
    expect(screen.getByTestId('opinions')).toHaveTextContent('0')
    expect(screen.getByTestId('paragraphs')).toHaveTextContent('0')
  })

  it('reports a failed read as a failure, not the sample, and reads again on retry', async () => {
    // Red when a failed read is drawn as the sample round: the whole page
    // would look like real content while the service never answered. The
    // retry asks again and shows the service's answer once it lands.
    fake.reviewReadsFail = true
    render(<RoundProbe />)

    await waitFor(() => {
      expect(screen.getByTestId('source')).toHaveTextContent('failed')
    })
    expect(screen.getByTestId('round')).toHaveTextContent('none')

    fake.reviewReadsFail = false
    fake.reviewReadsAnswer = true
    screen.getByRole('button', { name: 'read again' }).click()

    expect(await screen.findByText('proj-lc-p4-cap / ver-baseline-04')).toBeInTheDocument()
    expect(screen.getByTestId('source')).toHaveTextContent('service')
  })

  it('shows what the service says when the service changes its mind', async () => {
    fake.reviewReadsAnswer = true
    render(<RoundProbe />)
    await screen.findByText('proj-lc-p4-cap / ver-baseline-04')

    fake.reviewRounds = [
      {
        project_id: 'proj-second',
        version_id: 'ver-09',
        created_at: '2026-12-02T08:00:00+00:00',
        skill_id: null,
      },
    ]
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      project_id: 'proj-second',
      version_id: 'ver-09',
      opinions: fake.reviewOpinions.opinions.slice(0, 2),
    }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      project_id: 'proj-second',
      version_id: 'ver-09',
    }
    screen.getByRole('button', { name: 'read again' }).click()

    expect(await screen.findByText('proj-second / ver-09')).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByTestId('opinions')).toHaveTextContent('2')
    })
  })
})

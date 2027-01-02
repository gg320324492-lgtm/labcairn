import type { JSX } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { FakeApi, TASK_ID } from '../test/fakeApi'
import type { WorkbenchRound } from '../views/rounds'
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
function RoundProbe({
  entered = null,
  taskId = null,
  newest = true,
}: {
  readonly entered?: WorkbenchRound | null
  readonly taskId?: string | null
  readonly newest?: boolean
} = {}): JSX.Element {
  const round = useReviewRound(entered, { taskId, newest })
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
      <output data-testid="paragraphs">{round.manuscript.blocks.length}</output>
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

  it('ignores an entered round that belongs to another task', async () => {
    fake.reviewReadsAnswer = true
    const other = '0193f0a1-0000-7000-8000-00000000f001'
    render(
      <RoundProbe
        entered={{
          projectId: 'proj-lc-p4-cap',
          versionId: 'ver-baseline-04',
          createdAt: '2026-11-23T08:00:00+00:00',
          taskId: other,
        }}
        taskId={TASK_ID}
        newest={false}
      />,
    )

    await waitFor(() => {
      expect(screen.getByTestId('source')).toHaveTextContent('empty')
    })
    expect(screen.getByTestId('round')).toHaveTextContent('none')
  })

  it('reads the newest round only when it belongs to the task', async () => {
    fake.reviewReadsAnswer = true
    const other = '0193f0a1-0000-7000-8000-00000000f001'
    fake.reviewRounds = [
      {
        project_id: 'proj-second-paper',
        version_id: 'ver-second-02',
        created_at: '2026-12-02T08:00:00+00:00',
        skill_id: null,
        task_id: other,
      },
      {
        project_id: 'proj-lc-p4-cap',
        version_id: 'ver-baseline-04',
        created_at: '2026-12-01T08:00:00+00:00',
        skill_id: null,
        task_id: TASK_ID,
      },
    ]
    render(<RoundProbe taskId={TASK_ID} />)

    expect(await screen.findByText('proj-lc-p4-cap / ver-baseline-04')).toBeInTheDocument()
  })

  it('refuses a legacy entered round the service binds to another task', async () => {
    fake.reviewReadsAnswer = true
    const other = '0193f0a1-0000-7000-8000-00000000f001'
    fake.reviewCurrentRound = { ...fake.reviewCurrentRound, task_id: other }
    render(
      <RoundProbe
        entered={{
          projectId: 'proj-lc-p4-cap',
          versionId: 'ver-baseline-04',
          createdAt: '2026-11-23T08:00:00+00:00',
        }}
        taskId={TASK_ID}
      />,
    )

    await waitFor(() => {
      expect(screen.getByTestId('source')).toHaveTextContent('empty')
    })
    expect(screen.getByTestId('round')).toHaveTextContent('none')
  })

  it('accepts a legacy entered round the service binds to this task', async () => {
    fake.reviewReadsAnswer = true
    render(
      <RoundProbe
        entered={{
          projectId: 'proj-lc-p4-cap',
          versionId: 'ver-baseline-04',
          createdAt: '2026-11-23T08:00:00+00:00',
        }}
        taskId={TASK_ID}
      />,
    )

    expect(await screen.findByText('proj-lc-p4-cap / ver-baseline-04')).toBeInTheDocument()
    expect(screen.getByTestId('source')).toHaveTextContent('service')
  })

  it('clears the previous round while a newly entered round is being read', async () => {
    fake.reviewReadsAnswer = true
    const original = fake.fetch
    let release: (() => void) | null = null
    let holdOpinions = false
    vi.stubGlobal('fetch', async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
      if (holdOpinions && url.includes('/review/opinions')) {
        await new Promise<void>((resolve) => {
          release = resolve
        })
      }
      return original(input, init)
    })
    const first = {
      projectId: 'proj-lc-p4-cap',
      versionId: 'ver-baseline-04',
      createdAt: '2026-12-01T08:00:00+00:00',
      taskId: TASK_ID,
    }
    const second = {
      projectId: 'proj-second',
      versionId: 'ver-09',
      createdAt: '2026-12-02T08:00:00+00:00',
      taskId: TASK_ID,
    }
    const { rerender } = render(<RoundProbe entered={first} taskId={TASK_ID} newest={false} />)
    expect(await screen.findByText('proj-lc-p4-cap / ver-baseline-04')).toBeInTheDocument()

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
    fake.reviewCurrentRound = {
      ...fake.reviewCurrentRound,
      project_id: 'proj-second',
      version_id: 'ver-09',
    }
    holdOpinions = true
    rerender(<RoundProbe entered={second} taskId={TASK_ID} newest={false} />)
    await waitFor(() => {
      expect(release).not.toBeNull()
    })
    expect(screen.getByTestId('source')).toHaveTextContent('unread')
    expect(screen.getByTestId('round')).toHaveTextContent('none')
    expect(screen.getByTestId('opinions')).toHaveTextContent('0')
    expect(screen.getByTestId('paragraphs')).toHaveTextContent('0')

    const resume = release as (() => void) | null
    resume?.()
    expect(await screen.findByText('proj-second / ver-09')).toBeInTheDocument()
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

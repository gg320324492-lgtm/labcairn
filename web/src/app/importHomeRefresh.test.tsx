import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi, urlOf } from '../test/fakeApi'
import { TEXT } from './strings'

/**
 * The home after a successful import.
 *
 * **The import is an explicit action, so its answer re-reads the cards.**
 * The workbench's read cycle is what invalidates the provider's held papers
 * and workspaces; without joining it, the provider kept the empty list it
 * read before the upload and the home drew its empty state until a reload.
 */

let fake: FakeApi

function contextReadsFor(name: string): number {
  return fake.requests.filter((request) => {
    const path = request.url.replace(/^\/api/, '')
    return (
      request.method === 'GET' &&
      path.startsWith('/imports/context?') &&
      new URLSearchParams(path.split('?')[1] ?? '').get('filename') === name
    )
  }).length
}

beforeEach(() => {
  window.history.replaceState(null, '', '#/')
  fake = new FakeApi()
  fake.state.projectCards = []
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

describe('a successful import', () => {
  it('re-reads the cards and draws the new project on the home without a reload', async () => {
    const realFetch = fake.fetch
    vi.stubGlobal(
      'fetch',
      async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const response = await realFetch(input, init)
        const path = urlOf(input).replace(/^\/api/, '')
        if (init?.method === 'POST' && path === '/imports' && response.status === 201) {
          const job = (await response.clone().json()) as {
            project_id: string
            version_id: string
            project_name: string
          }
          const title = 'Newly imported synthetic paper'
          fake.state.projectCards = [
            {
              kind: 'paper',
              project_id: job.project_id,
              workspace_id: 'default',
              subject_pseudonym: job.project_name,
              consent_ref: null,
              created_at: '2026-12-30T00:00:00Z',
              title,
              title_source: 'content_first_paragraph',
              latest_round: {
                project_id: job.project_id,
                version_id: job.version_id,
                created_at: '2026-12-30T00:00:00+00:00',
                skill_id: null,
              },
              latest_round_applied: false,
              source_unreadable: false,
              opinion_count: 1,
              undecided_count: 1,
            },
            ...fake.state.projectCards,
          ]
        }
        return response
      },
    )

    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: TEXT.home.importFirst }))
    const input = await screen.findByLabelText(TEXT.import.choose)
    fireEvent.change(input, {
      target: {
        files: [
          new File(['# Synthetic\n\nParagraph one.\n'], 'new-paper.md', { type: 'text/markdown' }),
        ],
      },
    })
    await waitFor(() => {
      expect(contextReadsFor('new-paper.md')).toBe(1)
    })
    await waitFor(() => {
      expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
    })
    const nameInput = await screen.findByLabelText(TEXT.import.projectNameLabel)
    fireEvent.change(nameInput, { target: { value: 'Newly imported synthetic paper' } })
    await waitFor(() => {
      expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
    })

    const cardsBefore = fake.requestsTo('/projects/cards').length
    const workspacesBefore = fake.requestsTo('/workspaces').length
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      await screen.findByText(TEXT.import.jobSucceeded('Newly imported synthetic paper')),
    ).toBeInTheDocument()

    await waitFor(() => {
      expect(fake.requestsTo('/projects/cards').length).toBe(cardsBefore + 1)
      expect(fake.requestsTo('/workspaces').length).toBe(workspacesBefore + 1)
    })

    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.home }))
    expect(
      await screen.findByRole('heading', { name: 'Newly imported synthetic paper' }),
    ).toBeInTheDocument()
  }, 15000)
})

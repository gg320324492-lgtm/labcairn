import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { API_PATHS } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { FakeApi, TASK_ID } from '../test/fakeApi'
import { TEXT } from './strings'

/**
 * The import result's task binding and its plan, end to end.
 *
 * **The result page is about the task the import owns.** A successful import,
 * a failed import and a duplicate upload all name a task; the page binds the
 * service to that task at once, so health, the phase rail, the project cards
 * and the top bar draw the same task before the reader opens the review desk.
 * The backend writes the completed import stage the plan reads, so the import
 * phase stays complete when the review desk opens.
 */

let fake: FakeApi

beforeEach(() => {
  window.history.replaceState(null, '', '#/import')
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

function phaseStatus(phase: string): string | null {
  const rail = screen.getByRole('navigation', { name: TEXT.rail.label })
  return rail.querySelector(`[data-phase="${phase}"]`)?.getAttribute('data-status') ?? null
}

async function choose(name: string, content: string): Promise<void> {
  const input = await screen.findByLabelText(TEXT.import.choose)
  fireEvent.change(input, {
    target: { files: [new File([content], name, { type: 'text/markdown' })] },
  })
  await waitFor(() => {
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
  })
}

function selectionRequests(): Array<{ task_id: string; workspace_id?: string | null }> {
  return fake.requests
    .filter(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
    )
    .map(
      (request) =>
        JSON.parse(request.body ?? '{}') as { task_id: string; workspace_id?: string | null },
    )
}

describe('an import result binds its task at once', () => {
  it('keeps the import complete from the result page into the review desk', async () => {
    render(<App />)
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    const job = fake.state.imports[0]
    expect(job?.state).toBe('succeeded')
    expect(job?.task_id).toBeTruthy()
    expect(job?.task_id).not.toBe(TASK_ID)

    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(job?.task_id)
    })
    await waitFor(() => {
      expect(phaseStatus('import')).toBe('completed')
    })
    expect(selectionRequests()).toContainEqual({
      task_id: job?.task_id,
      workspace_id: 'default',
    })

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.openReview }))
    await waitFor(() => {
      expect(window.location.hash.startsWith('#/review')).toBe(true)
    })
    await waitFor(() => {
      expect(phaseStatus('import')).toBe('completed')
    })
    expect(fake.state.health.task_id).toBe(job?.task_id)
  })

  it('binds the task a failed import created and says the plan is waiting', async () => {
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    render(<App />)
    await choose('broken.docx', 'not a docx')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      await screen.findByText(TEXT.import.jobFailed + TEXT.import.problems.import_ingest_failed),
    ).toBeInTheDocument()

    const job = fake.state.imports[0]
    expect(job?.state).toBe('failed')
    expect(job?.task_id).toBeTruthy()
    expect(job?.task_id).not.toBe(TASK_ID)
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(job?.task_id)
    })
    await waitFor(() => {
      expect(phaseStatus('import')).toBe('pending')
    })
    const rail = screen.getByRole('navigation', { name: TEXT.rail.label })
    expect(within(rail).getByRole('status')).toHaveTextContent(TEXT.rail.waiting)
    expect(within(rail).getByRole('status')).not.toHaveTextContent(TEXT.rail.none)
    expect(window.location.hash).not.toContain('#/review')
    expect(selectionRequests()).toContainEqual({
      task_id: job?.task_id,
      workspace_id: 'default',
    })
  })

  it('binds the existing task again when a duplicate upload is shown', async () => {
    render(<App />)
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    const job = fake.state.imports[0]
    const importedTask = job?.task_id
    expect(importedTask).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })

    const original = fake.state.tasks.find((task) => task.task_id === TASK_ID)
    expect(original).toBeDefined()
    fireEvent.click(await screen.findByRole('button', { name: 'benchmark' }))
    fireEvent.click(
      await screen.findByRole('button', { name: original?.title ?? 'the original task' }),
    )
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(TASK_ID)
    })

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.importAnother }))
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.duplicateJob('benchmark'))).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expect(phaseStatus('import')).toBe('completed')
    })
    expect(fake.state.task.task.task_id).toBe(importedTask)
    expect(window.location.hash).not.toContain('#/review')
  })
})

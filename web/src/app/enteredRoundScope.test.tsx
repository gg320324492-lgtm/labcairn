import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi, TASK_ID } from '../test/fakeApi'
import { TEXT } from './strings'

/**
 * The entered round is scoped to its task.
 *
 * **An old task's round must never drive another task's rail.** The browser
 * remembers the round a reader entered; when a new import creates and binds
 * a task of its own, the remembered round belongs to the old task and must
 * not draw its opinions, suggestions, decisions or applied state over the
 * new task's plan. The same rule holds across a reload: the stale round is
 * not revived, and a task's own round still restores when the reader opens
 * its review desk again.
 */

let fake: FakeApi

const OLD_ROUND = {
  projectId: 'proj-lc-p4-cap',
  versionId: 'ver-baseline-04',
  createdAt: '2026-11-23T08:00:00+00:00',
}

beforeEach(() => {
  window.history.replaceState(null, '', '#/import')
  window.localStorage.clear()
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  fake.reviewCurrentRound = { ...fake.reviewCurrentRound, applied: true, task_id: TASK_ID }
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
  window.localStorage.clear()
})

function seedOldRound(taskId: string | null = null): void {
  const record: Record<string, unknown> = { ...OLD_ROUND }
  if (taskId !== null) {
    record.taskId = taskId
  }
  window.localStorage.setItem('labcairn.entered-round', JSON.stringify(record))
}

function phaseStatus(phase: string): string | null {
  const rail = screen.getByRole('navigation', { name: TEXT.rail.label })
  return rail.querySelector(`[data-phase="${phase}"]`)?.getAttribute('data-status') ?? null
}

function expectOnlyImportCompleted(): void {
  expect(phaseStatus('import')).toBe('completed')
  for (const phase of ['locate', 'suggest', 'review', 'apply', 'deliver']) {
    expect(phaseStatus(phase)).toBe('pending')
  }
}

function expectAllPending(): void {
  for (const phase of ['import', 'locate', 'suggest', 'review', 'apply', 'deliver']) {
    expect(phaseStatus(phase)).toBe('pending')
  }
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

async function cardNamed(title: string): Promise<HTMLElement> {
  const heading = await screen.findByRole('heading', { name: title })
  const card = heading.closest('article')
  if (card === null) throw new Error(`the heading ${title} is in no card`)
  return card
}

describe('the entered round is scoped to its task', () => {
  it('does not let an old applied round drive the rail after a successful import or its reload', async () => {
    seedOldRound(TASK_ID)
    const first = render(<App />)
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    const job = fake.state.imports[0]
    expect(job?.task_id).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(job?.task_id)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(window.localStorage.getItem('labcairn.entered-round')).toBeNull()

    first.unmount()
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    await screen.findByText(TEXT.import.jobSucceeded('benchmark'))
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(window.localStorage.getItem('labcairn.entered-round')).toBeNull()
  })

  it('does not let an old applied round drive the rail after a failed import or its reload', async () => {
    seedOldRound(TASK_ID)
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    const first = render(<App />)
    await choose('broken.docx', 'not a docx')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      await screen.findByText(
        TEXT.import.jobFailed + 'the file is not a Word document this reader can open',
      ),
    ).toBeInTheDocument()

    const job = fake.state.imports[0]
    expect(job?.state).toBe('failed')
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(job?.task_id)
    })
    await waitFor(() => {
      expectAllPending()
    })
    const rail = screen.getByRole('navigation', { name: TEXT.rail.label })
    expect(within(rail).getByRole('status')).toHaveTextContent(TEXT.rail.waiting)
    expect(window.localStorage.getItem('labcairn.entered-round')).toBeNull()

    first.unmount()
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    await screen.findByText(
      TEXT.import.jobFailed + 'the file is not a Word document this reader can open',
    )
    await waitFor(() => {
      expectAllPending()
    })
    expect(window.localStorage.getItem('labcairn.entered-round')).toBeNull()
  })

  it('does not let an old applied round drive the rail after a duplicate upload', async () => {
    seedOldRound(TASK_ID)
    const first = render(<App />)
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()
    const job = fake.state.imports[0]
    const importedTask = job?.task_id
    expect(importedTask).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    first.unmount()

    seedOldRound(TASK_ID)
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    await screen.findByText(TEXT.import.jobSucceeded('benchmark'))
    await choose('benchmark.md', '# Benchmark\n\nParagraph.\n')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.duplicateJob('benchmark'))).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(window.localStorage.getItem('labcairn.entered-round')).toBeNull()
  })

  it('still restores a task’s own entered round across a reload', async () => {
    fake.reviewCurrentRound = { ...fake.reviewCurrentRound, applied: false, task_id: TASK_ID }
    window.history.replaceState(null, '', '#/')
    const first = render(<App />)
    const card = await cardNamed('What the sediment record says about the winter')
    fireEvent.click(within(card).getByRole('button', { name: TEXT.home.enterProject }))
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    await waitFor(() => {
      expect(phaseStatus('locate')).toBe('active')
    })
    const stored = window.localStorage.getItem('labcairn.entered-round')
    expect(stored).not.toBeNull()
    expect(JSON.parse(stored ?? '{}')).toMatchObject({
      projectId: OLD_ROUND.projectId,
      versionId: OLD_ROUND.versionId,
      taskId: TASK_ID,
    })

    first.unmount()
    fake.reviewRoundsFail = true
    window.history.replaceState(null, '', '#/review')
    render(<App />)
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    await waitFor(() => {
      expect(phaseStatus('locate')).toBe('active')
    })
  })
})

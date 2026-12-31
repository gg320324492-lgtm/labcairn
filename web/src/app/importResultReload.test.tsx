import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi, TASK_ID } from '../test/fakeApi'
import { TEXT } from './strings'

/**
 * An import result page keeps its own job and task across a reload.
 *
 * **The listing's newest job is not always this result page's job.** A
 * duplicate upload returns the existing success while a later failed import
 * remains the newest job in GET /imports; reloading the result page
 * must keep the duplicate result and its success task rather than falling
 * back to the newest failed job. A successful or failed import result keeps
 * its own task the same way, and the duplicate request creates no second
 * job, task or project card.
 */

let fake: FakeApi

const SUCCESS_CONTENT = '# Plan success\n\nParagraph one.\n'

beforeEach(() => {
  window.history.replaceState(null, '', '#/import')
  window.localStorage.clear()
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
  window.localStorage.clear()
})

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

function startImport(): void {
  fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
}

describe('an import result page across a reload', () => {
  it('keeps a duplicate result and its existing success task after a reload', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'default',
        title: 'Default studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 0,
      },
    ]
    window.history.replaceState(null, '', '#/import?workspace=default')
    const first = render(<App />)
    await choose('al-plan-success.md', SUCCESS_CONTENT)
    startImport()
    expect(await screen.findByText(TEXT.import.jobSucceeded('al-plan-success'))).toBeInTheDocument()
    const successJob = fake.state.imports[0]
    const importedTask = successJob?.task_id
    expect(importedTask).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })

    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    await choose('al-bad-probe.docx', 'not a docx')
    startImport()
    expect(
      await screen.findByText(
        TEXT.import.jobFailed + 'the file is not a Word document this reader can open',
      ),
    ).toBeInTheDocument()
    const failedJob = fake.state.imports[0]
    expect(failedJob?.state).toBe('failed')
    expect(failedJob?.task_id).not.toBe(importedTask)
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(failedJob?.task_id)
    })

    fake.state.importFailure = null
    const beforeDuplicate = {
      imports: fake.state.imports.length,
      tasks: fake.state.tasks.length,
      cards: fake.state.projectCards.length,
    }
    await choose('al-plan-success-copy.md', SUCCESS_CONTENT)
    startImport()
    expect(await screen.findByText(TEXT.import.duplicateJob('al-plan-success'))).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(fake.state.imports).toHaveLength(beforeDuplicate.imports)
    expect(fake.state.tasks).toHaveLength(beforeDuplicate.tasks)
    expect(fake.state.projectCards).toHaveLength(beforeDuplicate.cards)
    expect(
      fake.state.imports.filter((job) => job.import_id === successJob?.import_id),
    ).toHaveLength(1)

    first.unmount()
    window.history.replaceState(null, '', '#/import?workspace=default')
    render(<App />)
    expect(await screen.findByText(TEXT.import.duplicateJob('al-plan-success'))).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.jobSucceeded('al-plan-success'))).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(fake.state.task.task.task_id).toBe(importedTask)
    expect(fake.state.plan.task_id).toBe(importedTask)
    expect(fake.state.plan.steps.find((step) => step.stage === 'import')?.status).toBe('completed')
    expect(fake.state.task.stages.map((stage) => stage.name)).toEqual(['import'])
    expect(fake.state.task.stages[0]?.status).toBe('completed')
    expect(fake.state.steps.map((item) => item.stage.name)).toEqual(['import'])
    expect(fake.state.steps[0]?.stage.status).toBe('completed')
    expect(fake.state.imports).toHaveLength(beforeDuplicate.imports)
    expect(fake.state.tasks).toHaveLength(beforeDuplicate.tasks)
    expect(fake.state.projectCards).toHaveLength(beforeDuplicate.cards)
  })

  it('keeps a successful result and its task when a newer failed job is listed', async () => {
    const first = render(<App />)
    await choose('al-plan-success.md', SUCCESS_CONTENT)
    startImport()
    expect(await screen.findByText(TEXT.import.jobSucceeded('al-plan-success'))).toBeInTheDocument()
    const successJob = fake.state.imports[0]
    const importedTask = successJob?.task_id
    expect(importedTask).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    first.unmount()

    fake.state.imports = [
      {
        ...successJob!,
        import_id: 'imp-ffffffffffffffff',
        filename: 'later-failure.docx',
        project_name: 'later-failure',
        state: 'failed',
        task_id: TASK_ID,
        created_at: '2026-12-13T09:00:00+00:00',
        updated_at: '2026-12-13T09:00:00+00:00',
      },
      ...fake.state.imports,
    ]
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    expect(await screen.findByText(TEXT.import.jobSucceeded('al-plan-success'))).toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.duplicateJob('al-plan-success'))).toBeNull()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(importedTask)
    })
    await waitFor(() => {
      expectOnlyImportCompleted()
    })
    expect(fake.state.task.task.task_id).toBe(importedTask)
    expect(fake.state.plan.task_id).toBe(importedTask)
  })

  it('keeps a failed result and its task when a newer success job is listed', async () => {
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    const first = render(<App />)
    await choose('al-bad-probe.docx', 'not a docx')
    startImport()
    expect(
      await screen.findByText(
        TEXT.import.jobFailed + 'the file is not a Word document this reader can open',
      ),
    ).toBeInTheDocument()
    const failedJob = fake.state.imports[0]
    const failedTask = failedJob?.task_id
    expect(failedTask).toBeTruthy()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(failedTask)
    })
    await waitFor(() => {
      expectAllPending()
    })
    first.unmount()

    fake.state.imports = [
      {
        ...failedJob!,
        import_id: 'imp-eeeeeeeeeeeeeeee',
        filename: 'later-success.md',
        project_name: 'later-success',
        state: 'succeeded',
        task_id: TASK_ID,
        created_at: '2026-12-13T09:00:00+00:00',
        updated_at: '2026-12-13T09:00:00+00:00',
      },
      ...fake.state.imports,
    ]
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    expect(
      await screen.findByText(
        TEXT.import.jobFailed + 'the file is not a Word document this reader can open',
      ),
    ).toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.jobSucceeded('later-success'))).toBeNull()
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(failedTask)
    })
    await waitFor(() => {
      expectAllPending()
    })
    expect(fake.state.task.task.task_id).toBe(failedTask)
    expect(fake.state.task.stages).toEqual([])
    expect(fake.state.plan.task_id).toBe(failedTask)
    expect(fake.state.plan.steps.every((step) => step.status === 'pending')).toBe(true)
    expect(fake.state.steps).toEqual([])
  })
})

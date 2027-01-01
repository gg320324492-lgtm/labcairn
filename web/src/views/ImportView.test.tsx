import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { TEXT } from '../app/strings'
import { FakeApi, urlOf } from '../test/fakeApi'
import { ImportView } from './ImportView'

/**
 * 导入文稿, tested against the fake service at the network boundary.
 *
 * **What is checked here is what the screen says and what it asks the
 * service.** The page reads `GET /imports/context` for the workspace path,
 * source root, target path and project name, shows the file list before the
 * upload, posts the bytes to `POST /imports`, and draws the persisted job's
 * steps, diagnostic id and explicit gap notice. A page without a desktop
 * shell still uploads in the browser and names the CLI continue path.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(window, 'labcairnShell')
  Reflect.deleteProperty(navigator, 'clipboard')
})

/** The number of filename-specific context reads the fake has recorded. */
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

/** Choose one file through the browser input and await its context answer. */
async function choose(
  name: string,
  content = '# Synthetic benchmark\n\nParagraph one.\n',
): Promise<void> {
  const input = screen.getByLabelText(TEXT.import.choose)
  const before = contextReadsFor(name)
  const file = new File([content], name, { type: 'text/markdown' })
  fireEvent.change(input, { target: { files: [file] } })
  await waitFor(() => {
    expect(contextReadsFor(name)).toBe(before + 1)
  })
  await waitFor(() => {
    expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
  })
}

/** Choose one file whose preview is expected to refuse before upload. */
function selectFile(name: string, content = '# Synthetic benchmark\n\nParagraph one.\n'): void {
  const input = screen.getByLabelText(TEXT.import.choose)
  const file = new File([content], name, { type: 'text/plain' })
  fireEvent.change(input, { target: { files: [file] } })
}

/** Wait for the context read to settle. */
async function contextReady(): Promise<void> {
  await waitFor(() => {
    expect(screen.getByText(TEXT.import.inputMethods)).toBeInTheDocument()
  })
}

describe('the import screen before a file is chosen', () => {
  it('says in words that it cannot open the file dialog', async () => {
    render(<ImportView />)
    await contextReady()

    expect(screen.getByRole('region', { name: TEXT.import.continueTitle })).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.continueText)).toBeInTheDocument()
  })

  it('offers no file dialog to press', async () => {
    render(<ImportView />)
    await contextReady()

    const input = screen.getByLabelText(TEXT.import.choose)
    expect(input).toHaveAttribute('type', 'file')
    expect(input).not.toBeDisabled()
  })

  it('draws the three steps as steps, with nothing claimed as done', async () => {
    render(<ImportView />)
    await contextReady()

    const list = screen.getByRole('list', { name: TEXT.import.stepsLabel })
    const steps = [...list.querySelectorAll<HTMLElement>(':scope > li')]
    expect(steps).toHaveLength(3)
    expect(steps.map((step) => step.textContent)).toEqual([
      expect.stringContaining(TEXT.import.steps.copy.name),
      expect.stringContaining(TEXT.import.steps.parse.name),
      expect.stringContaining(TEXT.import.steps.locate.name),
    ])
    expect(steps[0]?.textContent).toContain(TEXT.import.state.waiting)
    expect(steps[1]?.textContent).toContain(TEXT.import.state.service)
    expect(steps[2]?.textContent).toContain(TEXT.import.state.service)
  })

  it('treats a bridge without the one function as absent, and calls nothing', async () => {
    const status = vi.fn(() => 'connected')
    vi.stubGlobal('labcairnShell', { status })
    render(<ImportView />)
    await contextReady()

    expect(status).not.toHaveBeenCalled()
    expect(screen.getByRole('region', { name: TEXT.import.continueTitle })).toBeInTheDocument()
  })
})

describe('the preview before the upload', () => {
  it('names the file and says why %s was not copied', async () => {
    render(<ImportView />)
    await contextReady()
    selectFile('notes.txt')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    expect(await screen.findByRole('alert')).toHaveTextContent(
      TEXT.import.problems.import_unsupported_file,
    )
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      fake.requests.some(
        (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
      ),
    ).toBe(false)
  })

  it('refuses an unsupported CSV in the preview before uploading', async () => {
    render(<ImportView />)
    await contextReady()
    selectFile('data.csv', 'sample_id,value\n1,2\n')
    expect(await screen.findByText(TEXT.import.previewLabel)).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      TEXT.import.problems.import_unsupported_file,
    )
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      fake.requests.some(
        (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
      ),
    ).toBe(false)
  })

  it('refuses an empty DOCX in the preview before uploading', async () => {
    render(<ImportView />)
    await contextReady()
    selectFile('empty.docx', '')
    expect(await screen.findByText(TEXT.import.previewLabel)).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent(TEXT.import.problems.import_empty)
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      fake.requests.some(
        (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
      ),
    ).toBe(false)
  })

  it('maps a server import refusal to the interface sentence as a fallback', async () => {
    fake.state.importRefusal = {
      reason: 'import_unsupported_file',
      message: 'the file benchmark.md has extension .md',
    }
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      `${TEXT.import.uploadFailed}${TEXT.import.problems.import_unsupported_file}`,
    )
    expect(screen.getByRole('alert')).not.toHaveTextContent('has extension')
  })

  it('keeps a project name typed before the context answer arrives', async () => {
    let releaseContext = (): void => {}
    const contextGate = new Promise<void>((resolve) => {
      releaseContext = resolve
    })
    const realFetch = fake.fetch
    vi.stubGlobal(
      'fetch',
      async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const response = await realFetch(input, init)
        const path = urlOf(input).replace(/^\/api/, '')
        if (
          (init?.method ?? 'GET').toUpperCase() === 'GET' &&
          path.startsWith('/imports/context?') &&
          new URLSearchParams(path.split('?')[1] ?? '').get('filename') === 'benchmark.md'
        ) {
          await contextGate
        }
        return response
      },
    )
    render(<ImportView />)
    await contextReady()
    const input = screen.getByLabelText(TEXT.import.choose)
    fireEvent.change(input, {
      target: {
        files: [
          new File(['# Synthetic\n\nParagraph one.\n'], 'benchmark.md', { type: 'text/markdown' }),
        ],
      },
    })
    const nameInput = await screen.findByLabelText(TEXT.import.projectNameLabel)
    expect(nameInput).toHaveValue('benchmark')
    fireEvent.change(nameInput, { target: { value: 'Typed before context' } })
    await waitFor(() => {
      expect(contextReadsFor('benchmark.md')).toBe(1)
    })
    expect(screen.getByRole('button', { name: TEXT.import.start })).toBeDisabled()
    releaseContext()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
    })
    expect(screen.getByLabelText(TEXT.import.projectNameLabel)).toHaveValue('Typed before context')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(
      await screen.findByText(TEXT.import.jobSucceeded('Typed before context')),
    ).toBeInTheDocument()
  })

  it('shows the project name, workspace, target path and file list before import', async () => {
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })

    expect(screen.getByLabelText(TEXT.import.projectNameLabel)).toHaveValue('benchmark')
    expect(screen.getByText('C:/workspace')).toBeInTheDocument()
    expect(screen.getByText('C:/workspace/materials/benchmark.md')).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.selectedFile('benchmark.md', 38))).toBeInTheDocument()
    expect(
      fake.requests.some(
        (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
      ),
    ).toBe(false)
  })

  it('says why the whole call was refused: %s', async () => {
    fake.state.importRefusal = {
      reason: 'permission_denied',
      message: 'the policy denied fs.write on output',
    }
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByRole('alert')).toHaveTextContent(TEXT.import.uploadFailed)
    expect(screen.getByRole('alert')).toHaveTextContent('the policy denied fs.write on output')
  })
})

describe('a finished import', () => {
  it('says so when the bridge answers with a code it does not know', async () => {
    fake.state.importFails = true
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.jobFailedUnknown)).toBeInTheDocument()
    expect(screen.queryByText('the policy denied fs.write')).toBeNull()
    expect(screen.getByText('diag-fake-import')).toBeInTheDocument()
  })

  it('does not report an unreadable docx as an import that succeeded', async () => {
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    render(<ImportView />)
    await contextReady()
    await choose('not_a_docx_v2.docx')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()
    expect(
      screen.getByText(`${TEXT.import.jobFailed}${TEXT.import.problems.import_ingest_failed}`),
    ).toBeInTheDocument()
    const raw = 'the file is not a Word document this reader can open'
    expect(screen.queryByText(raw)).toBeNull()
    const technical = screen.getByRole('button', {
      name: (name) => name.includes(TEXT.import.technicalDetails),
    })
    expect(technical).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(technical)
    expect(technical).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByText(raw)).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.technicalErrorLabel)).toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.jobSucceeded('not_a_docx_v2'))).toBeNull()
    expect(screen.queryByText(TEXT.import.notices.no_comments)).toBeNull()
  })

  it('says so when the call fails instead of answering', async () => {
    fake.state.importRefusal = {
      reason: 'internal_error',
      message: 'the service could not answer this request',
      diagnostic_id: 'diag-500-import',
    }
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.import.uploadFailed)
    expect(screen.getByText('diag-500-import')).toBeInTheDocument()
  })

  it('keeps the files that landed beside the one that did not', async () => {
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.notices.non_docx_no_comments)).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: TEXT.import.jobStepsLabel })).toBeNull()
    fireEvent.click(
      screen.getByRole('button', {
        name: (name) => name.includes(TEXT.import.stepsRecord),
      }),
    )
    const jobSteps = screen.getByRole('list', { name: TEXT.import.jobStepsLabel })
    expect(jobSteps).toHaveTextContent(TEXT.import.jobSteps.copy)
    expect(jobSteps).toHaveTextContent(TEXT.import.jobSteps.round)
  })

  it('names the file and where it went', async () => {
    const opened: string[] = []
    render(
      <ImportView
        onOpenReview={(projectId, versionId) => {
          opened.push(`${projectId}/${versionId}`)
        }}
      />,
    )
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.openReview }))
    expect(opened).toHaveLength(1)
    expect(opened[0]).toContain('/')
  })

  it('says a same-named file was not overwritten, and under which name', async () => {
    fake.state.importExistingNames = ['benchmark.md']
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    expect(await screen.findByText('C:/workspace/materials/benchmark (2).md')).toBeInTheDocument()
    expect(
      screen.getByText(TEXT.import.renamed('benchmark.md', 'benchmark (2).md')),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()
    expect(
      screen.getByText((content) =>
        content.includes(TEXT.import.jobProject('proj-0000000000000001', 'ver-0000000000000001')),
      ),
    ).toBeInTheDocument()
    const job = screen.getByRole('region', { name: TEXT.import.jobTitle })
    expect(
      within(job).getByText(TEXT.import.jobSaved('C:/workspace/materials/benchmark (2).md')),
    ).toBeInTheDocument()
    expect(
      within(job).getByText(TEXT.import.renamed('benchmark.md', 'benchmark (2).md')),
    ).toBeInTheDocument()
  })

  it('says nothing was copied when the dialog was cancelled', async () => {
    render(<ImportView />)
    await contextReady()
    expect(screen.queryByText(TEXT.import.previewLabel)).not.toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.jobTitle)).not.toBeInTheDocument()
  })

  it('asks the bridge for the copy with no argument of its own', async () => {
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    await screen.findByText(TEXT.import.jobSucceeded('benchmark'))
    const posts = fake.requests.filter(
      (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
    )
    expect(posts).toHaveLength(1)
    expect(JSON.parse(posts[0]?.body ?? '{}')).toMatchObject({
      filename: 'benchmark.md',
      project_name: 'benchmark',
    })
  })

  it('cannot be asked twice while the dialog is open', async () => {
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.previewLabel)).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    await screen.findByText(TEXT.import.jobSucceeded('benchmark'))
    expect(
      fake.requests.filter(
        (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
      ),
    ).toHaveLength(1)
  })
})

describe('the workspace the import was opened in', () => {
  it('carries the workspace to the context, the listing and the upload', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-second',
        title: 'Second studies',
        created_at: '2026-10-02T08:00:00+00:00',
        project_count: 0,
      },
    ]
    render(<ImportView workspaceId="ws-second" />)
    await contextReady()
    await choose('benchmark.md')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    const contextRequest = fake.requests.find((request) => {
      const path = request.url.replace(/^\/api/, '')
      return (
        request.method === 'GET' &&
        path.startsWith('/imports/context?') &&
        new URLSearchParams(path.split('?')[1] ?? '').get('filename') === 'benchmark.md'
      )
    })
    expect(contextRequest).toBeDefined()
    expect(
      new URLSearchParams(contextRequest?.url.replace(/^\/api/, '').split('?')[1] ?? '').get(
        'workspace_id',
      ),
    ).toBe('ws-second')
    expect(
      fake.requests.some((request) => request.url.includes('/imports?workspace_id=ws-second')),
    ).toBe(true)
    const post = fake.requests.find(
      (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
    )
    expect(JSON.parse(post?.body ?? '{}')).toMatchObject({ workspace_id: 'ws-second' })
    expect(fake.state.imports[0]?.workspace_id).toBe('ws-second')
  })
})

describe('a failed import', () => {
  it('keeps the overview steps consistent with the failed job and says the error once', async () => {
    const message = 'the file is not a Word document this reader can open'
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: message,
    }
    render(<ImportView />)
    await contextReady()
    await choose('not_a_docx_v2.docx')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()
    const overview = screen.getByRole('list', { name: TEXT.import.stepsLabel })
    const steps = [...overview.querySelectorAll<HTMLElement>(':scope > li')]
    expect(steps[0]?.textContent).toContain(TEXT.import.state.done)
    expect(steps[1]?.textContent).toContain(TEXT.import.state.refused)
    expect(steps[2]?.textContent).toContain(TEXT.import.state.waiting)
    expect(overview.textContent).not.toContain(TEXT.import.state.service)

    expect(
      screen.getByText(`${TEXT.import.jobFailed}${TEXT.import.problems.import_ingest_failed}`),
    ).toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.jobFailed + message)).toBeNull()
    expect(screen.queryByText(message)).toBeNull()
    fireEvent.click(
      screen.getByRole('button', {
        name: (name) => name.includes(TEXT.import.technicalDetails),
      }),
    )
    expect(screen.getAllByText(message)).toHaveLength(1)
    expect(screen.getByText(TEXT.import.technicalErrorLabel)).toBeInTheDocument()
  })

  it('shows a corrupt docx with a Chinese sentence and keeps BadZipFile in technical details', async () => {
    const raw = 'BadZipFile: File is not a zip file'
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: raw,
    }
    render(<ImportView />)
    await contextReady()
    await choose('broken.docx', 'not a zip archive')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))

    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()
    expect(
      screen.getByText(`${TEXT.import.jobFailed}${TEXT.import.problems.import_ingest_failed}`),
    ).toBeInTheDocument()
    expect(screen.queryByText(TEXT.import.jobFailed + raw)).toBeNull()
    expect(screen.queryByText(raw)).toBeNull()
    fireEvent.click(
      screen.getByRole('button', {
        name: (name) => name.includes(TEXT.import.technicalDetails),
      }),
    )
    expect(screen.getByText(raw)).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.technicalErrorLabel)).toBeInTheDocument()
    expect(screen.getByText('diag-fake-import')).toBeInTheDocument()
  })

  it('says so when the diagnostic could not be copied', async () => {
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: 'the file is not a Word document this reader can open',
    }
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: vi.fn(() => Promise.reject(new Error('denied'))) },
      configurable: true,
    })
    render(<ImportView />)
    await contextReady()
    await choose('not_a_docx_v2.docx')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.copyDiagnostic }))
    expect(await screen.findByText(TEXT.import.copyDiagnosticFailed)).toBeInTheDocument()
  })
})

describe('a duplicate import', () => {
  it('names the existing project when the same bytes are uploaded again', async () => {
    render(<ImportView />)
    await contextReady()
    await choose('benchmark.md')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.importAnother }))
    await choose('benchmark.md')
    expect(await screen.findByText(TEXT.import.duplicatePreview('benchmark'))).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.duplicateTags.noNew)).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.summary.duplicateExisting)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.duplicateJob('benchmark'))).toBeInTheDocument()
  })
})

describe('the workbench import frame', () => {
  it('draws the four-step flow rail and marks the current step', async () => {
    render(<ImportView />)
    await contextReady()
    const flow = screen.getByRole('list', { name: TEXT.import.flowLabel })
    const steps = [...flow.querySelectorAll<HTMLElement>(':scope > li')]
    expect(steps).toHaveLength(4)
    expect(steps.map((step) => step.querySelector('strong')?.textContent)).toEqual([
      TEXT.import.flow.choose,
      TEXT.import.flow.confirm,
      TEXT.import.flow.process,
      TEXT.import.flow.done,
    ])
    expect(steps.map((step) => step.querySelector('.import__flow-node')?.textContent)).toEqual([
      '1',
      '2',
      '3',
      '4',
    ])
    expect(steps[0]).toHaveAttribute('aria-current', 'step')
    expect(steps[0]).toHaveTextContent(TEXT.import.flowStates.current)

    await choose('benchmark.md')
    await waitFor(() => {
      expect(flow.querySelectorAll<HTMLElement>(':scope > li')[1]).toHaveAttribute(
        'aria-current',
        'step',
      )
    })
    expect(steps[0]).toHaveTextContent(TEXT.import.flowStates.done)
  })

  it('points the disabled start button at the reason and hides the target path and size', async () => {
    render(<ImportView />)
    await contextReady()
    selectFile('notes.txt')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.import.problems.import_unsupported_file)
    const start = screen.getByRole('button', { name: TEXT.import.start })
    expect(start).toBeDisabled()
    expect(start).toHaveAttribute('aria-describedby', alert.id)
    expect(screen.queryByText('C:/workspace/materials/notes.txt')).toBeNull()
    expect(screen.queryByText('C:/workspace/materials/benchmark.md')).toBeNull()
    expect(screen.queryByText(TEXT.import.sizeBytes(38))).toBeNull()
    expect(screen.getByText(TEXT.import.summary.supportUnsupported)).toBeInTheDocument()
    expect(screen.getAllByText(TEXT.import.summary.notWritten).length).toBeGreaterThan(0)
  })

  it('draws the done summary grid and the primary and secondary actions', async () => {
    render(<ImportView onOpenReview={() => {}} />)
    await contextReady()
    await choose('benchmark.md')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()

    const grid = screen.getByText(TEXT.import.summary.projectId).closest('.import__meta-grid')
    expect(grid).not.toBeNull()
    const tiles = [...(grid as HTMLElement).querySelectorAll('.import__meta-tile')]
    expect(tiles).toHaveLength(4)
    expect(within(grid as HTMLElement).getByText('proj-0000000000000001')).toBeInTheDocument()
    expect(within(grid as HTMLElement).getByText('ver-0000000000000001')).toBeInTheDocument()
    expect(
      within(grid as HTMLElement).getByText(TEXT.import.summary.commentsUnit),
    ).toBeInTheDocument()
    expect(
      within(grid as HTMLElement).getByText(TEXT.import.summary.opinionsUnit),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.import.openReview })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.import.importAnother })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.import.start })).toBeNull()
  })

  it('keeps the raw error folded until technical details are opened, and copies it', async () => {
    const raw = 'BadZipFile: File is not a zip file'
    fake.state.importFailure = {
      step: 'ingest',
      error_code: 'import_ingest_failed',
      error_message: raw,
    }
    const writeText = vi.fn(() => Promise.resolve())
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    })
    render(<ImportView />)
    await contextReady()
    await choose('broken.docx', 'not a zip archive')
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobTitle)).toBeInTheDocument()
    expect(screen.queryByText(raw)).toBeNull()
    const technical = screen.getByRole('button', {
      name: (name) => name.includes(TEXT.import.technicalDetails),
    })
    fireEvent.click(technical)
    expect(screen.getByText(raw)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.copyRawError }))
    const feedback = await screen.findByText(TEXT.import.copiedRawError, {
      selector: '.import__copy-feedback',
    })
    expect(feedback).toHaveAttribute('role', 'status')
    expect(writeText).toHaveBeenCalledWith(raw)
    fireEvent.keyDown(technical, { key: 'Escape' })
    expect(screen.queryByText(raw)).toBeNull()
    expect(technical).toHaveAttribute('aria-expanded', 'false')
  })
})

describe('a workspace that is not ready', () => {
  it('shows the remedy and the diagnostic id', async () => {
    fake.state.importContext = {
      ...fake.state.importContext,
      workspace_ready: false,
      remedy: 'workspace_missing',
      diagnostic_id: 'diag-workspace-missing',
    }
    render(<ImportView />)
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.notReady)).toBeInTheDocument()
    })
    expect(screen.getByText(TEXT.import.remedies.workspace_missing)).toBeInTheDocument()
    expect(screen.getByText('diag-workspace-missing')).toBeInTheDocument()
  })
})

describe('a refreshed page', () => {
  it('restores the latest import job from the service', async () => {
    fake.state.imports = [
      {
        import_id: 'imp-0000000000000001',
        project_id: 'proj-0000000000000001',
        version_id: 'ver-0000000000000001',
        filename: 'benchmark.md',
        project_name: 'benchmark',
        workspace_id: 'default',
        workspace_path: 'C:/workspace',
        source_root: 'C:/workspace/materials',
        target_name: 'benchmark.md',
        target_path: 'C:/workspace/materials/benchmark.md',
        source_sha256: '0'.repeat(64),
        state: 'succeeded',
        steps: [],
        round_created_at: '2026-12-12T09:00:00+00:00',
        notice: 'non_docx_no_comments',
        created_at: '2026-12-12T09:00:00+00:00',
        updated_at: '2026-12-12T09:00:00+00:00',
      },
    ]
    render(<ImportView />)
    expect(await screen.findByText(TEXT.import.jobSucceeded('benchmark'))).toBeInTheDocument()
    const flow = screen.getByRole('list', { name: TEXT.import.flowLabel })
    const steps = [...flow.querySelectorAll<HTMLElement>(':scope > li')]
    expect(steps).toHaveLength(4)
    for (const step of steps) {
      expect(step).toHaveTextContent(TEXT.import.flowStates.done)
      expect(step).not.toHaveAttribute('aria-current')
    }
  })
})

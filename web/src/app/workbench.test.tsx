import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { apiUrl } from '../api/base'
import type { AnalysisBody, ApprovalBody, Task } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { REPORT_FIRST_PASS_NOTICE } from '../report/firstPassNotice'
import { ARTEFACT_CONTENT_MARKER, FakeApi, FAKE_TOKEN } from '../test/fakeApi'

/**
 * The workbench, tested against a fake of the local API at the network
 * boundary.
 *
 * The fake answers `fetch`, so everything between the screen and the wire is
 * the real thing: the client, the paths, the session scheme and the views.
 * What is being checked is the properties the work order states, and each
 * one is checked by breaking it — see the mutation table in the report.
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

describe('the views', () => {
  it('draws every one the work order names', async () => {
    render(<App />)

    for (const heading of [
      'Projects',
      'Events',
      'Plan',
      'Steps',
      'Approval',
      'Source anchors',
      'Evidence',
      'Artefacts',
      'Revisions',
      'Trajectory',
      'Version graph',
      'Multi-source search',
      'Guidance',
      'Issue record',
      'Record an issue',
      'Proposals',
    ]) {
      // A heading may be drawn more than once — the search panel names its
      // sources in subsections beside the panels that own the names — so
      // the assertion is that the panel is there, not that the word is
      // alone on the page.
      expect(await screen.findByRole('heading', { name: heading })).toBeInTheDocument()
    }
  })

  it('draws the task the service returned', async () => {
    render(<App />)

    expect(
      await screen.findByRole('heading', {
        name: 'What the sediment record says about the winter',
      }),
    ).toBeInTheDocument()
    expect(
      screen.getAllByText('Reconstruct the winter temperature from the sediment record.').length,
    ).toBeGreaterThan(0)
    expect(screen.getByText('Sediment core 04.pdf')).toBeInTheDocument()
    expect(screen.getByText('anchor key core-04.pdf')).toBeInTheDocument()
    expect(screen.getByText(/Declared by research-report/)).toBeInTheDocument()
    expect(screen.getAllByText('retrieve').length).toBeGreaterThan(0)
  })

  it('says the service did not answer, in the service’s words, and still draws the rest', async () => {
    // The health read is the one every other read is compared against: it
    // failed, and the page does not blank — the panels that could be drawn
    // are drawn, and the banner carries the service's own sentence rather
    // than a generic "offline".
    const realFetch = fake.fetch
    vi.stubGlobal(
      'fetch',
      async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const url = (
          typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
        ).replace(/^\/api/, '')
        if (url === '/health') {
          return new Response(
            JSON.stringify({
              reason: 'service_unavailable',
              message: 'the service is not answering on this port.',
            }),
            { status: 503, headers: { 'Content-Type': 'application/json' } },
          )
        }
        return realFetch(input, init)
      },
    )
    render(<App />)

    expect(
      await screen.findByText(
        'The local service did not answer: the service is not answering on this port.',
      ),
    ).toBeInTheDocument()
    // The rest of the page is the service's answer where it has one.
    expect(
      await screen.findByRole('heading', {
        name: 'What the sediment record says about the winter',
      }),
    ).toBeInTheDocument()
  })

  it('reads the event stream, and says how it is connected', async () => {
    render(<App />)

    // The work order's carried limitation was that the service offered a
    // stream and the workbench read none of it. The panel is the answer: it
    // is drawn, and its status line is the reader's connection reported and
    // not assumed.
    expect(await screen.findByRole('heading', { name: 'Events' })).toBeInTheDocument()
    expect(
      await screen.findByText(/The event stream is live; the service has sent no event/),
    ).toBeInTheDocument()
    expect(fake.streamAttempts).toBe(1)
  })
})

describe('the UI holds no state', () => {
  it('shows what the service says, even when the service changes its mind', async () => {
    const { rerender } = render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    fake.state.task.task.title = 'A title the service changed to'
    rerender(<App />)

    expect(
      await screen.findByRole('heading', { name: 'A title the service changed to' }),
    ).toBeInTheDocument()
  })

  it("shows the database's state after a reload, not a cached one", async () => {
    const { unmount } = render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    fake.state.task.task.title = 'A title that only the reload can show'
    unmount()
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: 'A title that only the reload can show' }),
    ).toBeInTheDocument()
  })
})

describe('the session token', () => {
  it('is never in the DOM', async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    expect(document.body.innerHTML).not.toContain(FAKE_TOKEN)
    expect(document.body.textContent).not.toContain(FAKE_TOKEN)
  })

  it("is never in the browser's storage", async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })

  it('is never in a log', async () => {
    const said: unknown[] = []
    for (const level of ['log', 'info', 'warn', 'error', 'debug'] as const) {
      vi.spyOn(console, level).mockImplementation((...args: unknown[]) => {
        said.push(...args)
      })
    }

    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    expect(JSON.stringify(said)).not.toContain(FAKE_TOKEN)
  })

  it('is never in a URL', async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    for (const request of fake.requests) {
      expect(request.url).not.toContain(FAKE_TOKEN)
    }
  })
})

describe('the changes the workbench makes', () => {
  it('asks the service once, with the token in the header', async () => {
    render(<App />)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    await waitFor(() => {
      expect(screen.getByText('granted')).toBeInTheDocument()
    })
    // The grant is the one change this page was asked for; the delivery
    // centre's preview is a read the mount makes on its own, and it is not
    // the page's write.
    const grants = fake.requests.filter(
      (request) => request.method === 'POST' && request.url.endsWith('/grant'),
    )
    expect(grants).toHaveLength(1)
    expect(grants[0]?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
  })

  it('does not mark the approval granted when the service refuses', async () => {
    fake.refuseGrants = true
    render(<App />)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    expect(await screen.findByText(/The service refused that/)).toBeInTheDocument()
    expect(screen.queryByText('granted')).toBeNull()
    expect(screen.getByRole('button', { name: 'Grant' })).toBeInTheDocument()
  })

  it('cannot be asked for twice while one is in flight', async () => {
    fake.grantDelayMs = 50
    render(<App />)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Grant' })).toBeDisabled()
    })
    fireEvent.click(screen.getByRole('button', { name: 'Grant' }))

    await waitFor(() => {
      expect(screen.getByText('granted')).toBeInTheDocument()
    })
    // The grant — not the delivery centre's own preview read — is the write
    // this test counts, and it happened exactly once.
    expect(
      fake.requests.filter(
        (request) => request.method === 'POST' && request.url.endsWith('/grant'),
      ),
    ).toHaveLength(1)
  })
})

describe('the panels that read for themselves', () => {
  it('read again when the workbench reads again', async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')
    const readsBefore = fake.requestsTo('/records').length

    // A rule confirmed is a write the task's own state does not carry, so
    // the workbench's answer does not change: the cycle turns because the
    // workbench was asked to read again, and not because the answer moved.
    // The panel that holds its own answer must read again all the same.
    fireEvent.change(await screen.findByLabelText('Whose word is it'), {
      target: { value: 'carol' },
    })
    const guidance = (await screen.findByRole('heading', { name: 'Guidance' })).closest('section')
    const rule = within(guidance as HTMLElement).getByText('Name the method before its result.')
    fireEvent.click(
      within(rule.closest('li') as HTMLElement).getByRole('button', { name: 'Confirm' }),
    )

    await waitFor(() => {
      expect(fake.requestsTo('/records').length).toBeGreaterThan(readsBefore)
    })
  })
})

describe('the artefact preview', () => {
  it('shows a figure as an image, and never as an inline SVG', async () => {
    render(<App />)

    const image = await screen.findByRole('img')
    expect(image).toHaveAttribute(
      'src',
      apiUrl('/artifacts/0193f0a1-0000-7000-8000-0000000000a1/content'),
    )
    expect(document.querySelector('svg')).toBeNull()
  })

  it('shows the report in a frame that can run nothing', async () => {
    render(<App />)

    const frame = await screen.findByTitle('Preview of reports/report.html')
    expect(frame.tagName).toBe('IFRAME')
    expect(frame.getAttribute('sandbox')).toBe('')
    expect(frame).not.toHaveAttribute('srcdoc')
  })

  it("never reads an artefact's bytes into the page", async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    expect(fake.artefactContentReads).toBe(0)
    expect(document.body.innerHTML).not.toContain(ARTEFACT_CONTENT_MARKER)
  })
})

describe("the report's own limit", () => {
  it('is on the screen when a report is shown', async () => {
    render(<App />)

    expect(await screen.findByText(REPORT_FIRST_PASS_NOTICE)).toBeInTheDocument()
  })
})

describe('where the workbench looks', () => {
  it('asks only for paths on its own origin', async () => {
    render(<App />)
    await screen.findByText('Sediment core 04.pdf')

    expect(fake.requests.length).toBeGreaterThan(0)
    for (const request of fake.requests) {
      expect(request.url.startsWith('/')).toBe(true)
      expect(request.url).not.toContain('://')
    }
  })
})

describe('the report the workbench asks for', () => {
  it('states the two claims the service takes no default for', async () => {
    render(<App />)
    const button = await screen.findByRole('button', { name: 'Render the report' })
    const readsBefore = fake.requestsTo('/artifacts').length

    fireEvent.click(button)

    await waitFor(() => {
      expect(fake.reportRenders).toBe(1)
    })
    const post = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/report'),
    )
    expect(post).toBeDefined()
    expect(JSON.parse(post?.body ?? '{}')).toEqual({ path: 'report', template_id: 'default' })
    expect(post?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)

    // The screen shows records, so it reads the artefact list again rather
    // than trusting the receipt the POST handed back.
    await waitFor(() => {
      expect(fake.requestsTo('/artifacts').length).toBeGreaterThan(readsBefore)
    })
    expect(screen.queryByText(/The service refused that/)).toBeNull()
  })

  it('shows the service’s refusal when the task has nothing to carry', async () => {
    /**
     * This is the ordinary case: no operation writes an evidence record, so a
     * fresh task is refused and **nothing is written**. A screen that showed a
     * report it did not have, or that swallowed the reason, would be the failure
     * this test exists to catch.
     */
    fake.refuseReport = true
    render(<App />)
    const button = await screen.findByRole('button', { name: 'Render the report' })

    fireEvent.click(button)

    expect(await screen.findByText(/The service refused that/)).toBeInTheDocument()
    expect(screen.getByText(/nothing a report may carry/)).toBeInTheDocument()
    expect(fake.reportRenders).toBe(1)
    // The button comes back: a refusal is not a broken page.
    const again = await screen.findByRole('button', { name: 'Render the report' })
    expect(again).toBeEnabled()
  })
})

describe('the figure the workbench draws', () => {
  const SOURCE_ID = '0193f0a1-0000-7000-8000-0000000000b1'

  async function chooseMaterial(): Promise<void> {
    const material = await screen.findByLabelText('Material')
    fireEvent.change(material, { target: { value: SOURCE_ID } })
  }

  async function askThenGrant(): Promise<void> {
    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))
    const pending = await screen.findByText(/is pending\. Grant it in the Approval panel/)
    expect(pending).toBeInTheDocument()
    const capability = await screen.findByText('analysis.run')
    const row = capability.closest('li')
    expect(row).not.toBeNull()
    fireEvent.click(within(row as HTMLElement).getByRole('button', { name: 'Grant' }))
    await waitFor(() => {
      expect(screen.getByText('granted')).toBeInTheDocument()
    })
  }

  it('asks a question whose arguments are the selection the form states', async () => {
    /**
     * **The digest is the property.** The approval binds the arguments the run
     * will state, so the page must build the selection and the operator's own
     * parameters into one object and send exactly that object. A page that sent
     * the fields loose, or let the human paste a second selection, would ask
     * for a consent the run cannot match.
     */
    render(<App />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))

    await waitFor(() => {
      expect(fake.approvalRequests).toBe(1)
    })
    const post = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/approvals'),
    )
    expect(post).toBeDefined()
    expect(post?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
    const body = JSON.parse(post?.body ?? '{}') as ApprovalBody
    expect(body.capability).toBe('analysis.run')
    expect(body.root_id).toBe('source:0')
    expect(body.resource_key).toBe('core-04.pdf')
    expect(body.arguments).toEqual({
      path: 'core-04.pdf',
      operator_id: 'labcairn.analysis.grouped_aggregate',
      recipe: 'recipe.json',
      parameters: {
        aggregate: 'labcairn.analysis.mean@1.0.0',
        by: 'group',
        of: 'value',
        selection: {
          source_id: SOURCE_ID,
          content_sha256: 'c'.repeat(64),
          columns: ['group', 'value'],
          rows: { start: 2, end: 17 },
          missing: 'exclude',
        },
      },
    })
  })

  it('draws under the granted approval and shows the figure the service recorded', async () => {
    render(<App />)
    await chooseMaterial()
    await askThenGrant()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    await waitFor(() => {
      expect(fake.analysisRuns).toBe(1)
    })
    const post = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/analysis'),
    )
    expect(post).toBeDefined()
    const body = JSON.parse(post?.body ?? '{}') as AnalysisBody
    expect(body.approval_id).toBe('0193f0a1-0000-7000-8000-0000000000c3')
    expect(body.path).toBe('core-04.pdf')
    expect(body.operator_id).toBe('labcairn.analysis.grouped_aggregate')
    const parameters = body.parameters as { selection: { source_id: string } }
    expect(parameters.selection.source_id).toBe(SOURCE_ID)

    // The service's answer, not the page's guess: the result kind and the
    // receipt path it returned are what the screen says. Scoped to the
    // Figure panel, because the artefact list shows the same figure again.
    const figurePanel = (await screen.findByRole('heading', { name: 'Figure' })).closest('section')
    expect(figurePanel).not.toBeNull()
    const figure = within(figurePanel as HTMLElement)
    expect(figure.getByText(/GroupedResult/)).toBeInTheDocument()
    expect(figure.getByText(/analysis\/figure\.svg/)).toBeInTheDocument()
    expect(figure.getByText(/analysis\/manifest\.json/)).toBeInTheDocument()
  })

  it('shows the service’s refusal, because a refused run writes nothing', async () => {
    fake.refuseAnalysis = true
    render(<App />)
    await chooseMaterial()
    await askThenGrant()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    expect(await screen.findByText(/The service refused that/)).toBeInTheDocument()
    expect(screen.getByText(/approval_missing/)).toBeInTheDocument()
    expect(fake.analysisRuns).toBe(1)
  })

  it('reports a result that is not a figure as no figure, rather than inventing one', async () => {
    fake.figureless = true
    render(<App />)
    await chooseMaterial()
    await askThenGrant()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    expect(await screen.findByText(/no figure/)).toBeInTheDocument()
    expect(fake.analysisRuns).toBe(1)
  })
})

describe('the selected project', () => {
  const OTHER_TASK_ID = '0193f0a1-0000-7000-8000-000000000002'

  /** The fake with a second task in the store and a state for it. */
  function withSecondTask(): FakeApi {
    const switching = new FakeApi()
    const other: Task = {
      ...switching.state.task.task,
      task_id: OTHER_TASK_ID,
      title: 'The second task',
      goal: {
        objective: 'Check the second observation.',
        success_criterion: 'An answer that names its records.',
      },
    }
    switching.state.tasks = [...switching.state.tasks, other]
    switching.taskStates.set(OTHER_TASK_ID, { ...switching.state.task, task: other })
    return switching
  }

  it('moves the service binding, and then shows the task the service named', async () => {
    fake = withSecondTask()
    vi.stubGlobal('fetch', fake.fetch)
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Select' }))

    // The page asked the service, and the heading is the service's answer
    // read again — not a class the page put on a row.
    expect(await screen.findByRole('heading', { name: 'The second task' })).toBeInTheDocument()
    expect(fake.state.health.task_id).toBe(OTHER_TASK_ID)
    const post = fake.requests.find(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === '/task/select',
    )
    expect(post?.body).toBe(JSON.stringify({ task_id: OTHER_TASK_ID }))
    expect(post?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
    expect(await screen.findByText('selected')).toBeInTheDocument()
  })

  it('does not change the bound task when the service refuses the selection', async () => {
    fake = withSecondTask()
    vi.stubGlobal('fetch', fake.fetch)
    render(<App />)
    await screen.findByRole('button', { name: 'Select' })

    // The row is stale: the store no longer holds the task it names.
    fake.taskStates.delete(OTHER_TASK_ID)
    fireEvent.click(screen.getByRole('button', { name: 'Select' }))

    expect(await screen.findByText(/The service refused that/)).toBeInTheDocument()
    expect(screen.getByText(/no Task row for/)).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'What the sediment record says about the winter' }),
    ).toBeInTheDocument()
  })
})

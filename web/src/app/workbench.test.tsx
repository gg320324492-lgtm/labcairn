import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { RenderResult } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { apiUrl } from '../api/base'
import type { AnalysisBody, ApprovalBody, Task } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { REPORT_FIRST_PASS_NOTICE } from '../report/firstPassNotice'
import { SKILL_TEXT } from '../skills/copy'
import { englishLayerOn } from '../test/englishLayer'
import {
  ARTEFACT_CONTENT_MARKER,
  FakeApi,
  FAKE_TOKEN,
  SECOND_PROJECT_ID,
  reportReceipt,
} from '../test/fakeApi'
import { navigate } from './router'
import { TEXT } from './strings'

/**
 * The frame, tested against a fake of the local API at the network
 * boundary.
 *
 * The fake answers `fetch`, so everything between the screen and the wire is
 * the real thing: the client, the paths, the session scheme and the views.
 * What is being checked is the properties the work order states, and each
 * one is checked by breaking it — see the mutation table in the report.
 *
 * **Where the panels are.** The frame draws one screen at a time, and the
 * panels the task's record is read from are mounted in the record sheet;
 * a test about one of those opens the sheet first.
 */

let fake: FakeApi

englishLayerOn()

beforeEach(() => {
  // The page opens on the home workbench, which has its own frame; this
  // file is about the revision frame, so its tests start on a revision
  // screen (ui-spec §4.5). `homeFrame.test.tsx` is the home's.
  window.history.replaceState(null, '', '#/manuscripts')
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  // The address is the browser's; one test's screen is not the next test's.
  window.history.replaceState(null, '', '/')
})

/** Render the page, and open the record sheet the reused panels are mounted in. */
async function renderWithRecord(tab?: string): Promise<RenderResult> {
  const result = render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: TEXT.topBar.record }))
  if (tab !== undefined) {
    openTab(tab)
  }
  return result
}

/** Open one of the record sheet's four tabs. */
function openTab(name: string): void {
  fireEvent.click(screen.getByRole('tab', { name }))
}

/** The record sheet's tab a panel is read from, by the panel's own heading. */
const TAB_OF_PANEL: Readonly<Record<string, string>> = {
  Events: TEXT.sheet.tabs.events,
  Plan: TEXT.sheet.tabs.plan,
  Steps: TEXT.sheet.tabs.plan,
  'Source anchors': TEXT.sheet.tabs.artefacts,
  Evidence: TEXT.sheet.tabs.artefacts,
  Artefacts: TEXT.sheet.tabs.artefacts,
  Revisions: TEXT.sheet.tabs.artefacts,
  'Version select': TEXT.sheet.tabs.artefacts,
  Approval: TEXT.sheet.tabs.approvals,
  Figure: TEXT.sheet.tabs.approvals,
}

describe('the frame', () => {
  it('draws the one screen the address names, and no other', async () => {
    render(<App />)

    // The tests here start on the manuscript list, and nothing else is
    // stacked under it.
    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: TEXT.review.label })).toBeNull()
    expect(screen.queryByRole('region', { name: TEXT.apply.label })).toBeNull()

    navigate('review')
    // **Query the document on each poll.** The review screen draws a
    // pending section and then replaces it when the round lands; holding
    // the node findByRole returned can assert against a section that has
    // already been swapped out.
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    expect(screen.queryByRole('heading', { name: TEXT.home.projectsTitle })).toBeNull()
    expect(screen.queryByRole('region', { name: TEXT.apply.label })).toBeNull()

    navigate('apply')
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.apply.label })).toBeInTheDocument()
    })
    expect(screen.queryByRole('region', { name: TEXT.review.label })).toBeNull()
  })

  it('holds each reused panel in the tab the design names, and in no other', async () => {
    await renderWithRecord()

    for (const tab of Object.values(TEXT.sheet.tabs)) {
      openTab(tab)
      const panel = screen.getByRole('tabpanel', { name: tab })

      // A panel's own headings arrive with the reads it makes, and the page
      // is mounted through the account gate, so the first question can be
      // asked before those reads have answered. Wait for the headings this
      // tab is home to, so that a heading missing from here is missing and
      // not merely not drawn yet.
      for (const [heading, home] of Object.entries(TAB_OF_PANEL)) {
        if (home === tab) await within(panel).findByRole('heading', { name: heading })
      }

      for (const [heading, home] of Object.entries(TAB_OF_PANEL)) {
        // A heading may be drawn more than once — a panel names its sources in
        // subsections beside the panels that own the names — so the assertion
        // is that the panel is there, not that the word is alone on the page.
        const found = within(panel).queryAllByRole('heading', { name: heading })
        if (home === tab) {
          expect(found.length).toBeGreaterThan(0)
        } else {
          expect(found).toHaveLength(0)
        }
      }
    }
  })

  it('leaves the top bar and the screen underneath usable while the sheet is open', async () => {
    await renderWithRecord()

    // The sheet is beside the work, not over it: the screen underneath
    // changes when the address does, and the sheet is still there.
    navigate('review')
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    expect(screen.getByRole('dialog', { name: TEXT.sheet.title })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeEnabled()
  })

  it('draws one overlay at a time: opening settings puts the record away', async () => {
    // The popover and the sheet share the frame's one overlay slot. With
    // both open the popover drew on top of the sheet, and the sheet's tabs
    // underneath could not be reached — a reader who opened the second one
    // was not asking for two panels.
    await renderWithRecord()
    expect(screen.getByRole('dialog', { name: TEXT.sheet.title })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))

    expect(screen.getByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: TEXT.sheet.title })).toBeNull()
  })

  it('draws one overlay at a time: opening the record puts settings away', async () => {
    render(<App />)
    // The record control is waited for: the frame draws the bar once the
    // account gate has let the page through.
    const record = await screen.findByRole('button', { name: TEXT.topBar.record })
    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))
    expect(screen.getByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()

    fireEvent.click(record)

    expect(screen.getByRole('dialog', { name: TEXT.sheet.title })).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: TEXT.settings.title })).toBeNull()
  })
})

describe('the panel that reads for itself', () => {
  const DOSSIER_ID = '0193f0a1-0000-7000-8000-00000000d001'

  /** The dossier manifest the binding wrote, at the version named. */
  function manifest(inputVersion: string): string {
    return JSON.stringify({
      input_version_id: inputVersion,
      output_version_id: 'v-out',
      marked_receipt_id: 'r-marked',
      clean_receipt_id: 'r-clean',
      opinions: [
        {
          feedback_id: 'fb-method',
          location_state: 'located',
          anchor_status: 'matched',
          anchor_paragraph: 3,
        },
      ],
      decisions: [
        {
          feedback_id: 'fb-method',
          verdict: 'accepted',
          operator: 'reviewer',
          needs_evidence: false,
        },
      ],
      unresolved: [],
      handovers: [],
    })
  }

  it('reads when its tab is opened, and again when the cycle turns', async () => {
    // The binding's dossier is an artefact whose bytes the panel reads for
    // itself, with the workbench's cycle. The panel is in 产物; the sheet
    // opens on 事件.
    fake.state.artifacts.push({
      receipt: {
        ...reportReceipt(),
        receipt_id: DOSSIER_ID,
        relative_path: 'reports/dossier.json',
        producer_id: 'labcairn.papers.binding',
        media_type: 'application/json',
      },
      resource_key: 'reports/dossier.json',
    })
    fake.state.artefactContent = manifest('v-in-1')
    await renderWithRecord()

    // The panel has read while its tab is not the one showing: a tab that
    // is not showing is hidden, not unmounted.
    await waitFor(() => {
      expect(fake.artefactContentReads).toBeGreaterThan(0)
    })
    const readsBefore = fake.artefactContentReads

    // Open the tab: the panel is there, with the answer to the cycle it
    // was given.
    openTab(TEXT.sheet.tabs.artefacts)
    const panel = screen.getByRole('tabpanel', { name: TEXT.sheet.tabs.artefacts })
    expect(
      await within(panel).findByRole('heading', { name: 'Binding review' }),
    ).toBeInTheDocument()
    expect(within(panel).getByText(/input v-in-1/)).toBeInTheDocument()
    expect(within(panel).getByText('accepted, by reviewer')).toBeInTheDocument()

    // The cycle turns — an explicit action asks the workbench to read again —
    // and the panel asks its own question again, in the new cycle.
    fake.state.task.task.title = 'A title the service changed to'
    fake.state.artefactContent = manifest('v-in-2')
    openTab(TEXT.sheet.tabs.approvals)
    fireEvent.click(await screen.findByRole('button', { name: 'Grant' }))

    await waitFor(() => {
      expect(fake.artefactContentReads).toBeGreaterThan(readsBefore)
    })
    // The count moving says the panel asked again; the text says the answer
    // to the new cycle is the one drawn, which is the later of the two.
    expect(await within(panel).findByText(/input v-in-2/)).toBeInTheDocument()
  })
})

describe('the views', () => {
  it('draws the task the service returned', async () => {
    render(<App />)

    // The open manuscript is named in the top bar, and the home's card for
    // the project the frame's round names carries the same title.
    expect(
      await screen.findByRole('button', {
        name: 'What the sediment record says about the winter',
      }),
    ).toBeInTheDocument()
    expect(
      screen
        .getByRole('heading', { name: 'What the sediment record says about the winter' })
        .closest('article'),
    ).not.toBeNull()

    // The material, the plan and the stages are the record's: the material
    // rests under 产物 and the plan is under 计划.
    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.record }))
    openTab(TEXT.sheet.tabs.artefacts)
    expect(await screen.findByText('Sediment core 04.pdf')).toBeInTheDocument()
    expect(screen.getByText('anchor key core-04.pdf')).toBeInTheDocument()
    openTab(TEXT.sheet.tabs.plan)
    expect(
      screen.getByText(/Declared by labcairn.manuscript-revision-round.v1/),
    ).toBeInTheDocument()
    expect(screen.getAllByText('suggest').length).toBeGreaterThan(0)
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
        `${TEXT.frame.serviceUnanswered}the service is not answering on this port.`,
      ),
    ).toBeInTheDocument()
    // The rest of the page is the service's answer where it has one.
    expect(
      await screen.findByRole('button', {
        name: 'What the sediment record says about the winter',
      }),
    ).toBeInTheDocument()
  })

  it('reads the event stream, and says how it is connected', async () => {
    await renderWithRecord()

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

describe('the read cycle', () => {
  const BATCH_PATHS = [
    '/health',
    '/session',
    '/tasks',
    '/task',
    '/plan',
    '/steps',
    '/sources',
    '/artifacts',
    '/review/authorisation',
  ] as const

  function batchCounts(): Record<string, number> {
    return Object.fromEntries(BATCH_PATHS.map((path) => [path, fake.requestsTo(path).length]))
  }

  function futureAccount(): void {
    if (fake.account === null) return
    fake.account = {
      ...fake.account,
      session: { ...fake.account.session, idle_expires_at: '2027-01-09T09:00:00Z' },
    }
  }

  it('reads one batch on load, one per readAgain, and none on a render or keystroke', async () => {
    futureAccount()
    const { rerender } = render(<App />)
    await screen.findByRole('button', { name: 'What the sediment record says about the winter' })
    const loaded = batchCounts()
    expect(loaded).toEqual(Object.fromEntries(BATCH_PATHS.map((path) => [path, 1])))

    // A render alone does not read.
    rerender(<App />)
    expect(batchCounts()).toEqual(loaded)

    // A keystroke in the composer does not read.
    const box = screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    fireEvent.change(box, { target: { value: 'a' } })
    fireEvent.change(box, { target: { value: 'ab' } })
    fireEvent.change(box, { target: { value: 'abc' } })
    expect(batchCounts()).toEqual(loaded)

    // An explicit action turns the cycle: one batch, not one per endpoint.
    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.record }))
    openTab(TEXT.sheet.tabs.approvals)
    fireEvent.click(await screen.findByRole('button', { name: 'Grant' }))
    await waitFor(() => {
      expect(fake.requestsTo('/task').length).toBe(2)
    })
    // The session path is cached: the second batch asks for the eight other
    // endpoints once each and does not ask `/session` again.
    expect(batchCounts()).toEqual(
      Object.fromEntries(BATCH_PATHS.map((path) => [path, path === '/session' ? 1 : 2])),
    )
  })
})

describe('the UI holds no state', () => {
  it('shows what the service says, even when the service changes its mind', async () => {
    render(<App />)
    await screen.findByRole('button', { name: 'What the sediment record says about the winter' })

    fake.state.task.task.title = 'A title the service changed to'
    // An explicit action asks the workbench to read again; a render alone no
    // longer does.
    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.record }))
    openTab(TEXT.sheet.tabs.approvals)
    fireEvent.click(await screen.findByRole('button', { name: 'Grant' }))

    expect(
      await screen.findByRole('button', { name: 'A title the service changed to' }),
    ).toBeInTheDocument()
  })

  it("shows the database's state after a reload, not a cached one", async () => {
    const { unmount } = render(<App />)
    await screen.findByRole('button', { name: 'What the sediment record says about the winter' })

    fake.state.task.task.title = 'A title that only the reload can show'
    unmount()
    render(<App />)

    expect(
      await screen.findByRole('button', { name: 'A title that only the reload can show' }),
    ).toBeInTheDocument()
  })
})

describe('the session token', () => {
  it('is never in the DOM', async () => {
    await renderWithRecord()
    await screen.findByText('Sediment core 04.pdf')

    expect(document.body.innerHTML).not.toContain(FAKE_TOKEN)
    expect(document.body.textContent).not.toContain(FAKE_TOKEN)
  })

  it("is never in the browser's storage", async () => {
    await renderWithRecord()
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

    await renderWithRecord()
    await screen.findByText('Sediment core 04.pdf')

    expect(JSON.stringify(said)).not.toContain(FAKE_TOKEN)
  })

  it('is never in a URL', async () => {
    await renderWithRecord()
    await screen.findByText('Sediment core 04.pdf')

    for (const request of fake.requests) {
      expect(request.url).not.toContain(FAKE_TOKEN)
    }
  })
})

describe('the changes the workbench makes', () => {
  it('asks the service once, with the token in the header', async () => {
    await renderWithRecord(TEXT.sheet.tabs.approvals)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    await waitFor(() => {
      expect(screen.getAllByText('granted').length).toBeGreaterThan(0)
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
    await renderWithRecord(TEXT.sheet.tabs.approvals)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    expect(await screen.findByText(new RegExp(TEXT.frame.serviceRefused))).toBeInTheDocument()
    expect(screen.queryByText('granted')).toBeNull()
    expect(screen.getByRole('button', { name: 'Grant' })).toBeInTheDocument()
  })

  it('cannot be asked for twice while one is in flight', async () => {
    fake.grantDelayMs = 50
    await renderWithRecord(TEXT.sheet.tabs.approvals)
    const button = await screen.findByRole('button', { name: 'Grant' })

    fireEvent.click(button)

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Grant' })).toBeDisabled()
    })
    fireEvent.click(screen.getByRole('button', { name: 'Grant' }))

    await waitFor(() => {
      expect(screen.getAllByText('granted').length).toBeGreaterThan(0)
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

describe('the artefact preview', () => {
  it('shows a figure as an image, and never as an inline SVG', async () => {
    await renderWithRecord(TEXT.sheet.tabs.artefacts)

    // The figure belongs to the artefacts panel, and the claim is about that
    // panel: the frame's own icons are inline SVG and are not figures.
    const panel = (await screen.findByRole('heading', { name: 'Artefacts' })).closest('section')
    const image = await within(panel as HTMLElement).findByRole('img')
    expect(image).toHaveAttribute(
      'src',
      apiUrl('/artifacts/0193f0a1-0000-7000-8000-0000000000a1/content'),
    )
    expect((panel as HTMLElement).querySelector('svg')).toBeNull()
  })

  it('shows the report in a frame that can run nothing', async () => {
    await renderWithRecord()

    const frame = await screen.findByTitle('Preview of reports/report.html')
    expect(frame.tagName).toBe('IFRAME')
    expect(frame.getAttribute('sandbox')).toBe('')
    expect(frame).not.toHaveAttribute('srcdoc')
  })

  it("never reads an artefact's bytes into the page", async () => {
    await renderWithRecord()
    await screen.findByText('Sediment core 04.pdf')

    expect(fake.artefactContentReads).toBe(0)
    expect(document.body.innerHTML).not.toContain(ARTEFACT_CONTENT_MARKER)
  })
})

describe("the report's own limit", () => {
  it('is on the screen when a report is shown', async () => {
    await renderWithRecord(TEXT.sheet.tabs.artefacts)

    expect(await screen.findByText(REPORT_FIRST_PASS_NOTICE)).toBeInTheDocument()
  })
})

describe('where the workbench looks', () => {
  it('asks only for paths on its own origin', async () => {
    await renderWithRecord()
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
    await renderWithRecord(TEXT.sheet.tabs.artefacts)
    const button = await screen.findByRole('button', { name: TEXT.frame.renderReport })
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
    expect(screen.queryByText(new RegExp(TEXT.frame.serviceRefused))).toBeNull()
  })

  it('shows the service’s refusal when the task has nothing to carry', async () => {
    /**
     * This is the ordinary case: no operation writes an evidence record, so a
     * fresh task is refused and **nothing is written**. A screen that showed a
     * report it did not have, or that swallowed the reason, would be the failure
     * this test exists to catch.
     */
    fake.refuseReport = true
    await renderWithRecord(TEXT.sheet.tabs.artefacts)
    const button = await screen.findByRole('button', { name: TEXT.frame.renderReport })

    fireEvent.click(button)

    expect(await screen.findByText(new RegExp(TEXT.frame.serviceRefused))).toBeInTheDocument()
    expect(screen.getByText(/nothing a report may carry/)).toBeInTheDocument()
    expect(fake.reportRenders).toBe(1)
    // The button comes back: a refusal is not a broken page.
    const again = await screen.findByRole('button', { name: TEXT.frame.renderReport })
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
    const capability = await screen.findByText('Run an analysis')
    const row = capability.closest('li')
    expect(row).not.toBeNull()
    fireEvent.click(within(row as HTMLElement).getByRole('button', { name: 'Grant' }))
    await waitFor(() => {
      expect(screen.getAllByText('granted').length).toBeGreaterThan(0)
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
    await renderWithRecord(TEXT.sheet.tabs.approvals)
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
    expect(body.depends_on).toEqual(['c'.repeat(64)])
    expect(body.arguments).toEqual({
      path: 'core-04.pdf',
      operator_id: 'labcairn.analysis.grouped_aggregate',
      recipe: 'recipe.json',
      parameters: {
        aggregate: 'labcairn.analysis.mean@1.0.0',
        aggregate_parameters: {},
        by: 'group',
        of: 'value',
        selection: {
          source_id: SOURCE_ID,
          content_sha256: 'c'.repeat(64),
          columns: ['group', 'value'],
          rows: { kind: 'range', start: 2, end: 17 },
          missing: 'exclude',
        },
      },
    })
  })

  it('draws under the granted approval and shows the figure the service recorded', async () => {
    await renderWithRecord(TEXT.sheet.tabs.approvals)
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
    await renderWithRecord(TEXT.sheet.tabs.approvals)
    await chooseMaterial()
    await askThenGrant()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    expect(await screen.findByText(/The service refused that/)).toBeInTheDocument()
    expect(screen.getByText(/approval_missing/)).toBeInTheDocument()
    expect(fake.analysisRuns).toBe(1)
  })

  it('reports a result that is not a figure as no figure, rather than inventing one', async () => {
    fake.figureless = true
    await renderWithRecord(TEXT.sheet.tabs.approvals)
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

    // The switcher is the page's way between manuscripts: it lists what the
    // service holds, and choosing one asks the service to bind itself.
    fireEvent.click(
      await screen.findByRole('button', { name: 'What the sediment record says about the winter' }),
    )
    fireEvent.click(screen.getByRole('button', { name: 'The second task' }))

    // The page asked the service, and the name in the top bar is the
    // service's answer read again — not a class the page put on a row.
    expect(await screen.findByRole('button', { name: 'The second task' })).toBeInTheDocument()
    expect(fake.state.health.task_id).toBe(OTHER_TASK_ID)
    const post = fake.requests.find(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === '/task/select',
    )
    expect(post?.body).toBe(JSON.stringify({ task_id: OTHER_TASK_ID }))
    expect(post?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
    // The home's cards are the projects the service lists, and selecting a
    // task does not change which projects they are.
    expect(screen.getAllByRole('article')).toHaveLength(fake.state.projectCards.length)
  })

  it('moves the review desk to the selected task’s own project round', async () => {
    fake = withSecondTask()
    fake.reviewReadsAnswer = true
    fake.state.projectCards = fake.state.projectCards.map((card) =>
      card.project_id === SECOND_PROJECT_ID
        ? {
            ...card,
            task_id: OTHER_TASK_ID,
            latest_round:
              card.latest_round === null
                ? null
                : { ...card.latest_round, version_id: 'ver-second-02' },
          }
        : card,
    )
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    fake.reviewAssertions = {
      ...fake.reviewAssertions,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    vi.stubGlobal('fetch', fake.fetch)
    window.history.replaceState(null, '', '#/review')
    window.localStorage.clear()
    render(<App />)
    fireEvent.click(
      await screen.findByRole('button', { name: 'What the sediment record says about the winter' }),
    )
    fireEvent.click(screen.getByRole('button', { name: 'The second task' }))

    await waitFor(() => {
      expect(fake.state.health.task_id).toBe(OTHER_TASK_ID)
    })
    expect(await screen.findByRole('button', { name: 'The second task' })).toBeInTheDocument()
    await waitFor(() => {
      expect(
        fake.requests.some(
          (request) =>
            request.url.replace(/^\/api/, '') ===
            `/review/round?project_id=${SECOND_PROJECT_ID}&version_id=ver-second-02`,
        ),
      ).toBe(true)
    })
    window.localStorage.clear()
  })

  it('does not change the bound task when the service refuses the selection', async () => {
    fake = withSecondTask()
    vi.stubGlobal('fetch', fake.fetch)
    render(<App />)
    fireEvent.click(
      await screen.findByRole('button', { name: 'What the sediment record says about the winter' }),
    )

    // The row is stale: the store no longer holds the task it names.
    fake.taskStates.delete(OTHER_TASK_ID)
    fireEvent.click(screen.getByRole('button', { name: 'The second task' }))

    expect(await screen.findByText(new RegExp(TEXT.frame.serviceRefused))).toBeInTheDocument()
    expect(screen.getByText(/no Task row for/)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'What the sediment record says about the winter' }),
    ).toBeInTheDocument()
  })

  it('shows the derived display title instead of the stored placeholder', async () => {
    const switching = new FakeApi()
    const first: Task = {
      ...switching.state.task.task,
      title: 'pilot',
      display_title: 'The first manuscript’s opening paragraph',
      display_title_source: 'content_first_paragraph',
    }
    const other: Task = {
      ...first,
      task_id: OTHER_TASK_ID,
      title: 'Pilot revision round 2 (desensitised copy pilot-paper-002)',
      display_title: 'The second manuscript’s opening paragraph',
    }
    switching.state.task = { ...switching.state.task, task: first }
    switching.state.tasks = [first, other]
    switching.taskStates.set(OTHER_TASK_ID, { ...switching.state.task, task: other })
    fake = switching
    vi.stubGlobal('fetch', fake.fetch)
    render(<App />)

    const open = await screen.findByRole('button', {
      name: 'The first manuscript’s opening paragraph',
    })
    expect(screen.queryByText('pilot')).toBeNull()
    fireEvent.click(open)
    const second = screen.getByRole('button', {
      name: 'The second manuscript’s opening paragraph',
    })
    expect(screen.queryByText(/Pilot revision round 2/)).toBeNull()
    fireEvent.click(second)

    expect(
      await screen.findByRole('button', { name: 'The second manuscript’s opening paragraph' }),
    ).toBeInTheDocument()
  })
})

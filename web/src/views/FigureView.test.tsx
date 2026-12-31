import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { api } from '../api/client'
import { API_PATHS } from '../api/paths'
import type { SourceView } from '../api/generated'
import type { ApiRead } from '../app/useWorkbench'
import { forgetSessionToken } from '../api/session'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi } from '../test/fakeApi'
import { FigureView } from './FigureView'

/**
 * The figure panel, tested against a fake of the local API at the network
 * boundary.
 *
 * **Why this file exists.** The figure is the one panel that both asks a
 * question and spends the answer, and its refusals are of three different
 * kinds: the form's own (parameters that cannot be read), and the service's
 * (a run the consent does not cover). The panel had no test file, so a
 * change to either of its refusal sentences would have landed green.
 *
 * **Each witness quotes the words it watches.** The service's refusal is
 * compared as the service wrote it, not as "a refusal appeared" — a panel
 * that said "The service refused that:" and swallowed the reason would pass
 * a test that only looked for the prefix.
 */

/** The id of the material the fake's task is bound to. */
const SOURCE_ID = '0193f0a1-0000-7000-8000-0000000000b1'

let fake: FakeApi

englishLayerOn()

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The material the panel draws, read through the real client. */
async function sourcesRead(): Promise<ApiRead<SourceView[]>> {
  const data = await api.get<SourceView[]>(API_PATHS.sources)
  return { data, error: null }
}

/** Choose the material, so the panel has something to ask about. */
async function chooseMaterial(): Promise<void> {
  fireEvent.change(await screen.findByLabelText('Material'), {
    target: { value: SOURCE_ID },
  })
}

describe('the form’s own refusal', () => {
  it('says the parameters are not JSON, and sends nothing', async () => {
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.change(screen.getByLabelText('Operator parameters (JSON, without the selection)'), {
      target: { value: '{not json' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))

    expect(await screen.findByText(/parameters are not JSON:/)).toBeInTheDocument()
    expect(fake.approvalRequests).toBe(0)
    expect(fake.requests.some((request) => request.method === 'POST')).toBe(false)
  })
})

describe('the figure the form asks for', () => {
  it('sends the selection shape and the material binding, and draws the figure', async () => {
    const sources = await sourcesRead()
    const source = sources.data?.[0]
    if (source === undefined) {
      throw new Error('the fake task is bound to a material')
    }
    render(<FigureView sources={sources} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))
    await waitFor(() => {
      expect(fake.approvalRequests).toBe(1)
      expect(screen.getByRole('button', { name: 'Draw the figure' })).toBeEnabled()
    })
    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    expect(await screen.findByText(/analysis\/figure\.svg/)).toBeInTheDocument()
    expect(screen.getByText(/analysis\/manifest\.json/)).toBeInTheDocument()
    expect(fake.analysisRuns).toBe(1)

    const approval = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/approvals'),
    )
    const approvalBody = JSON.parse(approval?.body ?? '{}') as {
      depends_on?: string[]
      arguments?: { parameters?: Record<string, unknown> }
    }
    expect(approvalBody.depends_on).toEqual([source.source.content_sha256])
    const askedParameters = approvalBody.arguments?.parameters as {
      aggregate_parameters?: unknown
      selection?: { rows?: unknown }
    }
    expect(askedParameters.aggregate_parameters).toEqual({})
    expect(askedParameters.selection?.rows).toEqual({ kind: 'range', start: 2, end: 17 })

    const analysis = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/analysis'),
    )
    const analysisBody = JSON.parse(analysis?.body ?? '{}') as {
      parameters?: {
        aggregate_parameters?: unknown
        selection?: { rows?: unknown }
      }
    }
    expect(analysisBody.parameters?.aggregate_parameters).toEqual({})
    expect(analysisBody.parameters?.selection?.rows).toEqual({
      kind: 'range',
      start: 2,
      end: 17,
    })
  })
})

describe('the service’s refusal', () => {
  it('shows the run refusal as the service wrote it, and draws no figure', async () => {
    // The ask lands, so the draw is a question the service was asked; the
    // run itself is refused because the approval does not cover it.
    fake.refuseAnalysis = true
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))
    await waitFor(() => {
      expect(fake.approvalRequests).toBe(1)
    })
    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    // The service's own sentence, not a generic failure: the consent that
    // does not cover the request is the fact a reader needs.
    expect(
      await screen.findByText(
        /analysis refused \(approval_missing\): the approval does not cover this exact request/,
      ),
    ).toBeInTheDocument()
    expect(screen.getByText(/Nothing was written\./)).toBeInTheDocument()
    expect(screen.queryByText(/GroupedResult/)).toBeNull()
    expect(fake.analysisRuns).toBe(1)
  })
})

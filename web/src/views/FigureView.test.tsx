import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { api } from '../api/client'
import { API_PATHS } from '../api/paths'
import type { SourceView } from '../api/generated'
import type { ApiRead } from '../app/useWorkbench'
import { forgetSessionToken } from '../api/session'
import { PANELS_EN } from '../app/strings'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi, RECIPE_TEMPLATE_FIXTURE } from '../test/fakeApi'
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

/** Ask for consent and wait until the form can draw. */
async function askForConsent(): Promise<void> {
  fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))
  await waitFor(() => {
    expect(fake.approvalRequests).toBe(1)
    expect(screen.getByRole('button', { name: 'Draw the figure' })).toBeEnabled()
  })
}

describe('the recipe precheck', () => {
  it('blocks the ask when the recipe is missing and shows a valid template', async () => {
    fake.recipeCheck = { state: 'missing', detail: "the recipe 'recipe.json' does not exist." }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(PANELS_EN.figure.recipeMissing('recipe.json'))
    expect(alert).toHaveTextContent(PANELS_EN.figure.recipeTemplate)
    expect(alert.querySelector('pre')).toHaveTextContent('"schema_version": 1')
    expect(alert.querySelector('pre')?.textContent).toBe(RECIPE_TEMPLATE_FIXTURE)
    expect(fake.approvalRequests).toBe(0)
    expect(fake.requests.some((request) => request.method === 'POST')).toBe(false)
    const precheck = fake.requests.find(
      (request) => request.method === 'GET' && request.url.includes('/analysis/recipe'),
    )
    expect(precheck?.url).toContain('/analysis/recipe?path=recipe.json')

    fireEvent.change(screen.getByLabelText('Recipe'), { target: { value: 'other.json' } })
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('reports an invalid recipe with the validation detail and the template', async () => {
    const detail = 'data.operator: Input should be a valid string'
    fake.recipeCheck = { state: 'invalid', detail }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: 'Ask for consent' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(PANELS_EN.figure.recipeInvalid('recipe.json', detail))
    expect(alert).toHaveTextContent(PANELS_EN.figure.recipeTemplate)
    expect(fake.approvalRequests).toBe(0)
  })

  it('asks for consent when the precheck says the recipe is ready', async () => {
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    await askForConsent()

    expect(await screen.findByText(PANELS_EN.figure.recipeReady('recipe.json'))).toBeInTheDocument()
    expect(
      await screen.findByText(/is pending\. Grant it in the Approval panel/),
    ).toBeInTheDocument()
  })
})

describe('the approval a failed draw leaves behind', () => {
  it('keeps the same approval for a retry when the refusal came before it was spent', async () => {
    fake.analysisRefusal = {
      reason: 'recipe_unreadable',
      message:
        "analysis refused (recipe_unreadable): the chart recipe 'recipe.json' could not be read.",
    }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()
    await askForConsent()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    const refusal = await screen.findByText(/analysis refused \(recipe_unreadable\)/)
    expect(refusal).toHaveTextContent(PANELS_EN.figure.approvalStillValid)
    expect(screen.getByRole('button', { name: 'Draw the figure' })).toBeEnabled()
    expect(fake.analysisRuns).toBe(1)

    fake.analysisRefusal = null
    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))
    await waitFor(() => {
      expect(fake.analysisRuns).toBe(2)
    })
    expect(await screen.findByText(/analysis\/figure\.svg/)).toBeInTheDocument()

    const posts = fake.requests.filter(
      (request) => request.method === 'POST' && request.url.endsWith('/analysis'),
    )
    expect(posts).toHaveLength(2)
    const approvalIds = posts.map(
      (request) => (JSON.parse(request.body ?? '{}') as { approval_id?: string }).approval_id,
    )
    expect(approvalIds[0]).toBe('0193f0a1-0000-7000-8000-0000000000c3')
    expect(approvalIds[1]).toBe(approvalIds[0])
  })

  it('asks for a fresh consent when the refusal spent the approval', async () => {
    fake.analysisRefusal = {
      reason: 'figure_refused',
      message:
        'analysis refused (figure_refused): the figure could not be drawn without missing glyphs.',
      consumed: true,
    }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()
    await askForConsent()

    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    const refusal = await screen.findByText(/analysis refused \(figure_refused\)/)
    expect(refusal).toHaveTextContent(PANELS_EN.figure.approvalSpent)
    expect(screen.getByRole('button', { name: 'Draw the figure' })).toBeDisabled()
    expect(screen.queryByText(/is pending\. Grant it in the Approval panel/)).toBeNull()
    const approval = fake.state.task.approvals.find(
      (item) => item.approval_id === '0193f0a1-0000-7000-8000-0000000000c3',
    )
    expect(approval?.state).toBe('consumed')
  })

  it('refuses to draw under an approval whose recipe path changed', async () => {
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()
    await askForConsent()

    fireEvent.change(screen.getByLabelText('Recipe'), { target: { value: 'other.json' } })
    fireEvent.click(screen.getByRole('button', { name: 'Draw the figure' }))

    expect(
      await screen.findByText(/The recipe path or request arguments changed/),
    ).toBeInTheDocument()
    expect(fake.analysisRuns).toBe(0)
    expect(screen.getByRole('button', { name: 'Draw the figure' })).toBeEnabled()
  })
})

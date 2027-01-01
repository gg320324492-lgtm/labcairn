import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { api } from '../api/client'
import { API_PATHS } from '../api/paths'
import type { SourceView } from '../api/generated'
import type { ApiRead } from '../app/useWorkbench'
import { applyEnglishChoice } from '../app/englishState'
import { forgetSessionToken } from '../api/session'
import { PANELS } from '../app/strings'
import { FakeApi } from '../test/fakeApi'
import { FigureView } from './FigureView'

/** The Chinese default copy for the recipe precheck and the retry state. */
const SOURCE_ID = '0193f0a1-0000-7000-8000-0000000000b1'

let fake: FakeApi

beforeEach(() => {
  applyEnglishChoice('off')
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

async function sourcesRead(): Promise<ApiRead<SourceView[]>> {
  const data = await api.get<SourceView[]>(API_PATHS.sources)
  return { data, error: null }
}

async function chooseMaterial(): Promise<void> {
  fireEvent.change(await screen.findByLabelText(PANELS.figure.material), {
    target: { value: SOURCE_ID },
  })
}

describe('the figure panel in Chinese', () => {
  it('shows the recipe repair and template before asking for consent', async () => {
    fake.recipeCheck = { state: 'missing', detail: "the recipe 'recipe.json' does not exist." }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: PANELS.figure.askForConsent }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(PANELS.figure.recipeMissing('recipe.json'))
    expect(alert).toHaveTextContent(PANELS.figure.recipeTemplate)
    expect(fake.approvalRequests).toBe(0)
  })

  it('says the approval is still valid after a refusal before it was spent', async () => {
    fake.analysisRefusal = {
      reason: 'recipe_unreadable',
      message:
        "analysis refused (recipe_unreadable): the chart recipe 'recipe.json' could not be read.",
    }
    render(<FigureView sources={await sourcesRead()} onChanged={() => {}} />)
    await chooseMaterial()

    fireEvent.click(screen.getByRole('button', { name: PANELS.figure.askForConsent }))
    await waitFor(() => {
      expect(fake.approvalRequests).toBe(1)
      expect(screen.getByRole('button', { name: PANELS.figure.drawTheFigure })).toBeEnabled()
    })
    fireEvent.click(screen.getByRole('button', { name: PANELS.figure.drawTheFigure }))

    const refusal = await screen.findByText(/recipe_unreadable/)
    expect(refusal).toHaveTextContent(PANELS.figure.approvalStillValid)
    expect(screen.getByRole('button', { name: PANELS.figure.drawTheFigure })).toBeEnabled()
  })
})

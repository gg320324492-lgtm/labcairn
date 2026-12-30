import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { TEXT } from '../app/strings'
import { resetSuggestionSource } from '../app/suggestionSource'
import type { RegistryModel } from '../models/contract'
import { ModelsProvider } from '../models/ModelsProvider'
import { resetModelSelection, setModelSelection } from '../models/selection'
import { useReviewRound } from '../app/useReviewRound'
import { FakeApi } from '../test/fakeApi'
import { ReviewDeskView } from './ReviewDeskView'

/**
 * The desk's suggestion loop, tested against a fake of the local API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so the client, the paths, the session scheme
 * and the panel are all the real thing.** What is checked here is the loop's
 * three states as the work order states them: a run's own account drawn on
 * the desk, a refused real run shown with its reason and its placeholder
 * fallback, and a failed run shown with retry and placeholder entries. The
 * default is checked too: the desk starts in placeholder mode, the mode that
 * spends nothing and sends nothing out of the machine.
 */

let fake: FakeApi

/** Render the desk and wait for the service's round to land. */
async function openDesk(
  props: Omit<React.ComponentProps<typeof ReviewDeskView>, 'round'> = {},
): Promise<void> {
  render(<Desk {...props} />)
  await screen.findByRole('navigation', { name: TEXT.review.opinionList })
}

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
  // The source is held for the life of the page, so each test starts from
  // the desk's own default rather than from what the last one chose.
  resetSuggestionSource()
  resetModelSelection()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The desk under the frame: the frame reads the round, and hands it in. */
function Desk({
  authorisation,
}: {
  readonly authorisation?: Parameters<typeof ReviewDeskView>[0]['authorisation']
}): JSX.Element {
  return <ReviewDeskView round={useReviewRound()} authorisation={authorisation ?? null} />
}

/** The run button, by either of its two names — idle, or in flight. */
function runButton(): HTMLButtonElement {
  return screen.getByRole('button', {
    name: new RegExp(`${TEXT.review.loopRun}|${TEXT.review.loopRunning}`),
  })
}

/** The body the client sent to `/review/suggest`, as the fake received it. */
function suggestBodies(): Array<Record<string, unknown>> {
  return fake.requests
    .filter((request) => request.method === 'POST' && request.url.includes('/review/suggest'))
    .map((request) => JSON.parse(request.body ?? '{}') as Record<string, unknown>)
}

/** The bodies the client sent to `POST /approvals`, in the order asked. */
function approvalBodies(): Array<Record<string, unknown>> {
  return fake.requests
    .filter((request) => request.method === 'POST' && request.url.endsWith('/approvals'))
    .map((request) => JSON.parse(request.body ?? '{}') as Record<string, unknown>)
}

/** How many times the round's opinions have been asked for. */
function opinionReads(): number {
  return fake.requests.filter((request) => request.url.includes('/review/opinions')).length
}

/** The workspace's authorisation record, as the workbench is handed it. */
const AUTHORISATION = {
  provider: 'minimax',
  model: 'MiniMax-M3.1-Flash',
  rootId: 'source:0',
  resourceKey: 'material/core-04.pdf',
}

/** The id the fake service mints for every consent question it is asked. */
const MINTED_APPROVAL_ID = '0193f0a1-0000-7000-8000-0000000000c3'

/** The opinions the fixture holds that a suggestion can be asked for. */
const LOCATABLE_IDS = [
  'fb-0193f0a1-0000-7000-8000-00000000c101',
  'fb-0193f0a1-0000-7000-8000-00000000c102',
  'fb-0193f0a1-0000-7000-8000-00000000c103',
  'fb-0193f0a1-0000-7000-8000-00000000c105',
]

describe('the review desk suggestion loop', () => {
  it('names the model the reader chose in the picker, in the run it starts', async () => {
    const models: RegistryModel[] = [
      {
        id: 'second',
        display_name: 'Second model',
        protocol: 'openai',
        available: true,
        note: null,
      },
    ]
    fake.state.models = models
    render(
      <ModelsProvider>
        <Desk />
      </ModelsProvider>,
    )
    // The registry has answered, so the first available model is the one the
    // requests carry until the reader chooses another.
    await waitFor(() => {
      expect(fake.requestsTo('/models')).toHaveLength(1)
    })
    setModelSelection('second')

    fireEvent.click(runButton())

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(1)
    })
    expect(suggestBodies()[0]?.model_id).toBe('second')
  })

  it('says no model when no registry answers the desk', async () => {
    await openDesk()

    fireEvent.click(runButton())

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(1)
    })
    expect(suggestBodies()[0]?.model_id).toBeNull()
  })

  it('defaults to placeholder mode, and the run the desk starts says so', async () => {
    await openDesk()

    const placeholder = screen.getByRole('radio', {
      name: new RegExp(TEXT.review.loopModePlaceholder),
    })
    expect(placeholder).toBeChecked()
    expect(
      screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }),
    ).not.toBeChecked()

    fireEvent.click(runButton())

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(1)
    })
    const body = suggestBodies()[0] ?? {}
    expect(body.mode).toBe('substitute')
    expect(body.project_id).toBe('proj-lc-p4-cap')
    expect(body.version_id).toBe('ver-baseline-04')
  })

  it('disables the real mode and says why when no authorisation reaches it', async () => {
    await openDesk()

    expect(
      screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }),
    ).toBeDisabled()
    expect(screen.getByText(TEXT.review.loopNoProvider)).toBeInTheDocument()
  })

  it('offers the real mode when the service reports an authorisation', async () => {
    await openDesk({ authorisation: AUTHORISATION })

    expect(
      screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }),
    ).toBeEnabled()
    expect(screen.queryByText(TEXT.review.loopNoProvider)).not.toBeInTheDocument()
  })

  it('draws the run record as counts and reasons, not request text', async () => {
    await openDesk()
    const readsBefore = opinionReads()

    fireEvent.click(runButton())

    const record = await screen.findByLabelText(TEXT.review.loopRecord)
    expect(record).toHaveTextContent(TEXT.review.loopMode)
    expect(record).toHaveTextContent('substitute')
    expect(record).toHaveTextContent('substitute-model')
    expect(record).toHaveTextContent(TEXT.review.loopRecorded)
    expect(record).toHaveTextContent('4')
    // A completed run names no stop condition, and the desk says so in words
    // rather than leaving the field blank.
    expect(record).toHaveTextContent(TEXT.review.loopStoppedNone)
    // The record is the account; the round's opinions are read again after
    // the run, because the run wrote them.
    await waitFor(() => {
      expect(opinionReads()).toBeGreaterThan(readsBefore)
    })
  })

  it('says a finished run skipped opinions rather than claiming every opinion walked', async () => {
    fake.suggestionRun = {
      ...fake.suggestionRun,
      stopped_reason: null,
      opinions_skipped: 2,
    }
    await openDesk()

    fireEvent.click(runButton())

    const record = await screen.findByLabelText(TEXT.review.loopRecord)
    expect(record).toHaveTextContent(TEXT.review.loopStoppedNoneWithSkipped(2))
    expect(record).not.toHaveTextContent(TEXT.review.loopStoppedNone)
  })

  it('shows a budget stop with its own words when the run stopped early', async () => {
    fake.suggestionRun = {
      ...fake.suggestionRun,
      stopped_reason: 'request_budget',
      requests_made: 3,
      suggestions_recorded: 3,
      opinions_skipped: 1,
    }
    await openDesk()

    fireEvent.click(runButton())

    const record = await screen.findByLabelText(TEXT.review.loopRecord)
    expect(record).toHaveTextContent(TEXT.review.loopStopRequestBudget)
    expect(record).toHaveTextContent(TEXT.review.loopSkipped)
    expect(record).toHaveTextContent('1')
  })

  it('asks for one approval per opinion before a real run, and presents the ids it got', async () => {
    await openDesk({ authorisation: AUTHORISATION })

    fireEvent.click(screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }))
    fireEvent.click(runButton())

    // **The ask comes first, one per locatable opinion.** The opinions whose
    // anchor covers no passage are not asked — there is nothing for a model
    // to rewrite, and an approval about nothing is consent spent for nothing.
    await waitFor(() => {
      expect(fake.approvalRequests).toBe(LOCATABLE_IDS.length)
    })
    expect(approvalBodies()).toHaveLength(LOCATABLE_IDS.length)

    // **The ids are keyed by the opinion's feedback_id** — the only key the
    // service's loop looks them up by — and each is one the service minted,
    // not one the page invented.
    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(1)
    })
    const body = suggestBodies()[0] ?? {}
    expect(body.mode).toBe('real')
    expect(body.approval_ids).toEqual(
      Object.fromEntries(LOCATABLE_IDS.map((feedbackId) => [feedbackId, MINTED_APPROVAL_ID])),
    )

    // **The asks precede the run, in the order the desk asked them.** A run
    // that started before its consents were written down would spend ids the
    // service never minted.
    const asked = fake.requests.filter((request) => request.url.endsWith('/approvals'))
    const ran = fake.requests.find((request) => request.url.includes('/review/suggest'))
    expect(asked.length).toBeGreaterThan(0)
    expect(ran).toBeDefined()
    expect(fake.requests.indexOf(asked[0]!)).toBeLessThan(fake.requests.indexOf(ran!))
    // The ask names the capability whose consent it is, the material, and
    // the excerpt the person is consenting to send.
    expect(approvalBodies()[0]?.capability).toBe('model.request')
    expect(approvalBodies()[0]?.resource_key).toBe(AUTHORISATION.resourceKey)
    expect(approvalBodies()[0]?.expires_at).not.toBe('')

    // **The grant sits between the ask and the run, and the run spends a
    // granted approval.** This is the property the shipped desk lacked: it
    // asked, then handed the ids straight to the run, and a run may spend
    // only a granted approval — so every opinion was refused with
    // `approval_refused` and nothing was recorded. The fake enforces the
    // service's rule, so a desk that skips the grant is refused here; this
    // assertion says the run was not refused, and the grant is in the
    // request stream before the run.
    expect(fake.refusedApprovalRuns).toBe(0)
    const grants = fake.requests.filter(
      (request) => request.method === 'POST' && request.url.endsWith('/grant'),
    )
    expect(grants).toHaveLength(LOCATABLE_IDS.length)
    expect(fake.requests.indexOf(grants[0]!)).toBeLessThan(fake.requests.indexOf(ran!))
  })

  it('asks for nothing on a placeholder run, which spends nothing', async () => {
    await openDesk({ authorisation: AUTHORISATION })

    fireEvent.click(runButton())

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(1)
    })
    expect(fake.approvalRequests).toBe(0)
    expect(approvalBodies()).toEqual([])
    expect((suggestBodies()[0] ?? {}).mode).toBe('substitute')
  })

  it('stops the run and draws the refusal when the ask is refused', async () => {
    fake.refuseApprovalAsks = true
    await openDesk({ authorisation: AUTHORISATION })

    fireEvent.click(screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }))
    fireEvent.click(runButton())

    // **No consent was granted, so nothing is spent.** The desk does not
    // call `review/suggest` with an id it was never given, and it does not
    // retry an ask the policy refused.
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.review.loopFailed)
    expect(alert).toHaveTextContent('permission_denied')
    expect(fake.suggestionRuns).toBe(0)
    expect(suggestBodies()).toEqual([])
    expect(screen.queryByLabelText(TEXT.review.loopRecord)).toBeNull()
  })

  it('shows the no-provider refusal with its reason, and offers the placeholder', async () => {
    fake.suggestionOutcome = 'no_provider'
    await openDesk({ authorisation: AUTHORISATION })

    fireEvent.click(screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }))
    fireEvent.click(runButton())

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.review.loopRefused)
    expect(alert).toHaveTextContent('model_suggestion_no_provider')
    expect(alert).toHaveTextContent(/no real-model transport is wired into this service/)
    // A refused real run offers the placeholder, and no retry of the same
    // mode — the service said no, and asking again the same way is not a way
    // out.
    expect(screen.queryByRole('button', { name: TEXT.review.loopRetry })).toBeNull()
    expect(screen.getByRole('button', { name: TEXT.review.loopUsePlaceholder })).toBeEnabled()

    fireEvent.click(screen.getByRole('button', { name: TEXT.review.loopUsePlaceholder }))

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(2)
    })
    expect((suggestBodies()[1] ?? {}).mode).toBe('substitute')
    // The mode choice follows the switch, so the next run is the placeholder's.
    expect(
      screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModePlaceholder) }),
    ).toBeChecked()
    await screen.findByLabelText(TEXT.review.loopRecord)
  })

  it('shows a failed run with its reason, and offers retry and placeholder', async () => {
    fake.suggestionOutcome = 'failure'
    await openDesk()

    fireEvent.click(runButton())

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.review.loopFailed)
    expect(alert).toHaveTextContent(/could not be reached/)
    // A failed run keeps both ways out: try the same mode again, or fall
    // back to the one that costs nothing.
    expect(screen.getByRole('button', { name: TEXT.review.loopRetry })).toBeEnabled()
    expect(screen.getByRole('button', { name: TEXT.review.loopUsePlaceholder })).toBeEnabled()
    expect(screen.queryByLabelText(TEXT.review.loopRecord)).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: TEXT.review.loopRetry }))

    await waitFor(() => {
      expect(fake.suggestionRuns).toBe(2)
    })
    expect((suggestBodies()[1] ?? {}).mode).toBe('substitute')
  })

  it('stands the run button down while a run is in flight', async () => {
    await openDesk()

    fireEvent.click(runButton())
    expect(runButton()).toBeDisabled()
    expect(runButton()).toHaveTextContent(TEXT.review.loopRunning)

    await screen.findByLabelText(TEXT.review.loopRecord)
    expect(runButton()).toBeEnabled()
  })

  it('cannot ask the external model for anything without an authorisation record', async () => {
    await openDesk()

    expect(
      screen.getByRole('radio', { name: new RegExp(TEXT.review.loopModeExternal) }),
    ).toBeDisabled()
    expect(screen.getByText(TEXT.review.loopNoProvider)).toBeInTheDocument()
  })
})

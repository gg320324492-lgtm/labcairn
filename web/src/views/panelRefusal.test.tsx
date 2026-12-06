import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import type { ApiError } from '../api/client'
import type { ApiRead } from '../app/useWorkbench'
import { applyEnglishChoice } from '../app/englishState'
import { PlanView } from './PlanView'

/**
 * The frame every read-only panel is drawn in, when the read fails.
 *
 * **Why this file exists.** Eight panels — Projects, Plan, Steps, Sources,
 * Artefacts, Revisions, Evidence, Approval — render their read failure
 * through one shared sentence in `Panel.tsx`, and no test asserted it: a
 * change to that sentence, or a panel that swallowed the error and drew an
 * empty state instead, would have landed green. The frame is the largest
 * single refusal surface in the workbench.
 *
 * **The witness quotes the service's own words.** The failure the frame
 * draws is the service's message passed through verbatim, so the test
 * compares that message rather than "an error appeared".
 *
 * **The label is the layer's, and the message is not.** Since step 8 the
 * label that says the service did not answer comes from the panels' table
 * and follows 英文对照; the message after it is the service's own and is
 * drawn as it arrived in both modes. So the same failure is drawn twice
 * here — once in the default mode, once with the layer switched on without
 * a reload — and the message is the same text in both.
 */

/** What the service said, in the service's words. */
const SERVICE_MESSAGE = 'the plan names no stage this task has.'

/** A read that failed, with the service's own reason and message. */
function failedRead(): ApiRead<never> {
  const error: ApiError = {
    reason: 'arguments_invalid',
    message: SERVICE_MESSAGE,
  }
  return { data: null, error }
}

/**
 * Turn the layer on or off, and let the panels re-read.
 *
 * The attribute's observer fires in a microtask, so the act callback yields
 * once: every mounted panel re-reads inside act rather than after it.
 */
async function switchLayer(choice: 'on' | 'off'): Promise<void> {
  await act(async () => {
    applyEnglishChoice(choice)
    await Promise.resolve()
  })
}

afterEach(() => {
  applyEnglishChoice('off')
})

describe('a read that failed', () => {
  it('says the service did not answer, in the service’s words', () => {
    render(<PlanView plan={failedRead()} />)

    expect(screen.getByText(`服务未应答这一项：${SERVICE_MESSAGE}`)).toBeInTheDocument()
  })

  it('draws no data beside the failure', () => {
    render(<PlanView plan={failedRead()} />)

    // An empty state drawn beside a failure would say "nothing to show"
    // where the truth is "the service did not answer".
    expect(screen.queryByText(/声明（摘要/)).toBeNull()
    expect(screen.queryAllByRole('listitem')).toHaveLength(0)
  })

  it('keeps the service’s words and changes only the label when the layer is switched on', async () => {
    render(<PlanView plan={failedRead()} />)
    expect(screen.getByText(`服务未应答这一项：${SERVICE_MESSAGE}`)).toBeInTheDocument()

    await switchLayer('on')

    expect(
      screen.getByText(`The service did not answer this: ${SERVICE_MESSAGE}`),
    ).toBeInTheDocument()
    expect(screen.queryByText(`服务未应答这一项：${SERVICE_MESSAGE}`)).toBeNull()

    await switchLayer('off')

    expect(screen.getByText(`服务未应答这一项：${SERVICE_MESSAGE}`)).toBeInTheDocument()
  })
})

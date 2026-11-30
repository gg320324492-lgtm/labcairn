import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { ApiError } from '../api/client'
import type { ApiRead } from '../app/useWorkbench'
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
 */

/** A read that failed, with the service's own reason and message. */
function failedRead(): ApiRead<never> {
  const error: ApiError = {
    reason: 'arguments_invalid',
    message: 'the plan names no stage this task has.',
  }
  return { data: null, error }
}

describe('a read that failed', () => {
  it('says the service did not answer, in the service’s words', () => {
    render(<PlanView plan={failedRead()} />)

    expect(
      screen.getByText('The service did not answer this: the plan names no stage this task has.'),
    ).toBeInTheDocument()
  })

  it('draws no data beside the failure', () => {
    render(<PlanView plan={failedRead()} />)

    // An empty state drawn beside a failure would say "nothing to show"
    // where the truth is "the service did not answer".
    expect(screen.queryByText(/Declared by/)).toBeNull()
    expect(screen.queryAllByRole('listitem')).toHaveLength(0)
  })
})

import { render, screen, within } from '@testing-library/react'
import type { JSX } from 'react'
import { describe, expect, it } from 'vitest'

import type { Approval, TaskState } from '../api/generated'
import { PANELS } from '../app/strings'
import type { ApiRead } from '../app/useWorkbench'
import { ApprovalView } from './ApprovalView'

/**
 * The approval panel, in the reader's words.
 *
 * **What is checked here is what a person who did not build the service
 * reads.** The request says what will happen and what is being asked of
 * them; the raw capability, resource key and arguments digest stay present
 * but folded under the details. Red when the panel goes back to printing
 * `model.request GRANTED` and a storage key as the whole story.
 */

const pendingApproval: Approval = {
  schema_version: 1,
  approval_id: 'appr-1',
  task_id: 'task-1',
  operation_id: 'op-1',
  capability: 'model.request',
  resource_key: 'pilot/LC-P4-PILOT/materials/spec.docx',
  args_digest: 'sha256:abc123',
  state: 'pending',
  expires_at: '2026-12-25T20:00:00+00:00',
}

const settledApproval: Approval = {
  ...pendingApproval,
  approval_id: 'appr-2',
  state: 'granted',
}

function stateWith(approvals: readonly Approval[]): ApiRead<TaskState> {
  return {
    data: { approvals: [...approvals] } as TaskState,
    error: null,
    pending: false,
  } as unknown as ApiRead<TaskState>
}

function Panel({ approvals }: { readonly approvals: readonly Approval[] }): JSX.Element {
  return (
    <ApprovalView
      state={stateWith(approvals)}
      onGrant={() => {
        /* the test does not send the grant */
      }}
      granting={false}
    />
  )
}

describe('the approval panel', () => {
  it('says what is being asked in the reader’s words, and keeps the raw fields in details', () => {
    render(<Panel approvals={[pendingApproval]} />)

    const words = PANELS.approval
    const row = screen.getByText(words.capability('model.request')).closest('li') as HTMLElement
    const body = within(row)
    expect(body.getByText(words.explain('model.request'))).toBeInTheDocument()
    expect(body.getByText(words.expires(pendingApproval.expires_at))).toBeInTheDocument()
    expect(body.getByRole('button', { name: words.grant })).toBeInTheDocument()
    // The verifiable facts are still there, inside the disclosure.
    const details = row.querySelector('details')
    expect(details).not.toBeNull()
    expect(details).toHaveTextContent('model.request')
    expect(details).toHaveTextContent(pendingApproval.resource_key)
    expect(details).toHaveTextContent(pendingApproval.args_digest)
    // The surface does not lead with the raw service vocabulary.
    expect(row.querySelector(':scope > .record__name')).toHaveTextContent(
      words.capability('model.request'),
    )
  })

  it('says what an answered request was, not the state-machine word alone', () => {
    render(<Panel approvals={[settledApproval]} />)

    const words = PANELS.approval
    expect(screen.getAllByText(words.state('granted')).length).toBeGreaterThan(0)
    expect(screen.getByText(words.capability('model.request'))).toBeInTheDocument()
  })
})

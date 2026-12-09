import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AccountsRoot } from './AccountsRoot'
import { ACCOUNT_TEXT, refusedSentence } from './strings'

/**
 * The gate, at the network boundary.
 *
 * The signed-out page is the sign-in sheet; a refused sign-in says so without
 * saying which half was wrong; and a successful sign-in mounts the page
 * behind the gate. The fake is `fetch`, so the client's paths, the service
 * token and the cookie mode are all exercised as they are in a browser.
 */

const POLICY = {
  password_min_length: 12,
  password_max_length: 128,
  code_length: 6,
  code_lifetime_minutes: 10,
  resend_cooldown_seconds: 60,
  max_code_attempts: 5,
  idle_timeout_minutes: 120,
  absolute_lifetime_days: 30,
}

const ACCOUNT = {
  account_id: 'acct_1',
  display_name: '林可',
  destination: 'l**e@example.com',
  created_at: '2026-12-10T09:00:00Z',
  password_changed_at: '2026-12-10T09:00:00Z',
  organization: { organization_id: 'org_1', display_name: 'Cairn Lab', role: 'owner' },
  session: {
    session_id: 'sess_1',
    stay_signed_in: false,
    created_at: '2026-12-10T09:00:00Z',
    idle_expires_at: '2026-12-10T11:00:00Z',
    absolute_expires_at: '2027-01-09T09:00:00Z',
  },
}

type Answer = { status: number; body: unknown }

function json(status: number, body: unknown): Answer {
  return { status, body }
}

function fakeFetch(answers: { signin?: Answer }): typeof fetch {
  return (async (input: RequestInfo | URL) => {
    const path = String(input)
    if (path === '/session') return Response.json({ token: 'service-token' })
    if (path === '/accounts/policy') return Response.json(POLICY)
    if (path === '/accounts/me') {
      return Response.json({ reason: 'session_missing', detail: '' }, { status: 401 })
    }
    if (path === '/accounts/signin') {
      const answer = answers.signin ?? json(200, { token: 'person-token', account: ACCOUNT })
      return Response.json(answer.body, { status: answer.status })
    }
    return Response.json({ reason: 'not_found', detail: path }, { status: 404 })
  }) as typeof fetch
}

beforeEach(() => {
  vi.stubGlobal('fetch', fakeFetch({}))
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the account gate', () => {
  it('draws the sign-in sheet when no session is held', async () => {
    render(
      <AccountsRoot>
        <main className="workbench">work</main>
      </AccountsRoot>,
    )
    expect(await screen.findByText(ACCOUNT_TEXT.signIn.title)).toBeInTheDocument()
    expect(screen.queryByText('work')).not.toBeInTheDocument()
  })

  it('does not say which half of the credentials was wrong', async () => {
    vi.stubGlobal(
      'fetch',
      fakeFetch({ signin: json(401, { reason: 'credentials_invalid', detail: 'no' }) }),
    )
    render(
      <AccountsRoot>
        <main className="workbench">work</main>
      </AccountsRoot>,
    )
    fireEvent.change(await screen.findByLabelText(ACCOUNT_TEXT.signIn.account), {
      target: { value: 'nobody@example.com' },
    })
    fireEvent.change(screen.getByLabelText(ACCOUNT_TEXT.signIn.password), {
      target: { value: 'a wrong password' },
    })
    fireEvent.click(screen.getByRole('button', { name: ACCOUNT_TEXT.signIn.submit }))
    expect(await screen.findByText(refusedSentence('credentials_invalid'))).toBeInTheDocument()
    expect(screen.getByText('credentials_invalid')).toBeInTheDocument()
  })

  it('mounts the page after a successful sign-in', async () => {
    render(
      <AccountsRoot>
        <main className="workbench">work</main>
      </AccountsRoot>,
    )
    fireEvent.change(await screen.findByLabelText(ACCOUNT_TEXT.signIn.account), {
      target: { value: 'someone@example.com' },
    })
    fireEvent.change(screen.getByLabelText(ACCOUNT_TEXT.signIn.password), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: ACCOUNT_TEXT.signIn.submit }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
  })
})

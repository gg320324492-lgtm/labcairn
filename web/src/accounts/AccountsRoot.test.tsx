import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { TEXT } from '../app/strings'
import { forgetSessionToken, holdSessionPath, sessionPathValue } from '../api/session'
import { AccountsRoot } from './AccountsRoot'
import { t } from './copy'

/**
 * The gate, at the network boundary.
 *
 * The signed-out page is the sign-in sheet; a refused sign-in says so without
 * saying which half was wrong, and the password node is cleared; sign-up asks
 * for a code, offers the next step, and creates the account with the
 * organization at the last step; a sign-out leaves the account this tab
 * remembers on the sign-in screen; and a session that has ended opens the
 * gate over the page, which stays mounted behind it. The fake is `fetch`, so
 * the client's paths, the service token and the cookie mode are all exercised
 * as they are in a browser.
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

function account(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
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
    ...overrides,
  }
}

type Answer = { status: number; body: unknown }

function json(status: number, body: unknown): Answer {
  return { status, body }
}

const SIGNED_OUT = json(401, { reason: 'session_missing', detail: '' })

interface Fake {
  readonly fetch: typeof fetch
  /** The bodies sent to the account routes, by path. */
  readonly sent: { path: string; body: unknown }[]
  /** Every request the page made, with its method and path. */
  readonly requests: { method: string; path: string }[]
}

function fakeFetch(
  answers: {
    me?: Answer[]
    signin?: Answer
    signup?: Answer
    signout?: Answer
    extend?: Answer
    invites?: Record<string, unknown>[]
  } = {},
): Fake {
  const sent: { path: string; body: unknown }[] = []
  const requests: { method: string; path: string }[] = []
  const invites = (answers.invites ?? []).map((invite) => ({ ...invite }))
  const me = [...(answers.me ?? [SIGNED_OUT])]
  function respond(input: RequestInfo | URL, init?: RequestInit): Response {
    const path = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
    const method = (init?.method ?? 'GET').toUpperCase()
    requests.push({ method, path })
    if (path === '/session') return Response.json({ token: 'service-token' })
    if (path === '/accounts/policy') return Response.json(POLICY)
    if (path === '/accounts/me') {
      const answer = me.shift() ?? SIGNED_OUT
      return Response.json(answer.body, { status: answer.status })
    }
    if (init?.body !== undefined) {
      sent.push({
        path,
        body: JSON.parse(
          typeof init.body === 'string' ? init.body : JSON.stringify(init.body),
        ) as unknown,
      })
    }
    if (path === '/organizations/invites') {
      if (method === 'GET') return Response.json(invites)
      if (method === 'POST') {
        const body = sent.at(-1)?.body as { role?: string; expires_in_hours?: number } | undefined
        const invite = {
          code: `INVITE0${invites.length + 1}`,
          role: body?.role ?? 'member',
          organization_id: 'org_1',
          organization_display_name: 'Cairn Lab',
          expires_at: '2027-01-09T09:00:00Z',
          revoked: false,
        }
        invites.unshift(invite)
        return Response.json(invite, { status: 201 })
      }
    }
    if (path.startsWith('/organizations/invites/') && method === 'DELETE') {
      const code = decodeURIComponent(path.slice('/organizations/invites/'.length))
      const found = invites.find((invite) => invite.code === code)
      if (found !== undefined) found.revoked = true
      return Response.json({ ok: true })
    }
    if (path === '/accounts/me/session/extend') {
      const answer =
        answers.extend ??
        json(200, {
          ...(account().session as Record<string, unknown>),
          idle_expires_at: '2026-12-10T13:00:00Z',
        })
      return Response.json(answer.body, { status: answer.status })
    }
    if (path === '/accounts/verifications') {
      return Response.json({
        challenge_id: 'chal_1',
        destination: 'l***o@example.com',
        purpose: 'signup',
        expires_in_minutes: 10,
        resend_after_seconds: 60,
        code_length: 6,
      })
    }
    if (path.startsWith('/accounts/invites/')) {
      return Response.json({
        code: path.slice('/accounts/invites/'.length),
        role: 'member',
        organization_id: 'org_2',
        organization_display_name: 'Cairn Lab',
        expires_at: '2027-01-09T09:00:00Z',
        revoked: false,
      })
    }
    if (path === '/accounts/signin') {
      const answer = answers.signin ?? json(200, { account: account() })
      return Response.json(answer.body, { status: answer.status })
    }
    if (path === '/accounts/signup') {
      const answer = answers.signup ?? json(200, { account: account() })
      return Response.json(answer.body, { status: answer.status })
    }
    if (path === '/accounts/signout') {
      const answer = answers.signout ?? json(204, null)
      return new Response(null, { status: answer.status })
    }
    return Response.json({ reason: 'not_found', detail: path }, { status: 404 })
  }
  // The client awaits a promise; nothing here is asynchronous, so the answer
  // is wrapped rather than the function declared `async`.
  const fetchFake = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> =>
    Promise.resolve(respond(input, init))
  return { fetch: fetchFake, sent, requests }
}

function renderRoot(): void {
  render(
    <AccountsRoot>
      <main className="workbench">work</main>
    </AccountsRoot>,
  )
}

beforeEach(() => {
  window.location.hash = ''
})

afterEach(() => {
  vi.unstubAllGlobals()
  forgetSessionToken()
})

describe('the account gate', () => {
  it('draws the sign-in sheet when no session is held', async () => {
    vi.stubGlobal('fetch', fakeFetch().fetch)
    renderRoot()
    expect(await screen.findByRole('heading', { name: t('signin.title') })).toBeInTheDocument()
    expect(screen.queryByText('work')).not.toBeInTheDocument()
  })

  it('does not say which half of the credentials was wrong, and keeps no password', async () => {
    vi.stubGlobal(
      'fetch',
      fakeFetch({ signin: json(401, { reason: 'credentials_invalid', detail: 'no' }) }).fetch,
    )
    renderRoot()
    fireEvent.change(await screen.findByLabelText(t('signin.field.account')), {
      target: { value: 'nobody@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a wrong password' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signin.action.submit') }))
    expect(await screen.findByText(t('signin.error.credentials.title'))).toBeInTheDocument()
    expect(screen.getByText('credentials_invalid')).toBeInTheDocument()
    expect(screen.getByLabelText(t('signin.field.password'))).toHaveValue('')
  })

  it('mounts the page after a successful sign-in', async () => {
    vi.stubGlobal('fetch', fakeFetch().fetch)
    holdSessionPath('/tmp/old-session-token')
    renderRoot()
    fireEvent.change(await screen.findByLabelText(t('signin.field.account')), {
      target: { value: 'someone@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signin.action.submit') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    expect(sessionPathValue()).toBeNull()
  })

  it('signs in when /session refuses the signed-out page in hosted mode', async () => {
    const base = fakeFetch()
    const seen: { path: string; init: RequestInit | undefined }[] = []
    let signedIn = false
    vi.stubGlobal('fetch', (input: RequestInfo | URL, init?: RequestInit) => {
      const path = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
      seen.push({ path, init })
      if (path === '/session' && !signedIn) {
        return Promise.resolve(
          Response.json(
            { reason: 'session_missing', detail: 'no account session was presented' },
            { status: 401 },
          ),
        )
      }
      if (path === '/accounts/signin') signedIn = true
      return base.fetch(input, init)
    })
    renderRoot()
    fireEvent.change(await screen.findByLabelText(t('signin.field.account')), {
      target: { value: 'someone@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signin.action.submit') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    const sessionRequest = seen.find((entry) => entry.path === '/session')
    expect(sessionRequest?.init?.credentials).toBe('same-origin')
    const signInRequest = seen.find((entry) => entry.path === '/accounts/signin')
    expect(signInRequest?.init?.credentials).toBe('same-origin')
    expect(new Headers(signInRequest?.init?.headers).get('authorization')).toBeNull()
  })

  it('creates the account with its organization at the last step of sign-up', async () => {
    const fake = fakeFetch()
    vi.stubGlobal('fetch', fake.fetch)
    renderRoot()
    fireEvent.click(await screen.findByRole('button', { name: t('signin.action.create_account') }))
    fireEvent.change(screen.getByLabelText(t('signin.field.account')), {
      target: { value: 'linxiao@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    expect(
      await screen.findByRole('heading', { name: t('signup.title.verify') }),
    ).toBeInTheDocument()
    // The account does not exist yet, so the step does not claim to create it.
    expect(screen.getByRole('button', { name: t('signup.action.next') })).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(t('code.field')), { target: { value: '123456' } })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    fireEvent.change(await screen.findByLabelText(t('signup.field.organization_name')), {
      target: { value: '星海课题组' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.create_organization') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    expect(fake.sent.find((call) => call.path === '/accounts/signup')?.body).toEqual({
      challenge_id: 'chal_1',
      code: '123456',
      display_name: 'linxiao',
      password: 'a sentence of twelve',
      organization_name: '星海课题组',
      invite_code: null,
      stay_signed_in: false,
    })
  })

  it('asks for the display name at sign-up and sends what the reader chose', async () => {
    const fake = fakeFetch()
    vi.stubGlobal('fetch', fake.fetch)
    renderRoot()
    fireEvent.click(await screen.findByRole('button', { name: t('signin.action.create_account') }))
    fireEvent.change(screen.getByLabelText(t('signin.field.account')), {
      target: { value: 'linxiao@example.com' },
    })
    const displayName = screen.getByLabelText(t('account.field.display_name'))
    expect(displayName).toHaveValue('linxiao')
    fireEvent.change(displayName, { target: { value: 'Lin Xiao' } })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    await screen.findByRole('heading', { name: t('signup.title.verify') })
    fireEvent.change(screen.getByLabelText(t('code.field')), { target: { value: '123456' } })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    expect(await screen.findByText(TEXT.accountMore.sharing)).toBeInTheDocument()
    fireEvent.change(await screen.findByLabelText(t('signup.field.organization_name')), {
      target: { value: '星海课题组' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.create_organization') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    expect(fake.sent.find((call) => call.path === '/accounts/signup')?.body).toMatchObject({
      display_name: 'Lin Xiao',
      organization_name: '星海课题组',
    })
  })

  it('shows which organization an invite code is for before it asks anything about the reader', async () => {
    const fake = fakeFetch()
    vi.stubGlobal('fetch', fake.fetch)
    renderRoot()
    fireEvent.click(await screen.findByRole('button', { name: t('signin.action.join_with_code') }))
    fireEvent.change(screen.getByLabelText(t('signup.field.invite_code')), {
      target: { value: 'INVITE01' },
    })
    // The choice and the form's button carry the same words; the form's is the submit.
    fireEvent.click(document.querySelector('button[type=submit]') as HTMLElement)
    expect(
      await screen.findByText(t('signup.join.resolved', { organization: 'Cairn Lab' })),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    fireEvent.change(await screen.findByLabelText(t('signin.field.account')), {
      target: { value: 'linxiao@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.next') }))
    fireEvent.change(await screen.findByLabelText(t('code.field')), { target: { value: '123456' } })
    // The invite order ends on the verification, and that step creates the account.
    fireEvent.click(screen.getByRole('button', { name: t('signup.action.verify') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    expect(fake.sent.find((call) => call.path === '/accounts/signup')?.body).toEqual({
      challenge_id: 'chal_1',
      code: '123456',
      display_name: 'linxiao',
      password: 'a sentence of twelve',
      organization_name: null,
      invite_code: 'INVITE01',
      stay_signed_in: false,
    })
  })

  it('does not offer the masked destination as a sign-in account after a sign-out', async () => {
    vi.stubGlobal('fetch', fakeFetch({ me: [json(200, account())] }).fetch)
    holdSessionPath('/tmp/old-session-token')
    window.location.hash = '#/account'
    renderRoot()
    // The way out is on the session tab; the tab is named in the address.
    fireEvent.click(await screen.findByRole('tab', { name: t('account.tab.session') }))
    expect(window.location.hash).toBe('#/account/session')
    fireEvent.click(await screen.findByRole('button', { name: t('account.action.sign_out') }))
    expect(await screen.findByText(t('signin.notice.signed_out'))).toBeInTheDocument()
    // The service only ever answered with the masked destination; a page
    // that prefilled it would submit an identifier no account holds.
    expect(screen.getByLabelText(t('signin.field.account'))).toHaveValue('')
    expect(screen.queryByRole('button', { name: t('signin.action.change_account') })).toBeNull()
    expect(sessionPathValue()).toBeNull()
  })

  it('offers the full account this tab signed in with after a sign-out', async () => {
    const fake = fakeFetch()
    vi.stubGlobal('fetch', fake.fetch)
    holdSessionPath('/tmp/old-session-token')
    renderRoot()
    fireEvent.change(await screen.findByLabelText(t('signin.field.account')), {
      target: { value: 'linxiao@example.com' },
    })
    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signin.action.submit') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())

    window.location.hash = '#/account/session'
    window.dispatchEvent(new Event('hashchange'))
    fireEvent.click(await screen.findByRole('button', { name: t('account.action.sign_out') }))
    expect(await screen.findByText(t('signin.notice.signed_out'))).toBeInTheDocument()

    const field = screen.getByLabelText(t('signin.field.account'))
    expect(field).toHaveValue('linxiao@example.com')
    expect(field).toHaveAttribute('readonly')
    expect(
      screen.getByRole('button', { name: t('signin.action.change_account') }),
    ).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(t('signin.field.password')), {
      target: { value: 'a sentence of twelve' },
    })
    fireEvent.click(screen.getByRole('button', { name: t('signin.action.submit') }))
    await waitFor(() => expect(screen.getByText('work')).toBeInTheDocument())
    const signIns = fake.sent.filter((call) => call.path === '/accounts/signin')
    expect(signIns.at(-1)?.body).toEqual({
      destination: 'linxiao@example.com',
      password: 'a sentence of twelve',
      stay_signed_in: false,
    })
  })

  it('opens the gate over the page when the session has ended, and later leaves it read-only', async () => {
    const ended = account({
      session: {
        session_id: 'sess_1',
        stay_signed_in: false,
        created_at: '2026-12-10T09:00:00Z',
        idle_expires_at: new Date(Date.now() - 60_000).toISOString(),
        absolute_expires_at: '2027-01-09T09:00:00Z',
      },
    })
    vi.stubGlobal(
      'fetch',
      fakeFetch({
        me: [json(200, ended), json(401, { reason: 'session_idle_expired', detail: '' })],
      }).fetch,
    )
    renderRoot()
    expect(
      await screen.findByRole('heading', { name: t('signin.title.reauth') }),
    ).toBeInTheDocument()
    // The account response is masked, so the gate does not prefill it as a
    // destination the reader could submit unchanged.
    expect(screen.getByLabelText(t('signin.field.account'))).toHaveValue('')
    expect(screen.getByText('work')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: t('gate.action.later') }))
    expect(screen.getByText(t('banner.expired'))).toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: t('signin.title.reauth') }),
    ).not.toBeInTheDocument()
  })

  it('shows the session expiry and stay-signed-in state, and extends the session', async () => {
    const fake = fakeFetch({ me: [json(200, account())] })
    vi.stubGlobal('fetch', fake.fetch)
    window.location.hash = '#/account/session'
    renderRoot()

    expect(await screen.findByRole('heading', { name: t('account.title') })).toBeInTheDocument()
    expect(screen.getByText(TEXT.accountMore.session.staySignedInNo)).toBeInTheDocument()
    expect(screen.getByText(TEXT.accountMore.session.idleExpiresAt)).toBeInTheDocument()
    expect(screen.getByText(TEXT.accountMore.session.absoluteExpiresAt)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: TEXT.accountMore.session.extend }))
    expect(await screen.findByText(TEXT.accountMore.session.extended)).toBeInTheDocument()
    expect(
      fake.requests.some(
        (request) => request.method === 'POST' && request.path === '/accounts/me/session/extend',
      ),
    ).toBe(true)
  })

  it('lists, creates and revokes invites on the organization tab', async () => {
    const fake = fakeFetch({
      me: [json(200, account())],
      invites: [
        {
          code: 'OLDINVITE',
          role: 'member',
          organization_id: 'org_1',
          organization_display_name: 'Cairn Lab',
          expires_at: '2027-01-09T09:00:00Z',
          revoked: false,
        },
      ],
    })
    vi.stubGlobal('fetch', fake.fetch)
    window.location.hash = '#/account/organization'
    renderRoot()

    expect(await screen.findByText(TEXT.accountMore.sharing)).toBeInTheDocument()
    expect(await screen.findByText('OLDINVITE')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: TEXT.accountMore.organization.create }))
    await waitFor(() => {
      expect(document.querySelector('.invites__created')?.textContent).toContain('INVITE02')
    })
    expect(fake.sent.find((call) => call.path === '/organizations/invites')?.body).toEqual({
      role: 'member',
      expires_in_hours: 168,
    })
    const revokeButtons = screen.getAllByRole('button', {
      name: TEXT.accountMore.organization.revoke,
    })
    fireEvent.click(revokeButtons[0] as HTMLElement)
    expect(await screen.findByText(TEXT.accountMore.organization.revokedStatus)).toBeInTheDocument()
    expect(
      fake.requests.some(
        (request) =>
          request.method === 'DELETE' && request.path.startsWith('/organizations/invites/'),
      ),
    ).toBe(true)
  })

  it('keeps invite management owner-only', async () => {
    const fake = fakeFetch({
      me: [
        json(
          200,
          account({
            organization: { organization_id: 'org_1', display_name: 'Cairn Lab', role: 'member' },
          }),
        ),
      ],
    })
    vi.stubGlobal('fetch', fake.fetch)
    window.location.hash = '#/account/organization'
    renderRoot()

    expect(await screen.findByText(TEXT.accountMore.organization.ownerOnly)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.accountMore.organization.create })).toBeNull()
    expect(fake.requests.some((request) => request.path === '/organizations/invites')).toBe(false)
  })
})

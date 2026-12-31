/**
 * The account routes, and the two credentials they use.
 *
 * **The service token is still the local service's.** Every request that
 * changes something presents it in `Authorization`, exactly as the rest of
 * the workbench does; it is fetched from the same origin's `/session`. In
 * hosted mode `/session` itself requires the signed-in account cookie, so
 * the public account-auth mutations (verification, sign-up, sign-in and
 * recovery) are sent without a service token when `/session` answers 401 to
 * the signed-out page; once signed in, the same-origin cookie lets `/session`
 * answer and the workbench reads the token as before.
 *
 * **The person's session is not held by this module at all.** The service
 * sets it as an `HttpOnly`, `SameSite=Strict` cookie, so nothing on the page
 * can read it and nothing needs to store it. A request simply carries the
 * cookie because it is same-origin (`credentials: 'same-origin'` is the
 * default, and it is stated here so that a later fetch does not lose it).
 *
 * A refused session is an event: the root listens for it and opens the gate
 * over the page. Making it an event rather than a return value means every
 * call site gets the behaviour without remembering to check.
 */

import { forgetSessionToken, holdSessionToken, sessionToken } from '../api/session'
import type { Account, Challenge, Invite, Policy, RefusalBody } from './types'

/** A refusal the service named, or the network's own failure. */
export class AccountError extends Error {
  readonly reason: string
  readonly status: number
  /** The service's own sentence, quoted as it answered. Empty when it sent none. */
  readonly detail: string
  /** The seconds a rate limit's `Retry-After` asked the page to wait, or `null`. */
  readonly retryAfter: number | null

  constructor(reason: string, status: number, detail = '', retryAfter: number | null = null) {
    super(reason)
    this.name = 'AccountError'
    this.reason = reason
    this.status = status
    this.detail = detail
    this.retryAfter = retryAfter
  }
}

/** The seconds a `Retry-After` header names, or `null` when it names none. */
function retryAfterOf(response: Response): number | null {
  const header = response.headers.get('Retry-After')
  if (header === null) return null
  const seconds = Number(header)
  return Number.isFinite(seconds) && seconds > 0 ? Math.ceil(seconds) : null
}

/** The reasons that mean "this session is over", not "this request was wrong". */
const SESSION_REASONS = new Set([
  'session_expired',
  'session_idle_expired',
  'session_revoked',
  'session_invalid',
])

type Listener = (reason: string) => void
let expiryListener: Listener | null = null

/** Register the one listener the gate is drawn from. */
export function onSessionExpired(listener: Listener): () => void {
  expiryListener = listener
  return () => {
    if (expiryListener === listener) expiryListener = null
  }
}

type CallOptions = { readonly allowMissingServiceToken?: boolean }

async function serviceToken(allowMissing = false): Promise<string | null> {
  const held = sessionToken()
  if (held !== null) return held
  const response = await fetch('/session', { credentials: 'same-origin' })
  if (response.status === 401) {
    if (allowMissing) return null
    throw new AccountError('session_missing', 401)
  }
  if (!response.ok) throw new AccountError('service_unreachable', response.status)
  const body = (await response.json()) as { token: string }
  holdSessionToken(body.token)
  return body.token
}

async function send(
  method: string,
  path: string,
  body?: unknown,
  options: CallOptions = {},
): Promise<Response> {
  const headers: Record<string, string> = {}
  if (method !== 'GET') {
    const token = await serviceToken(options.allowMissingServiceToken === true)
    if (token !== null) {
      headers['Authorization'] = `Bearer ${token}`
    }
    headers['Content-Type'] = 'application/json'
  }
  const init: RequestInit = { method, headers, credentials: 'same-origin' }
  if (body !== undefined) init.body = JSON.stringify(body)
  return fetch(path, init)
}

/**
 * One request that acts for the signed-in person, for a route outside this
 * module.
 *
 * **The two credentials are the ones every account-scoped route needs**, so
 * the Skills library's routes — the first such routes outside the account
 * surfaces — send them the same way: the person's session travels as the
 * cookie the browser already holds, and a change presents the service token.
 * The answer is handed back unread, because the refusal vocabularies differ
 * between the account routes (`{reason, detail}`) and the API's own
 * (`{reason, message}`) and the caller reads the one its route speaks.
 */
export async function signedInFetch(
  method: string,
  path: string,
  body?: unknown,
  options: CallOptions = {},
): Promise<Response> {
  let response = await send(method, path, body, options)
  if (response.status === 401) {
    const refusal = (await response
      .clone()
      .json()
      .catch(() => ({}))) as Partial<RefusalBody>
    if (refusal.reason === 'session_required') {
      // The service restarted and minted a new token; one retry, as the
      // workbench client does.
      forgetSessionToken()
      response = await send(method, path, body, options)
    }
  }
  return response
}

/** Tell the gate that a session was refused, when the reason says it is over. */
export function announceSessionExpired(reason: string): void {
  if (SESSION_REASONS.has(reason)) {
    expiryListener?.(reason)
  }
}

/** The reasons that mean "this session is over", for a caller that reads them. */
export { SESSION_REASONS }

async function call<T>(
  method: string,
  path: string,
  body?: unknown,
  options: { announceExpiry?: boolean } & CallOptions = {},
): Promise<T> {
  const response = await signedInFetch(method, path, body, options)
  if (response.status === 401) {
    const refusal = (await response.json().catch(() => ({}))) as Partial<RefusalBody>
    const reason = refusal.reason ?? 'session_invalid'
    if (options.announceExpiry !== false && SESSION_REASONS.has(reason)) {
      expiryListener?.(reason)
    }
    throw new AccountError(reason, 401, refusal.detail ?? '', retryAfterOf(response))
  }
  if (!response.ok) {
    const refusal = (await response.json().catch(() => ({}))) as Partial<RefusalBody>
    throw new AccountError(
      refusal.reason ?? 'request_refused',
      response.status,
      refusal.detail ?? '',
      retryAfterOf(response),
    )
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

// --------------------------------------------------------------------------- #
// the routes
// --------------------------------------------------------------------------- #

export const accounts = {
  policy: (): Promise<Policy> => call<Policy>('GET', '/accounts/policy'),

  me: (): Promise<Account> =>
    // The first read is how the page learns it is signed out; a 401 there is
    // not an expiry event and must not open a gate over the sign-in screen.
    call<Account>('GET', '/accounts/me', undefined, { announceExpiry: false }),

  requestCode: (destination: string, purpose: 'signup' | 'recovery'): Promise<Challenge> =>
    call<Challenge>(
      'POST',
      '/accounts/verifications',
      { destination, purpose },
      { allowMissingServiceToken: true },
    ),

  resendCode: (challengeId: string): Promise<Challenge> =>
    call<Challenge>(
      'POST',
      `/accounts/verifications/${encodeURIComponent(challengeId)}/resend`,
      {},
      { allowMissingServiceToken: true },
    ),

  signUp: (body: {
    challenge_id: string
    code: string
    display_name: string
    password: string
    organization_name?: string | null
    invite_code?: string | null
    stay_signed_in: boolean
  }): Promise<Account> =>
    call<{ account: Account }>('POST', '/accounts/signup', body, {
      allowMissingServiceToken: true,
    }).then((r) => r.account),

  signIn: (destination: string, password: string, staySignedIn: boolean): Promise<Account> =>
    call<{ account: Account }>(
      'POST',
      '/accounts/signin',
      {
        destination,
        password,
        stay_signed_in: staySignedIn,
      },
      { allowMissingServiceToken: true },
    ).then((r) => r.account),

  recover: (challengeId: string, code: string, newPassword: string): Promise<void> =>
    call<void>(
      'POST',
      '/accounts/recover',
      {
        challenge_id: challengeId,
        code,
        new_password: newPassword,
      },
      { allowMissingServiceToken: true },
    ),

  previewInvite: (code: string): Promise<Invite> =>
    call<Invite>('GET', `/accounts/invites/${encodeURIComponent(code)}`),

  listInvites: (): Promise<Invite[]> => call<Invite[]>('GET', '/organizations/invites'),

  createInvite: (role: 'owner' | 'member', expiresInHours: number): Promise<Invite> =>
    call<Invite>('POST', '/organizations/invites', {
      role,
      expires_in_hours: expiresInHours,
    }),

  revokeInvite: (code: string): Promise<void> =>
    call<void>('DELETE', `/organizations/invites/${encodeURIComponent(code)}`),

  join: (code: string): Promise<Account> =>
    call<Account>('POST', '/accounts/me/join', { invite_code: code }),

  updateName: (displayName: string): Promise<Account> =>
    call<Account>('PATCH', '/accounts/me', { display_name: displayName }),

  changePassword: (currentPassword: string, newPassword: string): Promise<void> =>
    call<void>('POST', '/accounts/me/password', {
      current_password: currentPassword,
      new_password: newPassword,
    }),

  extend: (): Promise<Account['session']> =>
    call<Account['session']>('POST', '/accounts/me/session/extend', {}),

  signOut: (): Promise<void> => call<void>('POST', '/accounts/signout', {}),
}

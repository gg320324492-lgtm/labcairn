import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { APPROVAL_ID, FakeApi, FAKE_TOKEN, urlOf } from '../test/fakeApi'
import { TEXT } from '../app/strings'
import { ApiFailure, ApiPathRefused, ApiRefusal, LabCairnClient, describeError } from './client'
import { forgetSessionToken, sessionPathValue, sessionToken } from './session'

/**
 * The client is the boundary where the rules are kept, so the tests are
 * about the boundary and not about the widgets above it.
 */

let fake: FakeApi
let client: LabCairnClient

beforeEach(() => {
  fake = new FakeApi()
  client = new LabCairnClient('')
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('reads', () => {
  it('asks for a path on its own origin and carries no token', async () => {
    await client.get('/task')

    expect(fake.requests).toHaveLength(1)
    expect(fake.requests[0]?.url).toBe('/task')
    expect(fake.requests[0]?.method).toBe('GET')
    expect(fake.requests[0]?.headers['authorization']).toBeUndefined()
  })

  it('never asks the session for the session response itself', async () => {
    await expect(client.get('/session')).rejects.toThrow(/sessionPath/)
    expect(fake.requests).toHaveLength(0)
  })

  it('asks for the session path once and then holds it', async () => {
    const first = await client.sessionPath()
    const second = await client.sessionPath()

    expect(first).toBe(second)
    expect(fake.requestsTo('/session')).toHaveLength(1)
    expect(sessionPathValue()).toBe(first)
  })

  it('asks for the session path again after the token is forgotten', async () => {
    await client.sessionPath()
    forgetSessionToken()
    await client.sessionPath()

    expect(fake.requestsTo('/session')).toHaveLength(2)
  })

  it('holds the session path when the token is fetched for a change', async () => {
    await client.post(`/approvals/${APPROVAL_ID}/grant`)
    expect(sessionPathValue()).not.toBeNull()

    await client.sessionPath()
    expect(fake.requestsTo('/session')).toHaveLength(1)
  })
})

describe('changes', () => {
  it('presents the token in the header and in no other place', async () => {
    await client.post(`/approvals/${APPROVAL_ID}/grant`)

    const request = fake.requests.find((entry) => entry.method === 'POST')
    expect(request?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)

    // Every header, not only the one the client is supposed to use: a second
    // header carrying the token is the kind of thing that gets added for a
    // debugging reason and forgotten, and the name of this test says there
    // is nowhere else for it to be.
    const carrying = Object.entries(request?.headers ?? {}).filter(([, value]) =>
      value.includes(FAKE_TOKEN),
    )
    expect(carrying.map(([name]) => name)).toEqual(['authorization'])

    expect(request?.url).not.toContain(FAKE_TOKEN)
    expect(request?.body ?? '').not.toContain(FAKE_TOKEN)
  })

  it('asks for the token once and then holds it', async () => {
    await client.post(`/approvals/${APPROVAL_ID}/grant`)
    await client.post(`/approvals/${APPROVAL_ID}/grant`)

    expect(fake.requestsTo('/session')).toHaveLength(1)
    expect(sessionToken()).toBe(FAKE_TOKEN)
  })

  it('asks the browser for the same-origin session cookie and no other origin', async () => {
    await client.post(`/approvals/${APPROVAL_ID}/grant`)

    const request = fake.requests.find((entry) => entry.method === 'POST')
    expect(request).toBeDefined()
    // The setting, not the effect. The page and the API share an origin in
    // production, so `same-origin` sends the account session cookie the
    // service set as `HttpOnly`; `include` would also send this origin's
    // cookie to a host named in a path. A stubbed `fetch` cannot see a real
    // cookie, which is why the setting is the thing observed here.
    expect(request?.credentials).toBe('same-origin')
    expect(request?.headers['cookie']).toBeUndefined()
  })

  it('asks the browser for no referrer', async () => {
    await client.post(`/approvals/${APPROVAL_ID}/grant`)

    const request = fake.requests.find((entry) => entry.method === 'POST')
    expect(request?.referrerPolicy).toBe('no-referrer')
  })
})

describe('hosted authentication', () => {
  /**
   * A stub for the hosted service's account requirement, as far as a stubbed
   * `fetch` can see it: a request that did not ask for same-origin
   * credentials arrives without the `HttpOnly` session cookie and is
   * answered 401 `session_missing`, the way `request_context` answers when
   * no account session was presented. `/session` is the service's own token;
   * this stub leaves it open so the token fetch is not the subject of these
   * two tests.
   */
  function hostedFetch(api: FakeApi): typeof fetch {
    return async (input, init) => {
      if (urlOf(input) !== '/session' && init?.credentials !== 'same-origin') {
        return new Response(
          JSON.stringify({ reason: 'session_missing', detail: 'no account session was presented' }),
          { status: 401, headers: { 'Content-Type': 'application/json' } },
        )
      }
      return api.fetch(input, init)
    }
  }

  it('reads /tasks in a signed-in session instead of being refused as session_missing', async () => {
    vi.stubGlobal('fetch', hostedFetch(fake))

    const tasks = await client.get<unknown[]>('/tasks')

    expect(Array.isArray(tasks)).toBe(true)
    const read = fake.requests.find((entry) => entry.url === '/tasks')
    expect(read?.credentials).toBe('same-origin')
    // The person's session is the cookie; the service token stays off reads.
    expect(read?.headers['authorization']).toBeUndefined()
  })

  it('carries the same-origin setting on the event stream and on changes', async () => {
    vi.stubGlobal('fetch', hostedFetch(fake))

    const stream = await client.stream('/events/stream')
    expect(stream.status).toBe(200)
    await stream.body?.cancel()
    await client.post(`/approvals/${APPROVAL_ID}/grant`)

    for (const request of fake.requests) {
      expect(request.credentials).toBe('same-origin')
    }
    const change = fake.requests.find((entry) => entry.method === 'POST')
    expect(change?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
  })

  it('reads /session with the same-origin cookie after sign-in', async () => {
    let signedIn = false
    const seen: { url: string; credentials: RequestCredentials | undefined }[] = []
    vi.stubGlobal('fetch', (input: RequestInfo | URL, init?: RequestInit) => {
      const url = urlOf(input)
      seen.push({ url, credentials: init?.credentials })
      if (url === '/session') {
        if (!signedIn) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                reason: 'session_missing',
                detail: 'no account session was presented',
              }),
              { status: 401, headers: { 'Content-Type': 'application/json' } },
            ),
          )
        }
        return Promise.resolve(
          new Response(JSON.stringify({ token: 'hosted-token', path: '/tmp/session-token' }), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        )
      }
      return Promise.resolve(
        new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } }),
      )
    })

    await expect(client.sessionPath()).rejects.toBeInstanceOf(ApiFailure)
    expect(seen).toEqual([{ url: '/session', credentials: 'same-origin' }])

    signedIn = true
    await expect(client.sessionPath()).resolves.toBe('/tmp/session-token')
    expect(sessionToken()).toBe('hosted-token')
  })
})

describe('the relative-path guard', () => {
  it('refuses a path that names a host, and sends nothing', async () => {
    await expect(client.get('https://example.com/collect')).rejects.toBeInstanceOf(ApiPathRefused)
    expect(fake.requests).toHaveLength(0)
  })

  it('refuses a protocol-relative path', async () => {
    await expect(client.get('//example.com/collect')).rejects.toBeInstanceOf(ApiPathRefused)
    expect(fake.requests).toHaveLength(0)
  })

  it('refuses a path that uses backslashes, which a browser reads as slashes', async () => {
    await expect(client.get('\\\\example.com\\collect')).rejects.toBeInstanceOf(ApiPathRefused)
    expect(fake.requests).toHaveLength(0)
  })

  it('refuses a path with any scheme, not only http', async () => {
    await expect(client.get('ftp://example.com/x')).rejects.toBeInstanceOf(ApiPathRefused)
    expect(fake.requests).toHaveLength(0)
  })
})

describe('refusals', () => {
  it("carries the service's reason and message", async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          new Response(JSON.stringify({ reason: 'session_required', message: 'no token' }), {
            status: 403,
            headers: { 'Content-Type': 'application/json' },
          }),
        ),
      ),
    )

    const failure = await client.get('/task').catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(ApiRefusal)
    expect((failure as ApiRefusal).reason).toBe('session_required')
    expect((failure as ApiRefusal).message).toBe('no token')
  })

  it('answers a status it does not understand as a failure, not as data', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(new Response('not json', { status: 500, statusText: 'Server Error' })),
      ),
    )

    const failure = await client.get('/task').catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(ApiFailure)
    expect((failure as ApiFailure).status).toBe(500)
  })

  it('says a 500 with no reason in words a reader can act on', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(new Response('not json', { status: 500, statusText: 'Server Error' })),
      ),
    )

    const failure = await client.get('/task').catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(ApiFailure)
    expect((failure as ApiFailure).message).toBe(TEXT.frame.serviceFailed(500))
    expect(describeError(failure)).toEqual({
      reason: null,
      message: TEXT.frame.serviceFailed(500),
    })
  })

  it('quotes the service’s own reason when a 500 names one', async () => {
    const message = 'the service could not answer this request: OperationalError: no such column'
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          new Response(JSON.stringify({ reason: 'internal_error', message }), {
            status: 500,
            headers: { 'Content-Type': 'application/json' },
          }),
        ),
      ),
    )

    const failure = await client.get('/task').catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(ApiRefusal)
    expect(describeError(failure)).toEqual({ reason: 'internal_error', message })
  })
})

describe('a refused token', () => {
  it('asks for a new token and makes the change once more', async () => {
    let posts = 0
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = urlOf(input)
        if (url === '/session') {
          return Promise.resolve(
            new Response(JSON.stringify({ token: 'new-token', path: 'p' }), {
              status: 200,
              headers: { 'Content-Type': 'application/json' },
            }),
          )
        }
        posts += 1
        if (posts === 1) {
          return Promise.resolve(
            new Response(JSON.stringify({ reason: 'session_required', message: 'no' }), {
              status: 401,
              headers: { 'Content-Type': 'application/json' },
            }),
          )
        }
        const headers = new Headers(init?.headers)
        expect(headers.get('authorization')).toBe('Bearer new-token')
        return Promise.resolve(
          new Response(JSON.stringify({ ok: true }), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        )
      }),
    )

    await expect(client.post(`/approvals/${APPROVAL_ID}/grant`)).resolves.toEqual({ ok: true })
    expect(posts).toBe(2)
    expect(sessionToken()).toBe('new-token')
    expect(sessionPathValue()).toBe('p')
  })

  it('stops after one retry rather than hammering a service that has said no', async () => {
    let posts = 0
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = urlOf(input)
        if (url === '/session') {
          return Promise.resolve(
            new Response(JSON.stringify({ token: 'new-token', path: 'p' }), {
              status: 200,
              headers: { 'Content-Type': 'application/json' },
            }),
          )
        }
        posts += 1
        return Promise.resolve(
          new Response(JSON.stringify({ reason: 'session_required', message: 'no' }), {
            status: 401,
            headers: { 'Content-Type': 'application/json' },
          }),
        )
      }),
    )

    await expect(client.post(`/approvals/${APPROVAL_ID}/grant`)).rejects.toBeInstanceOf(ApiRefusal)
    expect(posts).toBe(2)
  })
})

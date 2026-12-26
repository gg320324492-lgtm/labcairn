import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiFailure } from '../api/client'
import { TEXT } from '../app/strings'
import { listSkills } from './api'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('a 500 that names no reason', () => {
  it('is a readable failure, not “named no reason”', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(new Response('', { status: 500, statusText: 'Internal Server Error' })),
      ),
    )

    const failure = await listSkills().catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(ApiFailure)
    expect((failure as ApiFailure).message).toBe(TEXT.frame.serviceFailed(500))
    expect((failure as ApiFailure).message).not.toContain('named no reason')
  })
})

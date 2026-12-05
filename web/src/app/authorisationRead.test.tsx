import { renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { LabCairnClient } from '../api/client'
import type { ReviewAuthorisation } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { suggestionAuthorisation } from './authorisation'
import { useWorkbench } from './useWorkbench'

/**
 * The workbench's authorisation read, and the narrowing the desk sees.
 *
 * **The read is the property, not the shape.** The desk can only offer the
 * real mode if the workbench asks the service the question and hands the
 * answer on; a narrowing that was right and a read that was never made would
 * leave the desk disabled forever. So one test watches the request, and the
 * others watch the narrowing's refusal to guess.
 */

const AUTHORISATION: ReviewAuthorisation = {
  authorised: true,
  provider: 'minimax',
  model: 'MiniMax-M3.1-Flash',
  root_id: 'source:0',
  resource_key: 'material/core-04.pdf',
  expires_at: '2027-01-01T00:00:00+00:00',
}

/** A client that answers the authorisation read and settles everything else. */
function stubClient(answer: ReviewAuthorisation | null): {
  readonly client: LabCairnClient
  readonly paths: string[]
} {
  const paths: string[] = []
  const client = {
    get: vi.fn((path: string) => {
      paths.push(path)
      return Promise.resolve(path === API_PATHS.reviewAuthorisation ? answer : null)
    }),
    sessionPath: vi.fn(() => Promise.resolve('/session.json')),
  } as unknown as LabCairnClient
  return { client, paths }
}

describe('the workbench authorisation read', () => {
  it('asks the service for the authorisation and holds its answer', async () => {
    const { client, paths } = stubClient(AUTHORISATION)

    const { result } = renderHook(() => useWorkbench(client))

    await waitFor(() => {
      expect(result.current.reads.authorisation.data).toEqual(AUTHORISATION)
    })
    expect(paths).toContain(API_PATHS.reviewAuthorisation)
  })
})

describe('the desk authorisation narrowing', () => {
  it('passes all four facts through when the service authorised the run', () => {
    expect(suggestionAuthorisation(AUTHORISATION)).toEqual({
      provider: 'minimax',
      model: 'MiniMax-M3.1-Flash',
      rootId: 'source:0',
      resourceKey: 'material/core-04.pdf',
    })
  })

  it('stays null when the service says the workspace is unauthorised', () => {
    expect(suggestionAuthorisation({ ...AUTHORISATION, authorised: false })).toBeNull()
  })

  it('stays null when the service authorised the record but withheld the material', () => {
    expect(
      suggestionAuthorisation({ ...AUTHORISATION, root_id: null, resource_key: null }),
    ).toBeNull()
  })

  it('stays null when the read has not landed', () => {
    expect(suggestionAuthorisation(null)).toBeNull()
  })
})

// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { opinionStanding, standingFact } from './opinionStanding'
import { fixtureOpinions } from '../views/reviewFixture'

/**
 * Where a manuscript's opinions stand.
 *
 * **The count is read off the round's own answer.** The sample round holds
 * five opinions and two of them carry no decision — one waiting, one
 * unplaced and so never asked — and the standing says so without being told
 * which two. A round with nothing in it says nothing.
 */

describe('the standing of a round', () => {
  it('counts every opinion and the decisions they carry', () => {
    expect(opinionStanding(fixtureOpinions.opinions)).toEqual({ total: 5, pending: 2 })
  })

  it('says how many are still waiting', () => {
    expect(standingFact(fixtureOpinions.opinions)).toBe('还剩 2 条')
  })

  it('says a round with no opinions has nothing to say', () => {
    expect(standingFact([])).toBeNull()
  })

  it('says a round that is fully decided is fully decided', () => {
    const decided = fixtureOpinions.opinions.map((opinion) =>
      opinion.decision === null
        ? {
            ...opinion,
            decision: {
              verdict: 'rejected' as const,
              operator: 'user',
              decided_at: '2026-12-06T09:00:00+00:00',
              needs_evidence: false,
            },
          }
        : opinion,
    )

    expect(standingFact(decided)).toBe('已全部处理')
  })
})

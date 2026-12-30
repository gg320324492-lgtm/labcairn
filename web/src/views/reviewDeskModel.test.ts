// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { fixtureManuscript, fixtureOpinions } from './reviewFixture'
import { anchorTarget } from './reviewContract'
import type { ReviewOpinion } from './reviewContract'
import {
  anchorRange,
  isOpen,
  nextOpenOpinion,
  rewriteDiff,
  standingVerdict,
  suggestionSource,
  visibleOpinions,
} from './reviewDeskModel'
import type { DeskAction, DiffRun } from './reviewDeskModel'

/**
 * What the review desk decides.
 *
 * The sample round is the fixture every case is read off: five opinions,
 * two of them undecided — one waiting and one unplaced — and three that
 * carry the service's own verdicts.
 */

const OPINIONS = fixtureOpinions.opinions

/** The opinion at a position in the sample round, asserted present. */
function opinionAt(position: number): ReviewOpinion {
  const opinion = OPINIONS[position]
  if (opinion === undefined) {
    throw new Error(`the sample round holds no opinion at position ${position}`)
  }
  return opinion
}

/** The ids the sample round's opinions carry, in order. */
const IDS = OPINIONS.map((opinion) => opinion.feedback_id)

/** A page record of a verdict on the opinion at a position. */
function actionAt(position: number, verdict: DeskAction['verdict']): DeskAction {
  return { feedbackId: opinionAt(position).feedback_id, verdict, needsEvidence: false }
}

describe('the verdict that stands', () => {
  it('is the service’s row where the service holds one', () => {
    expect(standingVerdict(opinionAt(1), [])).toEqual({
      verdict: 'partly_accepted',
      needsEvidence: true,
    })
  })

  it('is this page’s record only where the service holds none', () => {
    const held = actionAt(0, 'accepted')

    expect(standingVerdict(opinionAt(0), [held])).toEqual({
      verdict: 'accepted',
      needsEvidence: false,
    })
    // The service's row outranks the page's record, whatever the record says.
    expect(standingVerdict(opinionAt(1), [held])).toEqual({
      verdict: 'partly_accepted',
      needsEvidence: true,
    })
  })

  it('is nothing where neither holds one', () => {
    expect(standingVerdict(opinionAt(0), [])).toBeNull()
    expect(isOpen(opinionAt(0), [])).toBe(true)
    expect(isOpen(opinionAt(1), [])).toBe(false)
  })

  it('is nothing for a pending verdict that does not wait on evidence', () => {
    // What the service is left holding when a decision is taken back: the
    // opinion is waiting again, and the page's count must say so.
    const waiting: ReviewOpinion = {
      ...opinionAt(0),
      decision: {
        verdict: 'pending',
        operator: 'user',
        decided_at: '2026-12-06T09:00:00+00:00',
        needs_evidence: false,
      },
    }

    expect(standingVerdict(waiting, [])).toBeNull()
    expect(isOpen(waiting, [])).toBe(true)
    // A pending verdict that does wait on evidence is a verdict: 待补证据.
    expect(standingVerdict(opinionAt(1), [])).toEqual({
      verdict: 'partly_accepted',
      needsEvidence: true,
    })
  })
})

describe('the rows the filter shows', () => {
  it('are every opinion under 全部, and the undecided ones under 待处理', () => {
    expect(visibleOpinions(OPINIONS, [], 'all')).toHaveLength(5)
    expect(visibleOpinions(OPINIONS, [], 'all').map((opinion) => opinion.feedback_id)).toEqual(IDS)
    expect(visibleOpinions(OPINIONS, [], 'open').map((opinion) => opinion.feedback_id)).toEqual([
      IDS[0],
      IDS[3],
    ])
  })

  it('leave the list as soon as the page records a verdict', () => {
    const held = actionAt(0, 'rejected')

    expect(visibleOpinions(OPINIONS, [held], 'open').map((opinion) => opinion.feedback_id)).toEqual(
      [IDS[3]],
    )
  })
})

describe('where the hand goes after a decision', () => {
  it('is the next undecided opinion in the round’s order', () => {
    expect(nextOpenOpinion(OPINIONS, [], IDS[0] ?? '')?.feedback_id).toBe(IDS[3])
  })

  it('goes round again from the last opinion', () => {
    expect(nextOpenOpinion(OPINIONS, [], IDS[3] ?? '')?.feedback_id).toBe(IDS[0])
  })

  it('skips an opinion the page has just decided, and goes round to the first still waiting', () => {
    const held = actionAt(3, 'rejected')

    expect(nextOpenOpinion(OPINIONS, [held], IDS[0] ?? '')?.feedback_id).toBe(IDS[0])
  })

  it('stays where it is when nothing is waiting', () => {
    const decided = OPINIONS.map((opinion) => ({
      feedbackId: opinion.feedback_id,
      verdict: 'rejected' as const,
      needsEvidence: false,
    }))

    expect(nextOpenOpinion(OPINIONS, decided, IDS[0] ?? '')).toBeNull()
  })
})

describe('where a suggestion came from', () => {
  it('is read from the author the service wrote', () => {
    expect(suggestionSource('model:labcairn-suggest-01')).toBe('external')
    expect(suggestionSource('substitute-model')).toBe('placeholder')
  })

  it('is unknown for an author that is neither', () => {
    expect(suggestionSource('someone-else')).toBe('unknown')
  })
})

describe('what a rewrite changes', () => {
  it('keeps what both texts say, and names what each adds or removes', () => {
    expect(rewriteDiff('the cold winter', 'the mild winter')).toEqual([
      { kind: 'same', text: 'the ' },
      { kind: 'removed', text: 'cold' },
      { kind: 'added', text: 'mild' },
      { kind: 'same', text: ' winter' },
    ])
  })

  it('reads a Chinese sentence character by character', () => {
    expect(rewriteDiff('冬季气温偏低。', '冬季气温明显偏低。')).toEqual([
      { kind: 'same', text: '冬季气温' },
      { kind: 'added', text: '明显' },
      { kind: 'same', text: '偏低。' },
    ])
  })

  it('says a whole passage is added when nothing was there', () => {
    expect(rewriteDiff('', 'a new sentence')).toEqual([{ kind: 'added', text: 'a new sentence' }])
  })

  it('puts the removed text before the added text where both stand in one place', () => {
    // The runs are in reading order and the removed one comes first, so a
    // struck-through word is followed by the underlined word that replaces it.
    const runs = rewriteDiff('one two three', 'one four three')
    const kinds = runs.map((run) => run.kind)

    expect(kinds.indexOf('removed')).toBeLessThan(kinds.indexOf('added'))
    expect(runs.map((run) => run.text).join('')).toContain('four')
  })

  it('aligns on words, so a comma the two texts share does not split an added clause', () => {
    // The old text's comma follows "basin"; the new text's follows the clause
    // it adds. Aligning on punctuation would let the first comma match the
    // second and cut the added clause in two.
    const runs = rewriteDiff(
      'for the basin, with a mean temperature reconstructed well below the average.',
      'for the basin in the reconstructed series (core 04, table 3), with a mean temperature well below the average.',
    )

    expect(runs.filter((run) => run.kind === 'added')).toEqual([
      { kind: 'added', text: ' in the reconstructed series (core 04, table 3)' },
    ])
    // The comma and the space after it are spelled the same in both texts, so
    // they are kept; only the word that moved is struck through.
    expect(runs.filter((run) => run.kind === 'removed')).toEqual([
      { kind: 'removed', text: 'reconstructed ' },
    ])
  })
  it('carries a single shared word into both sides of the change around it', () => {
    // "the" is in both texts, and keeping it between the two changes would
    // leave one change drawn as two with a word standing between them that
    // is marked as neither.
    const runs = rewriteDiff(
      'varve counting across the entire sequence.',
      'varve counting for the counted intervals;',
    )

    expect(runs.filter((run) => run.kind === 'removed')).toEqual([
      { kind: 'removed', text: 'across the entire sequence.' },
    ])
    expect(runs.filter((run) => run.kind === 'added')).toEqual([
      { kind: 'added', text: 'for the counted intervals;' },
    ])
  })

  it('keeps a phrase both texts share where it is', () => {
    // Two words and more are a phrase, not a fragment: marking it changed
    // would be a difference that is not there.
    const runs = rewriteDiff('a mean temperature low', 'a mean temperature high')

    expect(runs).toEqual([
      { kind: 'same', text: 'a mean temperature ' },
      { kind: 'removed', text: 'low' },
      { kind: 'added', text: 'high' },
    ])
  })

  it('reads back as the old text and as the new text, whatever the marks', () => {
    const pairs: ReadonlyArray<readonly [string, string]> = [
      ['the cold winter', 'the mild winter'],
      ['冬季气温偏低。', '冬季气温明显偏低。'],
      ['', 'a new sentence'],
      ['a sentence that goes away', ''],
      [
        'for the basin, with a mean temperature reconstructed well below the average.',
        'for the basin in the reconstructed series (core 04, table 3), with a mean temperature well below the average.',
      ],
      ['one two three', 'one four three'],
      ['the same sentence', 'the same sentence'],
    ]
    for (const [oldText, newText] of pairs) {
      const runs = rewriteDiff(oldText, newText)
      const readBack = (kinds: readonly DiffRun['kind'][]): string =>
        runs
          .filter((run) => kinds.includes(run.kind))
          .map((run) => run.text)
          .join('')
      expect(readBack(['same', 'removed'])).toBe(oldText)
      expect(readBack(['same', 'added'])).toBe(newText)
    }
  })
})

describe('where an opinion is anchored', () => {
  it('is the service’s own range in the paragraph it names', () => {
    const opinion = opinionAt(0)
    const target = anchorTarget(fixtureManuscript.blocks, opinion)
    const range = anchorRange(opinion, target?.text ?? '')

    expect(range).not.toBeNull()
    expect((target?.text ?? '').slice(range?.start, range?.end)).toBe(opinion.anchor_text)
  })

  it('is looked for by its text when the offsets do not name it', () => {
    const opinion: ReviewOpinion = { ...opinionAt(0), anchor_start: 0, anchor_end: 1 }

    expect(anchorRange(opinion, `x ${opinion.anchor_text ?? ''} y`)).toEqual({
      start: 2,
      end: 2 + (opinion.anchor_text ?? '').length,
    })
  })

  it('is nothing when the anchored text is not in the paragraph', () => {
    expect(anchorRange(opinionAt(0), 'a paragraph that says something else')).toBeNull()
    expect(anchorRange(opinionAt(3), 'any paragraph')).toBeNull()
  })
})

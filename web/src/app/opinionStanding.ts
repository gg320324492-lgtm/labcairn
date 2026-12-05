/**
 * Where a manuscript's opinions stand, counted from the review round's own
 * answer.
 *
 * **Counted from the round, not kept beside it.** The switcher and the
 * manuscript list both say how many opinions are still waiting, and both
 * count the same object the review screen draws: the opinions the service
 * answered with, and the decision each of them carries. A count kept
 * anywhere else would be a second source of truth about the round, and the
 * one that a verdict recorded on the review screen would not reach.
 */

import type { ReviewOpinion } from '../views/reviewContract'
import { TEXT } from './strings'

/** How many opinions there are, and how many of them are still undecided. */
export interface OpinionStanding {
  /** How many opinions the round holds. */
  readonly total: number
  /** How many carry no decision. */
  readonly pending: number
}

/** Count a round's opinions and the decisions they carry. */
export function opinionStanding(opinions: readonly ReviewOpinion[]): OpinionStanding {
  const pending = opinions.filter((opinion) => opinion.decision === null).length
  return { total: opinions.length, pending }
}

/**
 * The one fact a reader is told about a manuscript, or nothing.
 *
 * A round with no opinions has nothing to say, and a count of zero is not
 * drawn: a row that asks a reader to look at nothing is noise (ui-spec §4.1).
 */
export function standingFact(opinions: readonly ReviewOpinion[]): string | null {
  const standing = opinionStanding(opinions)
  if (standing.total === 0) {
    return null
  }
  return standing.pending > 0
    ? TEXT.manuscripts.remaining(standing.pending)
    : TEXT.manuscripts.allHandled
}

/**
 * The review round, read once and drawn by every screen.
 *
 * **Why this is one hook and not a read per screen.** The top bar's
 * switcher, the manuscript list, the review screen and the apply screen all
 * count the same opinions. When each of them asked for the round on its
 * own, two screens could hold two different answers to "how many are
 * waiting" at the same moment — and the list's count would not move when a
 * verdict was recorded, because the list never heard about the verdict. So
 * the round is read once, by the frame, and every screen draws that one
 * answer.
 *
 * **What is held is the service's answer, verbatim.** Nothing here merges,
 * derives or decides: the round the service named, the opinions it answered
 * with and the manuscript it returned are kept as they arrived, and a
 * change is a read again rather than an edit. That is what makes a reload
 * show the database's state rather than a copy of it.
 *
 * **The fixture stands only for an empty answer, and the caller says
 * which.** `fromService` is `null` until the first read lands, then the
 * service's own word. A screen that draws the sample round says so; a
 * fallback that hid itself would be a fixture that lied about being the
 * service. A read that fails is not an empty answer: `failed` is true and
 * the screens draw an error with a retry.
 */

import { useCallback, useEffect, useState } from 'react'
import type { Dispatch, SetStateAction } from 'react'

import { readManuscript, readOpinions } from '../views/reviewClient'
import { fixtureManuscript, fixtureOpinions } from '../views/reviewFixture'
import { FIXTURE_ROUND, readCurrentRound, readWorkbenchRound } from '../views/rounds'
import type { RoundCurrentData, WorkbenchRound } from '../views/rounds'
import type { ReviewManuscript, ReviewOpinions } from '../views/reviewContract'
import type { DeskAction } from '../views/reviewDeskModel'

/** What one read of the round answered with. */
interface RoundAnswer {
  /** The round the workbench addresses. */
  readonly round: WorkbenchRound
  /** Whether the service named the round, rather than the sample. */
  readonly roundFromService: boolean | null
  /**
   * Whether the read of the rounds answered at all, empty or not.
   *
   * The sample stands in for an empty list and for a read that failed
   * alike; a screen whose label has to say why it draws the sample reads
   * this, because `roundFromService` is `false` in both.
   */
  readonly roundsAnswered: boolean | null
  /** The opinions of that round. */
  readonly opinions: ReviewOpinions
  /**
   * Whether the service answered the opinions read, rather than the fixture.
   *
   * `fromService` is the two reads together; a screen that draws only the
   * opinions — the manuscript list counts them and quotes one — has to
   * know which side *these* came from, or it would label the service's own
   * numbers as the sample's whenever the manuscript alone fell back.
   */
  readonly opinionsFromService: boolean | null
  /** The manuscript of that round. */
  readonly manuscript: ReviewManuscript
  /**
   * The current round's material address and applied state, when the
   * service named them.
   *
   * **Null is a fallback, not a fact.** When the service does not answer
   * `GET /review/round`, the apply screen carries the sample binding's
   * address and the rail falls back to the plan, and the screen says so.
   * When it answers, the address is the round's own and `applied` is the
   * round's own — the two facts the apply and the rail were guessing.
   */
  readonly current: RoundCurrentData | null
  /** Whether the service answered the two reads, rather than the fixtures. */
  readonly fromService: boolean | null
  /** Whether the first read has landed. */
  readonly landed: boolean
  /**
   * Whether the read failed — the service did not answer.
   *
   * **A failure is not the sample.** When this is true the round on screen
   * is the fixture's address only as a placeholder: the desk and the
   * delivery centre draw an error with a retry rather than the sample's
   * opinions, so a transient failure never swaps a project's round for
   * sample data.
   */
  readonly failed: boolean
  /** The failure's message when `failed`, or `null`. */
  readonly error: string | null
}

/** The round the frame draws, and the way to ask for it again. */
export interface ReviewRound extends RoundAnswer {
  /** Read the round again on the next render. */
  readonly readAgain: () => void
  /**
   * The verdicts recorded on this page while the service holds none.
   *
   * This is the desk's own record, kept only where the round's routes do
   * not answer; it is held by the frame rather than by the review screen so
   * that the switcher and the manuscript list count the same verdicts the
   * review screen shows.
   */
  readonly actions: readonly DeskAction[]
  /** Record, replace or withdraw a verdict in this page's own record. */
  readonly setActions: Dispatch<SetStateAction<readonly DeskAction[]>>
}

/** What the hook holds before any read has landed: the sample, unmarked. */
const UNREAD: RoundAnswer = {
  round: FIXTURE_ROUND,
  roundFromService: null,
  roundsAnswered: null,
  opinions: fixtureOpinions,
  opinionsFromService: null,
  manuscript: fixtureManuscript,
  current: null,
  fromService: null,
  landed: false,
  failed: false,
  error: null,
}

/**
 * Read the round the workbench addresses.
 *
 * The round is read first and the desk's two reads follow it, because the
 * opinions and the manuscript belong to a round and the round has to be
 * known before they are asked for. One effect, four requests, one state
 * update: the screen renders the whole answer at once rather than four
 * times on the way in.
 *
 * **A round the reader entered is the one addressed.** `entered` is the
 * project and version a card named; the frame reads that round's opinions,
 * manuscript and current state. With nothing entered, the newest round the
 * service names is the one, as before. The entered round is the service's
 * own — its card came from the service's listing — so it is never the
 * sample.
 */
export function useReviewRound(entered: WorkbenchRound | null = null): ReviewRound {
  const [answer, setAnswer] = useState<RoundAnswer>(UNREAD)
  const [actions, setActions] = useState<readonly DeskAction[]>([])
  const [cycle, setCycle] = useState(0)
  const enteredProject = entered?.projectId ?? null
  const enteredVersion = entered?.versionId ?? null
  const enteredAt = entered?.createdAt ?? ''

  const readAgain = useCallback((): void => {
    setCycle((current) => current + 1)
  }, [])

  useEffect(() => {
    let live = true
    const load = async (): Promise<void> => {
      const roundRead =
        enteredProject === null || enteredVersion === null
          ? await readWorkbenchRound()
          : {
              round: {
                projectId: enteredProject,
                versionId: enteredVersion,
                createdAt: enteredAt,
              },
              fromService: true,
              roundsAnswered: true,
              failed: false,
              error: null,
            }
      if (!live) {
        return
      }
      if (roundRead.failed) {
        // **A failed read is drawn as an error, never as the sample.** The
        // fixture's address stays in the placeholder fields so the caller
        // has their shape, but `failed` keeps the desk from drawing them.
        setAnswer({
          ...UNREAD,
          roundFromService: false,
          roundsAnswered: false,
          landed: true,
          failed: true,
          error: roundRead.error,
        })
        return
      }
      if (!roundRead.fromService) {
        // **An empty answer is still an answer.** The workspace holds no
        // round to read, so the labelled sample stands in its place; the
        // reads still go to the sample address so a test (or a workspace
        // that does hold that round) can answer them, and a failed sample
        // read is still the labelled sample rather than an error.
        const [opinionsRead, manuscriptRead, current] = await Promise.all([
          readOpinions(roundRead.round.projectId, roundRead.round.versionId),
          readManuscript(roundRead.round.projectId, roundRead.round.versionId),
          readCurrentRound(roundRead.round.projectId, roundRead.round.versionId),
        ])
        if (!live) {
          return
        }
        setAnswer({
          round: roundRead.round,
          roundFromService: false,
          roundsAnswered: true,
          opinions: opinionsRead.data,
          opinionsFromService: opinionsRead.fromService,
          manuscript: manuscriptRead.data,
          current,
          fromService: opinionsRead.fromService && manuscriptRead.fromService,
          landed: true,
          failed: false,
          error: null,
        })
        return
      }
      const [opinionsRead, manuscriptRead, current] = await Promise.all([
        readOpinions(roundRead.round.projectId, roundRead.round.versionId),
        readManuscript(roundRead.round.projectId, roundRead.round.versionId),
        readCurrentRound(roundRead.round.projectId, roundRead.round.versionId),
      ])
      if (!live) {
        return
      }
      const failed = opinionsRead.failed === true || manuscriptRead.failed === true
      setAnswer({
        round: roundRead.round,
        roundFromService: roundRead.fromService,
        roundsAnswered: roundRead.roundsAnswered,
        opinions: opinionsRead.data,
        opinionsFromService: opinionsRead.fromService,
        manuscript: manuscriptRead.data,
        current,
        fromService: opinionsRead.fromService && manuscriptRead.fromService,
        landed: true,
        failed,
        error: opinionsRead.error ?? manuscriptRead.error ?? null,
      })
    }
    void load()
    return () => {
      live = false
    }
  }, [cycle, enteredProject, enteredVersion, enteredAt])

  return { ...answer, actions, setActions, readAgain }
}

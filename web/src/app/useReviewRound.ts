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

import { readAssertions, readManuscript, readOpinions } from '../views/reviewClient'
import { readCurrentRound, readWorkbenchRound } from '../views/rounds'
import type { RoundCurrentData, WorkbenchRound } from '../views/rounds'
import { EMPTY_ASSERTIONS } from '../views/reviewContract'
import type {
  ReviewManuscript,
  ReviewOpinions,
  ScientificAssertionReport,
} from '../views/reviewContract'

/** The empty answers held before a read lands: no round has been named yet. */
const NO_OPINIONS: ReviewOpinions = { project_id: '', version_id: '', opinions: [] }
const NO_ACTIONS: readonly DeskAction[] = []
const NO_MANUSCRIPT: ReviewManuscript = {
  project_id: '',
  version_id: '',
  sha256: '',
  blocks: [],
}
import type { DeskAction } from '../views/reviewDeskModel'

/** What one read of the round answered with. */
interface RoundAnswer {
  /**
   * The round the workbench addresses, or `null` when none is known.
   *
   * **Never a sample.** Before a read lands, when the workspace holds no
   * round, and when the read fails this is `null` and the screens draw a
   * loading, empty or failed state — not the sample round.
   */
  readonly round: WorkbenchRound | null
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
  /** The deterministic scientific assertions over that manuscript. */
  readonly assertions: ScientificAssertionReport
  /**
   * Whether the service answered the assertions read.
   *
   * **A failed assertions read is not a failed round.** The desk still draws
   * the manuscript and opinions; the assertions panel says it is unavailable
   * rather than showing another round's findings.
   */
  readonly assertionsFromService: boolean | null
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

/** What the hook holds before any read has landed: nothing, and it says so. */
const UNREAD: RoundAnswer = {
  round: null,
  roundFromService: null,
  roundsAnswered: null,
  opinions: NO_OPINIONS,
  opinionsFromService: null,
  manuscript: NO_MANUSCRIPT,
  assertions: EMPTY_ASSERTIONS,
  assertionsFromService: null,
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
/** How the frame scopes the round it asks for. */
export interface ReviewRoundOptions {
  /**
   * The task the frame is bound to.
   *
   * **A round owned by another task is not addressed.** When given, an
   * entered round whose task differs is ignored, the newest-round fallback
   * only considers rounds carrying this task id, and the round's own current
   * answer must not name another task.
   */
  readonly taskId?: string | null
  /**
   * Whether the newest round may be read when no entered round is addressed.
   *
   * The import result page suppresses this: its rail reads the task's plan
   * until the reader opens a review desk and binds a round to the task.
   */
  readonly newest?: boolean
}

const NO_ROUND_ANSWER: RoundAnswer = {
  round: null,
  roundFromService: false,
  roundsAnswered: true,
  opinions: NO_OPINIONS,
  opinionsFromService: false,
  manuscript: NO_MANUSCRIPT,
  assertions: EMPTY_ASSERTIONS,
  assertionsFromService: false,
  current: null,
  fromService: false,
  landed: true,
  failed: false,
  error: null,
}

export function useReviewRound(
  entered: WorkbenchRound | null = null,
  options: ReviewRoundOptions = {},
): ReviewRound {
  const [answerState, setAnswerState] = useState<{
    readonly key: string
    readonly answer: RoundAnswer
  } | null>(null)
  const [actionsState, setActionsState] = useState<{
    readonly key: string
    readonly actions: readonly DeskAction[]
  } | null>(null)
  const [cycle, setCycle] = useState(0)
  const taskId = options.taskId ?? null
  const newest = options.newest !== false
  const enteredTask = entered?.taskId ?? null
  const addressed =
    entered !== null && (taskId === null || enteredTask === null || enteredTask === taskId)
      ? entered
      : null
  const addressedProject = addressed?.projectId ?? null
  const addressedVersion = addressed?.versionId ?? null
  const addressedAt = addressed?.createdAt ?? ''
  const addressedTask = addressed?.taskId ?? null
  const targetKey = [
    addressedProject ?? '',
    addressedVersion ?? '',
    addressedAt,
    addressedTask ?? '',
    taskId ?? '',
    newest ? 'newest' : 'no-newest',
  ].join('\u0000')
  const setAnswer = useCallback(
    (next: RoundAnswer): void => {
      setAnswerState({ key: targetKey, answer: next })
    },
    [targetKey],
  )
  const actions =
    actionsState !== null && actionsState.key === targetKey ? actionsState.actions : NO_ACTIONS
  const setActions = useCallback<Dispatch<SetStateAction<readonly DeskAction[]>>>(
    (update) => {
      setActionsState((held) => {
        const current = held !== null && held.key === targetKey ? held.actions : NO_ACTIONS
        const next = typeof update === 'function' ? update(current) : update
        return { key: targetKey, actions: next }
      })
    },
    [targetKey],
  )

  const readAgain = useCallback((): void => {
    setCycle((current) => current + 1)
  }, [])

  useEffect(() => {
    let live = true
    const load = async (): Promise<void> => {
      const fromEntered = addressedProject !== null && addressedVersion !== null
      const roundRead = fromEntered
        ? {
            round: {
              projectId: addressedProject,
              versionId: addressedVersion,
              createdAt: addressedAt,
              taskId: addressedTask,
            },
            fromService: true,
            roundsAnswered: true,
            failed: false,
            error: null,
          }
        : newest
          ? await readWorkbenchRound(taskId)
          : null
      if (!live) {
        return
      }
      if (roundRead === null) {
        setAnswer(NO_ROUND_ANSWER)
        return
      }
      if (roundRead.failed) {
        // **A failed read is drawn as an error, never as the sample.** The
        // No sample round is held; the desk draws the failure.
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
      const named = roundRead.round
      if (named === null) {
        // **No round is named, and no sample stands in for one.** An empty
        // answer leaves the screen to say the workspace holds no round; a
        // sample round here is what swapped a real project for the fixture.
        setAnswer({
          ...NO_ROUND_ANSWER,
          roundsAnswered: roundRead.roundsAnswered,
        })
        return
      }
      const [opinionsRead, manuscriptRead, assertionsRead, current] = await Promise.all([
        readOpinions(named.projectId, named.versionId),
        readManuscript(named.projectId, named.versionId),
        readAssertions(named.projectId, named.versionId),
        readCurrentRound(named.projectId, named.versionId),
      ])
      if (!live) {
        return
      }
      const currentTaskId = current?.taskId ?? null
      if (taskId !== null) {
        // **The round's task must be the frame's task.** A legacy entered
        // round carries no task id of its own, so it is trusted only when
        // the service's current answer binds it to this task; a round whose
        // current answer names another task is refused.
        if (currentTaskId !== null && currentTaskId !== taskId) {
          setAnswer(NO_ROUND_ANSWER)
          return
        }
        if (fromEntered && enteredTask === null && currentTaskId !== taskId) {
          setAnswer(NO_ROUND_ANSWER)
          return
        }
      }
      const failed = opinionsRead.failed === true || manuscriptRead.failed === true
      setAnswer({
        round: { ...named, taskId: named.taskId ?? currentTaskId ?? addressedTask ?? null },
        roundFromService: roundRead.fromService,
        roundsAnswered: roundRead.roundsAnswered,
        opinions: opinionsRead.data,
        opinionsFromService: opinionsRead.fromService,
        manuscript: manuscriptRead.data,
        assertions: assertionsRead.data,
        assertionsFromService: assertionsRead.fromService,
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
  }, [
    cycle,
    targetKey,
    addressedProject,
    addressedVersion,
    addressedAt,
    addressedTask,
    enteredTask,
    taskId,
    newest,
    setAnswer,
  ])

  const answer = answerState !== null && answerState.key === targetKey ? answerState.answer : UNREAD
  return { ...answer, actions, setActions, readAgain }
}

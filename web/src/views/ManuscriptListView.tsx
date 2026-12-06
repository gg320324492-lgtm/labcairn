/**
 * 你的文稿 — the manuscript list.
 *
 * **The one subject is what the reader has to do next.** The screen is a
 * heading, two counts that need attention, the open manuscript as one card,
 * and one row for each of the other manuscripts. The six phases are the top
 * bar's and are not drawn again here.
 *
 * **Every number is read from the same objects the review screen reads.**
 * The card counts the round's own opinions and the verdicts that stand for
 * them — the service's rows, and this page's record where the service holds
 * none — and the comment it shows is the next opinion in that same list
 * that carries no verdict. A number kept anywhere else would be one the
 * review screen's decisions would not reach.
 *
 * **The card is the manuscript the top bar names**, and the service's
 * binding is what names it. A manuscript that is not the bound one is a row:
 * the service answers about one task at a time, so a row says what the task
 * list said about it and nothing more, and opening it is what turns it into
 * the card.
 *
 * **A page that draws the sample round says so before it draws a number.**
 * The counts and the quoted comment are the round's opinions, and when the
 * service did not answer that read they are the sample's. The note is the
 * first thing drawn, and its words carry what the page knows about why —
 * see `SampleDataNote`.
 *
 * **And it is where the other workspace is entered.** The multi-source
 * learning line is a workspace of its own (ui-spec §7.6), and this screen —
 * the first screen — is where a reader goes into it. The control is one
 * button beside the counts; it changes the page's address, and nothing else
 * on this screen changes with it.
 */

import { useId, useRef } from 'react'
import type { JSX } from 'react'

import type { Health, Task, TaskPlan, TaskState } from '../api/generated'
import { cx } from '../app/classNames'
import { usePanelWords } from '../app/englishState'
import { opinionStanding, standingFact } from '../app/opinionStanding'
import { TEXT } from '../app/strings'
import { taskFailure } from '../app/taskFailure'
import type { TaskFailure } from '../app/taskFailure'
import type { ApiRead } from '../app/useWorkbench'
import type { ReviewRound } from '../app/useReviewRound'
import { ProjectsView } from './ProjectsView'
import { nextOpenOpinion } from './reviewDeskModel'
import { lastChanged } from './taskChanged'

/** What the list is given. */
export interface ManuscriptListViewProps {
  /** The round the review screen reads, with this page's record of its verdicts. */
  readonly round: ReviewRound
  /** The declared workflow of the bound task, and how far it has got. */
  readonly plan: ApiRead<TaskPlan>
  /** The bound task as the service says it stands. */
  readonly state: ApiRead<TaskState>
  /** What the service is, and which task it is bound to. */
  readonly health: ApiRead<Health>
  /** Every manuscript in this workspace's store. */
  readonly tasks: ApiRead<Task[]>
  /** Whether a binding request is on its way to the service. */
  readonly selecting: boolean
  /** Ask the service to bind itself to another manuscript. */
  readonly onSelectTask: (taskId: string) => void
  /** Open the review screen. */
  readonly onOpenReview: () => void
  /** Open the apply screen. */
  readonly onOpenApply: () => void
  /** Open the multi-source workspace. */
  readonly onOpenLearning: () => void
}

/** What the card calls a failed task, by the phase it failed in. */
function failureChip(failure: TaskFailure): string {
  if (failure.phase === 'import') {
    return TEXT.manuscripts.failedImport
  }
  if (failure.phase === 'suggest') {
    return TEXT.manuscripts.failedSuggest
  }
  return TEXT.manuscripts.failedOther
}

/** The open manuscript, as one card. */
function OpenManuscript({
  round,
  plan,
  state,
  onOpenReview,
  onOpenApply,
  cardRef,
}: Pick<ManuscriptListViewProps, 'round' | 'plan' | 'state' | 'onOpenReview' | 'onOpenApply'> & {
  readonly cardRef: React.RefObject<HTMLElement | null>
}): JSX.Element {
  const headingId = useId()
  const task = state.data?.task ?? null
  const standing = opinionStanding(round.opinions.opinions, round.actions)
  const failure = taskFailure(plan.data, state.data)
  const fact = standingFact(round.opinions.opinions, round.actions)
  // The next opinion nobody has decided, in the advisor's own words. An
  // empty id starts the walk at the first opinion of the round.
  const next = nextOpenOpinion(round.opinions.opinions, round.actions, '')
  const changed = task === null ? null : lastChanged(task)
  // What the card offers. A failed task is not asked to go on as if nothing
  // had happened: its one action is the way to the reason. An import that
  // failed has no screen to go to until the import screen exists, so it
  // offers none rather than a button that leads nowhere.
  const action =
    failure !== null
      ? failure.phase === 'import'
        ? null
        : { label: TEXT.manuscripts.seeReason, onClick: onOpenReview }
      : standing.pending > 0
        ? { label: TEXT.manuscripts.continue, onClick: onOpenReview }
        : standing.total > 0
          ? { label: TEXT.manuscripts.applyAndExport, onClick: onOpenApply }
          : null

  return (
    <article className="manuscripts__card" ref={cardRef} tabIndex={-1} aria-labelledby={headingId}>
      {state.error !== null ? (
        <p className="manuscripts__status" role="status">
          {TEXT.frame.serviceUnanswered}
          {state.error.message}
        </p>
      ) : task === null ? (
        <p className="manuscripts__status" role="status">
          正在读取…
        </p>
      ) : (
        <>
          <header className="manuscripts__card-head">
            <h2 className="manuscripts__card-name" id={headingId}>
              {task.title}
            </h2>
            <span className="manuscripts__card-meta">
              {TEXT.manuscripts.opinions(standing.total)}
              {changed !== null ? ` · ${TEXT.manuscripts.lastChanged(changed)}` : ''}
            </span>
            {failure !== null ? (
              <span className="manuscripts__card-chip manuscripts__card-chip--danger">
                {failureChip(failure)}
              </span>
            ) : fact !== null ? (
              <span className="manuscripts__card-chip">{fact}</span>
            ) : null}
          </header>

          {failure !== null ? (
            <p className="manuscripts__card-reason" role="status">
              {failure.reason}
            </p>
          ) : null}

          {next !== null ? (
            <>
              <p className="manuscripts__card-comment-label">{TEXT.manuscripts.nextComment}</p>
              <blockquote className="manuscripts__card-comment">{next.comment_text}</blockquote>
            </>
          ) : standing.total > 0 ? (
            <p className="manuscripts__card-note">{TEXT.manuscripts.allDecided(standing.total)}</p>
          ) : (
            <p className="manuscripts__card-note">{TEXT.manuscripts.noOpinions}</p>
          )}

          {action !== null ? (
            <button type="button" className="manuscripts__primary" onClick={action.onClick}>
              {action.label}
            </button>
          ) : null}
        </>
      )}
    </article>
  )
}

/**
 * Where this page's numbers come from, said before the numbers.
 *
 * **The page draws no manuscript**, so what its counts and its quoted
 * comment rest on is the opinions' own answer. When that is not the
 * service's, the page is drawing the sample round, and the note says so.
 * When the opinions are the service's and only the manuscript fell back,
 * nothing on this page is the sample's and a note saying otherwise would be
 * a false claim — so none is drawn.
 *
 * **The words carry what the page knows, and nothing more.** Before the
 * first read has landed it knows nothing, and says so. Afterwards it knows
 * whether the list of rounds answered and whether it named a round; a read
 * that failed is reported as a read that failed, which is true of a service
 * that was not there and of one that refused alike.
 */
function SampleDataNote({ round }: { readonly round: ReviewRound }): JSX.Element | null {
  if (round.opinionsFromService === true) {
    return null
  }
  const note = TEXT.manuscripts.sampleNote
  const reason =
    round.opinionsFromService === null
      ? note.reading
      : round.roundFromService === true
        ? note.roundNamed
        : round.roundsAnswered === true
          ? note.noRound
          : note.roundUnread
  return (
    <p className="panel__note manuscripts__fixture-note" role="note">
      {note.sentence(reason)}
    </p>
  )
}

/** The manuscript list, drawn. */
export function ManuscriptListView({
  round,
  plan,
  state,
  health,
  tasks,
  selecting,
  onSelectTask,
  onOpenReview,
  onOpenApply,
  onOpenLearning,
}: ManuscriptListViewProps): JSX.Element {
  const cardRef = useRef<HTMLElement | null>(null)
  const standing = opinionStanding(round.opinions.opinions, round.actions)
  const failure = taskFailure(plan.data, state.data)
  const workspace = usePanelWords().workspace
  return (
    <section className="manuscripts" aria-label={TEXT.manuscripts.title}>
      <SampleDataNote round={round} />

      <header className="manuscripts__head">
        <h1 className="manuscripts__title">{TEXT.manuscripts.title}</h1>
        <div className="manuscripts__summary">
          {standing.pending > 0 ? (
            <button type="button" className="manuscripts__count" onClick={onOpenReview}>
              {TEXT.manuscripts.pending(standing.pending)}
            </button>
          ) : null}
          {failure !== null ? (
            <button
              type="button"
              className={cx('manuscripts__count', 'manuscripts__count--danger')}
              onClick={() => {
                // The reason is on the card; the count takes the reader there.
                cardRef.current?.focus()
              }}
            >
              {TEXT.manuscripts.failed(1)}
            </button>
          ) : null}
          <button type="button" className="manuscripts__workspace" onClick={onOpenLearning}>
            {workspace.enter}
          </button>
        </div>
      </header>

      <OpenManuscript
        round={round}
        plan={plan}
        state={state}
        onOpenReview={onOpenReview}
        onOpenApply={onOpenApply}
        cardRef={cardRef}
      />

      <ProjectsView health={health} tasks={tasks} onSelect={onSelectTask} selecting={selecting} />
    </section>
  )
}

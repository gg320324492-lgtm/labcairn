/**
 * The phase rail: the workbench's six phases, drawn in the top bar.
 *
 * **The rail draws the service's answers, and nothing else.** Which phase is
 * done, which is running and which is waiting is read from the declared
 * round's own steps, the task's runtime stages and the round's opinions; which
 * answer each phase is read from is `stageFeedback.ts`'s and is not restated
 * here. A rail that moved on its own would be an animation pretending to be
 * information.
 *
 * **A phase's state is carried by its glyph, never by colour alone.** A tick
 * when it is done, an ellipsis while it is working, its number when it is
 * waiting — and the state is also said in words for a reader who does not
 * see the glyph, in the button's own name and in the live region. The words
 * that explain what each phase does live in the record, where there is room
 * for them.
 *
 * **Every phase is a button.** Each one opens the screen its work is visible
 * on, so the rail is the reader's way between the review desk and the apply
 * screen as well as the place they read where the task stands.
 */

import { useMemo } from 'react'
import type { JSX } from 'react'

import type { TaskPlan, TaskState } from '../api/generated'
import { cx } from '../app/classNames'
import { PHASE_NAMES, PHASE_STATES, TEXT } from '../app/strings'
import { currentPhase, phaseSegments, roundStandingFor, WORKBENCH_PHASES } from './stageFeedback'
import type { PhaseStatus, RoundStanding, WorkbenchPhase } from './stageFeedback'

/** What the rail is given. */
export interface StageFeedbackBarProps {
  /** The declared round, as the service answers it. */
  readonly plan: TaskPlan | null
  /** The task's runtime stages. */
  readonly state: TaskState | null
  /** The round's opinions and the verdicts that stand for them. */
  readonly round: RoundStanding | null
  /** Open the screen a phase's work is visible on. */
  readonly onOpenPhase: (phase: WorkbenchPhase) => void
}

/** The glyph a phase's state is carried by, drawn as a character. */
function phaseGlyph(index: number, status: PhaseStatus | 'unknown'): string {
  if (status === 'completed') {
    return '✓'
  }
  if (status === 'active') {
    return '…'
  }
  return String(index + 1)
}

/** The words a phase's state is said in. */
function phaseState(status: PhaseStatus | 'unknown'): string {
  return status === 'unknown' ? PHASE_STATES.unknown : PHASE_STATES[status]
}

/**
 * The phase rail, drawn from the service's own plan, task state and round.
 *
 * Each read arrives as one of the workbench's answers, and each phase is drawn
 * from its own: a read that has not landed leaves its phases without a claim to
 * make, and those phases are drawn as unclaimed — the rail says so rather than
 * showing a phase as waiting when the answer it is read from has not come. The
 * plan and the task state answer the phases that are stages; the round answers
 * the two that are facts about its opinions.
 */
export function StageFeedbackBar({
  plan,
  state,
  round,
  onOpenPhase,
}: StageFeedbackBarProps): JSX.Element {
  const standing = roundStandingFor(plan, state, round)
  const segments = useMemo(() => phaseSegments(plan, state, standing), [plan, state, standing])
  const active = currentPhase(segments)
  const hasStages = plan !== null || (state?.stages.length ?? 0) > 0
  const statusOf = (phase: WorkbenchPhase): PhaseStatus | 'unknown' => {
    const segment = segments.find((entry) => entry.phase === phase)
    const answered =
      segment?.source === 'opinions' || segment?.source === 'decisions'
        ? standing !== null
        : hasStages
    return answered ? (segment?.status ?? 'pending') : 'unknown'
  }

  return (
    <nav className="phase-rail" aria-label={TEXT.rail.label} data-stage={active ?? 'none'}>
      <ol className="phase-rail__phases">
        {WORKBENCH_PHASES.map((phase, index) => {
          const status = statusOf(phase)
          const segment = segments.find((entry) => entry.phase === phase)
          const done = status === 'completed'
          return (
            <li
              key={phase}
              className={cx(
                'phase-rail__phase',
                phase === 'review' && 'phase-rail__phase--handover',
              )}
            >
              <button
                type="button"
                className={cx(
                  'phase-rail__step',
                  status === 'active' && 'phase-rail__step--active',
                  status === 'completed' && 'phase-rail__step--completed',
                )}
                data-phase={phase}
                data-status={status}
                data-stages={segment?.stageNames.join(' ') ?? ''}
                data-source={segment?.source ?? ''}
                aria-current={phase === active ? 'step' : undefined}
                onClick={() => {
                  onOpenPhase(phase)
                }}
              >
                <span className="phase-rail__glyph" aria-hidden="true">
                  {phaseGlyph(index, status)}
                </span>
                <span className="phase-rail__name">{PHASE_NAMES[phase]}</span>
                <span className="phase-rail__state">{phaseState(status)}</span>
              </button>
              {index < WORKBENCH_PHASES.length - 1 ? (
                <span
                  className={cx('phase-rail__connector', done && 'phase-rail__connector--done')}
                  aria-hidden="true"
                />
              ) : null}
            </li>
          )
        })}
      </ol>
      <p className="phase-rail__status" role="status" aria-live="polite">
        {active === null
          ? hasStages
            ? TEXT.rail.waiting
            : TEXT.rail.none
          : TEXT.rail.current(
              PHASE_NAMES[active],
              PHASE_STATES[
                segments.find((segment) => segment.phase === active)?.status ?? 'pending'
              ],
            )}
      </p>
    </nav>
  )
}

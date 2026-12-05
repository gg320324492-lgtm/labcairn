/**
 * Whether the task the service is bound to has failed, and where.
 *
 * **A failure is the service's own word for one.** A stage the service
 * records as `failed` carries the reason it failed; a stage that is
 * `blocked` has not failed — the review's draft stage waits on an approval,
 * and waiting is not an error. So the card says a task failed only where the
 * service said so, and shows the service's own sentence rather than a
 * summary of it.
 */

import type { TaskPlan, TaskState } from '../api/generated'
import { phaseSegments } from '../views/stageFeedback'
import type { WorkbenchPhase } from '../views/stageFeedback'

/** What failed, as the service recorded it. */
export interface TaskFailure {
  /** The phase of the round the failed stage belongs to, when it belongs to one. */
  readonly phase: WorkbenchPhase | null
  /** The stage the service recorded as failed. */
  readonly stage: string
  /** The reason the service gave. */
  readonly reason: string
}

/** The one status that says a stage failed. */
const FAILED = 'failed'

/**
 * The first failed stage of the bound task, or nothing.
 *
 * The plan's declared steps are read first and the store's runtime stages
 * after them, which is the order the phase rail reads them in: the plan's
 * steps carry the service's own derivation, and a stage that ran without
 * being in the plan read is still the service's word.
 */
export function taskFailure(plan: TaskPlan | null, state: TaskState | null): TaskFailure | null {
  const failed: Array<{ readonly stage: string; readonly reason: string }> = []
  for (const step of plan?.steps ?? []) {
    const reason = step.blocked_reason
    if (step.status === FAILED && reason !== undefined && reason !== null && reason !== '') {
      failed.push({ stage: step.stage, reason })
    }
  }
  for (const stage of state?.stages ?? []) {
    const reason = stage.blocked_reason
    if (stage.status === FAILED && reason !== undefined && reason !== null && reason !== '') {
      failed.push({ stage: stage.name, reason })
    }
  }
  const first = failed[0]
  if (first === undefined) {
    return null
  }
  // Which phase the failed stage belongs to is the rail's own mapping, so
  // the card and the rail cannot disagree about what a stage is part of.
  const phase =
    phaseSegments(plan, state).find((segment) => segment.stageNames.includes(first.stage))?.phase ??
    null
  return { phase, stage: first.stage, reason: first.reason }
}

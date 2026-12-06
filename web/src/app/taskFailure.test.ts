// @vitest-environment node
import { describe, expect, it } from 'vitest'

import type { PlanStage, Stage, StageStatus, TaskPlan, TaskState } from '../api/generated'
import { taskFailure } from './taskFailure'

/**
 * Whether a task has failed, read from the service's own record.
 *
 * The distinction the cases turn on is the one a reader would get wrong
 * without it: a stage that is blocked is waiting — the suggest stage waits
 * on an approval — and a stage that failed is the only thing the card
 * calls a failure.
 */

const TASK_ID = '0193f0a1-0000-7000-8000-00000000b001'

/** A declared step. */
function step(stage: string, status: PlanStage['status'], blockedReason?: string): PlanStage {
  return { stage: stage as PlanStage['stage'], status, blocked_reason: blockedReason ?? null }
}

/** A runtime stage. */
function runtime(name: string, status: StageStatus, blockedReason?: string): Stage {
  return {
    stage_id: `stage-${name}`,
    task_id: TASK_ID,
    run_id: 'run-1',
    name,
    status,
    blocked_reason: blockedReason ?? null,
  }
}

/** A task state over the given runtime stages. */
function stateOf(stages: readonly Stage[]): TaskState {
  return {
    task: {
      task_id: TASK_ID,
      title: 'A revision round',
      goal: { objective: 'Revise the paper', success_criterion: 'All opinions answered' },
    },
    runs: [],
    stages: [...stages],
    artifacts: [],
    approvals: [],
    last_event_seq: 0,
  }
}

describe('whether a task has failed', () => {
  it('is nothing when no stage has failed', () => {
    const plan: TaskPlan = {
      task_id: TASK_ID,
      skill_id: 'labcairn.manuscript-revision-round.v1',
      skill_digest: 'c'.repeat(64),
      steps: [step('import', 'completed'), step('suggest', 'entered')],
    }

    expect(taskFailure(plan, stateOf([runtime('suggest', 'entered')]))).toBeNull()
    expect(taskFailure(null, null)).toBeNull()
  })

  it('is the failed stage, its phase and the service’s own reason', () => {
    const plan: TaskPlan = {
      task_id: TASK_ID,
      skill_id: 'labcairn.manuscript-revision-round.v1',
      skill_digest: 'c'.repeat(64),
      steps: [
        step('import', 'completed'),
        step('suggest', 'failed', 'the provider refused every request.'),
        step('apply', 'pending'),
        step('export', 'pending'),
      ],
    }

    expect(taskFailure(plan, null)).toEqual({
      phase: 'suggest',
      stage: 'suggest',
      reason: 'the provider refused every request.',
    })
  })

  it('reads a failed runtime stage the plan does not name', () => {
    // The plan's apply step joins the loop's two rows, and the store holds
    // the rows themselves: one of them failing is the apply phase failing.
    const state = stateOf([runtime('revision-copy', 'failed', 'the file could not be read.')])

    expect(taskFailure(null, state)).toEqual({
      phase: 'apply',
      stage: 'revision-copy',
      reason: 'the file could not be read.',
    })
  })

  it('is not a stage that is blocked: waiting on an approval is not failing', () => {
    const plan: TaskPlan = {
      task_id: TASK_ID,
      skill_id: 'labcairn.manuscript-revision-round.v1',
      skill_digest: 'c'.repeat(64),
      steps: [step('suggest', 'blocked', 'waiting for the approval the suggestion needs.')],
    }

    expect(taskFailure(plan, null)).toBeNull()
  })

  it('is nothing when a failed stage gives no reason, because the card has nothing to say', () => {
    const plan: TaskPlan = {
      task_id: TASK_ID,
      skill_id: 'labcairn.manuscript-revision-round.v1',
      skill_digest: 'c'.repeat(64),
      steps: [step('export', 'failed')],
    }

    expect(taskFailure(plan, null)).toBeNull()
  })
})

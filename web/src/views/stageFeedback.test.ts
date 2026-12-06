// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

import type { PlanStage, Stage, StageStatus, TaskPlan, TaskState } from '../api/generated'
import { taskFailure } from '../app/taskFailure'
import { phaseSegments, REVISION_COPY_STAGE, REVISION_PUBLICATION_STAGE } from './stageFeedback'

/**
 * The phase mapping, and the two stages it names that the plan does not.
 *
 * **The apply phase is the reason this file exists.** The rail read the
 * plan's declared stages alone, and the revision loop's two stages are not
 * in that vocabulary — they are named in
 * `src/labcairn/application/revision_loop.py` and written to the store when
 * the loop asks for its copy and its publication. So the apply phase was
 * drawn as waiting over a round that had applied, and no test said so
 * because no test ever gave the rail a loop stage to read.
 *
 * **The two names here are copies of values the service owns**, so the last
 * test reads the service's file and fails when the two spellings drift
 * apart. A rail that quietly stopped finding the apply's stages would be a
 * rail that says a finished round is waiting, which is the defect again.
 */

const TASK_ID = '0193f0a1-0000-7000-8000-00000000b001'

function plan(stages: readonly string[]): TaskPlan {
  return {
    task_id: TASK_ID,
    skill_id: 'paper-revision',
    skill_digest: 'c'.repeat(64),
    steps: stages.map((stage) => ({ stage, status: 'pending' }) as PlanStage),
  }
}

function state(
  stages: ReadonlyArray<readonly [string, StageStatus]>,
  reason: string | null = null,
): TaskState {
  return {
    task: {
      task_id: TASK_ID,
      title: 'A revision round',
      goal: { objective: 'Revise the paper', success_criterion: 'All opinions answered' },
    },
    runs: [],
    stages: stages.map(([name, status]): Stage => ({
      stage_id: `stage-${name}`,
      task_id: TASK_ID,
      run_id: 'run-1',
      name,
      status,
      blocked_reason: reason,
    })),
    artifacts: [],
    approvals: [],
    last_event_seq: 0,
  }
}

const DECLARED = ['intake', 'inventory', 'retrieve', 'evidence', 'propose', 'draft', 'validate']

describe('the apply phase', () => {
  it('stands for the revision loop’s two stages, read from the runtime record', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([
        [REVISION_COPY_STAGE, 'completed'],
        [REVISION_PUBLICATION_STAGE, 'blocked'],
      ]),
    )
    const apply = segments.find((segment) => segment.phase === 'apply')

    expect(apply?.stageNames).toEqual([REVISION_COPY_STAGE, REVISION_PUBLICATION_STAGE])
    // The publication is waiting on its approval, and the copy has landed:
    // the phase has begun, so it is not waiting.
    expect(apply?.status).toBe('active')
  })

  it('is complete when both of the loop’s stages have finished', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([
        [REVISION_COPY_STAGE, 'completed'],
        [REVISION_PUBLICATION_STAGE, 'completed'],
      ]),
    )

    expect(segments.find((segment) => segment.phase === 'apply')?.status).toBe('completed')
  })

  it('is waiting when neither of the loop’s stages has run', () => {
    const segments = phaseSegments(plan(DECLARED), state([]))

    expect(segments.find((segment) => segment.phase === 'apply')).toMatchObject({
      stageNames: [],
      status: 'pending',
    })
  })
})

describe('a phase with some of its stages done', () => {
  it('has begun, rather than waiting', () => {
    // The copy landed and the publication has not asked yet. Reading only
    // `entered`/`blocked` drew this as waiting — a claim that nothing had
    // happened, over a store that holds a completed stage.
    const segments = phaseSegments(plan(DECLARED), state([[REVISION_COPY_STAGE, 'completed']]))

    expect(segments.find((segment) => segment.phase === 'apply')?.status).toBe('active')
  })

  it('is still complete only when every one of them is', () => {
    const segments = phaseSegments(plan(DECLARED), state([[REVISION_COPY_STAGE, 'completed']]))

    expect(segments.find((segment) => segment.phase === 'apply')?.status).not.toBe('completed')
  })
})

describe('a failure on a loop stage', () => {
  it('is attributed to the apply phase, not to no phase', () => {
    // The service's own sentence is what makes it a failure `taskFailure`
    // reports; a stage marked failed with no reason is a row the card cannot
    // explain, and it says nothing rather than guessing.
    const failed = taskFailure(
      plan(DECLARED),
      state([[REVISION_PUBLICATION_STAGE, 'failed']], 'the publication was refused'),
    )

    // `taskFailure` names the phase through this module's mapping, so the
    // card and the rail cannot disagree about what a stage is part of.
    expect(failed?.phase).toBe('apply')
    expect(failed?.stage).toBe(REVISION_PUBLICATION_STAGE)
  })
})

describe('the stage names this module copies', () => {
  /** The repository root, from this file's own location. */
  const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
  const loopPath = resolve(repoRoot, 'src', 'labcairn', 'application', 'revision_loop.py')

  it('are the ones the service declares', () => {
    if (!existsSync(loopPath)) {
      throw new Error(
        `the revision loop is not where this test looks for it (${loopPath}). ` +
          'The drift check cannot run, and a check that cannot run is not a check. ' +
          'Point this test at the new file rather than deleting the assertion.',
      )
    }
    const source = readFileSync(loopPath, 'utf-8')
    const declared = (name: string): string | null => {
      const match = new RegExp(`^${name}\\s*=\\s*"([^"]+)"`, 'm').exec(source)
      return match?.[1] ?? null
    }

    expect(declared('COPY_STAGE_NAME')).toBe(REVISION_COPY_STAGE)
    expect(declared('PUBLICATION_STAGE_NAME')).toBe(REVISION_PUBLICATION_STAGE)
  })
})

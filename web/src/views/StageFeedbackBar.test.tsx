import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { PlanStage, Stage, StageStatus, TaskPlan, TaskState } from '../api/generated'
import { TEXT } from '../app/strings'
import { StageFeedbackBar } from './StageFeedbackBar'
import { currentPhase, phaseSegments } from './stageFeedback'
import type { WorkbenchPhase } from './stageFeedback'

/**
 * The phase rail, read off the service's own answers.
 *
 * **What is checked here is that the rail does not invent state.** The phases
 * it draws come from the plan's declared stages and the task's runtime
 * statuses; a plan the service has not answered leaves the rail without a
 * claim; and every state is said twice — in text and in structure — so a
 * reader who cannot see the animation still knows where the work stands.
 */

const TASK_ID = '0193f0a1-0000-7000-8000-00000000b001'

const PLAN: TaskPlan = {
  task_id: TASK_ID,
  skill_id: 'paper-revision',
  skill_digest: 'c'.repeat(64),
  steps: [
    { stage: 'intake', status: 'completed' },
    { stage: 'inventory', status: 'completed' },
    { stage: 'retrieve', status: 'completed' },
    { stage: 'evidence', status: 'entered' },
    { stage: 'propose', status: 'pending' },
    { stage: 'draft', status: 'pending' },
    { stage: 'validate', status: 'pending' },
    { stage: 'deliver', status: 'pending' },
  ] as PlanStage[],
}

function runtimeStage(name: string, status: StageStatus): Stage {
  return {
    stage_id: `stage-${name}`,
    task_id: TASK_ID,
    run_id: 'run-1',
    name,
    status,
  }
}

const STATE: TaskState = {
  task: {
    task_id: TASK_ID,
    title: 'A revision round',
    goal: { objective: 'Revise the paper', success_criterion: 'All opinions answered' },
  },
  runs: [],
  stages: [runtimeStage('evidence', 'entered')],
  artifacts: [],
  approvals: [],
  last_event_seq: 4,
}

describe('the workbench phases', () => {
  it('read the plan’s declared stages and the runtime statuses', () => {
    const segments = phaseSegments(PLAN, STATE)

    expect(segments.map((segment) => segment.phase)).toEqual([
      'import',
      'locate',
      'suggest',
      'review',
      'apply',
      'deliver',
    ])
    expect(segments[0]).toMatchObject({ status: 'completed', stageNames: ['intake', 'inventory'] })
    expect(segments[1]).toMatchObject({ status: 'active', stageNames: ['retrieve', 'evidence'] })
    expect(segments[2]).toMatchObject({ status: 'pending', stageNames: ['propose'] })
    // The apply phase is the revision loop's, and the loop has not run in
    // this fixture: the plan declares none of its stages, so the phase has
    // no stage to read and says so rather than borrowing one.
    expect(segments[4]).toMatchObject({ status: 'pending', stageNames: [] })

    // The plan's steps carry the service's own derivation of status; the bar
    // reads that, so a runtime stage that is absent still lands as declared.
    const planOnly = phaseSegments(PLAN, null)
    expect(planOnly[0]?.status).toBe('completed')
    expect(planOnly[1]?.status).toBe('active')
  })

  it('name the current phase: the first active one, else the furthest finished one', () => {
    expect(currentPhase(phaseSegments(PLAN, STATE))).toBe('locate')

    // A round at rest is at its last finished phase, not a decorated "active".
    const finished: TaskState = {
      ...STATE,
      stages: [
        runtimeStage('intake', 'completed'),
        runtimeStage('inventory', 'completed'),
        runtimeStage('retrieve', 'completed'),
        runtimeStage('evidence', 'completed'),
        runtimeStage('propose', 'completed'),
        runtimeStage('draft', 'completed'),
        runtimeStage('validate', 'completed'),
        runtimeStage('deliver', 'completed'),
      ],
    }
    expect(currentPhase(phaseSegments(PLAN, finished))).toBe('deliver')
  })
})

describe('the phase rail', () => {
  /** The phases the rail was asked to open. */
  const opened: WorkbenchPhase[] = []
  const onOpenPhase = (phase: WorkbenchPhase): void => {
    opened.push(phase)
  }

  /** The rail, by the name the top bar gives it. */
  function theRail(): HTMLElement {
    return screen.getByRole('navigation', { name: TEXT.rail.label })
  }

  it('says the current phase in text and marks it in structure', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    expect(rail.getAttribute('data-stage')).toBe('locate')

    const status = within(rail).getByRole('status')
    expect(status).toHaveAttribute('aria-live', 'polite')
    expect(status).toHaveTextContent('当前阶段：定位（进行中）')

    // The active phase carries the mapping in structure too: the step is
    // named, and it is the one the round is on.
    const activeStep = rail.querySelector('[data-phase="locate"]')
    expect(activeStep).not.toBeNull()
    expect(activeStep?.getAttribute('data-status')).toBe('active')
    expect(activeStep).toHaveAttribute('aria-current', 'step')
  })

  it('draws every phase with its own name and state word', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    for (const label of ['导入', '定位', '生成', '审阅', '应用', '交付']) {
      expect(within(rail).getByText(label)).toBeInTheDocument()
    }
    // The fixture's round: import has finished, locate is running, and the
    // four phases behind it are still waiting.
    expect(within(rail).getAllByText('已完成')).toHaveLength(1)
    expect(within(rail).getAllByText('进行中')).toHaveLength(1)
    expect(within(rail).getAllByText('等待')).toHaveLength(4)
  })

  it('carries each phase’s state by a glyph, so no state is left to colour', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    const glyph = (phase: string): string | null =>
      rail.querySelector(`[data-phase="${phase}"] .phase-rail__glyph`)?.textContent ?? null
    // Done is a tick, working is an ellipsis, and waiting is the phase's own
    // number.
    expect(glyph('import')).toBe('✓')
    expect(glyph('locate')).toBe('…')
    expect(glyph('suggest')).toBe('3')
    expect(glyph('review')).toBe('4')
    expect(glyph('apply')).toBe('5')
    expect(glyph('deliver')).toBe('6')
  })

  it('claims no phase when the service has not answered with a plan', () => {
    render(<StageFeedbackBar plan={null} state={null} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    expect(rail.getAttribute('data-stage')).toBe('none')
    expect(within(rail).getByRole('status')).toHaveTextContent('尚未认定任何阶段')
    for (const step of rail.querySelectorAll('[data-phase]')) {
      expect(step.getAttribute('data-status')).toBe('unknown')
    }
  })

  it('draws the runtime stages the store holds, even before a plan lands', () => {
    render(<StageFeedbackBar plan={null} state={STATE} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    expect(within(rail).getByRole('status')).toHaveTextContent('当前阶段：定位（进行中）')
    // With no plan, the locate phase stands for the one stage the store's
    // runtime record holds.
    expect(rail.querySelector('[data-phase="locate"]')?.getAttribute('data-stages')).toBe(
      'evidence',
    )
  })

  it('opens the phase a reader presses', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} onOpenPhase={onOpenPhase} />)

    fireEvent.click(within(theRail()).getByRole('button', { name: /审阅/ }))

    expect(opened).toEqual(['review'])
  })
})

import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { PlanStage, Stage, StageStatus, TaskPlan, TaskState } from '../api/generated'
import { TEXT } from '../app/strings'
import type { LocationState, ReviewDecision, ReviewOpinion } from './reviewContract'
import { StageFeedbackBar } from './StageFeedbackBar'
import { currentPhase, phaseSegments } from './stageFeedback'
import type { RoundStanding, WorkbenchPhase } from './stageFeedback'

/**
 * The phase rail, read off the service's own answers.
 *
 * **What is checked here is that the rail does not invent state.** Each phase
 * is drawn from the answer it is about — the plan's steps, the task's runtime
 * stages, or the round's opinions — and says which one in its structure; an
 * answer the service has not given leaves its phases without a claim; and
 * every state is said twice — in text and in structure — so a reader who
 * cannot see the animation still knows where the work stands.
 */

const TASK_ID = '0193f0a1-0000-7000-8000-00000000b001'

const PLAN: TaskPlan = {
  task_id: TASK_ID,
  skill_id: 'labcairn.manuscript-revision-round.v1',
  skill_digest: 'c'.repeat(64),
  steps: [
    { stage: 'import', status: 'completed' },
    { stage: 'suggest', status: 'pending' },
    { stage: 'apply', status: 'pending' },
    { stage: 'export', status: 'pending' },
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
  stages: [],
  artifacts: [],
  approvals: [],
  last_event_seq: 4,
}

/** One opinion, placed or not, decided or not. */
function opinion(
  id: string,
  location: LocationState,
  decision: ReviewDecision | null = null,
): ReviewOpinion {
  return {
    feedback_id: id,
    issue_key: id,
    version_id: 'v1',
    comment_text: `comment ${id}`,
    author: 'advisor',
    anchor_status: location === 'located' ? 'resolved' : 'unknown',
    anchor_reason: null,
    anchor_paragraph: location === 'located' ? 1 : null,
    anchor_start: 0,
    anchor_end: 0,
    anchor_text: null,
    comment_locator: null,
    location_state: location,
    suggestion: null,
    decision,
    response_states: [],
  }
}

/** A round in which locating is under way and nothing is decided. */
const ROUND: RoundStanding = {
  opinions: [opinion('a', 'located'), opinion('b', 'uncertain_location')],
  actions: [],
}

describe('the workbench phases', () => {
  it('read the answer each one is about', () => {
    const segments = phaseSegments(PLAN, STATE, ROUND)

    expect(segments.map((segment) => segment.phase)).toEqual([
      'import',
      'locate',
      'suggest',
      'review',
      'apply',
      'deliver',
    ])
    expect(segments.map((segment) => segment.source)).toEqual([
      'plan',
      'opinions',
      'opinions',
      'decisions',
      'runtime',
      'plan',
    ])
    expect(segments[0]).toMatchObject({ status: 'completed', stageNames: ['import'] })
    expect(segments[1]).toMatchObject({ status: 'active', stageNames: [] })
    expect(segments[2]).toMatchObject({ status: 'pending', stageNames: ['suggest'] })
    expect(segments[3]).toMatchObject({ status: 'pending', stageNames: [] })
    // The apply phase is the revision loop's, and the loop has not run in
    // this fixture: the runtime record holds neither of its rows, so the
    // phase has no stage to read and says so rather than borrowing one.
    expect(segments[4]).toMatchObject({ status: 'pending', stageNames: [] })
    expect(segments[5]).toMatchObject({ status: 'pending', stageNames: ['export'] })

    // The plan's steps carry the service's own derivation of status; the bar
    // reads that, so a runtime stage that is absent still lands as declared.
    const planOnly = phaseSegments(PLAN, null, null)
    expect(planOnly[0]?.status).toBe('completed')
    expect(planOnly[2]?.status).toBe('pending')
  })

  it('name the current phase: the first active one, else the furthest finished one', () => {
    expect(currentPhase(phaseSegments(PLAN, STATE, ROUND))).toBe('locate')

    // A round at rest is at its last finished phase, not a decorated "active".
    const finishedPlan: TaskPlan = {
      ...PLAN,
      steps: [
        { stage: 'import', status: 'completed' },
        { stage: 'suggest', status: 'completed' },
        { stage: 'apply', status: 'completed' },
        { stage: 'export', status: 'completed' },
      ] as PlanStage[],
    }
    const finished: TaskState = {
      ...STATE,
      stages: [
        runtimeStage('revision-copy', 'completed'),
        runtimeStage('revision-publication', 'completed'),
      ],
    }
    const finishedRound: RoundStanding = {
      opinions: [
        opinion('a', 'located', {
          verdict: 'accepted',
          operator: 'user',
          decided_at: '2026-12-06T00:00:00Z',
          needs_evidence: false,
        }),
      ],
      actions: [],
    }
    expect(currentPhase(phaseSegments(finishedPlan, finished, finishedRound))).toBe('deliver')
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
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={ROUND} onOpenPhase={onOpenPhase} />)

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

  it('says in structure which answer each phase is read from', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={ROUND} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    const source = (phase: string): string | null =>
      rail.querySelector(`[data-phase="${phase}"]`)?.getAttribute('data-source') ?? null

    expect(source('import')).toBe('plan')
    expect(source('locate')).toBe('opinions')
    expect(source('suggest')).toBe('opinions')
    expect(source('review')).toBe('decisions')
    expect(source('apply')).toBe('runtime')
    expect(source('deliver')).toBe('plan')
  })

  it('draws every phase with its own name and state word', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={ROUND} onOpenPhase={onOpenPhase} />)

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
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={ROUND} onOpenPhase={onOpenPhase} />)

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

  it('says the plan is waiting rather than missing when every step is pending', () => {
    const pendingPlan: TaskPlan = {
      ...PLAN,
      steps: [
        { stage: 'import', status: 'pending' },
        { stage: 'suggest', status: 'pending' },
        { stage: 'apply', status: 'pending' },
        { stage: 'export', status: 'pending' },
      ] as PlanStage[],
    }
    render(
      <StageFeedbackBar
        plan={pendingPlan}
        state={STATE}
        round={{ opinions: [], actions: [] }}
        onOpenPhase={onOpenPhase}
      />,
    )

    const rail = theRail()
    const status = within(rail).getByRole('status')
    expect(status).toHaveTextContent(TEXT.rail.waiting)
    expect(status).not.toHaveTextContent(TEXT.rail.none)
    for (const step of rail.querySelectorAll('[data-phase]')) {
      expect(step.getAttribute('data-status')).toBe('pending')
    }
  })

  it('claims no phase when the service has not answered at all', () => {
    render(<StageFeedbackBar plan={null} state={null} round={null} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    expect(rail.getAttribute('data-stage')).toBe('none')
    expect(within(rail).getByRole('status')).toHaveTextContent('尚未认定任何阶段')
    for (const step of rail.querySelectorAll('[data-phase]')) {
      expect(step.getAttribute('data-status')).toBe('unknown')
    }
  })

  it('claims the three opinion phases, and only those, when only the round has answered', () => {
    render(<StageFeedbackBar plan={null} state={null} round={ROUND} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    const status = (phase: string): string | null =>
      rail.querySelector(`[data-phase="${phase}"]`)?.getAttribute('data-status') ?? null

    // The round is what locate, suggest and review are about, so a round
    // that has been read is an answer for those three and for nothing else:
    // the stages are still unclaimed rather than drawn as waiting.
    expect(status('locate')).toBe('active')
    expect(status('suggest')).toBe('pending')
    expect(status('review')).toBe('pending')
    expect(status('import')).toBe('unknown')
    expect(status('apply')).toBe('unknown')
    expect(status('deliver')).toBe('unknown')
  })

  it('draws the runtime stages the store holds, even before a plan lands', () => {
    const applied: TaskState = { ...STATE, stages: [runtimeStage('revision-copy', 'completed')] }
    render(<StageFeedbackBar plan={null} state={applied} round={null} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    expect(within(rail).getByRole('status')).toHaveTextContent('当前阶段：应用（进行中）')
    // With no plan, the apply phase stands for the one row the store's
    // runtime record holds.
    expect(rail.querySelector('[data-phase="apply"]')?.getAttribute('data-stages')).toBe(
      'revision-copy',
    )
    // And the two opinion phases make no claim, because no round was read.
    expect(rail.querySelector('[data-phase="locate"]')?.getAttribute('data-status')).toBe('unknown')
  })

  it('ignores a round whose task differs from the task the plan names', () => {
    const stale: RoundStanding = {
      ...ROUND,
      taskId: '0193f0a1-0000-7000-8000-00000000f001',
    }
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={stale} onOpenPhase={onOpenPhase} />)

    const rail = theRail()
    const status = (phase: string): string | null =>
      rail.querySelector(`[data-phase="${phase}"]`)?.getAttribute('data-status') ?? null
    // The stale round's located opinion must not mark locate active; the
    // plan's import step remains the only completed phase.
    expect(status('import')).toBe('completed')
    expect(status('locate')).toBe('unknown')
    expect(status('suggest')).toBe('pending')
    expect(status('review')).toBe('unknown')
  })

  it('opens the phase a reader presses', () => {
    render(<StageFeedbackBar plan={PLAN} state={STATE} round={ROUND} onOpenPhase={onOpenPhase} />)

    fireEvent.click(within(theRail()).getByRole('button', { name: /审阅/ }))

    expect(opened).toEqual(['review'])
  })
})

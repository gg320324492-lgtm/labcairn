// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

import type { PlanStage, Stage, StageStatus, TaskPlan, TaskState } from '../api/generated'
import { taskFailure } from '../app/taskFailure'
import type {
  LocationState,
  ReviewDecision,
  ReviewOpinion,
  ReviewSuggestion,
} from './reviewContract'
import type { DeskAction } from './reviewDeskModel'
import {
  phaseSegments,
  REVISION_COPY_STAGE,
  REVISION_PUBLICATION_STAGE,
  roundStandingFor,
} from './stageFeedback'
import type { RoundStanding } from './stageFeedback'

/**
 * Which answer each phase is read from, and that it is read from that one.
 *
 * **The apply phase is why this file exists.** The rail once read the plan's
 * declared stages alone, and the revision loop's two stages were not in that
 * vocabulary — so the apply phase was drawn as waiting over a round that had
 * applied.
 *
 * **Locate and review are the reason the second half exists.** They were drawn
 * from stage names nothing in the service writes a row under, so they were
 * waiting however far the round got. Each is now read from the round's own
 * answer — where each opinion is anchored, and which verdict stands for it —
 * and the tests below give the rail rounds that differ in exactly one of those
 * facts, so a phase that read the other one would go red.
 *
 * **The names here are copies of values the service owns**, so the last test
 * reads the service's declaration and fails when the two spellings drift
 * apart. A rail that quietly stopped finding the round's stages would be a
 * rail that says a finished round is waiting, which is the defect again.
 */

const TASK_ID = '0193f0a1-0000-7000-8000-00000000b001'

/** A plan whose declared steps carry the given statuses, and reasons where given. */
function plan(steps: ReadonlyArray<readonly [string, StageStatus, (string | null)?]>): TaskPlan {
  return {
    task_id: TASK_ID,
    skill_id: 'labcairn.manuscript-revision-round.v1',
    skill_digest: 'c'.repeat(64),
    steps: steps.map(
      ([stage, status, reason]) => ({ stage, status, blocked_reason: reason ?? null }) as PlanStage,
    ),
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

/** The decision the service recorded. */
function decided(verdict: ReviewDecision['verdict']): ReviewDecision {
  return { verdict, operator: 'user', decided_at: '2026-12-06T00:00:00Z', needs_evidence: false }
}

/** A verdict the review screen recorded while the service's routes did not answer. */
function action(feedbackId: string, verdict: DeskAction['verdict']): DeskAction {
  return { feedbackId, verdict, needsEvidence: false }
}

function round(
  opinions: readonly ReviewOpinion[],
  actions: readonly DeskAction[] = [],
  applied: boolean | null = null,
): RoundStanding {
  return { opinions, actions, applied }
}

/** One suggestion, as the service records it against an opinion. */
function suggestion(): ReviewSuggestion {
  return {
    part: 'word/document.xml',
    paragraph: 1,
    old_text: 'before',
    new_text: 'after',
    author: 'model:test',
    proposed_at: '2026-12-06T00:00:00Z',
    evidence_refs: [],
    grounds: null,
  }
}

/** One opinion that already carries a suggestion. */
function suggested(id: string, location: LocationState): ReviewOpinion {
  return { ...opinion(id, location), suggestion: suggestion() }
}

const DECLARED: ReadonlyArray<readonly [string, StageStatus]> = [
  ['import', 'pending'],
  ['suggest', 'pending'],
  ['apply', 'pending'],
  ['export', 'pending'],
]

describe('what each phase is read from', () => {
  it('is the answer the phase is about, and no other', () => {
    const segments = phaseSegments(plan(DECLARED), state([]), round([]))

    expect(segments.map((segment) => [segment.phase, segment.source])).toEqual([
      ['import', 'plan'],
      ['locate', 'opinions'],
      ['suggest', 'opinions'],
      ['review', 'decisions'],
      ['apply', 'runtime'],
      ['deliver', 'plan'],
    ])
  })

  it('gives the two phases read off the round no stage name at all', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([[REVISION_COPY_STAGE, 'completed']]),
      round([opinion('a', 'located')]),
    )

    // The runtime record holds a stage and the round holds an opinion, and
    // neither is read by the other's phase: locate and review stand for no
    // stage, and the apply phase reads neither opinion.
    expect(segments.find((segment) => segment.phase === 'locate')?.stageNames).toEqual([])
    expect(segments.find((segment) => segment.phase === 'review')?.stageNames).toEqual([])
    expect(segments.find((segment) => segment.phase === 'apply')?.stageNames).toEqual([
      REVISION_COPY_STAGE,
    ])
  })
})

describe('the phases that are stages', () => {
  it('read the plan’s own steps for import, suggest and export', () => {
    const segments = phaseSegments(
      plan([
        ['import', 'completed'],
        ['suggest', 'blocked'],
        ['apply', 'pending'],
        ['export', 'pending'],
      ]),
      state([]),
      round([]),
    )

    expect(segments.find((segment) => segment.phase === 'import')).toMatchObject({
      stageNames: ['import'],
      status: 'completed',
    })
    // A suggestion ask that is waiting for a human's consent is the suggest
    // phase being under way, not waiting to begin.
    expect(segments.find((segment) => segment.phase === 'suggest')).toMatchObject({
      stageNames: ['suggest'],
      status: 'active',
    })
    expect(segments.find((segment) => segment.phase === 'deliver')).toMatchObject({
      stageNames: ['export'],
      status: 'pending',
    })
  })

  it('do not move when the round’s opinions change', () => {
    const undecided = phaseSegments(plan(DECLARED), state([]), round([opinion('a', 'located')]))
    const decidedRound = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located', decided('accepted'))]),
    )
    const stages = (segments: readonly { readonly phase: string; readonly status: string }[]) =>
      segments
        .filter((segment) => segment.phase !== 'locate' && segment.phase !== 'review')
        .map((segment) => segment.status)

    // A verdict is the review phase's fact; the four phases that are stages
    // read the plan and the runtime record, and neither of those changed.
    expect(stages(decidedRound)).toEqual(stages(undecided))
  })
})

describe('the apply phase', () => {
  it('stands for the revision loop’s two stages, read from the runtime record', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([
        [REVISION_COPY_STAGE, 'completed'],
        [REVISION_PUBLICATION_STAGE, 'blocked'],
      ]),
      round([]),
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
      round([]),
    )

    expect(segments.find((segment) => segment.phase === 'apply')?.status).toBe('completed')
  })

  it('is waiting when neither of the loop’s stages has run', () => {
    const segments = phaseSegments(plan(DECLARED), state([]), round([]))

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
    const segments = phaseSegments(
      plan(DECLARED),
      state([[REVISION_COPY_STAGE, 'completed']]),
      round([]),
    )

    expect(segments.find((segment) => segment.phase === 'apply')?.status).toBe('active')
  })

  it('is still complete only when every one of them is', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([[REVISION_COPY_STAGE, 'completed']]),
      round([]),
    )

    expect(segments.find((segment) => segment.phase === 'apply')?.status).not.toBe('completed')
  })
})

describe('the locate phase', () => {
  it('is complete when every opinion is located', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located'), opinion('b', 'located')]),
    )

    expect(segments.find((segment) => segment.phase === 'locate')?.status).toBe('completed')
  })

  it('is under way when some are and some are not', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located'), opinion('b', 'uncertain_location')]),
    )

    expect(segments.find((segment) => segment.phase === 'locate')?.status).toBe('active')
  })

  it('is waiting when no opinion is located, and when there is none', () => {
    const unlocated = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'needs_evidence')]),
    )
    const none = phaseSegments(plan(DECLARED), state([]), round([]))

    expect(unlocated.find((segment) => segment.phase === 'locate')?.status).toBe('pending')
    expect(none.find((segment) => segment.phase === 'locate')?.status).toBe('pending')
  })

  it('does not move for a decision, which is the review phase’s fact', () => {
    const located = phaseSegments(plan(DECLARED), state([]), round([opinion('a', 'located')]))
    const locatedAndDecided = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located', decided('accepted'))]),
    )

    expect(locatedAndDecided.find((segment) => segment.phase === 'locate')?.status).toBe(
      located.find((segment) => segment.phase === 'locate')?.status,
    )
  })

  it('settles unlocatable opinions once every opinion is decided or the round is applied', () => {
    const decidedRound = phaseSegments(
      plan(DECLARED),
      state([]),
      round([
        opinion('a', 'located', decided('accepted')),
        opinion('b', 'uncertain_location', decided('rejected')),
      ]),
    )
    const appliedRound = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located'), opinion('b', 'needs_evidence')], [], true),
    )

    // An unlocatable opinion cannot become located by waiting; leaving it in
    // the denominator would keep the phase spinning over a finished review.
    expect(decidedRound.find((segment) => segment.phase === 'locate')?.status).toBe('completed')
    expect(appliedRound.find((segment) => segment.phase === 'locate')?.status).toBe('completed')
  })
})

describe('the review phase', () => {
  it('is complete when every opinion carries a standing decision', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([
        opinion('a', 'located', decided('accepted')),
        opinion('b', 'located', decided('rejected')),
      ]),
    )

    expect(segments.find((segment) => segment.phase === 'review')?.status).toBe('completed')
  })

  it('is under way when some do and some do not', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located', decided('accepted')), opinion('b', 'located')]),
    )

    expect(segments.find((segment) => segment.phase === 'review')?.status).toBe('active')
  })

  it('is waiting when no opinion is decided, and when there is none', () => {
    const undecided = phaseSegments(plan(DECLARED), state([]), round([opinion('a', 'located')]))
    const none = phaseSegments(plan(DECLARED), state([]), round([]))

    expect(undecided.find((segment) => segment.phase === 'review')?.status).toBe('pending')
    expect(none.find((segment) => segment.phase === 'review')?.status).toBe('pending')
  })

  it('reads the verdict the review screen recorded where the service holds none', () => {
    // The round's routes do not answer on every machine, and the screen keeps
    // the verdict a person chose. `standingVerdict` decides which stands; this
    // phase reads its answer rather than the service's row alone.
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located')], [action('a', 'accepted')]),
    )

    expect(segments.find((segment) => segment.phase === 'review')?.status).toBe('completed')
  })

  it('does not move for an anchor, which is the locate phase’s fact', () => {
    const undecided = phaseSegments(plan(DECLARED), state([]), round([opinion('a', 'located')]))
    const undecidedAndUnlocated = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'needs_evidence')]),
    )

    expect(undecidedAndUnlocated.find((segment) => segment.phase === 'review')?.status).toBe(
      undecided.find((segment) => segment.phase === 'review')?.status,
    )
  })
})

describe('the suggest phase with unlocatable opinions', () => {
  it('excludes opinions a suggestion cannot answer from its denominator', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([suggested('a', 'located'), opinion('b', 'uncertain_location')]),
    )

    expect(segments.find((segment) => segment.phase === 'suggest')?.status).toBe('completed')
  })

  it('settles a closed round whose locatable opinions have no suggestion', () => {
    const segments = phaseSegments(
      plan(DECLARED),
      state([]),
      round([opinion('a', 'located'), opinion('b', 'uncertain_location')], [], true),
    )

    expect(segments.find((segment) => segment.phase === 'suggest')?.status).toBe('completed')
  })
})

describe('a round that has not been read', () => {
  it('leaves the two opinion phases waiting, whatever the plan says', () => {
    const segments = phaseSegments(
      plan([
        ['import', 'completed'],
        ['suggest', 'completed'],
        ['apply', 'completed'],
        ['export', 'completed'],
      ]),
      state([]),
      null,
    )

    expect(segments.find((segment) => segment.phase === 'locate')?.status).toBe('pending')
    expect(segments.find((segment) => segment.phase === 'review')?.status).toBe('pending')
    expect(segments.find((segment) => segment.phase === 'import')?.status).toBe('completed')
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

  it('is attributed through the plan’s own step, which is the phase’s name', () => {
    const failed = taskFailure(
      plan([
        ['import', 'completed'],
        ['suggest', 'completed'],
        ['apply', 'failed', 'the publication was refused'],
        ['export', 'pending'],
      ]),
      state([]),
    )

    expect(failed?.phase).toBe('apply')
    expect(failed?.stage).toBe('apply')
  })
})

describe('the stage names this module copies', () => {
  /** The repository root, from this file's own location. */
  const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
  const declarationPath = resolve(repoRoot, 'src', 'labcairn', 'application', 'round_plan.py')

  it('are the ones the service declares', () => {
    if (!existsSync(declarationPath)) {
      throw new Error(
        `the round's declaration is not where this test looks for it (${declarationPath}). ` +
          'The drift check cannot run, and a check that cannot run is not a check. ' +
          'Point this test at the new file rather than deleting the assertion.',
      )
    }
    const source = readFileSync(declarationPath, 'utf-8')
    const declared = (name: string): string | null => {
      // The declaration is typed (`NAME: Final[str] = "…"`), so the name may
      // carry an annotation between itself and the value.
      const match = new RegExp(`^${name}(?::[^=]+)?\\s*=\\s*"([^"]+)"`, 'm').exec(source)
      return match?.[1] ?? null
    }

    expect(declared('APPLY_COPY_ROW')).toBe(REVISION_COPY_STAGE)
    expect(declared('APPLY_PUBLICATION_ROW')).toBe(REVISION_PUBLICATION_STAGE)
    // The three single-row phases are drawn from the plan's steps, so the
    // names the rail looks for there are the declaration's rows too.
    expect(declared('IMPORT_ROW')).toBe('import')
    expect(declared('SUGGEST_ROW')).toBe('suggest')
    expect(declared('EXPORT_ROW')).toBe('export')
  })

  it('are the ones the front end asks under, and the one ask that is not a step of the round', () => {
    const pathsPath = resolve(repoRoot, 'web', 'src', 'api', 'paths.ts')
    const analysisPath = resolve(repoRoot, 'src', 'labcairn', 'application', 'analysis.py')
    for (const path of [pathsPath, analysisPath]) {
      if (!existsSync(path)) {
        throw new Error(
          `a file this drift check reads is not where it looks for it (${path}). ` +
            'The drift check cannot run, and a check that cannot run is not a check.',
        )
      }
    }
    const sent = [...readFileSync(pathsPath, 'utf-8').matchAll(/stage_name: '([^']+)'/g)]
      .map((match) => match[1])
      .sort()

    // Every ask the front end sends writes a stage row under the name it
    // carries, so the names it sends are read here as well as the names the
    // rail reads. `suggest` is the round's own row, and the first test holds
    // it to the declaration. `analysis` is the figure's ask, and it is not a
    // step of the round: a figure is drawn from a source's material, so the
    // plan has no step to report it under. It is the service's own name for
    // that effect, and the copy here is held to it.
    expect(sent).toEqual(['analysis', 'suggest'])
    const analysisSource = readFileSync(analysisPath, 'utf-8')
    const analysisName =
      /^ANALYSIS_STAGE_NAME(?::[^=]+)?\s*=\s*"([^"]+)"/m.exec(analysisSource)?.[1] ?? null
    expect(analysisName).toBe(sent[0])
  })
})

/**
 * The rail on a workspace whose plan carries an earlier round.
 *
 * **The G1-3 witness.** The plan is one set of rows for the workspace, not
 * one per round, so a second round on the same paper inherits `apply` and
 * `export` as `completed` from the round before it. The trial measured the
 * rail drawing exactly that beside a `suggest` step still `pending`, over a
 * round whose fourteen opinions already carried suggestions. These tests
 * give the rail that contradictory plan and a round of the current round's
 * own facts, and hold it to the facts.
 */
describe('the round the rail describes', () => {
  // An earlier round's apply and export, accumulated in the shared plan.
  const CUMULATIVE: ReadonlyArray<readonly [string, StageStatus]> = [
    ['import', 'completed'],
    ['suggest', 'pending'],
    ['apply', 'completed'],
    ['export', 'completed'],
  ]
  const FINISHED_APPLY: ReadonlyArray<readonly [string, StageStatus]> = [
    [REVISION_COPY_STAGE, 'completed'],
    [REVISION_PUBLICATION_STAGE, 'completed'],
  ]

  it('reads suggest, apply and deliver from the current round, not the cumulative plan', () => {
    // Two opinions that each already carry a suggestion, in a round that has
    // not been applied; the plan still claims the previous round's apply.
    const current = round([suggested('a', 'located'), suggested('b', 'located')], [], false)
    const segments = phaseSegments(plan(CUMULATIVE), state(FINISHED_APPLY), current)
    const statuses = Object.fromEntries(segments.map((segment) => [segment.phase, segment.status]))

    expect(statuses.suggest).toBe('completed')
    expect(statuses.apply).toBe('pending')
    expect(statuses.deliver).toBe('pending')
  })

  it("draws apply and deliver complete only when the round's own applied fact says so", () => {
    const applied = phaseSegments(plan(DECLARED), state([]), round([], [], true))
    const statuses = Object.fromEntries(applied.map((segment) => [segment.phase, segment.status]))

    expect(statuses.apply).toBe('completed')
    expect(statuses.deliver).toBe('completed')
  })
})

describe('a round scoped to another task', () => {
  const OTHER_TASK = '0193f0a1-0000-7000-8000-00000000f001'
  const IMPORT_ONLY: ReadonlyArray<readonly [string, StageStatus]> = [
    ['import', 'completed'],
    ['suggest', 'pending'],
    ['apply', 'pending'],
    ['export', 'pending'],
  ]

  it('is ignored for every phase, including its applied state', () => {
    // Red when an old task's applied round drives this task's rail: every
    // phase would read the old round's opinions, decisions and apply.
    const stale: RoundStanding = {
      ...round([opinion('a', 'located', decided('accepted'))], [], true),
      taskId: OTHER_TASK,
    }
    const segments = phaseSegments(plan(IMPORT_ONLY), state([]), stale)
    const statuses = Object.fromEntries(segments.map((segment) => [segment.phase, segment.status]))

    expect(statuses.import).toBe('completed')
    expect(statuses.locate).toBe('pending')
    expect(statuses.suggest).toBe('pending')
    expect(statuses.review).toBe('pending')
    expect(statuses.apply).toBe('pending')
    expect(statuses.deliver).toBe('pending')
  })

  it('applies when the round names the plan task, in either task-id spelling', () => {
    const owned: RoundStanding = {
      ...round([opinion('a', 'located', decided('accepted'))], [], true),
      taskId: TASK_ID,
    }
    const serviceSpelling: RoundStanding = {
      opinions: owned.opinions,
      actions: owned.actions,
      applied: true,
      task_id: TASK_ID,
    }
    for (const candidate of [owned, serviceSpelling]) {
      const segments = phaseSegments(plan(IMPORT_ONLY), state([]), candidate)
      const statuses = Object.fromEntries(
        segments.map((segment) => [segment.phase, segment.status]),
      )
      expect(statuses.locate).toBe('completed')
      expect(statuses.suggest).toBe('completed')
      expect(statuses.review).toBe('completed')
      expect(statuses.apply).toBe('completed')
      expect(statuses.deliver).toBe('completed')
    }
  })

  it('roundStandingFor returns the round only when its task matches', () => {
    const owned: RoundStanding = { ...round([]), taskId: TASK_ID }
    const stale: RoundStanding = { ...round([]), taskId: OTHER_TASK }
    expect(roundStandingFor(plan(IMPORT_ONLY), state([]), owned)).toBe(owned)
    expect(roundStandingFor(plan(IMPORT_ONLY), state([]), stale)).toBeNull()
    expect(roundStandingFor(null, null, stale)).toBe(stale)
  })
})

/**
 * The stage feedback bar's reading of the service's state.
 *
 * **The phases are read, not declared.** Everything here maps the service's
 * own answers — the declared plan's steps and the runtime stages — onto the
 * workbench's phases, and nothing here invents a stage the service has not
 * named. The module is separate from the bar's component so that both the
 * mapping and the component can be witnessed apart.
 */

import type { TaskPlan, TaskState } from '../api/generated'

/** The phases the workbench follows, in the order a round runs. */
export const WORKBENCH_PHASES = [
  'import',
  'locate',
  'suggest',
  'review',
  'apply',
  'deliver',
] as const

export type WorkbenchPhase = (typeof WORKBENCH_PHASES)[number]

/** How a phase stands, in the service's own vocabulary. */
export type PhaseStatus = 'pending' | 'active' | 'completed'

/** What one bar segment is drawn from. */
export interface PhaseSegment {
  /** The workbench phase the segment names. */
  readonly phase: WorkbenchPhase
  /** The declared stage names the phase stands for. */
  readonly stageNames: readonly string[]
  /** How far the phase has got, read off its stages. */
  readonly status: PhaseStatus
}

/**
 * The two stages the revision loop runs under, named as the service names
 * them.
 *
 * **They are not in the declared vocabulary.** `StageName` carries the eight
 * stages of the report workflow (`intake` … `deliver`); the apply is a
 * different path, and its two approval-gated effects run under these names
 * (`src/labcairn/application/revision_loop.py`). The rail read the plan
 * alone, so it never saw them, and the apply phase was drawn as waiting for
 * a round that had already applied.
 *
 * **A literal here is a copy of a value the service owns**, so
 * `stageFeedback.test.ts` reads that file and fails when the two spellings
 * drift apart. A rail that silently stopped finding the apply's stages would
 * be a rail that says a finished round is waiting.
 */
export const REVISION_COPY_STAGE = 'revision-copy'
export const REVISION_PUBLICATION_STAGE = 'revision-publication'

/**
 * Which stages stand behind each workbench phase.
 *
 * The plan's stage vocabulary is the service's (`StageName`): the intake and
 * inventory stages import the material, the retrieve and evidence stages
 * locate what the comments anchor to, the propose stage generates the
 * suggestions, and the draft and validate stages are the desk's review work.
 * The apply phase is the revision loop's two stages, which are read from the
 * task's runtime record rather than from the plan.
 *
 * **Three of the plan's names are declared and never written.** `propose`,
 * `validate` and `deliver` are in the plan's vocabulary, so the phases that
 * stand for them are drawn — but nothing in this tree writes a stage row
 * under those names:
 *
 * - the suggestions are asked for under `suggestion` (the desk) and
 *   `suggest` (the CLI's own command), neither of which is `propose`;
 * - `draft` is written by the revision loop's copy, which is the apply
 *   phase's own stage, not the review's;
 * - `validate` and `deliver` have no writer at all — the export reads the
 *   binding's manifest and records no stage.
 *
 * So those three phases stay pending however far the round gets. That is the
 * service's state, not the rail's guess, and this module does not paper over
 * it by mapping a phase onto a stage name the service does not use for it: a
 * rail that reported the suggestion phase as running because an approval row
 * named `suggestion` would be reporting a stage the plan does not have.
 * Closing it is the service's call — one vocabulary for the suggestion's
 * stage, and a stage the export runs — not the front end's.
 */
const PHASE_STAGE_NAMES: Readonly<Record<WorkbenchPhase, readonly string[]>> = {
  import: ['intake', 'inventory'],
  locate: ['retrieve', 'evidence'],
  suggest: ['propose'],
  review: ['draft', 'validate'],
  apply: [REVISION_COPY_STAGE, REVISION_PUBLICATION_STAGE],
  deliver: ['deliver'],
}

/** The declared statuses that mean a stage has finished. */
const COMPLETED_STATUSES: ReadonlySet<string> = new Set(['completed'])

/** The declared statuses that mean a stage is running or blocked on work. */
const ACTIVE_STATUSES: ReadonlySet<string> = new Set(['entered', 'blocked'])

/**
 * Read the workbench's phases off the service's own answers.
 *
 * **A phase is its stages.** A phase whose stages have all completed is
 * complete; a phase with any stage entered or blocked is active; and a phase
 * whose stages are all still pending is pending. The plan's steps carry the
 * declared order and the service's own derivation of each step's status, and
 * the task's runtime stages carry the store's record — a step the plan
 * declares but the store has not run yet is a pending stage, not a missing
 * one.
 *
 * **A phase that has started is not waiting.** A phase with some stages
 * completed and the rest untouched was, until this rule, drawn as pending —
 * so a round whose copy had landed but whose publication had not yet asked
 * showed the apply phase as waiting, which reads as "nothing has happened
 * here" over work the store records. Half a phase's stages done is the phase
 * being under way, and the rail says it is active. The statuses are the
 * service's; only the summary of them is this module's.
 */
export function phaseSegments(plan: TaskPlan | null, state: TaskState | null): PhaseSegment[] {
  const declared: string[] = []
  for (const step of plan?.steps ?? []) {
    if (!declared.includes(step.stage)) {
      declared.push(step.stage)
    }
  }
  // The runtime stages are the store's own record; a stage that ran without
  // being in the plan read is still the service's word, and it is drawn.
  for (const stage of state?.stages ?? []) {
    if (!declared.includes(stage.name)) {
      declared.push(stage.name)
    }
  }

  const statuses = new Map<string, string>()
  // The plan's steps already carry the service's derivation — read_plan sets
  // each declared step's status from the store's latest stage — so they are
  // read first, and the runtime stages (which may name a stage the plan read
  // has not) are laid over them.
  for (const step of plan?.steps ?? []) {
    statuses.set(step.stage, step.status)
  }
  for (const stage of state?.stages ?? []) {
    if (stage.status !== undefined) {
      statuses.set(stage.name, stage.status)
    }
  }

  return WORKBENCH_PHASES.map((phase) => {
    // **What the phase is said to stand for is what the service named.** The
    // reported list is the declared subset, so a reader of `stageNames` is
    // reading names the service has actually spoken.
    const stageNames = PHASE_STAGE_NAMES[phase].filter((name) => declared.includes(name))
    if (stageNames.length === 0) {
      return { phase, stageNames, status: 'pending' as const }
    }
    // **The status is read over every stage the phase stands for, not only
    // the named ones.** A stage that has not been named yet is a stage that
    // has not run, and leaving it out of the count made a phase with one
    // stage done and one untouched read as complete — the apply was drawn
    // finished after its copy landed and before its publication asked.
    const stageStatuses = PHASE_STAGE_NAMES[phase].map((name) => statuses.get(name) ?? 'pending')
    if (stageStatuses.every((status) => COMPLETED_STATUSES.has(status))) {
      return { phase, stageNames, status: 'completed' as const }
    }
    // A stage the service is on, or one it has finished while another has
    // not started, both mean the phase has begun. Reading only the first
    // would draw a half-applied round as waiting.
    if (
      stageStatuses.some((status) => ACTIVE_STATUSES.has(status)) ||
      stageStatuses.some((status) => COMPLETED_STATUSES.has(status))
    ) {
      return { phase, stageNames, status: 'active' as const }
    }
    return { phase, stageNames, status: 'pending' as const }
  })
}

/**
 * The phase the workbench is in: the first active one, or the last completed
 * one, or none.
 *
 * **A round at rest is at its last finished phase.** When every stage has
 * completed — or when none has started — the bar does not invent motion: the
 * current phase is the furthest one the service has actually reached, and a
 * bar that showed "active" for a finished round would be decorating.
 */
export function currentPhase(segments: readonly PhaseSegment[]): WorkbenchPhase | null {
  const active = segments.find((segment) => segment.status === 'active')
  if (active !== undefined) {
    return active.phase
  }
  let reached: WorkbenchPhase | null = null
  for (const segment of segments) {
    if (segment.status === 'completed') {
      reached = segment.phase
    }
  }
  return reached
}

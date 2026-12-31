/**
 * The stage feedback bar's reading of the service's state.
 *
 * **Each phase is read from the thing it is about.** The workbench's six
 * phases are not all stages: three of them are, one is two stage rows, and two
 * are facts about the round's opinions. So this module names, for every phase,
 * the answer its state is read from, and reads it from there and nowhere else:
 *
 * | Phase | Read from | What it is |
 * |---|---|---|
 * | import | the plan's `import` step | the manuscript was imported |
 * | locate | the round's opinions | every opinion is located in the text |
 * | suggest | the round's opinions | every opinion carries a suggestion |
 * | review | the round's opinions | every opinion carries a standing decision |
 * | apply | the round's applied state | the copy and the publication |
 * | deliver | the round's applied state | the four deliverables were exported |
 *
 * **Why suggest, apply and deliver are the round's own facts.** The plan's
 * steps are one set of rows for the workspace, not one per round: a second
 * round on an already-suggested paper read `suggest` as waiting beside
 * fourteen suggestions, and an earlier round's apply made this round look
 * applied and delivered (the G1-3 finding). So the suggestion phase counts
 * the round's own opinion rows, and the apply and deliver phases read the
 * round's own applied fact from `GET /review/round`. A caller that has not
 * read that fact falls back to the plan, which is the older behaviour and
 * still honest for a single round.
 *
 * **Why locate and review are not stages.** They used to be drawn from stage
 * names — `retrieve` and `evidence`, `draft` and `validate` — and nothing in
 * the service writes a stage row under any of those names. So the two phases
 * were structurally waiting however far the round got: a rail that says
 * "waiting" over ten located comments and ten recorded decisions is not reading
 * the round, it is reading a vocabulary the round does not use. What each of
 * them describes is a fact the round's own answer already carries — where each
 * opinion is anchored, and which verdict stands for it — so each is read from
 * that.
 *
 * **A phase that has started is not waiting.** Whichever source a phase reads,
 * some of its work done and the rest not is the phase being under way, and the
 * rail says it is active. The statuses are the service's; only the summary of
 * them is this module's.
 */

import type { TaskPlan, TaskState } from '../api/generated'
import type { ReviewOpinion } from './reviewContract'
import { standingVerdict } from './reviewDeskModel'
import type { DeskAction } from './reviewDeskModel'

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

/** Which answer a phase's state is read from. */
export type PhaseSource = 'plan' | 'runtime' | 'opinions' | 'decisions'

/** What one bar segment is drawn from. */
export interface PhaseSegment {
  /** The workbench phase the segment names. */
  readonly phase: WorkbenchPhase
  /** The answer the phase's state is read from. */
  readonly source: PhaseSource
  /** The stage names the phase stands for; empty for a phase read off the round. */
  readonly stageNames: readonly string[]
  /** How far the phase has got, read off its source. */
  readonly status: PhaseStatus
}

/**
 * The round's opinions, and the verdicts that stand for them.
 *
 * **The round's own answer, and the page's record only where the service holds
 * none.** `actions` is what the review screen recorded while the service's
 * routes did not answer; `standingVerdict` already decides which of the two
 * stands for an opinion, and this module does not decide it again.
 */
export interface RoundStanding {
  readonly opinions: readonly ReviewOpinion[]
  readonly actions: readonly DeskAction[]
  /**
   * Whether *this* round was applied, as the service named it.
   *
   * **The round's own fact, and null when nobody asked.** The plan's
   * `apply`/`export` steps accumulate across rounds, so they cannot say
   * whether the round now on screen was applied; `GET /review/round`
   * answers with the version edge the apply writes, and that answer is
   * this field. A caller that has not read it leaves it null and the rail
   * falls back to the plan, as it did before the field existed.
   */
  readonly applied?: boolean | null
  /**
   * The task this round belongs to, when known.
   *
   * **A round is scoped to its task.** An entered round from one task must
   * not drive another task's rail; `phaseSegments` ignores a round whose
   * task differs from the task the plan or state names.
   */
  readonly taskId?: string | null
  /** The service's spelling of the same task binding. */
  readonly task_id?: string | null
}

/**
 * The two stages the revision loop runs under, named as the service names
 * them.
 *
 * **They are rows of the plan's `apply` step.** The plan joins the two into one
 * step (`src/labcairn/application/round_plan.py`); the rail reads the two rows
 * themselves, so that a failed row is attributed to the phase it belongs to.
 *
 * **A literal here is a copy of a value the service owns**, so
 * `stageFeedback.test.ts` reads that file and fails when the two spellings
 * drift apart. A rail that silently stopped finding the apply's stages would
 * be a rail that says a finished round is waiting.
 */
export const REVISION_COPY_STAGE = 'revision-copy'
export const REVISION_PUBLICATION_STAGE = 'revision-publication'

/** Which answer each phase's state is read from. */
const PHASE_SOURCES: Readonly<Record<WorkbenchPhase, PhaseSource>> = {
  import: 'plan',
  locate: 'opinions',
  suggest: 'plan',
  review: 'decisions',
  apply: 'runtime',
  deliver: 'plan',
}

/**
 * Which stages stand behind each phase that is read off stages.
 *
 * The names are the round's own (`src/labcairn/application/round_plan.py`):
 * `import`, `suggest` and `export` are the plan's steps, each one row; the
 * apply is the revision loop's two rows, read from the task's runtime record.
 * A phase read off the round's opinions stands for no stage at all, and its
 * list is empty.
 */
const PHASE_STAGE_NAMES: Readonly<Record<WorkbenchPhase, readonly string[]>> = {
  import: ['import'],
  locate: [],
  suggest: ['suggest'],
  review: [],
  apply: [REVISION_COPY_STAGE, REVISION_PUBLICATION_STAGE],
  deliver: ['export'],
}

/** The declared statuses that mean a stage has finished. */
const COMPLETED_STATUSES: ReadonlySet<string> = new Set(['completed'])

/** The declared statuses that mean a stage is running or blocked on work. */
const ACTIVE_STATUSES: ReadonlySet<string> = new Set(['entered', 'blocked'])

/** Whether a verdict stands for every opinion in the round. */
function allDecided(round: RoundStanding): boolean {
  return (
    round.opinions.length > 0 &&
    round.opinions.every((opinion) => standingVerdict(opinion, round.actions) !== null)
  )
}

/**
 * How far the opinions have been located in the text.
 *
 * **An unlocatable opinion is settled by a decision or an apply.** An opinion
 * whose location is uncertain or that needs evidence cannot become located by
 * waiting; once every opinion is decided, or the round has been applied, the
 * locate phase has nothing left to do and is complete rather than a permanent
 * spinner beside a finished review.
 */
function locatedStatus(round: RoundStanding): PhaseStatus {
  const total = round.opinions.length
  if (total === 0) {
    return 'pending'
  }
  const located = round.opinions.filter((opinion) => opinion.location_state === 'located').length
  if (located === total) {
    return 'completed'
  }
  if (round.applied === true || allDecided(round)) {
    return 'completed'
  }
  return located > 0 ? 'active' : 'pending'
}

/** Whether a suggestion can be asked for this opinion at all. */
function askable(opinion: ReviewOpinion): boolean {
  return opinion.location_state === 'located' && opinion.comment_text.trim() !== ''
}

/**
 * How many of the opinions carry a suggestion.
 *
 * **The round's own suggestions, not the plan's cumulative step.** The
 * plan's `suggest` step is one row for the whole workspace, so a new round
 * on an already-suggested paper showed `waiting` beside fourteen opinions
 * that each already carried a suggestion (the G1-3 finding). The opinion
 * rows belong to this version, so their count is the round's own answer.
 */
function suggestStatus(round: RoundStanding): PhaseStatus {
  const total = round.opinions.length
  if (total === 0) {
    return 'pending'
  }
  // **The denominator is the opinions a suggestion can answer.** The loop
  // skips opinions that cannot be located, so counting them made a completed
  // run draw as active forever. A closed round is settled whatever its
  // unlocatable opinions left unanswered.
  const locatable = round.opinions.filter(askable)
  const suggested = locatable.filter((opinion) => opinion.suggestion !== null).length
  if (round.applied === true) {
    return 'completed'
  }
  if (locatable.length > 0 && suggested === locatable.length) {
    return 'completed'
  }
  return suggested > 0 ? 'active' : 'pending'
}

/** How many of the opinions carry a decision that stands. */
function decidedStatus(round: RoundStanding): PhaseStatus {
  const total = round.opinions.length
  if (total === 0) {
    return 'pending'
  }
  const decided = round.opinions.filter(
    (opinion) => standingVerdict(opinion, round.actions) !== null,
  ).length
  if (decided === total) {
    return 'completed'
  }
  return decided > 0 ? 'active' : 'pending'
}

/** The task a round names, in either spelling the UI or the service uses. */
function roundTaskId(round: RoundStanding): string | null {
  return round.taskId ?? round.task_id ?? null
}

/**
 * The round when it belongs to the task the plan or state names, else `null`.
 *
 * **A stale entered round is not this task's answer.** The round carries its
 * task binding; when the plan or runtime state names another task, the round
 * is ignored rather than allowed to draw its opinions, suggestions, decisions
 * or applied state over the current task. A round with no recorded binding
 * (a legacy round) keeps the older behaviour.
 */
export function roundStandingFor(
  plan: TaskPlan | null,
  state: TaskState | null,
  round: RoundStanding | null,
): RoundStanding | null {
  if (round === null) {
    return null
  }
  const owned = roundTaskId(round)
  if (owned === null) {
    return round
  }
  const current = [plan?.task_id, state?.task.task_id].filter(
    (id): id is string => id !== undefined && id !== null && id !== '',
  )
  if (current.length > 0 && current.some((id) => id !== owned)) {
    return null
  }
  return round
}

/**
 * Read the workbench's phases off the service's own answers.
 *
 * **A phase that is read off stages is its stages.** A phase whose stages have
 * all completed is complete; a phase with any stage entered or blocked — or
 * with some stages completed and the rest untouched — is active; and a phase
 * whose stages are all still pending is pending. The plan's steps carry the
 * declared order and the service's own derivation of each step's status, and
 * the task's runtime stages carry the store's record.
 *
 * **A phase that is read off the round is the round's own count.** Locate is
 * the opinions whose anchor is located; review is the opinions a verdict stands
 * for. A round that has not been read makes no claim about either.
 */
export function phaseSegments(
  plan: TaskPlan | null,
  state: TaskState | null,
  round: RoundStanding | null,
): PhaseSegment[] {
  const standing = roundStandingFor(plan, state, round)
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
    const source = PHASE_SOURCES[phase]
    // **The suggestion phase is the round's own rows.** The plan's step is
    // one row for the workspace; the opinions this round carries each say
    // whether a suggestion was recorded for them, so the rail reads the
    // round rather than a step that cannot tell one round from the next. A
    // *live* plan status still wins: `entered` and `blocked` are a run or a
    // consent ask happening now, which the opinions cannot show, and only a
    // `completed` step is the cumulative value this fix stops trusting.
    if (phase === 'suggest' && standing !== null) {
      const stageNames = PHASE_STAGE_NAMES[phase].filter((name) => declared.includes(name))
      const live = ACTIVE_STATUSES.has(statuses.get('suggest') ?? 'pending')
      const status = live ? ('active' as const) : suggestStatus(standing)
      return { phase, source: 'opinions' as const, stageNames, status }
    }
    // **Apply and deliver are the round's own applied fact.** The plan's
    // `apply`/`export` steps accumulate, so an earlier round's apply would
    // draw this round as finished. `GET /review/round` answers with the
    // edge this round's own apply writes; when it has answered, that answer
    // is the phase's state and the plan is not consulted.
    if (
      (phase === 'apply' || phase === 'deliver') &&
      standing !== null &&
      standing.applied != null
    ) {
      const stageNames = PHASE_STAGE_NAMES[phase].filter((name) => declared.includes(name))
      const running = PHASE_STAGE_NAMES[phase].some((name) =>
        ACTIVE_STATUSES.has(statuses.get(name) ?? 'pending'),
      )
      const status = standing.applied
        ? ('completed' as const)
        : running
          ? ('active' as const)
          : ('pending' as const)
      return { phase, source, stageNames, status }
    }
    if (source === 'opinions') {
      return {
        phase,
        source,
        stageNames: [],
        status: standing === null ? ('pending' as const) : locatedStatus(standing),
      }
    }
    if (source === 'decisions') {
      return {
        phase,
        source,
        stageNames: [],
        status: standing === null ? ('pending' as const) : decidedStatus(standing),
      }
    }
    // **What the phase is said to stand for is what the service named.** The
    // reported list is the declared subset, so a reader of `stageNames` is
    // reading names the service has actually spoken.
    const stageNames = PHASE_STAGE_NAMES[phase].filter((name) => declared.includes(name))
    if (stageNames.length === 0) {
      return { phase, source, stageNames, status: 'pending' as const }
    }
    // **The status is read over every stage the phase stands for, not only
    // the named ones.** A stage that has not been named yet is a stage that
    // has not run, and leaving it out of the count made a phase with one
    // stage done and one untouched read as complete — the apply was drawn
    // finished after its copy landed and before its publication asked.
    const stageStatuses = PHASE_STAGE_NAMES[phase].map((name) => statuses.get(name) ?? 'pending')
    if (stageStatuses.every((status) => COMPLETED_STATUSES.has(status))) {
      return { phase, source, stageNames, status: 'completed' as const }
    }
    if (
      stageStatuses.some((status) => ACTIVE_STATUSES.has(status)) ||
      stageStatuses.some((status) => COMPLETED_STATUSES.has(status))
    ) {
      return { phase, source, stageNames, status: 'active' as const }
    }
    return { phase, source, stageNames, status: 'pending' as const }
  })
}

/**
 * Which phase a stage name belongs to, by the rail's own mapping.
 *
 * A plan step named after a phase is that phase: the plan's `apply` step joins
 * the two rows the apply phase reads, and a failure reported against the step
 * is a failure of the apply.
 */
export function phaseOfStage(stage: string): WorkbenchPhase | null {
  const phase = WORKBENCH_PHASES.find(
    (candidate) => PHASE_STAGE_NAMES[candidate].includes(stage) || candidate === stage,
  )
  return phase ?? null
}

/**
 * The phase the workbench is in: the first active one, or the last completed
 * one, or none.
 *
 * **A round at rest is at its last finished phase.** When every phase has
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

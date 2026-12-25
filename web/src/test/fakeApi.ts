/**
 * A fake of the local API, at the network boundary.
 *
 * **Why the fake is at this boundary and not inside the components.** A test
 * that hands a component a made-up object is a test of the component's
 * drawing, and it proves nothing about the part that matters: whether the
 * component asks the service the right question and shows what it was told.
 * This fake answers `fetch`, so the component, the client, the paths and the
 * session scheme are all exercised exactly as they are in the browser.
 *
 * **The answers are the contract's shapes.** Every fixture below is built
 * from the generated types, so a change in the API's models breaks this
 * file at compile time rather than at a reader's convenience.
 *
 * **The data can be changed between reads.** That is the point of the fake:
 * a test that changes the service's answer and looks at the screen again is
 * how "the UI holds no state" is checked rather than asserted.
 */

import type {
  AgentConfiguration,
  AnalysisBody,
  Approval,
  ApprovalBody,
  ApprovalGranted,
  ApprovalRequested,
  ApprovalUseBody,
  ArtifactReceipt,
  ArtifactView,
  ConversationApprovalUseBody,
  ConversationListed,
  ConversationMessage,
  ConversationMessageBody,
  ConversationRead,
  ConversationStarted,
  ConversationStartBody,
  ConversationTurn,
  Event,
  EventStreamPage,
  EvidenceRecord,
  FigureRun,
  GateResult,
  GuidanceRule,
  GuidanceRuleVerdictBody,
  Health,
  InterruptedPublication,
  IssueData,
  IssueKeys,
  IssueRecordBody,
  IssueStatusBody,
  MeetingHit,
  MeetingTextIngested,
  PptDeckIngested,
  PptHit,
  ProjectCard,
  ProjectGraph,
  ProposalAcceptanceBody,
  ProposalSettled,
  RefusalBody,
  ReportRendered,
  ReviewDecisionBody,
  ReviewDecisionData,
  ReviewManuscript,
  ReviewOpinions,
  ReviewRoundCurrent,
  ReviewRoundListed,
  ReviewSuggestRun,
  RoundQualityReport,
  RoundSkillBody,
  RoundSkillSelection,
  Selection,
  SessionInfo,
  SkillDetail,
  SkillDownload,
  SkillSummary,
  SkillVersionEntry,
  Source,
  SourceView,
  Task,
  TaskPlan,
  TaskState,
  TaskStep,
  Trajectory,
  TrajectoryHit,
  UsableRule,
} from '../api/generated'
import type { RegistryModel } from '../models/contract'
import type { WorkspaceListed } from '../skills/api'
import { SKILL_DOWNLOAD_FORMAT } from '../skills/download'
import type { SkillAuthor } from '../skills/scope'
import type { Account, Policy } from '../accounts/types'
import {
  fixtureDeliverablesExport,
  fixturePreview,
  FIXTURE_INPUT_VERSION_ID,
  FIXTURE_PROJECT_ID,
} from '../views/deliveryFixture'
import { fixtureManuscript, fixtureOpinions } from '../views/reviewFixture'

/**
 * The sample round's opinions, in the wire's own shape.
 *
 * **Built from the generated type, not cast to it.** The sample is the
 * review fixture, whose own type is the workbench's contract; this copy is
 * the service's answer, so it is written out field by field and checked
 * against `ReviewOpinions` at compile time — a model that changed would
 * break this line rather than quietly produce an answer the page misreads.
 */
function wireOpinions(): ReviewOpinions {
  return {
    project_id: fixtureOpinions.project_id,
    version_id: fixtureOpinions.version_id,
    opinions: fixtureOpinions.opinions.map((opinion) => ({
      feedback_id: opinion.feedback_id,
      issue_key: opinion.issue_key,
      version_id: opinion.version_id,
      comment_text: opinion.comment_text,
      author: opinion.author,
      anchor_status: opinion.anchor_status,
      anchor_reason: opinion.anchor_reason,
      anchor_paragraph: opinion.anchor_paragraph,
      anchor_start: opinion.anchor_start,
      anchor_end: opinion.anchor_end,
      anchor_text: opinion.anchor_text,
      comment_locator: opinion.comment_locator,
      location_state: opinion.location_state,
      suggestion:
        opinion.suggestion === null
          ? null
          : { ...opinion.suggestion, evidence_refs: [...opinion.suggestion.evidence_refs] },
      decision: opinion.decision === null ? null : { ...opinion.decision },
      response_states: [...opinion.response_states],
    })),
  }
}

/** The sample round's manuscript, in the wire's own shape. */
function wireManuscript(): ReviewManuscript {
  return {
    project_id: fixtureManuscript.project_id,
    version_id: fixtureManuscript.version_id,
    sha256: fixtureManuscript.sha256,
    blocks: fixtureManuscript.blocks.map((block) =>
      block.block_kind === 'paragraph'
        ? { block_kind: 'paragraph', paragraph: { ...block.paragraph } }
        : {
            block_kind: 'table',
            table: {
              ...block.table,
              rows: block.table.rows.map((row) => ({
                cells: row.cells.map((cell) => ({
                  text: cell.text,
                  paragraphs: [...cell.paragraphs],
                })),
              })),
              paragraphs: [...block.table.paragraphs],
            },
          },
    ),
  }
}

/** The token the fake service mints. */
export const FAKE_TOKEN = 'fake-session-token-2f4a9c'

/** Where the fake service says it wrote the token. */
export const FAKE_TOKEN_PATH = 'C:/workspace/.labcairn/session-token'

/** A marker that would be visible if an artefact's bytes were ever read into the page. */
export const ARTEFACT_CONTENT_MARKER = 'ARTEFACT-BYTES-AS-TEXT'

/**
 * The refusal a report render gets when the task holds nothing a report may
 * carry.
 *
 * **The service's own shape**: the reason a machine branches on and the
 * message a person reads, and both are the layer's words rather than the
 * fake's.
 */
export const REPORT_CONTENT_REFUSED: RefusalBody = {
  reason: 'report_content_refused',
  message:
    'application refused (report_content_refused): the task has nothing a report ' +
    'may carry. Nothing was written.',
}

/** One request the fake was asked to make. */
export interface RecordedRequest {
  /** The URL the client asked for. */
  readonly url: string
  /** The method. */
  readonly method: string
  /** The headers the client set. */
  readonly headers: Record<string, string>
  /** The body the client sent, when it sent one. */
  readonly body: string | null
  /**
   * What the client asked the browser to do about credentials.
   *
   * Recorded because the setting is the client's decision and the browser's
   * behaviour is not: a request that says `include` sends whatever cookie
   * the origin happens to hold, and the request itself would not show it.
   */
  readonly credentials: string | null
  /** What the client asked the browser to do about the referrer. */
  readonly referrerPolicy: string | null
}

/** What the fake service knows. Every field can be changed between reads. */
export interface FakeApiState {
  health: Health
  session: SessionInfo
  tasks: Task[]
  task: TaskState
  plan: TaskPlan
  steps: TaskStep[]
  sources: SourceView[]
  artifacts: ArtifactView[]
  /** The artefact bytes the service would serve. */
  artefactContent: string
  /** The chain's comments, the edits that answered them, and the states. */
  trajectory: Trajectory
  /** The project's versions and the accepted edges between them. */
  trajectoryGraph: ProjectGraph
  /** The issue keys the chain holds for the project, and the project they are about. */
  issueKeys: IssueKeys
  /** The guidance rules the memory holds. */
  guidanceRules: GuidanceRule[]
  /** The rules the retrieval answers with: confirmed, standing, resolved. */
  guidanceUsable: UsableRule[]
  /** The trajectory index's hits, for the search the panel asks. */
  trajectoryHits: TrajectoryHit[]
  /** The deck index's hits, for the search the panel asks. */
  pptHits: PptHit[]
  /** The meeting index's hits, for the search the panel asks. */
  meetingHits: MeetingHit[]
  /** The ledger's records for this task. */
  records: EvidenceRecord[]
  /** The publication a crash left undone in one revision loop, by its receipt. */
  interrupted: InterruptedPublication
  /** The pilot's issues, as the listing route serves them. */
  issues: IssueData[]
  /** The signed-in organization's Skills library, as `GET /skills` serves it. */
  skills: SkillSummary[]
  /** Each skill's detail, keyed by the id the listing named. */
  skillDetails: Record<string, SkillDetail>
  /**
   * Each skill's version history, as `GET /skills/{id}/versions` serves it.
   *
   * A key the map lacks is answered `skill_not_found` the way the live route
   * answers an id the organization does not hold.
   */
  skillVersions: Record<string, SkillVersionEntry[]>
  /** Every paper project as the home's cards draw it. */
  projectCards: ProjectCard[]
  /**
   * The organization's workspaces, as the home's groups read them.
   *
   * **Empty by default, because the service does not serve the route yet.**
   * The design (`docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`,
   * §4.2) settles `GET /workspaces`; the backend card serves it. While this
   * list is empty the fake answers `404`, the way today's service would, and
   * the home falls back to grouping by each card's `workspace_id`. A test
   * that wants groups fills it.
   */
  workspaces: WorkspaceListed[]
  /**
   * Whether the service serves the workspace-scoped reads (design §4.2).
   *
   * The sibling backend card serves them; the fake refuses by default so
   * the home's fallback to the store-wide reads is what every other test
   * measures. A test that wants the scoped path turns this on.
   */
  workspaceScopesServed: boolean
  /** Whether the workspace configures a model a conversation can talk to. */
  agentConfiguration: AgentConfiguration
  /** The models the hosted registry holds, as `GET /models` serves them. */
  models: RegistryModel[]
}

/** The task the fake service is bound to. */
export const TASK_ID = '0193f0a1-0000-7000-8000-000000000001'

/** The pending approval the fake service holds. */
export const APPROVAL_ID = '0193f0a1-0000-7000-8000-0000000000c1'

/** The receipt of a figure: an SVG, which can carry script. */
export function figureReceipt(): ArtifactReceipt {
  return {
    receipt_id: '0193f0a1-0000-7000-8000-0000000000a1',
    task_id: TASK_ID,
    kind: 'figure',
    relative_path: 'figures/landscape.svg',
    content_sha256: 'a'.repeat(64),
    size_bytes: 2048,
    revision: 1,
    produced_by: 'stage',
    producer_id: 'inventory',
    staleness: 'current',
    media_type: 'image/svg+xml',
    created_at: '2026-10-20T09:00:00+00:00',
  }
}

/** The receipt of the report's own HTML form. */
export function reportReceipt(): ArtifactReceipt {
  return {
    receipt_id: '0193f0a1-0000-7000-8000-0000000000a2',
    task_id: TASK_ID,
    kind: 'report',
    relative_path: 'reports/report.html',
    content_sha256: 'b'.repeat(64),
    size_bytes: 4096,
    revision: 1,
    produced_by: 'stage',
    producer_id: 'draft',
    staleness: 'current',
    media_type: 'text/html',
    created_at: '2026-10-20T09:05:00+00:00',
  }
}

/** The chain's own key for the issue the fake serves. */
export const ISSUE_KEY = 'issue-method'

/** The paper project the fake serves. */
export const PROJECT_ID = 'project-core'

/** The advisor's comment, and the change that answered it. */
export const FEEDBACK_ID = 'fb-method'

/** The rule the fake serves as a candidate, with a case against it. */
export const RULE_ID = 'rule-method'

/** A digest the search fixtures carry, where the service carries a hash. */
const SEARCH_SHA = 'c'.repeat(64)

/** An instant every search fixture is stamped with. */
const SEARCH_TIME = '2026-11-20T08:00:00+00:00'

/**
 * The slide-deck ingest's answer, as the route serves it.
 *
 * **The counts are the disclosure.** `limitations_recorded` counts the
 * objects the reader honestly could not index — a chart, a missing part —
 * so a panel that draws it draws the deck's limits beside its contents.
 */
export const PPT_INGEST_FIXTURE: PptDeckIngested = {
  project_id: PROJECT_ID,
  source_sha256: SEARCH_SHA,
  objects_indexed: 14,
  title_objects: 2,
  body_objects: 7,
  notes_objects: 3,
  table_objects: 1,
  image_objects: 1,
  limitations_recorded: 1,
  ingested_at: SEARCH_TIME,
}

/**
 * The meeting-text ingest's answer, as the route serves it.
 *
 * **The two shapes are counted apart.** The timestamped entries and the
 * organised paragraphs are indexed by the same route and addressed
 * differently, so the answer names both counts rather than one total.
 */
export const MEETING_INGEST_FIXTURE: MeetingTextIngested = {
  project_id: PROJECT_ID,
  source_sha256: SEARCH_SHA,
  records_indexed: 9,
  entry_records: 6,
  paragraph_records: 3,
  limitations_recorded: 1,
  ingested_at: SEARCH_TIME,
}

/**
 * The six quality checks' verdicts, as the route serves them.
 *
 * **Five stand, one fails, and the failure names its facts.** A report
 * where every check passed would teach nothing about how a failing check
 * is drawn; the failing one here carries the fact's own fields — the
 * opinion it is about, the paragraph, and the two sides of the mismatch —
 * the way the service's checks write them.
 */
export const QUALITY_REPORT_FIXTURE: RoundQualityReport = {
  project_id: PROJECT_ID,
  input_version_id: 'ver-baseline-04',
  output_version_id: 'ver-applied-05',
  dossier_artifact_id: '0193f0a1-0000-7000-8000-00000000d001',
  checks: [
    { check: 'opinion_coverage', passed: true, facts: [] },
    { check: 'suggestion_correspondence', passed: true, facts: [] },
    {
      check: 'edit_scope',
      passed: false,
      facts: [
        {
          check: 'edit_scope',
          detail:
            'An edit landed outside the paragraphs the round anchored: the anchor names ¶4, ' +
            'the edit sits at ¶9.',
          feedback_id: 'fb-method',
          paragraph: 9,
          expected: '4',
          actual: '9',
        },
      ],
    },
    { check: 'evidence_complete', passed: true, facts: [] },
    { check: 'response_table_consistency', passed: true, facts: [] },
    { check: 'report_binding', passed: true, facts: [] },
  ],
}

/**
 * The trajectory index's hits, as the search route serves them.
 *
 * **The comment and the edit that answered it are two rows.** The index
 * indexes both, and the route answers with whichever matched — so a query
 * that reaches both kinds arrives as two hits, each carrying its own
 * locator and its own version.
 */
export function trajectoryHitsFixture(): TrajectoryHit[] {
  return [
    {
      trajectory_id: 'traj-comment-method',
      project_id: PROJECT_ID,
      entry_kind: 'comment',
      feedback_id: FEEDBACK_ID,
      edit_action_id: null,
      revision_event_id: null,
      version_id: 'v1',
      issue_key: ISSUE_KEY,
      comment_text: 'Name the method before its result.',
      anchor_text: 'the method was not named',
      anchor_paragraph: 2,
      verdict: null,
      change_kind: null,
      change_text: null,
      text_digest: 'a'.repeat(64),
      source_version_id: 'v1',
      source_locator: 'paragraph:2:start:12:end:40',
      source_sha256: SEARCH_SHA,
      ingested_at: SEARCH_TIME,
    },
    {
      trajectory_id: 'traj-edit-method',
      project_id: PROJECT_ID,
      entry_kind: 'edit',
      feedback_id: FEEDBACK_ID,
      edit_action_id: 'edit-method',
      revision_event_id: 'rev-1',
      version_id: 'v2',
      issue_key: ISSUE_KEY,
      comment_text: null,
      anchor_text: null,
      anchor_paragraph: null,
      verdict: null,
      change_kind: 'insertion',
      change_text: 'The method was X-ray diffraction.',
      text_digest: 'b'.repeat(64),
      source_version_id: 'v2',
      source_locator: 'word/document.xml#/w:body/w:p[2]',
      source_sha256: SEARCH_SHA,
      ingested_at: SEARCH_TIME,
    },
  ]
}

/**
 * The deck index's hits, as the search route serves them.
 *
 * **A title and its note are two objects on one slide.** The index indexes
 * each object the deck carries, so one slide can arrive twice with two
 * different texts — and the locator says which object, not only which
 * slide.
 */
export function pptHitsFixture(): PptHit[] {
  return [
    {
      object_id: 'ppt-object-title',
      project_id: PROJECT_ID,
      source_sha256: SEARCH_SHA,
      slide_no: 4,
      object_position: 1,
      object_kind: 'title',
      object_fingerprint: 'ppt-fp-title',
      text: 'The silt record of the northern core',
      media_target: null,
      locator_json: '{"locator_kind":"pptx","object_kind":"title","position":1,"slide":4}',
      ingested_at: SEARCH_TIME,
    },
    {
      object_id: 'ppt-object-note',
      project_id: PROJECT_ID,
      source_sha256: SEARCH_SHA,
      slide_no: 4,
      object_position: 3,
      object_kind: 'notes',
      object_fingerprint: 'ppt-fp-note',
      text: 'The depth was measured at 4.2 mm.',
      media_target: null,
      locator_json: '{"locator_kind":"pptx","object_kind":"notes","position":3,"slide":4}',
      ingested_at: SEARCH_TIME,
    },
  ]
}

/**
 * The meeting index's hits, as the search route serves them.
 *
 * **A timestamped entry and an organised paragraph are two shapes.** The
 * same container can carry both, and the locator names the shape as well as
 * the place: the entry carries its timestamp, the paragraph its index.
 */
export function meetingHitsFixture(): MeetingHit[] {
  return [
    {
      record_id: 'meeting-record-entry',
      project_id: PROJECT_ID,
      source_sha256: SEARCH_SHA,
      record_format: 'entry',
      record_index: 7,
      timestamp_label: '00:14:32',
      record_fingerprint: 'meeting-fp-entry',
      text: 'We agreed to name the method in the revision.',
      locator_json:
        '{"locator_kind":"meeting","record_format":"entry","record_index":7,"timestamp":"00:14:32"}',
      ingested_at: SEARCH_TIME,
    },
    {
      record_id: 'meeting-record-paragraph',
      project_id: PROJECT_ID,
      source_sha256: SEARCH_SHA,
      record_format: 'paragraph',
      record_index: 2,
      timestamp_label: null,
      record_fingerprint: 'meeting-fp-paragraph',
      text: 'The depth measurement stands at 4.2 mm.',
      locator_json:
        '{"locator_kind":"meeting","record_format":"paragraph","record_index":2,"timestamp":null}',
      ingested_at: SEARCH_TIME,
    },
  ]
}

/**
 * The rules the retrieval answers with, as the usable route serves them.
 *
 * **The withdrawn one is not here.** The fixture carries a confirmed rule
 * beside the candidate's confirmed neighbour, and nothing else: the route
 * serves confirmed-and-standing rules only, so a test that needs a withdrawn
 * rule absent finds it absent because the route said so.
 */
export function guidanceUsableFixture(): UsableRule[] {
  return [
    {
      rule_id: 'rule-units',
      version: 2,
      name: 'Give the unit with the number.',
      summary: 'A number without a unit is not a quantity.',
      scope: 'Every numeric claim.',
      state: 'confirmed',
      sources: ['issue-units'],
      confirmed_by: 'carol',
      confirmed_at: '2026-10-22T09:00:00+00:00',
    },
    {
      rule_id: 'rule-anchors',
      version: 3,
      name: 'Cite the anchor the claim rests on.',
      summary: 'A claim with no address cannot be found again.',
      scope: 'Every claim.',
      state: 'confirmed',
      sources: ['issue-anchors', 'issue-method'],
      confirmed_by: 'dave',
      confirmed_at: '2026-10-23T08:00:00+00:00',
    },
  ]
}

/**
 * The chain's rows, as the mentor line's route serves them.
 *
 * **The states are the chain's own vocabulary** — pending, addressed,
 * partially addressed, not addressed — and the grades are observed,
 * inferred and human verified.
 */
export function trajectoryFixture(): Trajectory {
  return {
    comments: [
      {
        feedback_id: FEEDBACK_ID,
        issue_key: ISSUE_KEY,
        version_id: 'v1',
        comment_text: 'Name the method before its result.',
        anchor_text: 'the method was not named',
        anchor_status: 'resolved',
        anchor_reason: null,
      },
      {
        feedback_id: 'fb-units',
        issue_key: ISSUE_KEY,
        version_id: 'v2',
        comment_text: 'Say which core the depth came from.',
        anchor_text: '4.2 mm of silt',
        anchor_status: 'resolved',
        anchor_reason: null,
      },
    ],
    edits: [
      {
        edit_action_id: 'edit-method',
        feedback_id: FEEDBACK_ID,
        version_edge_id: 'edge-1',
        actor_kind: 'student',
        grade: 'observed',
      },
      {
        edit_action_id: 'edit-method-2',
        feedback_id: FEEDBACK_ID,
        version_edge_id: 'edge-1',
        actor_kind: 'model',
        grade: 'inferred',
      },
      {
        edit_action_id: 'edit-no-comment',
        feedback_id: null,
        version_edge_id: 'edge-2',
        actor_kind: 'advisor',
        grade: 'human_verified',
      },
    ],
    responses: [
      { feedback_id: FEEDBACK_ID, states: ['addressed'] },
      { feedback_id: 'fb-units', states: ['pending', 'partially_addressed'] },
    ],
  }
}

/** The project's versions and the accepted edges between them. */
export function projectGraphFixture(): ProjectGraph {
  return {
    version_ids: ['v1', 'v2'],
    edges: [{ edge_id: 'edge-1', parent_version_id: 'v1', child_version_id: 'v2' }],
  }
}

/**
 * The chain's issue keys, as the mentor line's route serves them.
 *
 * **Two keys, and only one of them has comments in the trajectory
 * fixture.** The list is what there is to look at, and the service sorts
 * it — so the answer arrives in the service's order and the panel draws
 * that order rather than one of its own.
 */
export function issueKeysFixture(): IssueKeys {
  return {
    project_id: PROJECT_ID,
    issue_keys: [ISSUE_KEY, 'issue-units'],
  }
}

/**
 * The rules the memory holds.
 *
 * **One candidate with a case against it, and one that stands.** The
 * candidate is the one a person may settle; the confirmed one is the one
 * the memory refuses to settle twice.
 *
 * **And the checks that decide them.** The candidate names none: a
 * rule may only name a check a person has confirmed, and this one has
 * not been settled. The confirmed rule names one, and the withdrawn
 * one names none, because a binding is in force only while both of its
 * ends are.
 */
export function guidanceRulesFixture(): GuidanceRule[] {
  return [
    {
      rule_id: RULE_ID,
      version: 1,
      issue_type: 'method',
      statement: 'Name the method before its result.',
      context: 'A result with no method cannot be checked by anybody else.',
      scope: 'Every claim about a measurement.',
      example: 'The core was X-rayed before it was sectioned.',
      state: 'candidate',
      proposed_by: 'alice',
      proposed_at: '2026-10-20T09:00:00+00:00',
      confirmed_by: null,
      confirmed_at: null,
      resolution_reason: null,
      sources: [ISSUE_KEY],
      checks: [],
      counterexamples: [
        {
          statement: 'A reading from a published protocol needs no naming.',
          issue_key: 'issue-protocol',
          recorded_by: 'bob',
          recorded_at: '2026-10-21T11:30:00+00:00',
        },
      ],
    },
    {
      rule_id: 'rule-units',
      version: 2,
      issue_type: 'units',
      statement: 'Give the unit with the number.',
      context: 'A number without a unit is not a quantity.',
      scope: 'Every numeric claim.',
      example: '4.2 mm, and not 4.2.',
      state: 'confirmed',
      proposed_by: 'bob',
      proposed_at: '2026-10-22T08:00:00+00:00',
      confirmed_by: 'carol',
      confirmed_at: '2026-10-22T09:00:00+00:00',
      resolution_reason: null,
      sources: ['issue-units'],
      checks: [
        {
          check_id: 'check-units',
          question: 'Does every number in this sentence carry its unit?',
          pass_criterion: 'The number is followed by the unit it is measured in.',
          state: 'confirmed',
          proposed_by: 'bob',
          proposed_at: '2026-10-22T08:00:00+00:00',
          confirmed_by: 'carol',
          confirmed_at: '2026-10-22T09:00:00+00:00',
          resolution_reason: null,
        },
      ],
      counterexamples: [
        {
          statement: 'A dimensionless ratio needs no unit.',
          issue_key: 'issue-ratio',
          recorded_by: 'carol',
          recorded_at: '2026-10-23T10:00:00+00:00',
        },
      ],
      // The confirmed rule stands unshared: it is the one a mentor may
      // publish, and the publication is the second reader's act.
      shared_scope: 'private',
      published_by: null,
      published_at: null,
    },
    {
      rule_id: 'rule-anchors',
      version: 1,
      issue_type: 'anchors',
      statement: 'Cite the anchor the claim rests on.',
      context: 'A claim with no address cannot be found again.',
      scope: 'Every claim.',
      example: 'Anchor the sentence that carries the number.',
      state: 'withdrawn',
      proposed_by: 'carol',
      proposed_at: '2026-10-18T08:00:00+00:00',
      confirmed_by: 'dave',
      confirmed_at: '2026-10-19T08:00:00+00:00',
      resolution_reason: 'the ledger cannot check an anchor yet',
      sources: ['issue-anchors'],
      checks: [],
      counterexamples: [],
      // The withdrawn rule was once shared, and the sharing's record is
      // kept: a retraction clears it, and a withdrawn rule keeps its own.
      shared_scope: 'group',
      published_by: 'dave',
      published_at: '2026-10-19T12:00:00+00:00',
    },
  ]
}

/**
 * The ledger's records: a model's proposal, and the person's own record
 * beside it.
 *
 * **The proposal is marked as superseded by the person's record**, which is
 * the only link the contract carries between them.
 */
export function recordsFixture(): EvidenceRecord[] {
  return [
    {
      schema_version: 1,
      evidence_id: 'rec-model',
      task_id: TASK_ID,
      kind: 'claim',
      text: 'The core records 4.2 mm of silt.',
      value: null,
      unit: null,
      tolerance: null,
      anchor_ids: ['anchor-core-1'],
      extracted_span: '4.2 mm of silt',
      extracted_span_sha256: 'e'.repeat(64),
      status: 'extracted',
      verification_log: [],
      created_by: 'model_proposal',
      created_by_id: 'model-1',
      source_content_hash: 'c'.repeat(64),
      created_at: '2026-10-25T09:00:00+00:00',
      superseded_by: 'rec-person',
    },
    {
      schema_version: 1,
      evidence_id: 'rec-person',
      task_id: TASK_ID,
      kind: 'claim',
      text: 'The core records 4.2 mm of silt.',
      value: null,
      unit: null,
      tolerance: null,
      anchor_ids: ['anchor-core-1'],
      extracted_span: '4.2 mm of silt',
      extracted_span_sha256: 'e'.repeat(64),
      status: 'user_attested',
      verification_log: [
        {
          schema_version: 1,
          check: 'c4',
          checker_id: 'alice',
          outcome: 'not_checked',
          detail: 'confirmed. I read the core log.',
          checked_at: '2026-10-25T10:00:00+00:00',
        },
      ],
      created_by: 'user',
      created_by_id: 'alice',
      source_content_hash: 'c'.repeat(64),
      created_at: '2026-10-25T09:30:00+00:00',
      superseded_by: null,
    },
    {
      schema_version: 1,
      evidence_id: 'rec-rule',
      task_id: TASK_ID,
      kind: 'result',
      text: 'The core holds 4.2 mm of silt.',
      value: 4.2,
      unit: 'mm',
      tolerance: 0.1,
      anchor_ids: ['anchor-core-1'],
      extracted_span: '4.2 mm of silt',
      extracted_span_sha256: 'e'.repeat(64),
      status: 'verified_by_rule',
      verification_log: [
        {
          schema_version: 1,
          check: 'c2',
          checker_id: 'rule-units',
          outcome: 'pass',
          detail: 'the number carries its unit',
          checked_at: '2026-10-24T09:00:00+00:00',
        },
      ],
      created_by: 'rule',
      created_by_id: 'rule-units',
      source_content_hash: 'c'.repeat(64),
      created_at: '2026-10-24T08:00:00+00:00',
      superseded_by: null,
    },
  ]
}

/** The receipt of the revision loop whose publication the fake left undone. */
export const INTERRUPTED_RECEIPT_ID = '0193f0a1-0000-7000-8000-0000000000e1'

/**
 * The publication a crash left undone in that loop.
 *
 * Built from the generated type, so a change in the service's model breaks
 * this fixture at compile time rather than at a reader's convenience.
 */
export function interruptedFixture(): InterruptedPublication {
  return {
    operation_id: '0193f0a1-0000-7000-8000-0000000000e2',
    import_receipt: {
      receipt_id: INTERRUPTED_RECEIPT_ID,
      task_id: TASK_ID,
      source_id: '0193f0a1-0000-7000-8000-0000000000b1',
      source_root_id: '0193f0a1-0000-7000-8000-0000000000b2',
      source_key: 'sources/winter-core.pdf',
      relative_path: 'reports/winter.md',
      original_sha256: 'b'.repeat(64),
      size_bytes: 512,
      imported_at: '2026-10-20T09:00:00+00:00',
    },
    copy_key: 'staging/winter.md',
    publication_key: 'reports/winter.md',
    manifest_key: 'manifests/winter.json',
    publication_artifact_id: '0193f0a1-0000-7000-8000-0000000000e3',
    import_artifact_id: '0193f0a1-0000-7000-8000-0000000000e4',
    edited_sha256: 'd'.repeat(64),
  }
}

/** The issue the fake serves as open, with the two numbers recorded. */
export const OPEN_ISSUE_ID = 'issue-pilot-method'

/** The issue the fake serves as confirmed, with neither number recorded. */
export const CONFIRMED_ISSUE_ID = 'issue-pilot-units'

/**
 * The pilot's issues, as the listing route serves them.
 *
 * **One of each of the walk's middle states.** An open issue and a confirmed
 * one are the two a reader can move; a closed one is here so the panel's
 * "closed" line is drawn against a real answer rather than assumed. The
 * first carries both numbers, the second neither — the contract makes the
 * two nullable, and a panel that drew a zero for an absent number would be
 * drawing a measurement nobody made.
 */
export function issuesFixture(): IssueData[] {
  return [
    {
      issue_id: OPEN_ISSUE_ID,
      project_id: PROJECT_ID,
      task_id: TASK_ID,
      version_id: 'v1',
      feedback_id: FEEDBACK_ID,
      step: 'draft',
      error_text: 'The method was named after the result it produced.',
      duration_seconds: 12.5,
      retry_count: 1,
      severity: 'serious',
      category: 'function',
      reported_by: 'alice',
      reported_at: '2026-11-20T09:00:00+00:00',
      status: 'open',
      fix_version: null,
      regression_note: null,
    },
    {
      issue_id: CONFIRMED_ISSUE_ID,
      project_id: PROJECT_ID,
      task_id: null,
      version_id: 'v2',
      feedback_id: null,
      step: 'review',
      error_text: 'The depth was reported without its unit.',
      duration_seconds: null,
      retry_count: null,
      severity: 'blocker',
      category: 'documentation',
      reported_by: 'bob',
      reported_at: '2026-11-21T10:00:00+00:00',
      status: 'confirmed',
      fix_version: null,
      regression_note: null,
    },
    {
      issue_id: 'issue-pilot-anchors',
      project_id: PROJECT_ID,
      task_id: null,
      version_id: 'v1',
      feedback_id: null,
      step: 'render',
      error_text: 'The figure carried no anchor for its own caption.',
      duration_seconds: 3,
      retry_count: 0,
      severity: 'minor',
      category: 'interface',
      reported_by: 'carol',
      reported_at: '2026-11-22T11:00:00+00:00',
      status: 'wontfix',
      fix_version: null,
      regression_note: null,
    },
  ]
}

/** One label of a closed vocabulary, with its count. */
function skillCount(label: string, count: number) {
  return { label, count }
}

/** The whole vocabulary of a family, with the counts a fixture sets. */
function skillFamily(labels: readonly string[], counts: Readonly<Record<string, number>>) {
  return labels.map((label) => skillCount(label, counts[label] ?? 0))
}

const EDIT_KINDS = ['insert', 'delete', 'move'] as const
const PHRASING_MOVES = ['add', 'cut', 'compress', 'expand', 'reword', 'reorder'] as const
const DECISION_PATTERNS = [
  'verdict_accepted',
  'verdict_partly_accepted',
  'verdict_rejected',
  'verdict_pending',
  'response_addressed',
  'response_partially_addressed',
  'response_not_addressed',
  'response_pending',
  'undecided',
] as const

/** An active skill, `advisor-2`, distilled from two papers. */
export const SKILL_ACTIVE_ID = 'skill-advisor-2'

/**
 * The organization the fake's skills belong to.
 *
 * A test that changes this on the detail map makes the read answer
 * `skill_not_found`: an id this organization does not hold is answered the
 * same way as an id nobody holds, which is what "another organization's
 * skill" looks like to the client.
 */
export const SKILL_ORGANIZATION_ID = 'org-core'

/** The signed-in member's account id, as the fixture account records it. */
export const SKILL_OWN_AUTHOR_ID = 'acct_fixture'

/** The signed-in member's display name, as the fixture account records it. */
export const SKILL_OWN_AUTHOR_NAME = '林可'

/** The active skill's detail, as `GET /skills/{id}` serves it. */
export function activeSkillDetail(): SkillDetail {
  return {
    skill_id: SKILL_ACTIVE_ID,
    organization_id: SKILL_ORGANIZATION_ID,
    display_name: 'advisor-2',
    version: 2,
    status: 'active',
    source_project_count: 2,
    source_version_count: 5,
    feedback_event_count: 41,
    revision_event_count: 208,
    decision_count: 33,
    edit_action_count: 120,
    selected_round_count: 3,
    distilled_by: SKILL_OWN_AUTHOR_ID,
    distilled_by_display_name: SKILL_OWN_AUTHOR_NAME,
    created_at: '2026-11-28T09:00:00+00:00',
    archived_at: null,
    edit_kinds: skillFamily(EDIT_KINDS, { insert: 132, delete: 54, move: 22 }),
    phrasing_moves: skillFamily(PHRASING_MOVES, {
      add: 61,
      cut: 28,
      compress: 19,
      expand: 12,
      reword: 35,
      reorder: 0,
    }),
    decision_patterns: skillFamily(DECISION_PATTERNS, {
      verdict_accepted: 18,
      verdict_partly_accepted: 7,
      verdict_rejected: 4,
      verdict_pending: 2,
      response_addressed: 9,
      response_partially_addressed: 3,
      response_not_addressed: 1,
      response_pending: 1,
      undecided: 2,
    }),
    unplaced_change_count: 6,
    provenance: [
      { source_kind: 'feedback_event', source_count: 41 },
      { source_kind: 'revision_event', source_count: 208 },
      { source_kind: 'decision', source_count: 33 },
      { source_kind: 'edit_action', source_count: 120 },
    ],
    prompt_summary: [
      'Style advisor-2, distilled from 2 papers the mentor marked up.',
      'Prefer small insertions and rewordings over large rewrites.',
      'Push toward compression when a paragraph carries a repeated claim.',
    ],
  }
}

/** An archived skill, `advisor-1`, whose record is kept. */
export const SKILL_ARCHIVED_ID = 'skill-advisor-1'

/** The archived skill's detail. It carries no prompt: it is not consulted. */
export function archivedSkillDetail(): SkillDetail {
  const detail = activeSkillDetail()
  return {
    ...detail,
    skill_id: SKILL_ARCHIVED_ID,
    display_name: 'advisor-1',
    version: 1,
    status: 'archived',
    selected_round_count: 0,
    created_at: '2026-10-02T08:00:00+00:00',
    archived_at: '2026-12-01T12:00:00+00:00',
    prompt_summary: [],
  }
}

/** One skill's summary, as the listing serves it: the detail's own fields. */
export function skillSummary(detail: SkillDetail): SkillSummary {
  return {
    skill_id: detail.skill_id,
    organization_id: detail.organization_id,
    display_name: detail.display_name,
    version: detail.version,
    status: detail.status,
    source_project_count: detail.source_project_count,
    source_version_count: detail.source_version_count,
    feedback_event_count: detail.feedback_event_count,
    revision_event_count: detail.revision_event_count,
    decision_count: detail.decision_count,
    edit_action_count: detail.edit_action_count,
    selected_round_count: detail.selected_round_count,
    distilled_by: detail.distilled_by,
    distilled_by_display_name: detail.distilled_by_display_name,
    created_at: detail.created_at,
    archived_at: detail.archived_at,
  }
}

/** A second paper project, with a round of its own. */
export const SECOND_PROJECT_ID = 'proj-second-paper'

/** A paper project with no round: the dialog lists it and cannot check it. */
export const THIRD_PROJECT_ID = 'proj-third-paper'

/** Every paper project as the home's cards draw it, oldest first. */
export function projectCardsFixture(): ProjectCard[] {
  return [
    {
      kind: 'paper',
      project_id: FIXTURE_PROJECT_ID,
      workspace_id: 'ws-core',
      subject_pseudonym: 'subject-core',
      consent_ref: null,
      created_at: '2026-10-20T08:00:00+00:00',
      title: 'What the sediment record says about the winter',
      title_source: 'version_label',
      latest_round: {
        project_id: FIXTURE_PROJECT_ID,
        version_id: FIXTURE_INPUT_VERSION_ID,
        created_at: '2026-11-23T08:00:00+00:00',
        skill_id: null,
      },
      opinion_count: 14,
      undecided_count: 3,
    },
    {
      kind: 'paper',
      project_id: SECOND_PROJECT_ID,
      workspace_id: 'ws-core',
      subject_pseudonym: 'subject-second',
      consent_ref: null,
      created_at: '2026-10-21T08:00:00+00:00',
      title: 'A second paper the mentor marked up',
      title_source: 'version_label',
      latest_round: {
        project_id: SECOND_PROJECT_ID,
        version_id: 'ver-second-02',
        created_at: '2026-11-20T08:00:00+00:00',
        skill_id: null,
      },
      opinion_count: 9,
      undecided_count: 0,
    },
    {
      kind: 'paper',
      project_id: THIRD_PROJECT_ID,
      workspace_id: 'ws-core',
      subject_pseudonym: 'subject-third',
      consent_ref: null,
      created_at: '2026-10-22T08:00:00+00:00',
      title: 'A paper with no round yet',
      title_source: 'none',
      latest_round: null,
      opinion_count: 0,
      undecided_count: 0,
    },
  ]
}

/** The listing, as `GET /skills` serves it: the summary of each held skill. */
export function skillsFixture(): {
  skills: SkillSummary[]
  skillDetails: Record<string, SkillDetail>
} {
  const active = activeSkillDetail()
  const archived = archivedSkillDetail()
  const summary = (detail: SkillDetail): SkillSummary => ({
    skill_id: detail.skill_id,
    organization_id: detail.organization_id,
    display_name: detail.display_name,
    version: detail.version,
    status: detail.status,
    source_project_count: detail.source_project_count,
    source_version_count: detail.source_version_count,
    feedback_event_count: detail.feedback_event_count,
    revision_event_count: detail.revision_event_count,
    decision_count: detail.decision_count,
    edit_action_count: detail.edit_action_count,
    selected_round_count: detail.selected_round_count,
    distilled_by: detail.distilled_by,
    distilled_by_display_name: detail.distilled_by_display_name,
    created_at: detail.created_at,
    archived_at: detail.archived_at,
  })
  const skills = [summary(active), summary(archived)]
  return {
    skills,
    skillDetails: { [active.skill_id]: active, [archived.skill_id]: archived },
  }
}

/** The curator's note one fixture version carries, as the service would send it. */
export const SKILL_VERSION_SUMMARY = '合并第二轮批注。'

/**
 * The version history, as the live `GET /skills/{id}/versions` route
 * serves it: newest first, one entry with a curator's note and a role label
 * and one with neither, so a test can see both shapes drawn.
 */
export function skillVersionsFixture(): Record<string, SkillVersionEntry[]> {
  return {
    [SKILL_ACTIVE_ID]: [
      {
        skill_id: SKILL_ACTIVE_ID,
        version: 2,
        status: 'active',
        summary: SKILL_VERSION_SUMMARY,
        distilled_by_role: 'member',
        created_at: '2026-11-28T09:00:00+00:00',
        archived_at: null,
      },
      {
        skill_id: 'skill-advisor-2-v1',
        version: 1,
        status: 'archived',
        summary: null,
        distilled_by_role: null,
        created_at: '2026-11-10T08:30:00+00:00',
        archived_at: '2026-11-28T09:00:00+00:00',
      },
    ],
    [SKILL_ARCHIVED_ID]: [
      {
        skill_id: SKILL_ARCHIVED_ID,
        version: 1,
        status: 'archived',
        summary: null,
        distilled_by_role: 'owner',
        created_at: '2026-11-05T10:00:00+00:00',
        archived_at: '2026-11-20T12:00:00+00:00',
      },
    ],
  }
}

/**
 * A skill a teammate distilled, `reviewer-2`, in the same organization.
 *
 * **The default fake does not hold it, and that is on purpose.** The two
 * skills the fake holds are the signed-in member's own; a test that
 * exercises the organization-shared scope swaps this one in, author fields
 * and all, through `sharedSkillLibrary()`.
 */
export const SKILL_SHARED_ID = 'skill-reviewer-2'

/** The account id the fake attributes the teammate's style to. */
export const SKILL_SHARED_AUTHOR_ID = 'acct_teammate'

/** The teammate's display name, as the accounts service holds it. */
export const SKILL_SHARED_AUTHOR_NAME = '周岚'

/**
 * The teammate's active skill's detail, with the author fields.
 *
 * The base detail carries the signed-in member's own author; the two fields
 * are overwritten below, so the spread never leaks the wrong name.
 */
export function sharedSkillDetail(): SkillDetail & SkillAuthor {
  const detail = activeSkillDetail()
  return {
    ...detail,
    skill_id: SKILL_SHARED_ID,
    display_name: 'reviewer-2',
    version: 1,
    source_project_count: 3,
    source_version_count: 4,
    revision_event_count: 96,
    selected_round_count: 1,
    created_at: '2026-12-02T10:00:00+00:00',
    distilled_by: SKILL_SHARED_AUTHOR_ID,
    distilled_by_display_name: SKILL_SHARED_AUTHOR_NAME,
  }
}

/**
 * The listing a service sends once the author fields are wired: the two
 * skills the fake holds, each attributed to the signed-in member
 * (`acct_fixture`), and the teammate's style beside them.
 */
export function sharedSkillLibrary(): {
  skills: SkillSummary[]
  skillDetails: Record<string, SkillDetail>
} {
  const fixture = skillsFixture()
  const author = (detail: SkillDetail): SkillDetail & SkillAuthor => ({
    ...detail,
    distilled_by: SKILL_OWN_AUTHOR_ID,
    distilled_by_display_name: SKILL_OWN_AUTHOR_NAME,
  })
  const own = Object.values(fixture.skillDetails).map(author)
  const shared = sharedSkillDetail()
  const summaryOf = (detail: SkillDetail & SkillAuthor): SkillSummary & SkillAuthor => ({
    ...skillSummary(detail),
    distilled_by: detail.distilled_by,
    distilled_by_display_name: detail.distilled_by_display_name,
  })
  return {
    skills: [...own.map(summaryOf), summaryOf(shared)],
    skillDetails: Object.fromEntries([...own, shared].map((detail) => [detail.skill_id, detail])),
  }
}

/** The state the fake service starts in. */
export function initialState(): FakeApiState {
  const task: Task = {
    task_id: TASK_ID,
    title: 'What the sediment record says about the winter',
    goal: {
      objective: 'Reconstruct the winter temperature from the sediment record.',
      success_criterion: 'Every claim in the report names the record it rests on.',
    },
    bound_source_ids: ['0193f0a1-0000-7000-8000-0000000000b1'],
    revision: 1,
    created_at: '2026-10-20T08:00:00+00:00',
    updated_at: '2026-10-20T09:05:00+00:00',
  }
  const source: Source = {
    source_id: '0193f0a1-0000-7000-8000-0000000000b1',
    kind: 'pdf',
    display_name: 'Sediment core 04.pdf',
    relative_path: 'material/core-04.pdf',
    content_sha256: 'c'.repeat(64),
    size_bytes: 1048576,
    readability: 'readable',
    readability_disclosure: null,
    identifiers: [{ kind: 'doi', value: '10.0000/labcairn.04' }],
    ingested_at: '2026-10-20T08:30:00+00:00',
  }
  const approval: Approval = {
    approval_id: APPROVAL_ID,
    task_id: TASK_ID,
    operation_id: '0193f0a1-0000-7000-8000-0000000000c2',
    capability: 'model.request',
    resource_key: 'material/core-04.pdf',
    args_digest: 'd'.repeat(64),
    state: 'pending',
    expires_at: '2026-10-20T10:00:00+00:00',
  }
  return {
    health: {
      status: 'ok',
      host: '127.0.0.1',
      port: 8000,
      origins: ['http://127.0.0.1:8000'],
      task_id: TASK_ID,
    },
    session: { token: FAKE_TOKEN, path: FAKE_TOKEN_PATH },
    tasks: [task],
    task: {
      task,
      runs: [],
      stages: [],
      artifacts: [figureReceipt(), reportReceipt()],
      approvals: [approval],
      last_event_seq: 12,
    },
    plan: {
      task_id: TASK_ID,
      skill_id: 'labcairn.manuscript-revision-round.v1',
      skill_digest: 'e'.repeat(64),
      steps: [
        { stage: 'import', status: 'completed' },
        { stage: 'suggest', status: 'entered' },
        { stage: 'apply', status: 'pending' },
        { stage: 'export', status: 'pending' },
      ],
    },
    steps: [
      {
        stage: {
          stage_id: '0193f0a1-0000-7000-8000-0000000000d1',
          task_id: TASK_ID,
          run_id: '0193f0a1-0000-7000-8000-0000000000d2',
          name: 'suggest',
          status: 'entered',
        },
        attempt: 1,
      },
    ],
    sources: [{ source, resource_key: 'core-04.pdf' }],
    artifacts: [
      { receipt: figureReceipt(), resource_key: 'figures/landscape.svg' },
      { receipt: reportReceipt(), resource_key: 'reports/report.html' },
    ],
    artefactContent: `<html><body><p>${ARTEFACT_CONTENT_MARKER}</p></body></html>`,
    trajectory: trajectoryFixture(),
    trajectoryGraph: projectGraphFixture(),
    issueKeys: issueKeysFixture(),
    guidanceRules: guidanceRulesFixture(),
    guidanceUsable: guidanceUsableFixture(),
    trajectoryHits: trajectoryHitsFixture(),
    pptHits: pptHitsFixture(),
    meetingHits: meetingHitsFixture(),
    records: recordsFixture(),
    interrupted: interruptedFixture(),
    issues: issuesFixture(),
    ...skillsFixture(),
    skillVersions: skillVersionsFixture(),
    projectCards: projectCardsFixture(),
    workspaces: [],
    workspaceScopesServed: false,
    agentConfiguration: {
      configured: true,
      provider: 'anthropic',
      protocol: 'messages',
      model: 'claude',
      destination: 'https://api.example.invalid',
      credential_present: true,
      credential_source: 'environment',
    },
    // The registry's first entry is the MiniMax configuration the workspace
    // already runs, named the way the registry names a model: an id to send
    // and a display name to draw. A second entry, not available, is here so
    // that a test can see the unavailable state without changing the list.
    models: [
      {
        id: 'minimax',
        display_name: 'MiniMax-M3.1-Flash',
        protocol: 'anthropic',
        available: true,
        note: null,
      },
      {
        id: 'standby',
        display_name: 'Standby model',
        protocol: 'openai_compatible',
        available: false,
        note: null,
      },
    ],
  }
}

/** One stream the fake should answer with when it is asked. */
export interface FakeStreamAttempt {
  /** The frames to send before the body ends, or before it is held open. */
  readonly frames?: readonly string[]
  /** Keep the body open after the frames, until a test closes it. */
  readonly hold?: boolean
  /** Refuse the attempt with this status instead of streaming. */
  readonly status?: number
}

/** A page of events, as the service's stream frame carries it. */
export function eventPage(events: readonly Event[], taskId = TASK_ID): EventStreamPage {
  const last = events.length === 0 ? 0 : (events[events.length - 1]?.seq ?? 0)
  return {
    schema_version: 1,
    task_id: taskId,
    events: [...events],
    next_after_seq: last,
    caught_up: true,
  }
}

/** One server-sent frame, in the service's own spelling. */
export function sseFrame(body: unknown): string {
  return `data: ${JSON.stringify(body)}\n\n`
}

/**
 * The fake service.
 *
 * It answers the routes the workbench uses, records every request, and
 * serves the state it holds — which a test may change between reads.
 */
/** One conversation the fake holds: what the listing and the read are answered from. */
interface FakeConversation {
  readonly projectId: string
  readonly title: string | null
  readonly createdAt: string
  updatedAt: string
  readonly messages: ConversationMessage[]
  /** Whether a reply is refused, and why — the service's `reply_refusal` vocabulary. */
  replyRefusal: string | null
}

export class FakeApi {
  /** Everything the fake knows. Change it and the next read sees the change. */
  state: FakeApiState = initialState()

  /** Every request the client has made. */
  readonly requests: RecordedRequest[] = []

  /** The events the stream reports, in the order the fake's log holds them. */
  events: Event[] = []

  /** What the next stream connections should answer with, in order. */
  streamScript: FakeStreamAttempt[] = []

  /** How many event streams have been opened. */
  streamAttempts = 0

  /** The task states a selection can choose from, keyed by task id. */
  readonly taskStates = new Map<string, TaskState>()

  /** The bodies held open, so a test can close one as a disconnect would. */
  private readonly openStreams: ReadableStreamDefaultController<Uint8Array>[] = []

  /** How many times the artefact's bytes have been asked for as a value. */
  artefactContentReads = 0

  /**
   * Whether the service fails the model registry's read.
   *
   * **A failure is not a registry with no models.** The read answers 503,
   * and the pickers must say the list could not be read rather than offer
   * nothing as though nothing were there.
   */
  failModelList = false

  /** Whether the service refuses a grant, without changing the approval. */
  refuseGrants = false

  /**
   * Whether the service fails the Skills listing read.
   *
   * **A failure is not an empty library.** The listing answers 503, and the
   * surface must report it to the frame rather than draw the empty hint: an
   * answer that never arrived and an organization with no styles are two
   * different facts.
   */
  failSkillList = false

  /**
   * The refusal a download is answered with, or `null` for the ordinary
   * answer. The contract is the service's `SkillDownload` model and
   * `web/src/skills/download.ts`; the fake answers it the way the route does.
   */
  refuseDownload: RefusalBody | null = null

  /**
   * Whether a download answers without a `Content-Disposition` header.
   *
   * The header is the author of the file's name; a service that omits it is
   * one the page must still save under a name of its own, not under an empty
   * one.
   */
  downloadWithoutName = false

  /** The refusal an archive is answered with, or `null` for the ordinary answer. */
  refuseArchive: RefusalBody | null = null

  /** The refusal a round's selection write is answered with, or `null` for the ordinary answer. */
  refuseRoundSkill: RefusalBody | null = null

  /**
   * The session reason every Skills route answers with, or `null`.
   *
   * The service reads the organization from the session, so a session it
   * does not accept takes the library away: the reason here is what the
   * surface has to draw the signed-out hint for.
   */
  refuseSkillsSession: string | null = null

  /** How many skill downloads the service was asked for. */
  downloads = 0

  /** How many selections were written for a round, and how many were cleared. */
  roundSkillWrites = 0
  roundSkillClears = 0

  /** How many turns were recorded in a conversation. */
  conversationSends = 0

  /** How many times a turn's approval derivation was asked for. */
  conversationApprovalUses = 0

  /** How many approvals the fake granted for a conversation turn's reply. */
  conversationGrants = 0

  /**
   * Whether the next `POST /approvals` is a conversation turn's ask.
   *
   * **Set by the derivation, consumed by the ask.** The desk and the figure ask
   * with bodies a conversation's ask also matches (the same capability, a stage
   * of their own), so the fake cannot tell them apart from the body alone; the
   * page's own order can — it derives, then asks — so the derivation marks the
   * next ask and the ask clears the mark.
   */
  private conversationAskPending = false

  /** The approval ids the fake minted for a conversation turn's reply. */
  private readonly conversationApprovalIds = new Set<string>()

  /**
   * Whether a turn's reply is refused, and the reason it carries.
   *
   * `null` means the gates permit the reply and the agent's turn is recorded
   * and served. A reason is the service's `reply_refusal` vocabulary — the
   * refusals `docs/acceptance/home-conversation-reply-backend-2026-12-14.md`
   * §5 documents — and the reader's turn is recorded either way.
   */
  conversationReplyRefusal: string | null = null

  /**
   * Whether the workspace refuses to mint a conversation turn's approval.
   *
   * A workspace with no `external_transmit` grant for the purpose is refused
   * by its own gate, before any reply is asked for. The reader's turn stays.
   */
  refuseConversationApproval = false

  /** The conversations the fake holds, by id. */
  private readonly conversations = new Map<string, FakeConversation>()

  /**
   * Whether the service refuses a report render.
   *
   * **This is the normal case, not the unusual one**: no operation writes an
   * evidence record, so a task the workbench is showing usually has nothing a
   * report may carry, and the honest answer is a refusal that writes nothing.
   */
  refuseReport = false

  /**
   * The refusal the service answers a refused report with.
   *
   * `null` means the ordinary content refusal — the one above, about a task
   * that holds nothing a report may carry. **The gate's own refusal is a
   * different reason and a different sentence**, and a test that wants to see
   * what the workbench does with *that* one names it here: the reason the
   * machine branches on, and the message a person reads, which is the gate's
   * own sentence naming every objection it raised.
   */
  reportRefusal: RefusalBody | null = null

  /**
   * The gate's verdict the service answers an accepted report with.
   *
   * **The default is over records whose ids say what they are.** A test that
   * says "the verdict is not on the screen" is only worth reading if the
   * service really answered with one, so the default is a verdict with ids in
   * it rather than an empty one.
   */
  reportGate: GateResult = {
    passed: true,
    findings: [],
    considered: ['rec-judged-by-the-gate'],
  }

  /**
   * The records the report names and the gate did not judge.
   *
   * The other half of the same statement, and the ids are distinctive for the
   * same reason the gate's are.
   */
  reportUnjudged: string[] = ['rec-unjudged-by-the-gate']

  /**
   * The body the service last answered an accepted report with.
   *
   * Held so that a test can say what the service answered and not only what
   * the screen shows.
   */
  lastReportRendered: ReportRendered | null = null

  /** The body the service last answered a refused report with. */
  lastReportRefusal: RefusalBody | null = null

  /** How many report renders the service has been asked for. */
  reportRenders = 0

  /**
   * Whether the fake answers the round's reads and its verdict.
   *
   * **`/review/opinions`, `/review/manuscript` and `/review/decision` are
   * off until a test asks for them.** When they are off, `/review/rounds`
   * answers an empty list — the workspace holds no round — so the labelled
   * sample stands, which is what every surface's fixture fallback is
   * witnessed against. A test that exercises the service's own answers
   * turns them on. **A failed read is its own switch** (`reviewReadsFail`):
   * the desk must draw an error with a retry rather than the sample.
   */
  reviewReadsAnswer = false

  /** Make every `/review/` read answer 503, for the failure state's witness. */
  reviewReadsFail = false

  /** Refuse the decision write, for the local-record witness. */
  reviewDecisionRefuse = false

  /** Make only `GET /review/rounds` answer 503, for the refresh witness. */
  reviewRoundsFail = false

  /**
   * How long the review reads are held open, in milliseconds.
   *
   * A page's "still reading" state is a fact only while the read is in
   * flight, and the page now mounts behind the account gate; a test that
   * wants to see that state holds the read open rather than racing it.
   */
  reviewReadDelayMs = 0

  /** The rounds the workspace holds, newest first. */
  reviewRounds: ReviewRoundListed[] = [
    {
      project_id: FIXTURE_PROJECT_ID,
      version_id: FIXTURE_INPUT_VERSION_ID,
      created_at: '2026-11-23T08:00:00+00:00',
      skill_id: null,
    },
    {
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
      created_at: '2026-11-20T08:00:00+00:00',
      skill_id: null,
    },
  ]

  /**
   * The newest round's material address and applied state.
   *
   * **The address is NOT the sample binding's.** The fixture's sample
   * address is `sources` / `binding-sample.docx`; this answer names a
   * different root and key so a test can tell which one an apply body
   * carried. `applied` is the round's own state and starts false.
   */
  reviewCurrentRound: ReviewRoundCurrent = {
    project_id: FIXTURE_PROJECT_ID,
    version_id: FIXTURE_INPUT_VERSION_ID,
    source_root_id: 'source:0',
    source_key: 'round-material.docx',
    applied: false,
    skill_id: null,
  }

  /** The opinions the round answers with, each carrying its standing verdict. */
  reviewOpinions: ReviewOpinions = wireOpinions()

  /** The manuscript the round answers with. */
  reviewManuscript: ReviewManuscript = wireManuscript()

  /** How many verdicts the service has been asked to record. */
  reviewDecisions = 0

  /** How many review previews the service has been asked to measure. */
  reviewPreviews = 0

  /** How many review applies the service has been asked to commit. */
  reviewApplies = 0

  /** How many apply cancellations the service has been asked for. */
  reviewApplyCancels = 0

  /**
   * Whether a cancellation is standing for the next apply round.
   *
   * **The flag is the service's own shape.** A cancel plants a flag that the
   * running or the next round reads at its first publication checkpoint, and
   * the round that honours it retires it — so the flag is spent by the
   * round it stops, and the round after that runs clean.
   */
  applyCancelled = false

  /**
   * The review preview the fake answers with.
   *
   * **The answer is replaceable, as every answer here is.** A test that
   * changes the preview and reads the centre again is how "the centre holds
   * no state" is checked rather than assumed.
   */
  reviewPreview: unknown = fixturePreview

  /** How many suggestion runs the service has been asked to start. */
  suggestionRuns = 0

  /**
   * How many real suggestion runs were refused for presenting an approval the
   * service never granted.
   *
   * **This is the service's `approval_refused`, counted.** The rule is in
   * `src/labcairn/runtime/operation.py`: a run may spend only a granted
   * approval. A desk that asks and then runs without granting between gets
   * one refusal per opinion and records nothing — measured against the
   * service at `7afcafeb` — and this counter is what a test reads to see that
   * the desk no longer does that.
   */
  refusedApprovalRuns = 0

  /**
   * What the suggestion loop answers with, as the service would.
   *
   * `'run'` answers with `suggestionRun`; `'no_provider'` is the route's own
   * refusal of a real run with no transport wired in; `'failure'` answers
   * `503` — a retryable transport failure, the kind the loop's own budget
   * and retry machinery exists for.
   */
  suggestionOutcome: 'run' | 'no_provider' | 'failure' = 'run'

  /** The suggestion run the fake answers with, in the API's own shape. */
  suggestionRun: ReviewSuggestRun = {
    run_id: '0193f0a1-0000-7000-8000-00000000s001',
    project_id: 'proj-lc-p4-cap',
    version_id: 'ver-baseline-04',
    mode: 'substitute',
    model_id: 'substitute-model',
    requests_made: 0,
    tokens_estimated: 0,
    stopped_reason: null,
    suggestions_recorded: 4,
    opinions_skipped: 0,
    started_at: '2026-11-24T09:00:00+00:00',
    finished_at: '2026-11-24T09:00:01+00:00',
    duration_seconds: 1,
  }

  /** The deliverables export the fake answers with. */
  deliverablesExport: unknown = fixtureDeliverablesExport

  /**
   * Which of the three search sources refuse the query.
   *
   * **One source's failure is that source's.** The flags are per source, so
   * a test can fail one and find the others still answering — which is the
   * property the search panel is written to hold, and the reason the three
   * reads are separate requests in the first place.
   */
  refuseSearch = { trajectory: false, ppt: false, meeting: false }

  /** The searches the service has been asked to run, by the path asked. */
  searchesRun: string[] = []

  /**
   * Whether the service refuses the slide-deck ingest.
   *
   * **The ingest's own refusal**: `source_unreadable`, for a resource the
   * workspace does not hold at the size the gate reads. The flag exists so
   * a test can watch the panel draw the service's reason rather than a
   * success the service never sent.
   */
  refusePptIngest = false

  /**
   * Whether the service refuses the meeting-text ingest.
   *
   * **The gate's own refusal**: `permission_denied`, for a read the policy
   * does not cover. A refusal and a zero-count success are different facts,
   * and the fake keeps them apart the way the service does.
   */
  refuseMeetingIngest = false

  /** How many deck ingests the service has been asked for. */
  pptIngests = 0

  /** How many meeting-text ingests the service has been asked for. */
  meetingIngests = 0

  /** How many quality reports the service has been asked to run. */
  qualityReads = 0

  /**
   * What the quality report answers with.
   *
   * **The answer is replaceable, as every answer here is.** A test that
   * changes the report and reads the panel again is how "the panel holds no
   * state" is checked rather than assumed; the default is the fixture.
   */
  qualityReport: unknown = QUALITY_REPORT_FIXTURE

  /**
   * The refusal the quality report answers with, when it is refused.
   *
   * **The report's own refusals, by name:** `chain_project_not_found` for a
   * project nobody holds, `artifact_not_found` for a dossier that is not
   * there, and `arguments_invalid` for an artefact that is not a manifest.
   * The value is the reason the fake answers with; `null` means the report
   * is answered, not refused.
   */
  qualityRefusal: null | 'chain_project_not_found' | 'artifact_not_found' | 'arguments_invalid' =
    null

  /**
   * Whether the service refuses the figure run.
   *
   * A run is refused before anything is written — a consent that does not
   * cover the exact request, a policy that says no, or a material that moved —
   * so the page's only correct response is to show the service's reason.
   */
  refuseAnalysis = false

  /** Whether the operator's result produces no figure, as a scalar's does. */
  figureless = false

  /** How many figure runs the service has been asked for. */
  analysisRuns = 0

  /** How many consent questions the service has been asked to write down. */
  approvalRequests = 0

  /**
   * Whether the service refuses a consent question, without recording one.
   *
   * **The review desk's own ask path.** The desk asks `POST /approvals` once
   * per locatable opinion before a real run, and a refusal there must stop
   * the run: an ask that the policy refuses is a question nobody answered, and
   * presenting an id the service never minted would be a consent the page
   * invented. The switch exists so a test can watch the desk stop and draw the
   * refusal rather than run anyway.
   */
  refuseApprovalAsks = false

  /** How many verdicts the service has been asked for. */
  ruleConfirmations = 0

  /** How many proposals the fake has settled. */
  proposalSettlements = 0

  /**
   * Whether the service refuses the verdict in the route's own vocabulary.
   *
   * **This is the route's own refusal**, the one it makes before the memory
   * is asked: `arguments_invalid`, with the message the route writes.
   */
  refuseWithArguments = false

  /**
   * Whether the service answers the verdict in the schema's vocabulary.
   *
   * **The schema's answer, not the layer's refusal**: a status, and the
   * schema's own lines about which part of the body it would not accept.
   */
  refuseWithSchema = false

  /**
   * Whether the service refuses the issue record.
   *
   * **The layer's own refusal**, by name: a severity or a type outside the
   * closed vocabulary is refused where the mistake is made, and a project
   * nobody holds is refused before the store is asked. The flag exists so a
   * test can watch the panel draw the service's reason rather than its own.
   */
  refuseIssueRecord = false

  /**
   * Whether the service refuses an issue's status move.
   *
   * **The walk's own refusal**: `pilot_issue_status_move_refused`, for a move
   * that skips a state or closes a closed issue. The panel draws the moves
   * the state machine allows, so a refused move is the service answering
   * something the panel should not have offered — and a test that wants to
   * see that answer sets this flag and makes the move anyway.
   */
  refuseIssueMove = false

  /**
   * Whether the service refuses the guidance rule's publication.
   *
   * **The publication's own refusal**: `guidance_publish_not_confirmed`, for
   * a rule that does not stand. The panel offers the button only for a
   * confirmed, unshared rule, so a refused publication is the service
   * answering a rule that moved under the reader — and the answer is the
   * reader sees the service's reason.
   */
  refuseRulePublish = false

  /**
   * Whether the service refuses the guidance rule's retraction.
   *
   * **The retraction's own refusal**: `guidance_transition_not_possible`,
   * because a rule that is not shared has no sharing to retract.
   */
  refuseRuleRetract = false

  /** How many issues the service has been asked to record. */
  issueRecords = 0

  /** How many status moves the service has been asked for. */
  issueMoves = 0

  /** How many publications the service has been asked for. */
  rulePublications = 0

  /** How many retractions the service has been asked for. */
  ruleRetractions = 0

  /**
   * Whether the trajectory's answer carries a change that answers no
   * comment.
   *
   * **The service cannot send one**: it reads its changes by the comments it
   * read, so every change it answers with answers a comment. The flag
   * exists so that the panel's handling of the contract's nullable field is
   * watched rather than assumed.
   */
  serveLooseEdits = false

  /** How long a grant takes to answer, in milliseconds. */
  grantDelayMs = 0

  /**
   * How long the project graph takes to answer, in milliseconds.
   *
   * **A slow answer is a state the panels must survive**, and the test
   * runner is slower than this machine: a helper that waited on a string the
   * trajectory panel also draws resolved before the graph's own answer
   * landed. This field lets a test hold the graph back on purpose, so the
   * race is exercised here rather than discovered on a runner.
   */
  graphDelayMs = 0

  /** The account the page is signed in as; ``null`` makes it signed out. */
  account: Account | null = {
    account_id: 'acct_fixture',
    display_name: '林可',
    destination: 'l**e@example.com',
    created_at: '2026-12-10T09:00:00Z',
    password_changed_at: '2026-12-10T09:00:00Z',
    organization: {
      organization_id: 'org_fixture',
      display_name: 'Cairn Lab',
      role: 'owner',
    },
    session: {
      session_id: 'sess_fixture',
      stay_signed_in: false,
      created_at: '2026-12-10T09:00:00Z',
      idle_expires_at: '2026-12-10T11:00:00Z',
      absolute_expires_at: '2027-01-09T09:00:00Z',
    },
  }

  /** The policy the account forms read. */
  readonly policy: Policy = {
    password_min_length: 12,
    password_max_length: 128,
    code_length: 6,
    code_lifetime_minutes: 10,
    resend_cooldown_seconds: 60,
    max_code_attempts: 5,
    idle_timeout_minutes: 120,
    absolute_lifetime_days: 30,
  }

  /** The route table, keyed by path. */
  private readonly routes: Map<string, () => unknown>

  constructor(state?: FakeApiState) {
    if (state !== undefined) {
      this.state = state
    }
    this.routes = new Map<string, () => unknown>([
      ['/health', () => this.state.health],
      ['/session', () => this.state.session],
      ['/tasks', () => this.state.tasks],
      ['/task', () => this.state.task],
      ['/plan', () => this.state.plan],
      ['/steps', () => this.state.steps],
      ['/sources', () => this.state.sources],
      ['/artifacts', () => this.state.artifacts],
      ['/records', () => this.state.records],
      ['/guidance/rules', () => this.state.guidanceRules],
      ['/accounts/policy', () => this.policy],
      ['/accounts/me', () => this.account],
    ])
    this.taskStates.set(this.state.health.task_id, this.state.task)
    // Two conversations the workspace already holds for the open project,
    // so the rail has something to list before the reader asks anything.
    this.conversations.set('conv-seed-1', {
      projectId: FIXTURE_PROJECT_ID,
      title: 'Why is this paragraph marked?',
      createdAt: '2026-12-10T09:00:00+00:00',
      updatedAt: '2026-12-10T09:02:00+00:00',
      messages: [
        {
          message_id: 'conv-seed-1-m1',
          seq: 1,
          role: 'reader',
          kind: 'question',
          text: 'Why is this paragraph marked as needing evidence?',
          model_id: null,
          created_at: '2026-12-10T09:00:00+00:00',
        },
      ],
      replyRefusal: null,
    })
    this.conversations.set('conv-seed-2', {
      projectId: FIXTURE_PROJECT_ID,
      title: 'Spell out the control experiment in section 9',
      createdAt: '2026-12-09T09:00:00+00:00',
      updatedAt: '2026-12-09T09:05:00+00:00',
      messages: [
        {
          message_id: 'conv-seed-2-m1',
          seq: 1,
          role: 'reader',
          kind: 'question',
          text: 'Spell out the control experiment in section 9.',
          model_id: null,
          created_at: '2026-12-09T09:00:00+00:00',
        },
        {
          message_id: 'conv-seed-2-m2',
          seq: 2,
          role: 'agent',
          kind: 'answer',
          text: 'Section 9 names the control, but not the temperature it ran at.',
          model_id: null,
          created_at: '2026-12-09T09:05:00+00:00',
        },
      ],
      replyRefusal: null,
    })
  }

  /** The fetch the client calls. Bound, so it can be handed to a stub. */
  readonly fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const url = urlOf(input)
    const method = (init?.method ?? 'GET').toUpperCase()
    const path = url.replace(/^\/api/, '')
    this.requests.push({
      url,
      method,
      headers: headersOf(init?.headers),
      body: typeof init?.body === 'string' ? init.body : null,
      credentials: init?.credentials ?? null,
      referrerPolicy: init?.referrerPolicy ?? null,
    })

    if (
      method === 'GET' &&
      (path === '/review/round' || path === '/review/rounds') &&
      this.reviewReadDelayMs > 0
    ) {
      await new Promise<void>((resolve) => setTimeout(resolve, this.reviewReadDelayMs))
    }

    if (method === 'POST' && path === '/task/select') {
      const body = JSON.parse(init?.body as string) as {
        task_id: string
        workspace_id?: string | null
      }
      // A named workspace is resolved from the store before anything moves,
      // the way the service's route does; an id no row carries is refused
      // as `workspace_not_found` and nothing is written.
      const namedWorkspace =
        body.workspace_id === undefined || body.workspace_id === null
          ? undefined
          : this.state.workspaces.find((workspace) => workspace.workspace_id === body.workspace_id)
      if (
        body.workspace_id !== undefined &&
        body.workspace_id !== null &&
        namedWorkspace === undefined
      ) {
        return jsonResponse(403, {
          reason: 'workspace_not_found',
          message: `this store holds no workspace named '${body.workspace_id}'`,
        })
      }
      const selected = this.taskStates.get(body.task_id)
      if (selected === undefined) {
        return jsonResponse(403, {
          reason: 'task_not_found',
          message: `no Task row for ${body.task_id}`,
        })
      }
      // The service's answer is the binding, and the reads after it see the
      // new task — the fake changes the same two answers for the same reason.
      this.state.task = selected
      this.state.health = { ...this.state.health, task_id: body.task_id }
      // A named workspace's row records the selection, as the service does.
      if (namedWorkspace !== undefined) {
        const workspaceId = namedWorkspace.workspace_id
        this.state.workspaces = this.state.workspaces.map((workspace) =>
          workspace.workspace_id === workspaceId
            ? { ...workspace, current_task_id: body.task_id }
            : workspace,
        )
      }
      return jsonResponse(200, this.state.health)
    }

    if (method === 'GET' && path.startsWith('/events/stream')) {
      return this.eventStream(path)
    }

    if (method === 'POST' && path.endsWith('/grant')) {
      const approvalId = path.replace('/approvals/', '').replace('/grant', '')
      if (this.conversationApprovalIds.has(approvalId)) {
        // The conversation's own approval: the mint above answered it granted,
        // and this door records the operator's answer to the same row.
        return jsonResponse(200, {
          approval: {
            approval_id: approvalId,
            task_id: TASK_ID,
            operation_id: '0193f0a1-0000-7000-8000-0000000000c4',
            capability: 'model.request',
            resource_key: 'output',
            args_digest: 'e'.repeat(64),
            state: 'granted',
            expires_at: '2026-12-11T09:10:00+00:00',
            granted_at: '2026-12-11T09:00:30+00:00',
          },
        } satisfies ApprovalGranted)
      }
      const approval = this.state.task.approvals.find((item) => item.approval_id === approvalId)
      if (this.grantDelayMs > 0) {
        await new Promise((resolve) => {
          setTimeout(resolve, this.grantDelayMs)
        })
      }
      if (this.refuseGrants) {
        return jsonResponse(403, {
          reason: 'permission_denied',
          message: 'the policy denied this capability.',
        })
      }
      if (approval === undefined) {
        return jsonResponse(403, {
          reason: 'approval_not_found',
          message: `the store holds no approval with the id ${approvalId}.`,
        })
      }
      approval.state = 'granted'
      approval.granted_at = '2026-10-20T09:30:00+00:00'
      const granted: ApprovalGranted = { approval }
      return jsonResponse(200, granted)
    }

    if (method === 'POST' && path === '/approvals') {
      const asked = JSON.parse(init?.body as string) as ApprovalBody
      // **The conversation's ask is the one its derivation just preceded.**
      // The desk's and the figure's asks carry bodies this one also matches,
      // so the order is what tells them apart: derive, then ask.
      if (this.conversationAskPending) {
        this.conversationAskPending = false
        if (this.refuseConversationApproval) {
          return jsonResponse(403, {
            reason: 'consent_no_grant',
            message: 'the workspace grants no external transmit for this purpose.',
          })
        }
        const granted = this.grantConversationApproval(asked)
        return jsonResponse(201, granted)
      }
      this.approvalRequests += 1
      if (this.refuseApprovalAsks) {
        return jsonResponse(403, {
          reason: 'permission_denied',
          message: 'the policy denied this capability.',
        })
      }
      const body = JSON.parse(init?.body as string) as ApprovalBody
      const approval: Approval = {
        approval_id: '0193f0a1-0000-7000-8000-0000000000c3',
        task_id: TASK_ID,
        operation_id: '0193f0a1-0000-7000-8000-0000000000c4',
        capability: body.capability,
        resource_key: body.resource_key,
        args_digest: 'f'.repeat(64),
        state: 'pending',
        expires_at: body.expires_at,
      }
      // Adding it to the task is what lets the Approval panel show it: the
      // question the page asked is a record, and the screen reads records.
      this.state.task.approvals.push(approval)
      const requested: ApprovalRequested = {
        operation: {
          task_id: TASK_ID,
          run_id: '0193f0a1-0000-7000-8000-0000000000d2',
          stage_id: '0193f0a1-0000-7000-8000-0000000000d1',
          state: 'awaiting_approval',
          capability: body.capability,
          resource_key: body.resource_key,
          depends_on: body.depends_on ?? [],
          args_digest: approval.args_digest,
        },
        approval,
      }
      return jsonResponse(201, requested)
    }

    if (method === 'POST' && path === '/analysis') {
      this.analysisRuns += 1
      const body = JSON.parse(init?.body as string) as AnalysisBody
      const first = this.state.sources[0]
      if (first === undefined) {
        return jsonResponse(404, {
          reason: 'source_not_found',
          message: 'this task is bound to no source.',
        })
      }
      if (this.refuseAnalysis) {
        return jsonResponse(403, {
          reason: 'approval_missing',
          message:
            'analysis refused (approval_missing): the approval does not cover this exact ' +
            'request. Nothing was written.',
        })
      }
      const selection: Selection = {
        source_id: first.source.source_id,
        content_sha256: first.source.content_sha256,
        columns: ['value'],
        rows: { start: 2, end: 3 },
        missing: 'exclude',
      }
      const figure = this.figureless
        ? null
        : {
            ...figureReceipt(),
            receipt_id: '0193f0a1-0000-7000-8000-0000000000a4',
            relative_path: 'analysis/figure.svg',
            content_sha256: 'd'.repeat(64),
          }
      if (figure !== null) {
        this.state.task.artifacts.push(figure)
        this.state.artifacts.push({ receipt: figure, resource_key: figure.relative_path })
      }
      const drawn: FigureRun = {
        source: first.source,
        selection,
        result: { groups: [] },
        result_kind: 'GroupedResult',
        manifest: {
          input_file: {
            relative_path: body.path,
            content_sha256: first.source.content_sha256,
          },
          operator: body.operator_id,
          locator: {
            operator_id: body.operator_id,
            operator_version: '1.0.0',
            parameters: {},
            input_hashes: [first.source.content_sha256],
          },
          recipe: { relative_path: body.recipe, content_sha256: 'e'.repeat(64) },
          output: {},
          output_sha256: 'f'.repeat(64),
          environment: {
            matplotlib_version: '3.10.0',
            svg_hashsalt: '0',
            font_families: ['DejaVu Sans'],
            platform: 'win32',
          },
        },
        manifest_receipt: {
          receipt_id: '0193f0a1-0000-7000-8000-0000000000a3',
          task_id: TASK_ID,
          kind: 'manifest',
          relative_path: 'analysis/manifest.json',
          content_sha256: 'e'.repeat(64),
          size_bytes: 512,
          produced_by: 'analysis_operator',
          producer_id: body.operator_id,
          created_at: '2026-10-27T09:10:00+00:00',
        },
        figure_receipt: figure,
      }
      return jsonResponse(201, drawn)
    }

    if (method === 'POST' && path === '/report') {
      this.reportRenders += 1
      if (this.refuseReport) {
        const refusal = this.reportRefusal ?? REPORT_CONTENT_REFUSED
        this.lastReportRefusal = refusal
        return jsonResponse(403, refusal)
      }
      const rendered: ReportRendered = {
        receipt: {
          receipt_id: 'report-receipt-1',
          task_id: this.state.task.task.task_id ?? TASK_ID,
          kind: 'report',
          relative_path: 'report/v1/report.md',
          content_sha256: 'a'.repeat(64),
          size_bytes: 2048,
          revision: 1,
          produced_by: 'stage',
          producer_id: 'default',
          derived_from: [],
          staleness: 'current',
          staleness_reason: null,
          media_type: 'text/markdown',
          created_at: '2026-10-27T09:00:00+00:00',
          schema_version: 1,
        },
        resource_key: 'report',
        evidence_gate: this.reportGate,
        unjudged_records: this.reportUnjudged,
      }
      this.lastReportRendered = rendered
      return jsonResponse(201, rendered)
    }

    if (method === 'POST' && path.startsWith('/guidance/rules/') && path.endsWith('/confirm')) {
      return this.settleTheRule(path, init)
    }

    // The Skills library. The organization comes from the session in the
    // real service; here the fake holds one organization's library, and an
    // id it does not hold — including another organization's — is answered
    // `skill_not_found`, the same reason the service gives.
    //
    // **The session is the credential, and the fake reads the client's
    // choice.** A cookie is invisible to a stubbed `fetch`, so what the fake
    // can see is the credential mode the client asked for: a request that
    // would not carry the session cookie is answered the way the service
    // answers a request without a session. A change presents the service
    // token as well, and one that does not is refused once.
    if (
      path === '/skills' ||
      path.startsWith('/skills/') ||
      path.startsWith('/review/round/skill')
    ) {
      if (this.refuseSkillsSession !== null) {
        return jsonResponse(401, {
          reason: this.refuseSkillsSession,
          detail: 'the session is not one this service accepts',
        })
      }
      if (init?.credentials !== 'same-origin' || this.account === null) {
        return jsonResponse(401, {
          reason: 'session_missing',
          detail: 'no account session was presented',
        })
      }
      if (
        method !== 'GET' &&
        headersOf(init?.headers)['authorization'] !== `Bearer ${FAKE_TOKEN}`
      ) {
        return jsonResponse(401, {
          reason: 'session_required',
          message: 'the service token is missing or stale.',
        })
      }
    }

    if (method === 'GET' && path === '/skills') {
      if (this.failSkillList) {
        return jsonResponse(503, {
          reason: 'service_unavailable',
          message: 'the service is not answering the skills listing.',
        })
      }
      return jsonResponse(200, this.state.skills)
    }

    if (method === 'POST' && path.startsWith('/skills/') && path.endsWith('/archive')) {
      return this.archive(path)
    }

    if (method === 'GET' && path.startsWith('/skills/') && path.endsWith('/download')) {
      return this.download(path)
    }

    // The version history's live route, scoped to the session's
    // organization exactly as the detail is: an id the organization holds
    // no entry for is answered `skill_not_found` with status 403.
    if (method === 'GET' && path.startsWith('/skills/') && path.endsWith('/versions')) {
      const skillId = decodeURIComponent(path.slice('/skills/'.length, -'/versions'.length))
      const versions = this.state.skillVersions[skillId]
      if (versions === undefined) {
        return jsonResponse(403, {
          reason: 'skill_not_found',
          message: `the store holds no skill with the id ${JSON.stringify(skillId)} for this organization.`,
        })
      }
      return jsonResponse(200, versions)
    }

    if (method === 'GET' && path.startsWith('/skills/')) {
      const skillId = decodeURIComponent(path.slice('/skills/'.length))
      const detail = this.state.skillDetails[skillId]
      if (detail === undefined) {
        return jsonResponse(404, {
          reason: 'skill_not_found',
          message: `the store holds no skill with the id ${JSON.stringify(skillId)} for this organization.`,
        })
      }
      return jsonResponse(200, detail)
    }

    if (method === 'PUT' && path.startsWith('/review/round/skill')) {
      return this.selectTheRoundSkill(init)
    }

    if (method === 'DELETE' && path.startsWith('/review/round/skill')) {
      return this.clearTheRoundSkill(path)
    }

    if (method === 'GET' && path === '/projects/cards') {
      return jsonResponse(200, this.state.projectCards)
    }

    // The design's workspace list (design §4.2). It is served here only when a
    // test fills `state.workspaces`; otherwise it refuses the way a service
    // without the route does, and the home groups by each card's workspace_id.
    if (method === 'GET' && path === '/workspaces') {
      if (this.state.workspaces.length === 0) {
        return jsonResponse(404, { reason: 'not_found', message: 'no route serves /workspaces' })
      }
      return jsonResponse(200, this.state.workspaces)
    }

    // The workspace-scoped reads (design §4.2). Served only where a test
    // asks for them, because this branch's `main` does not serve the routes;
    // the refusal below is what the home's fallback is written against.
    if (method === 'GET' && path.startsWith('/workspaces/')) {
      const scoped = /^\/workspaces\/([^/]+)\/(projects\/cards|projects|conversations)$/.exec(path)
      const workspaceId = scoped === null ? null : decodeURIComponent(scoped[1] ?? '')
      const known =
        workspaceId !== null &&
        this.state.workspaces.some((workspace) => workspace.workspace_id === workspaceId)
      if (this.state.workspaceScopesServed && scoped !== null && known && workspaceId !== null) {
        if (scoped[2] === 'projects/cards') {
          return jsonResponse(
            200,
            this.state.projectCards.filter((card) => card.workspace_id === workspaceId),
          )
        }
        if (scoped[2] === 'projects') {
          return jsonResponse(
            200,
            this.state.projectCards
              .filter((card) => card.workspace_id === workspaceId)
              .map((card) => ({
                project_id: card.project_id,
                workspace_id: card.workspace_id,
                subject_pseudonym: card.subject_pseudonym,
                consent_ref: card.consent_ref,
                created_at: card.created_at,
                title: card.title,
                title_source: card.title_source,
              })),
          )
        }
        const projects = new Set(
          this.state.projectCards
            .filter((card) => card.workspace_id === workspaceId)
            .map((card) => card.project_id),
        )
        return jsonResponse(
          200,
          this.listTheConversations().filter((conversation) =>
            projects.has(conversation.project_id),
          ),
        )
      }
      return jsonResponse(404, {
        reason: 'not_found',
        message: 'no route serves the workspace-scoped reads',
      })
    }

    if (method === 'GET' && path === '/agent/configuration') {
      return jsonResponse(200, this.state.agentConfiguration)
    }

    // The hosted model registry. The route is agreed and not built: the
    // backend card adds it to the service, and until then this is what
    // answers. A reader picks a model by display name; no base URL and no
    // key is in the answer.
    if (method === 'GET' && path === '/models') {
      if (this.failModelList) {
        return jsonResponse(503, {
          reason: 'service_unavailable',
          message: 'the model registry is not answering.',
        })
      }
      return jsonResponse(200, this.state.models)
    }

    if (path === '/conversations' || path.startsWith('/conversations/')) {
      if (init?.credentials !== 'same-origin' || this.account === null) {
        return jsonResponse(401, {
          reason: 'session_missing',
          detail: 'no account session was presented',
        })
      }
      if (
        method !== 'GET' &&
        headersOf(init?.headers)['authorization'] !== `Bearer ${FAKE_TOKEN}`
      ) {
        return jsonResponse(401, {
          reason: 'session_required',
          message: 'the service token is missing or stale.',
        })
      }
    }

    if (method === 'POST' && path === '/conversations') {
      return this.startTheConversation(init)
    }

    if (method === 'POST' && path.startsWith('/conversations/') && path.endsWith('/messages')) {
      return this.recordTheTurn(path, init)
    }

    if (method === 'POST' && path.startsWith('/conversations/') && path.endsWith('/approval-use')) {
      return this.conversationApprovalUseOf(path, init)
    }

    if (method === 'GET' && path === '/conversations') {
      return jsonResponse(200, this.listTheConversations())
    }

    if (method === 'GET' && path.startsWith('/conversations/')) {
      return this.readTheConversation(path)
    }

    if (method === 'GET' && path.startsWith('/issues')) {
      return this.answerTheIssues(path)
    }

    if (method === 'POST' && path === '/issues') {
      return this.recordTheIssue(init)
    }

    if (method === 'POST' && path.startsWith('/issues/') && path.endsWith('/status')) {
      return this.moveTheIssue(path, init)
    }

    if (method === 'POST' && path.startsWith('/guidance/rules/') && path.endsWith('/publish')) {
      return this.publishTheRule(path, init)
    }

    if (method === 'POST' && path.startsWith('/guidance/rules/') && path.endsWith('/retract')) {
      return this.retractTheRule(path)
    }

    // The publication a crash left undone belongs to one revision loop, and
    // the loop is addressed by its import receipt — the service refuses a
    // read that names none, and refuses one it does not hold the same way.
    if (method === 'GET' && path.startsWith('/revision/interrupted')) {
      const query = new URLSearchParams(path.split('?')[1] ?? '')
      const receipt = query.get('receipt_id') ?? ''
      if (receipt === this.state.interrupted.import_receipt.receipt_id) {
        return jsonResponse(200, this.state.interrupted)
      }
      return jsonResponse(403, {
        reason: 'identifier_not_found',
        message:
          `the record holds no interrupted publication for the loop receipt ` +
          `${JSON.stringify(receipt)}. A loop that is not interrupted, or was ` +
          'never opened, names nothing to resolve or replay.',
      })
    }

    // The review round's own reads and its verdict. A test that wants the
    // failure state turns `reviewReadsFail` on; a test that leaves
    // `reviewReadsAnswer` off gets the empty-round answer, so the labelled
    // sample stands. The remaining routes answer only when a test has asked
    // for them.
    if (this.reviewReadsFail && path.startsWith('/review/')) {
      return jsonResponse(503, {
        reason: 'service_unavailable',
        message: 'the review routes did not answer',
      })
    }
    if (this.reviewRoundsFail && method === 'GET' && path === '/review/rounds') {
      return jsonResponse(503, {
        reason: 'service_unavailable',
        message: 'the round list did not answer',
      })
    }
    if (!this.reviewReadsAnswer && method === 'GET' && path === '/review/rounds') {
      return jsonResponse(200, [])
    }
    if (this.reviewReadsAnswer) {
      if (method === 'GET' && path === '/review/rounds') {
        return jsonResponse(200, this.reviewRounds)
      }

      if (method === 'GET' && (path === '/review/round' || path.startsWith('/review/round?'))) {
        // The newest round when no pair is named; the round the pair names
        // when it is, which is the entry an older project needs.
        const query = new URLSearchParams(path.split('?')[1] ?? '')
        const projectId = query.get('project_id')
        const versionId = query.get('version_id')
        if (projectId === null || versionId === null) {
          return jsonResponse(200, this.reviewCurrentRound)
        }
        if (
          projectId === this.reviewCurrentRound.project_id &&
          versionId === this.reviewCurrentRound.version_id
        ) {
          return jsonResponse(200, this.reviewCurrentRound)
        }
        const listed = this.reviewRounds.find(
          (round) => round.project_id === projectId && round.version_id === versionId,
        )
        if (listed === undefined) {
          return jsonResponse(404, {
            reason: 'round_not_found',
            message: 'the store holds no round for that project and version.',
          })
        }
        return jsonResponse(200, {
          project_id: listed.project_id,
          version_id: listed.version_id,
          source_root_id: 'source:0',
          source_key: 'round-material.docx',
          applied: false,
          skill_id: listed.skill_id,
        })
      }

      if (method === 'GET' && path.startsWith('/review/opinions')) {
        const query = new URLSearchParams(path.split('?')[1] ?? '')
        const round = `${query.get('project_id') ?? ''}/${query.get('version_id') ?? ''}`
        const held = `${this.reviewOpinions.project_id}/${this.reviewOpinions.version_id}`
        if (round !== held) {
          return jsonResponse(404, {
            reason: 'chain_project_not_found',
            message: `the fake service holds no round at ${round}.`,
          })
        }
        return jsonResponse(200, this.reviewOpinions)
      }

      if (method === 'GET' && path.startsWith('/review/manuscript')) {
        const query = new URLSearchParams(path.split('?')[1] ?? '')
        const round = `${query.get('project_id') ?? ''}/${query.get('version_id') ?? ''}`
        const held = `${this.reviewManuscript.project_id}/${this.reviewManuscript.version_id}`
        if (round !== held) {
          return jsonResponse(404, {
            reason: 'chain_project_not_found',
            message: `the fake service holds no round at ${round}.`,
          })
        }
        return jsonResponse(200, this.reviewManuscript)
      }

      if (method === 'POST' && path === '/review/decision') {
        if (this.reviewDecisionRefuse) {
          return jsonResponse(503, {
            reason: 'service_unavailable',
            message: 'the decision write did not answer',
          })
        }
        this.reviewDecisions += 1
        const body = JSON.parse(init?.body as string) as ReviewDecisionBody
        // **The service's own four refusals, enforced here rather than
        // assumed.** A verdict names the reviewer, is one of the four, is
        // about an opinion the chain holds, and accepts nothing that was
        // never proposed (`record_review_decision`, read 2026-12-06).
        if (!body.operator) {
          return jsonResponse(403, {
            reason: 'arguments_invalid',
            message: 'a decision names the reviewer; the operator handle was empty.',
          })
        }
        if (!['accepted', 'partly_accepted', 'rejected', 'pending'].includes(body.verdict)) {
          return jsonResponse(403, {
            reason: 'arguments_invalid',
            message: `${JSON.stringify(body.verdict)} is not one of the four review verdicts.`,
          })
        }
        const opinion = this.reviewOpinions.opinions.find(
          (entry) => entry.feedback_id === body.feedback_id,
        )
        if (opinion === undefined || body.project_id !== this.reviewOpinions.project_id) {
          return jsonResponse(404, {
            reason: 'feedback_not_found',
            message:
              `the chain holds no comment with the id ${JSON.stringify(body.feedback_id)}. ` +
              'A verdict is about an opinion, and a verdict about an opinion nobody holds ' +
              'decides nothing.',
          })
        }
        if (
          (body.verdict === 'accepted' || body.verdict === 'partly_accepted') &&
          opinion.suggestion === null
        ) {
          return jsonResponse(403, {
            reason: 'arguments_invalid',
            message:
              `the opinion ${JSON.stringify(body.feedback_id)} carries no stored suggestion, ` +
              `so there is nothing for the verdict ${JSON.stringify(body.verdict)} to accept.`,
          })
        }
        // A verdict that stands is one row: a later verdict overwrites the
        // standing one, and the answer is the row as it now stands.
        const decision: ReviewDecisionData = {
          verdict: body.verdict,
          needs_evidence: body.needs_evidence ?? false,
          operator: body.operator,
          decided_at: '2026-12-06T09:00:00+00:00',
        }
        opinion.decision = decision
        return jsonResponse(200, decision)
      }
    }

    // The review round's preview, apply and deliverables — the delivery
    // centre's three routes. The preview is a dry run: it answers and writes
    // nothing. The apply answers with the binding the round closed, and the
    // deliverables are answered from the dossier the apply named.
    if (method === 'POST' && path === '/review/preview') {
      this.reviewPreviews += 1
      return jsonResponse(200, this.reviewPreview)
    }

    if (method === 'POST' && path === '/review/apply') {
      this.reviewApplies += 1
      // **A cancellation asked for while the round ran is the round's own
      // outcome.** The next apply after a cancel answers with the service's
      // `apply_cancelled`, and the flag is spent: the round after that runs
      // clean, the way the real service's per-round flag does.
      if (this.applyCancelled) {
        this.applyCancelled = false
        return jsonResponse(403, {
          reason: 'apply_cancelled',
          message:
            "the apply round was cancelled at 'before_marked_publication': " +
            'cancelled from the delivery centre. Nothing further was published; ' +
            'the round may be applied again from the start, and the approvals it ' +
            'had not spent remain granted.',
        })
      }
      return jsonResponse(200, {
        project_id: 'proj-lc-p4-cap',
        input_version_id: 'ver-baseline-04',
        output_version_id: 'ver-applied-05',
        edge_id: '0193f0a1-0000-7000-8000-00000000e001',
        marked_receipt_id: '0193f0a1-0000-7000-8000-00000000a101',
        marked_sha256: 'a'.repeat(64),
        clean_receipt_id: '0193f0a1-0000-7000-8000-00000000a102',
        clean_sha256: 'b'.repeat(64),
        dossier_artifact_id: '0193f0a1-0000-7000-8000-00000000d001',
        applied: ['fb-0193f0a1-0000-7000-8000-00000000c101'],
        handovers: [],
        unresolved: [],
      })
    }

    if (method === 'POST' && path === '/review/apply/cancel') {
      this.reviewApplyCancels += 1
      // **The cancel is a question about the request, not about the round.**
      // The service accepts a cancellation whether a round is in flight or
      // not: the flag stands for the project until the next apply reaches
      // its first checkpoint, which it stops at — because "a flag that
      // vanished before that round started would be a cancel that silently
      // did nothing". So the fake plants the flag and says so.
      this.applyCancelled = true
      return jsonResponse(200, {
        project_id: 'proj-lc-p4-cap',
        reason: 'cancelled from the delivery centre',
        accepted: true,
      })
    }

    // The suggestion loop: the desk asks one version's pending opinions be
    // walked by a source. The refusals and the failure are the route's own —
    // no transport wired in refuses a real run by name, and a transport that
    // cannot be reached answers with the failure the loop's budget exists
    // for. The run's answer is the account, and the suggestions themselves
    // are read back through `/review/opinions`.
    if (method === 'POST' && path === '/review/suggest') {
      this.suggestionRuns += 1
      const body = JSON.parse(init?.body as string) as {
        mode?: string
        approval_ids?: Record<string, string>
      }
      const mode = body.mode ?? 'substitute'
      // **The service's own rule, enforced here so a test can catch a desk
      // that skips it.** A real run may spend only an approval that is
      // granted (`src/labcairn/runtime/operation.py` — `if self.state is not
      // ApprovalState.GRANTED`). An id that is pending, denied, expired or
      // unknown is refused with `approval_refused` and records nothing. A
      // fake that answered anyway would let a desk that never grants pass.
      if (mode === 'real') {
        const ids = Object.values(body.approval_ids ?? {})
        const ungranted = ids.filter((approvalId) => {
          const held = this.state.task.approvals.find((item) => item.approval_id === approvalId)
          return held === undefined || held.state !== 'granted'
        })
        if (ungranted.length > 0) {
          this.refusedApprovalRuns += 1
          return jsonResponse(403, {
            reason: 'approval_refused',
            message:
              `the run may spend only a granted approval, and ${ungranted.length} ` +
              'of the ids presented are not granted.',
          })
        }
      }
      if (this.suggestionOutcome === 'no_provider' && mode === 'real') {
        return jsonResponse(403, {
          reason: 'model_suggestion_no_provider',
          message:
            'no real-model transport is wired into this service, so there is ' +
            'nothing to ask. A real run is refused rather than simulated: an ' +
            'invented suggestion would put words in a model’s mouth that no ' +
            'model said.',
        })
      }
      if (this.suggestionOutcome === 'failure') {
        return jsonResponse(503, {
          reason: 'model_suggestion_unavailable',
          message: 'the suggestion source could not be reached for this opinion.',
        })
      }
      return jsonResponse(201, { ...this.suggestionRun, mode })
    }

    if (method === 'GET' && path.startsWith('/review/deliverables')) {
      return jsonResponse(200, this.deliverablesExport)
    }

    if (method === 'GET' && path.startsWith('/trajectory/search')) {
      return this.answerTheSearch(path, 'trajectory')
    }

    if (method === 'GET' && path.startsWith('/ppt/search')) {
      return this.answerTheSearch(path, 'ppt')
    }

    if (method === 'POST' && path === '/ppt/ingest') {
      return this.ingestTheDeck()
    }

    if (method === 'GET' && path.startsWith('/meeting/search')) {
      return this.answerTheSearch(path, 'meeting')
    }

    if (method === 'POST' && path === '/meeting/ingest') {
      return this.ingestTheMeeting()
    }

    if (method === 'GET' && path.startsWith('/review/quality')) {
      return this.answerTheQuality(path)
    }

    if (method === 'GET' && path.startsWith('/guidance/usable')) {
      return this.answerTheUsableRules(path)
    }

    if (method === 'GET' && path.startsWith('/trajectory/issue-keys')) {
      return this.answerTheIssueKeys(path)
    }

    if (method === 'GET' && path.startsWith('/trajectory/graph')) {
      if (this.graphDelayMs > 0) {
        await new Promise((resolve) => {
          setTimeout(resolve, this.graphDelayMs)
        })
      }
      return this.answerTheGraph(path)
    }

    if (method === 'POST' && path.startsWith('/records/') && path.endsWith('/accept')) {
      return this.settleTheProposal(path, init)
    }

    if (method === 'GET' && path.startsWith('/trajectory')) {
      return this.answerTheTrajectory(path)
    }

    if (path.startsWith('/artifacts/') && path.endsWith('/content')) {
      this.artefactContentReads += 1
      return new Response(this.state.artefactContent, {
        status: 200,
        headers: { 'Content-Type': 'text/html' },
      })
    }

    const route = this.routes.get(path)
    if (route === undefined) {
      return jsonResponse(404, {
        reason: 'not_found',
        message: `the fake service has no route for ${path}.`,
      })
    }
    return jsonResponse(200, route())
  }

  /**
   * The settlement of one proposal, and the two records it leaves.
   *
   * **The service's own three moves**: the person's record is written with
   * the proposal's text unchanged (acceptance is as-is), the proposal is
   * marked superseded and kept, and the answer is the pair. The refusals are
   * the layer's — a dispute carries a note, a confirmation carries none, and
   * a proposal is settled once.
   */
  private settleTheProposal(path: string, init?: RequestInit): Response {
    const evidenceId = decodeURIComponent(path.slice('/records/'.length, -'/accept'.length))
    const body = JSON.parse(init?.body as string) as ProposalAcceptanceBody
    const proposal = this.state.records.find((record) => record.evidence_id === evidenceId)
    if (proposal === undefined || proposal.created_by !== 'model_proposal') {
      return jsonResponse(404, {
        reason: 'evidence_not_found',
        message: `the ledger holds no model's proposal with the id ${JSON.stringify(evidenceId)}.`,
      })
    }
    if (proposal.superseded_by !== null && proposal.superseded_by !== undefined) {
      return jsonResponse(403, {
        reason: 'proposal_already_settled',
        message:
          `the proposal ${JSON.stringify(evidenceId)} was already settled by ` +
          `${JSON.stringify(proposal.superseded_by)}. A proposal is settled once.`,
      })
    }
    if (body.verdict !== 'confirmed' && body.verdict !== 'disputed') {
      return jsonResponse(403, {
        reason: 'proposal_verdict_unknown',
        message: `${JSON.stringify(body.verdict)} is not a verdict a person can return about a proposal.`,
      })
    }
    if (body.user_id.trim() === '') {
      return jsonResponse(403, {
        reason: 'attestation_identity_empty',
        message: 'an attestation nobody signs is not an attestation.',
      })
    }
    if (body.verdict === 'disputed' && (body.note ?? '').trim() === '') {
      return jsonResponse(403, {
        reason: 'proposal_note_missing',
        message:
          "a dispute must say what is disputed. The note is the disagreement's " +
          'content, and a disagreement nobody states is an accusation with none.',
      })
    }
    if (body.verdict === 'confirmed' && (body.note ?? '').trim() !== '') {
      return jsonResponse(403, {
        reason: 'proposal_note_unexpected',
        message:
          'a confirmation carries no note: acceptance is as-is, and a confirmation ' +
          "with a correction would be an amendment wearing acceptance's name.",
      })
    }
    this.proposalSettlements += 1
    const confirmation: EvidenceRecord = {
      ...proposal,
      evidence_id: `rec-person-${this.proposalSettlements}`,
      status: 'user_attested',
      created_by: 'user',
      created_by_id: body.user_id,
      verification_log: [
        {
          schema_version: 1,
          check: 'c4',
          checker_id: body.user_id,
          outcome: 'not_checked',
          detail: body.verdict === 'disputed' ? `disputed. ${body.note}` : 'confirmed',
          checked_at: '2026-11-02T09:00:00+00:00',
        },
      ],
      superseded_by: null,
      created_at: '2026-11-02T09:00:00+00:00',
    }
    const settled: EvidenceRecord = {
      ...proposal,
      superseded_by: confirmation.evidence_id,
    }
    this.state.records = this.state.records
      .map((record) => (record.evidence_id === evidenceId ? settled : record))
      .concat(confirmation)
    const answer: ProposalSettled = {
      proposal: settled,
      confirmation,
      verdict: body.verdict,
      user_id: body.user_id,
    }
    return jsonResponse(200, answer)
  }

  /**
   * The verdict on one rule, and the rule as it stands afterwards.
   *
   * **The refusals are the service's own, in the service's own order.** The
   * route checks its body before the memory is asked, so an empty `user_id`
   * and a reason given with a confirmation are `arguments_invalid` — and the
   * memory's own reasons come after: the second reader, the closed state
   * machine, and the reason a dispute must carry.
   */
  private settleTheRule(path: string, init?: RequestInit): Response {
    const ruleId = decodeURIComponent(path.slice('/guidance/rules/'.length, -'/confirm'.length))
    const body = JSON.parse(init?.body as string) as GuidanceRuleVerdictBody
    this.ruleConfirmations += 1
    if (this.refuseWithSchema) {
      return jsonResponse(422, {
        detail: [
          {
            loc: ['body', 'verdict'],
            msg: "Input should be 'confirmed' or 'disputed'",
            type: 'literal_error',
            input: body.verdict,
          },
        ],
      })
    }
    if (this.refuseWithArguments) {
      return jsonResponse(403, {
        reason: 'arguments_invalid',
        message:
          'a confirmation nobody signs is not a confirmation. Name the person whose word it is.',
      })
    }
    if (body.verdict === 'confirmed' && (body.reason ?? '').trim() !== '') {
      return jsonResponse(403, {
        reason: 'arguments_invalid',
        message:
          'a reason belongs to a dispute, and a confirmed rule carries none: the memory holds ' +
          'no reason on a rule that stands. Dispute the rule with the reason instead.',
      })
    }
    const rule = this.state.guidanceRules.find((entry) => entry.rule_id === ruleId)
    if (rule === undefined) {
      return jsonResponse(403, {
        reason: 'guidance_rule_not_found',
        message: `no rule carries the id ${JSON.stringify(ruleId)}`,
      })
    }
    if (body.verdict === 'disputed' && (body.reason ?? '').trim() === '') {
      return jsonResponse(403, {
        reason: 'guidance_resolution_without_reason',
        message: 'a dispute without a reason is a shrug.',
      })
    }
    if (rule.proposed_by === body.user_id) {
      return jsonResponse(403, {
        reason: 'guidance_confirmer_is_proposer',
        message:
          'the person who proposed a rule cannot be the one who confirms it: one person ' +
          'reading twice is one person reading once with extra steps.',
      })
    }
    if (body.verdict === 'confirmed' && rule.state !== 'candidate') {
      return jsonResponse(403, {
        reason: 'guidance_transition_not_possible',
        message: `a rule in state ${JSON.stringify(rule.state)} cannot be confirmed; only a candidate can`,
      })
    }
    if (body.verdict === 'disputed' && rule.state === 'withdrawn') {
      return jsonResponse(403, {
        reason: 'guidance_transition_not_possible',
        message: 'a withdrawn rule cannot be disputed; propose a new version instead',
      })
    }
    rule.state = body.verdict
    rule.confirmed_by = rule.confirmed_by ?? body.user_id
    rule.confirmed_at = rule.confirmed_at ?? '2026-11-01T09:00:00+00:00'
    if (body.verdict === 'disputed') {
      rule.resolution_reason = body.reason ?? null
    }
    return jsonResponse(200, rule)
  }

  /**
   * The pilot's issues, narrowed by what the panel asked for.
   *
   * **The project is required, the service refuses a listing without one** —
   * an issue is recorded about a project — and the two filters narrow the
   * answer rather than refusing it: an empty answer is a fact about the
   * project, not a failure. A filter outside the closed vocabulary is
   * refused by name, the way the layer refuses it.
   */
  private answerTheIssues(path: string): Response {
    const query = queryOf(path)
    const projectId = query.get('project_id')
    if (projectId === null || projectId.trim() === '') {
      return jsonResponse(422, {
        detail: [{ loc: ['query', 'project_id'], msg: 'String should have at least 1 character' }],
      })
    }
    const status = query.get('status')
    const SEVERITIES = ['blocker', 'serious', 'minor', 'suggestion']
    const STATUSES = ['open', 'confirmed', 'fixed', 'wontfix']
    if (status !== null && status !== '' && !STATUSES.includes(status)) {
      return jsonResponse(403, {
        reason: 'pilot_issue_status_move_refused',
        message: `${JSON.stringify(status)} is not one of the four statuses.`,
      })
    }
    const severity = query.get('severity')
    if (severity !== null && severity !== '' && !SEVERITIES.includes(severity)) {
      return jsonResponse(403, {
        reason: 'pilot_issue_severity_unknown',
        message: `${JSON.stringify(severity)} is not one of the four severities.`,
      })
    }
    const issues = this.state.issues.filter(
      (issue) =>
        issue.project_id === projectId &&
        (status === null || status === '' || issue.status === status) &&
        (severity === null || severity === '' || issue.severity === severity),
    )
    return jsonResponse(200, issues)
  }

  /**
   * The record of one problem the trial met.
   *
   * **The record is about something, and the vocabularies are closed.** The
   * project, the step, the error text and the reporter are required; the
   * severity and the type are checked against the service's closed
   * vocabularies, in the service's own order — the vocabulary before the
   * store — and the answer is the record as it stands: `open`, and dated.
   */
  private recordTheIssue(init?: RequestInit): Response {
    this.issueRecords += 1
    const body = JSON.parse(init?.body as string) as IssueRecordBody
    if (this.refuseIssueRecord) {
      return jsonResponse(403, {
        reason: 'pilot_issue_severity_unknown',
        message:
          'application refused (pilot_issue_severity_unknown): the severity is outside the ' +
          'closed vocabulary, and the record refuses it where the mistake was made.',
      })
    }
    if (body.project_id.trim() === '') {
      return jsonResponse(422, {
        detail: [{ loc: ['body', 'project_id'], msg: 'String should have at least 1 character' }],
      })
    }
    const SEVERITIES = ['blocker', 'serious', 'minor', 'suggestion']
    const CATEGORIES = ['function', 'interface', 'performance', 'model', 'documentation']
    if (!SEVERITIES.includes(body.severity)) {
      return jsonResponse(403, {
        reason: 'pilot_issue_severity_unknown',
        message: `${JSON.stringify(body.severity)} is not one of the four severities.`,
      })
    }
    if (!CATEGORIES.includes(body.category)) {
      return jsonResponse(403, {
        reason: 'pilot_issue_category_unknown',
        message: `${JSON.stringify(body.category)} is not one of the five categories.`,
      })
    }
    const issue: IssueData = {
      issue_id: body.issue_id,
      project_id: body.project_id,
      task_id: body.task_id ?? null,
      version_id: body.version_id ?? null,
      feedback_id: body.feedback_id ?? null,
      step: body.step,
      error_text: body.error_text,
      duration_seconds: body.duration_seconds ?? null,
      retry_count: body.retry_count ?? null,
      severity: body.severity,
      category: body.category,
      reported_by: body.reported_by,
      reported_at: '2026-11-24T09:00:00+00:00',
      status: 'open',
      fix_version: null,
      regression_note: null,
    }
    this.state.issues = [issue, ...this.state.issues]
    return jsonResponse(201, issue)
  }

  /**
   * One issue's walk along its four states.
   *
   * **The states are walked, not set.** `open` is confirmed; `confirmed` is
   * fixed — naming the version that fixed it — or wontfix; a closed issue
   * moves nowhere. The refusals are the layer's, in the layer's own order:
   * the issue, the project it belongs to, the vocabulary, the walk, and the
   * fix version a `fixed` move must name.
   */
  private moveTheIssue(path: string, init?: RequestInit): Response {
    this.issueMoves += 1
    const issueId = decodeURIComponent(path.slice('/issues/'.length, -'/status'.length))
    const body = JSON.parse(init?.body as string) as IssueStatusBody
    if (this.refuseIssueMove) {
      return jsonResponse(403, {
        reason: 'pilot_issue_status_move_refused',
        message:
          'an issue in state open moves to one of (confirmed), not to confirmed. ' +
          'The states are walked, not set.',
      })
    }
    const issue = this.state.issues.find((row) => row.issue_id === issueId)
    if (issue === undefined || issue.project_id !== body.project_id) {
      return jsonResponse(403, {
        reason: 'pilot_issue_not_found',
        message: `the store holds no pilot issue with the id ${JSON.stringify(issueId)}.`,
      })
    }
    const MOVES: Record<string, string[]> = {
      open: ['confirmed'],
      confirmed: ['fixed', 'wontfix'],
      fixed: [],
      wontfix: [],
    }
    const allowed = MOVES[issue.status] ?? []
    if (!allowed.includes(body.status)) {
      return jsonResponse(403, {
        reason: 'pilot_issue_status_move_refused',
        message:
          `an issue in state ${JSON.stringify(issue.status)} moves to one of ` +
          `(${allowed.length === 0 ? 'nothing — the state is closed' : allowed.join(', ')}), ` +
          `not to ${JSON.stringify(body.status)}. The states are walked, not set.`,
      })
    }
    if (body.status === 'fixed' && (body.fix_version ?? '').trim() === '') {
      return jsonResponse(403, {
        reason: 'arguments_invalid',
        message:
          'a fixed issue names the version that fixed it; the fix version was empty. ' +
          'A fix without a version is a claim the next regression cannot check.',
      })
    }
    issue.status = body.status
    if (body.status === 'fixed') {
      issue.fix_version = body.fix_version ?? null
      issue.regression_note = body.regression_note ?? null
    }
    return jsonResponse(200, { issue })
  }

  /**
   * The publication of a confirmed rule to the group.
   *
   * **The refusals are the service's own, in the service's own order.** The
   * route checks its body first, so an empty `user_id` is
   * `arguments_invalid`; the memory's own reasons come after — the
   * second reader, the state the rule stands in, and the sharing that has
   * already happened. The answer is the rule as it now stands: shared with
   * the group, and dated.
   */
  private publishTheRule(path: string, init?: RequestInit): Response {
    this.rulePublications += 1
    const ruleId = decodeURIComponent(path.slice('/guidance/rules/'.length, -'/publish'.length))
    const body = JSON.parse(init?.body as string) as { user_id?: string }
    if ((body.user_id ?? '').trim() === '') {
      return jsonResponse(403, {
        reason: 'arguments_invalid',
        message:
          'a publication nobody signs is not a publication. Name the mentor whose word it is.',
      })
    }
    if (this.refuseRulePublish) {
      return jsonResponse(403, {
        reason: 'guidance_publish_not_confirmed',
        message:
          'the rule is not confirmed, and only a confirmed rule is published to the group. ' +
          'A candidate is unreviewed experience, and a disputed or withdrawn rule is not standing.',
      })
    }
    const rule = this.state.guidanceRules.find((row) => row.rule_id === ruleId)
    if (rule === undefined) {
      return jsonResponse(403, {
        reason: 'guidance_rule_not_found',
        message: `the memory holds no rule with the id ${JSON.stringify(ruleId)}.`,
      })
    }
    if (rule.proposed_by === body.user_id) {
      return jsonResponse(403, {
        reason: 'guidance_publisher_is_proposer',
        message:
          `the rule was proposed by ${rule.proposed_by}, and its proposer` +
          ' cannot be the one who publishes it to the group',
      })
    }
    if (rule.state !== 'confirmed') {
      return jsonResponse(403, {
        reason: 'guidance_publish_not_confirmed',
        message:
          `the rule is ${JSON.stringify(rule.state)}, and only a confirmed rule is published ` +
          'to the group.',
      })
    }
    if (rule.shared_scope === 'group') {
      return jsonResponse(403, {
        reason: 'guidance_transition_not_possible',
        message: 'the rule is already shared with the group, and a publication is not twice.',
      })
    }
    rule.shared_scope = 'group'
    rule.published_by = body.user_id ?? null
    rule.published_at = '2026-11-24T09:00:00+00:00'
    return jsonResponse(200, rule)
  }

  /**
   * The retraction of a rule's sharing, leaving the rule standing.
   *
   * **Retracting a sharing is not withdrawing a rule.** The scope goes back
   * to `private` and the publication's name and moment are cleared; the
   * rule's own state is untouched. A rule that is not shared has no sharing
   * to retract, and the service refuses that by name.
   */
  private retractTheRule(path: string): Response {
    this.ruleRetractions += 1
    const ruleId = decodeURIComponent(path.slice('/guidance/rules/'.length, -'/retract'.length))
    if (this.refuseRuleRetract) {
      return jsonResponse(403, {
        reason: 'guidance_transition_not_possible',
        message: 'the rule is not shared with the group, so there is no sharing to retract',
      })
    }
    const rule = this.state.guidanceRules.find((row) => row.rule_id === ruleId)
    if (rule === undefined) {
      return jsonResponse(403, {
        reason: 'guidance_rule_not_found',
        message: `the memory holds no rule with the id ${JSON.stringify(ruleId)}.`,
      })
    }
    if (rule.shared_scope !== 'group') {
      return jsonResponse(403, {
        reason: 'guidance_transition_not_possible',
        message: 'the rule is not shared with the group, so there is no sharing to retract',
      })
    }
    rule.shared_scope = 'private'
    rule.published_by = null
    rule.published_at = null
    return jsonResponse(200, rule)
  }

  /**
   * One search source's answer, at the question the panel asked.
   *
   * **The question is checked, not assumed.** The route requires at least
   * one character, so an empty term is refused in the service's own
   * vocabulary — the panel should never send one, and a test that wants to
   * know whether it did can look at `searchesRun`. A source's refusal is
   * that source's: the flags are per source, and the other two keep
   * answering.
   */
  private answerTheSearch(path: string, source: 'trajectory' | 'ppt' | 'meeting'): Response {
    this.searchesRun.push(path)
    const query = queryOf(path)
    const term = query.get('q') ?? ''
    if (term.trim() === '') {
      return jsonResponse(422, {
        detail: [{ loc: ['query', 'q'], msg: 'String should have at least 1 character' }],
      })
    }
    if (this.refuseSearch[source]) {
      return jsonResponse(503, {
        reason: 'search_unavailable',
        message: `the ${source} index could not be reached for this query.`,
      })
    }
    const hits =
      source === 'trajectory'
        ? this.state.trajectoryHits
        : source === 'ppt'
          ? this.state.pptHits
          : this.state.meetingHits
    return jsonResponse(200, hits)
  }

  /**
   * One deck ingest, and the count it honestly answers with.
   *
   * **The body names where to read; the fake does not read anything.** The
   * answer is the fixture, counted the way the service counts: objects by
   * kind, and the limitations the reader recorded. A refusal is the gate's
   * own — `source_unreadable` — and it is a refusal, never a zero-count
   * success dressed up as one.
   */
  private ingestTheDeck(): Response {
    this.pptIngests += 1
    if (this.refusePptIngest) {
      return jsonResponse(403, {
        reason: 'source_unreadable',
        message:
          'the deck at the named resource key could not be read as a PowerPoint container. ' +
          'Nothing was indexed.',
      })
    }
    return jsonResponse(201, PPT_INGEST_FIXTURE)
  }

  /**
   * One meeting-text ingest, and the records it honestly answers with.
   *
   * **The refusal is the policy's, not the reader's.** `permission_denied`
   * is what a read the policy does not cover answers with, and the fake
   * keeps that distinct from an empty container — a container with no
   * records is a count, a denied read is a refusal.
   */
  private ingestTheMeeting(): Response {
    this.meetingIngests += 1
    if (this.refuseMeetingIngest) {
      return jsonResponse(403, {
        reason: 'permission_denied',
        message: 'the policy denied reading the meeting container at the named resource key.',
      })
    }
    return jsonResponse(201, MEETING_INGEST_FIXTURE)
  }

  /**
   * The six quality checks over one closed round's manifest.
   *
   * **The refusals are the route's own, in its own vocabulary.** A project
   * nobody holds is `chain_project_not_found`; a dossier that is not there
   * is `artifact_not_found`; an artefact that is not a manifest is
   * `arguments_invalid`. A fake that answered every question with the same
   * green report would let a panel that asked about the wrong round look
   * right.
   */
  private answerTheQuality(path: string): Response {
    this.qualityReads += 1
    const query = queryOf(path)
    const projectId = query.get('project_id')
    const dossierId = query.get('dossier_artifact_id')
    if (projectId === null || projectId === '') {
      return jsonResponse(422, {
        detail: [{ loc: ['query', 'project_id'], msg: 'String should have at least 1 character' }],
      })
    }
    if (dossierId === null || dossierId === '') {
      return jsonResponse(422, {
        detail: [
          { loc: ['query', 'dossier_artifact_id'], msg: 'String should have at least 1 character' },
        ],
      })
    }
    if (this.qualityRefusal !== null) {
      const reason = this.qualityRefusal
      const message =
        reason === 'chain_project_not_found'
          ? `the store holds no paper project with the id ${projectId}.`
          : reason === 'artifact_not_found'
            ? `no artefact carries the id ${dossierId}.`
            : `the artefact ${dossierId} is not a dossier manifest.`
      return jsonResponse(403, { reason, message })
    }
    return jsonResponse(200, this.qualityReport)
  }

  /**
   * The rules the retrieval answers with.
   *
   * **The scope is the route's own filter, and the fake applies it.** A
   * caller that names a scope is answered with the rules that carry it —
   * the service's rule — so a panel that asked for the wrong scope sees the
   * emptiness that wrong scope deserves, not a list meant for another
   * question.
   */
  private answerTheUsableRules(path: string): Response {
    const query = queryOf(path)
    const scope = query.get('scope')
    const rules =
      scope === null || scope === ''
        ? this.state.guidanceUsable
        : this.state.guidanceUsable.filter((rule) => rule.scope === scope)
    return jsonResponse(200, rules)
  }

  /**
   * The chain's issue keys for the project named.
   *
   * **The service refuses a project the chain does not hold**, by name and
   * not with an empty list — so the fake refuses one too, in the service's
   * own vocabulary. A fake that answered every project with the same list
   * would let a panel that asked about the wrong project look right.
   */
  private answerTheIssueKeys(path: string): Response {
    const query = queryOf(path)
    const projectId = query.get('project_id')
    if (projectId !== this.state.issueKeys.project_id) {
      return jsonResponse(403, {
        reason: 'chain_project_not_found',
        message:
          'application refused (chain_project_not_found): the store holds no paper project ' +
          `with the id ${projectId ?? ''}, so the chain holds no issue key for it.`,
      })
    }
    return jsonResponse(200, this.state.issueKeys)
  }

  /**
   * The project's versions among the ones named, and the accepted edges
   * between them.
   *
   * **Only the versions named are answered with**, and only the edges whose
   * two ends were both named — the service's own rule.
   */
  private answerTheGraph(path: string): Response {
    const query = queryOf(path)
    const named = query.getAll('version_id')
    const versionIds = this.state.trajectoryGraph.version_ids.filter((id) => named.includes(id))
    const edges = this.state.trajectoryGraph.edges.filter(
      (edge) => named.includes(edge.parent_version_id) && named.includes(edge.child_version_id),
    )
    return jsonResponse(200, { version_ids: versionIds, edges })
  }

  /**
   * The chain's comments under the issues named, the edits that answered
   * them, and the states of the responses.
   *
   * **The edits are read by the comments, as the service reads them**, so an
   * edit that answers no comment is not among them — unless the flag says
   * the service sent one anyway.
   */
  private answerTheTrajectory(path: string): Response {
    const query = queryOf(path)
    const keys = query.getAll('issue_key')
    const comments = this.state.trajectory.comments.filter((comment) =>
      keys.includes(comment.issue_key),
    )
    const feedbackIds = comments.map((comment) => comment.feedback_id)
    const edits = this.state.trajectory.edits.filter(
      (edit) => edit.feedback_id !== null && feedbackIds.includes(edit.feedback_id),
    )
    if (this.serveLooseEdits) {
      edits.push(...this.state.trajectory.edits.filter((edit) => edit.feedback_id === null))
    }
    const responses = this.state.trajectory.responses.filter((response) =>
      feedbackIds.includes(response.feedback_id),
    )
    return jsonResponse(200, { comments, edits, responses })
  }

  /**
   * One event-stream connection.
   *
   * **A scripted attempt wins; otherwise the stream is held open.** The
   * default is the service's own behaviour for `follow=true` — the events
   * after the cursor, then nothing until something happens — and holding it
   * open means a test that does not care about disconnects sees no
   * reconnects.
   */
  private eventStream(path: string): Response {
    const scripted = this.streamScript[this.streamAttempts]
    this.streamAttempts += 1

    if (scripted?.status !== undefined) {
      return jsonResponse(scripted.status, {
        reason: 'not_implemented',
        message: `the fake event stream refused attempt ${this.streamAttempts}.`,
      })
    }

    let frames: readonly string[]
    let hold: boolean
    if (scripted === undefined) {
      const query = new URLSearchParams(path.split('?')[1] ?? '')
      const after = Number(query.get('after_seq') ?? '0')
      const pending = this.events.filter((event) => event.seq > after)
      frames = pending.length === 0 ? [] : [sseFrame(eventPage(pending))]
      hold = true
    } else {
      frames = scripted.frames ?? []
      hold = scripted.hold === true
    }

    const encoder = new TextEncoder()
    const body = new ReadableStream<Uint8Array>({
      start: (controller) => {
        for (const frame of frames) {
          controller.enqueue(encoder.encode(frame))
        }
        if (hold) {
          this.openStreams.push(controller)
        } else {
          controller.close()
        }
      },
    })
    return new Response(body, {
      status: 200,
      headers: { 'Content-Type': 'text/event-stream' },
    })
  }

  /** Close the most recently held-open stream, the way a dropped service does. */
  closeStream(): boolean {
    const controller = this.openStreams.pop()
    if (controller === undefined) {
      return false
    }
    controller.close()
    return true
  }

  /**
   * Download one skill, as the contract in `skills/download.ts` serves it:
   * the detail document, named by the header, under a format marker.
   */
  private download(path: string): Response {
    this.downloads += 1
    if (this.refuseDownload !== null) return jsonResponse(403, this.refuseDownload)
    const skillId = decodeURIComponent(path.slice('/skills/'.length, -'/download'.length))
    const detail = this.state.skillDetails[skillId]
    if (detail === undefined) {
      return jsonResponse(404, {
        reason: 'skill_not_found',
        message: `the store holds no skill with the id ${JSON.stringify(skillId)} for this organization.`,
      })
    }
    const body: SkillDownload = {
      format: SKILL_DOWNLOAD_FORMAT,
      exported_at: '2026-12-13T12:00:00+00:00',
      skill: detail,
    }
    return jsonResponse(
      200,
      body,
      this.downloadWithoutName
        ? {}
        : {
            'Content-Disposition': `attachment; filename="${detail.display_name}-v${detail.version}.skill.json"`,
          },
    )
  }

  /** Archive one skill: the record stays, and the listing says so. */
  private archive(path: string): Response {
    if (this.refuseArchive !== null) return jsonResponse(403, this.refuseArchive)
    const skillId = decodeURIComponent(path.slice('/skills/'.length, -'/archive'.length))
    const detail = this.state.skillDetails[skillId]
    if (detail === undefined) {
      return jsonResponse(404, {
        reason: 'skill_not_found',
        message: `the store holds no skill with the id ${JSON.stringify(skillId)} for this organization.`,
      })
    }
    const archived: SkillDetail = {
      ...detail,
      status: 'archived',
      archived_at: '2026-12-11T09:00:00+00:00',
    }
    this.state.skillDetails[skillId] = archived
    this.state.skills = this.state.skills.map((skill) =>
      skill.skill_id === skillId ? skillSummary(archived) : skill,
    )
    // The row the version history names moved with it; a re-read draws it.
    const history = this.state.skillVersions[skillId]
    if (history !== undefined) {
      this.state.skillVersions[skillId] = history.map((entry) =>
        entry.skill_id === skillId
          ? { ...entry, status: 'archived', archived_at: archived.archived_at }
          : entry,
      )
    }
    return jsonResponse(200, archived)
  }

  /** Move one skill's round count, in the detail and in the listing alike. */
  private countTheRound(skillId: string | null, delta: number): void {
    if (skillId === null) return
    const detail = this.state.skillDetails[skillId]
    if (detail === undefined) return
    const counted: SkillDetail = {
      ...detail,
      selected_round_count: Math.max(0, detail.selected_round_count + delta),
    }
    this.state.skillDetails[skillId] = counted
    this.state.skills = this.state.skills.map((skill) =>
      skill.skill_id === skillId ? skillSummary(counted) : skill,
    )
  }

  /** Select a skill for the frame's round, replacing what it selected. */
  private selectTheRoundSkill(init?: RequestInit): Response {
    if (this.refuseRoundSkill !== null) return jsonResponse(403, this.refuseRoundSkill)
    const body = JSON.parse(init?.body as string) as RoundSkillBody
    const detail = this.state.skillDetails[body.skill_id]
    if (detail === undefined) {
      return jsonResponse(404, {
        reason: 'skill_not_found',
        message: `the store holds no skill with the id ${JSON.stringify(body.skill_id)} for this organization.`,
      })
    }
    if (detail.status !== 'active') {
      return jsonResponse(403, {
        reason: 'skill_not_active',
        message: `the skill ${JSON.stringify(body.skill_id)} is archived, and an archived skill is not selected.`,
      })
    }
    const round = this.reviewCurrentRound
    if (body.project_id !== round.project_id || body.version_id !== round.version_id) {
      return jsonResponse(404, {
        reason: 'chain_project_not_found',
        message: 'the round is not a version of the project.',
      })
    }
    this.roundSkillWrites += 1
    this.countTheRound(round.skill_id, -1)
    this.countTheRound(body.skill_id, 1)
    this.reviewCurrentRound = { ...round, skill_id: body.skill_id }
    this.reviewRounds = this.reviewRounds.map((listed) =>
      listed.project_id === round.project_id && listed.version_id === round.version_id
        ? { ...listed, skill_id: body.skill_id }
        : listed,
    )
    const selection: RoundSkillSelection = {
      project_id: round.project_id,
      version_id: round.version_id,
      skill_id: body.skill_id,
      organization_id: SKILL_ORGANIZATION_ID,
      selected_by: 'acct_fixture',
      selected_at: '2026-12-11T09:00:00+00:00',
    }
    return jsonResponse(200, selection)
  }

  /** Clear the frame's round's selection. A round that holds none says so. */
  private clearTheRoundSkill(path: string): Response {
    if (this.refuseRoundSkill !== null) return jsonResponse(403, this.refuseRoundSkill)
    const query = queryOf(path)
    const round = this.reviewCurrentRound
    if (
      query.get('project_id') !== round.project_id ||
      query.get('version_id') !== round.version_id
    ) {
      return jsonResponse(404, {
        reason: 'chain_project_not_found',
        message: 'the round is not a version of the project.',
      })
    }
    if (round.skill_id === null) {
      return jsonResponse(404, {
        reason: 'skill_selection_not_found',
        message: 'the round holds no selection of this organization to clear.',
      })
    }
    this.roundSkillClears += 1
    this.countTheRound(round.skill_id, -1)
    this.reviewCurrentRound = { ...round, skill_id: null }
    this.reviewRounds = this.reviewRounds.map((listed) =>
      listed.project_id === round.project_id && listed.version_id === round.version_id
        ? { ...listed, skill_id: null }
        : listed,
    )
    return new Response(null, { status: 204 })
  }

  /** Open a conversation about one paper project. */
  private startTheConversation(init?: RequestInit): Response {
    const body = JSON.parse(init?.body as string) as ConversationStartBody
    if (!this.state.projectCards.some((card) => card.project_id === body.project_id)) {
      return jsonResponse(404, {
        reason: 'chain_project_not_found',
        message: 'the project is not in the store.',
      })
    }
    const conversationId = `conv-${this.conversations.size + 1}`
    this.conversations.set(conversationId, {
      projectId: body.project_id,
      title: body.title ?? null,
      createdAt: '2026-12-11T09:00:00+00:00',
      updatedAt: '2026-12-11T09:00:00+00:00',
      messages: [],
      replyRefusal: null,
    })
    const started: ConversationStarted = {
      conversation_id: conversationId,
      project_id: body.project_id,
      title: body.title ?? null,
      created_at: '2026-12-11T09:00:00+00:00',
    }
    return jsonResponse(201, started)
  }

  /** Record the reader's turn; the prompt names the round's style, if any. */
  private recordTheTurn(path: string, init?: RequestInit): Response {
    const conversationId = decodeURIComponent(
      path.slice('/conversations/'.length, -'/messages'.length),
    )
    const conversation = this.conversations.get(conversationId)
    if (conversation === undefined) {
      return jsonResponse(404, {
        reason: 'conversation_not_found',
        message: `the store holds no conversation with the id ${JSON.stringify(conversationId)}.`,
      })
    }
    const body = JSON.parse(init?.body as string) as ConversationMessageBody
    const seq = conversation.messages.length + 1
    conversation.updatedAt = '2026-12-11T09:01:00+00:00'
    this.conversationSends += 1
    const readerMessage: ConversationMessage = {
      message_id: `${conversationId}-m${seq}`,
      seq,
      role: 'reader',
      kind: 'question',
      text: body.text,
      model_id: body.model_id ?? null,
      created_at: '2026-12-11T09:01:00+00:00',
    }
    conversation.messages.push(readerMessage)
    // **The service's order, in the fake too.** No approval is no reply, and
    // the refusal is the one the service names: the reader's row is kept and
    // the answer reports why nothing was asked.
    const refusal =
      body.approval_id === undefined || body.approval_id === null
        ? 'approval_missing'
        : this.conversationReplyRefusal
    let reply: ConversationMessage | null = null
    if (refusal === null) {
      reply = {
        message_id: `${conversationId}-m${seq + 1}`,
        seq: seq + 1,
        role: 'agent',
        kind: 'answer',
        text: this.conversationReplyText(),
        model_id: body.model_id ?? null,
        created_at: '2026-12-11T09:01:01+00:00',
      }
      conversation.messages.push(reply)
    }
    conversation.replyRefusal = refusal
    const turn: ConversationTurn = {
      conversation_id: conversationId,
      reader_message: readerMessage,
      agent_reply: reply,
      reply_deferred: refusal !== null,
      reply_refusal: refusal,
      agent_prompt: {
        text: this.conversationPrompt(),
        skill_id: this.currentRoundSkill()?.skill_id ?? null,
        skill_display_name: this.currentRoundSkill()?.display_name ?? null,
        skill_version: this.currentRoundSkill()?.version ?? null,
      },
    }
    return jsonResponse(200, turn)
  }

  /** The prompt the send would carry, with the round's style summary in it. */
  private conversationPrompt(): string {
    const skillId = this.reviewCurrentRound.skill_id
    const detail = skillId === null ? undefined : this.state.skillDetails[skillId]
    return detail === undefined
      ? 'The reader asks about the open project.'
      : `The reader asks about the open project. ${detail.prompt_summary.join(' ')}`
  }

  private currentRoundSkill(): SkillDetail | undefined {
    const skillId = this.reviewCurrentRound.skill_id
    return skillId === null ? undefined : this.state.skillDetails[skillId]
  }

  /** The words a permitted reply carries: a synthetic answer, never a model's. */
  private conversationReplyText(): string {
    return 'A suggested revision in the selected style, with its evidence cited.'
  }

  /** Derive the approval a turn's reply is spent against, as the service does. */
  private conversationApprovalUseOf(path: string, init?: RequestInit): Response {
    const conversationId = decodeURIComponent(
      path.slice('/conversations/'.length, -'/approval-use'.length),
    )
    if (!this.conversations.has(conversationId)) {
      return jsonResponse(404, {
        reason: 'conversation_not_found',
        message: `the store holds no conversation with the id ${JSON.stringify(conversationId)}.`,
      })
    }
    const body = JSON.parse(init?.body as string) as ConversationApprovalUseBody
    if (body.model_id === '') {
      return jsonResponse(409, {
        reason: 'conversation_model_not_chosen',
        message: 'an approval covers a request to one model, and this body names none.',
      })
    }
    this.conversationApprovalUses += 1
    this.conversationAskPending = true
    const use: ApprovalUseBody = {
      capability: 'model.request',
      arguments: {
        provider: 'anthropic',
        model: body.model_id,
        path: 'output',
        excerpts: [`${body.prompt ?? this.conversationPrompt()}\n\n${body.text}`],
        purpose: 'transmit',
      },
      root_id: 'root-conversation',
      resource_key: 'output',
      depends_on: [],
    }
    return jsonResponse(200, use)
  }

  /** The conversations the store holds, newest first, as the listing answers. */
  private listTheConversations(): ConversationListed[] {
    return [...this.conversations.entries()]
      .map(([conversationId, conversation]) => ({
        conversation_id: conversationId,
        project_id: conversation.projectId,
        title: conversation.title ?? this.projectTitle(conversation.projectId),
        message_count: conversation.messages.length,
        created_at: conversation.createdAt,
        updated_at: conversation.updatedAt,
      }))
      .sort((left, right) => right.updated_at.localeCompare(left.updated_at))
  }

  /** One conversation with its turns. */
  private readTheConversation(path: string): Response {
    const conversationId = decodeURIComponent(path.slice('/conversations/'.length))
    const conversation = this.conversations.get(conversationId)
    if (conversation === undefined) {
      return jsonResponse(404, {
        reason: 'conversation_not_found',
        message: `the store holds no conversation with the id ${JSON.stringify(conversationId)}.`,
      })
    }
    const read: ConversationRead = {
      conversation_id: conversationId,
      project_id: conversation.projectId,
      title: conversation.title ?? this.projectTitle(conversation.projectId),
      messages: conversation.messages,
      created_at: conversation.createdAt,
      updated_at: conversation.updatedAt,
    }
    return jsonResponse(200, read)
  }

  /** A project's title, as its card gives it. */
  private projectTitle(projectId: string): string | null {
    const card = this.state.projectCards.find((item) => item.project_id === projectId)
    return card?.title ?? card?.subject_pseudonym ?? null
  }

  /**
   * Mint the approval a conversation turn's reply spends.
   *
   * **A conversation's approval has its own id.** The other surfaces' ask
   * answers one fixed id and adds the row to the task's list, because their
   * approval is the task's own record; a conversation's is spent inside the
   * turn's request, so the fake hands back a distinct id and counts the
   * grants rather than drawing a row the Approval panel would show.
   */
  private grantConversationApproval(body: ApprovalBody): ApprovalRequested {
    const approval: Approval = {
      approval_id: `0193f0a1-0000-7000-8000-0000000000${(this.conversationGrants + 17).toString(16).padStart(2, '0')}`,
      task_id: TASK_ID,
      operation_id: '0193f0a1-0000-7000-8000-0000000000c4',
      capability: body.capability,
      resource_key: body.resource_key,
      args_digest: 'e'.repeat(64),
      state: 'granted',
      expires_at: body.expires_at,
      granted_at: '2026-12-11T09:00:30+00:00',
    }
    this.conversationGrants += 1
    this.conversationApprovalIds.add(String(approval.approval_id))
    return {
      operation: {
        task_id: TASK_ID,
        run_id: '0193f0a1-0000-7000-8000-0000000000d2',
        stage_id: '0193f0a1-0000-7000-8000-0000000000d1',
        state: 'awaiting_approval',
        capability: body.capability,
        resource_key: body.resource_key,
        depends_on: body.depends_on ?? [],
        args_digest: approval.args_digest,
      },
      approval,
    }
  }

  requestsTo(path: string): RecordedRequest[] {
    return this.requests.filter((request) => request.url.replace(/^\/api/, '') === path)
  }
}

/**
 * The query parameters of the path the fake was asked for.
 *
 * **The query is part of the question**, so the fake reads it: the route
 * that takes an issue key answers about that issue and no other.
 */
function queryOf(path: string): URLSearchParams {
  const [, query = ''] = path.split('?')
  return new URLSearchParams(query)
}

/** The URL a request was made to. */
export function urlOf(input: RequestInfo | URL): string {
  if (typeof input === 'string') {
    return input
  }
  if (input instanceof URL) {
    return input.href
  }
  return input.url
}

/** The headers of a request, as plain pairs. */
function headersOf(headers: HeadersInit | undefined): Record<string, string> {
  const plain: Record<string, string> = {}
  if (headers === undefined) {
    return plain
  }
  if (headers instanceof Headers) {
    headers.forEach((value, name) => {
      plain[name.toLowerCase()] = value
    })
    return plain
  }
  if (Array.isArray(headers)) {
    for (const [name, value] of headers) {
      plain[name.toLowerCase()] = value
    }
    return plain
  }
  for (const [name, value] of Object.entries(headers)) {
    plain[name.toLowerCase()] = value
  }
  return plain
}

/** A JSON response, as the service would send it. */
function jsonResponse(
  status: number,
  payload: unknown,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  })
}

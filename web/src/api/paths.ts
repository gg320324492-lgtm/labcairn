/**
 * The API paths the workbench uses.
 *
 * One list, so that two things can be checked against it: the drift check
 * compares every path here with a route the service actually declares, and the
 * proxy's mount point is the one place the development server's rewrite is
 * written down.
 *
 * The paths are the service's, not ours. They are written as the service
 * declares them — `/task` and not `/tasks/current`, `/plan` and not
 * `/task/plan` — because a path the service does not serve is a 404 that
 * looks like an empty workspace.
 *
 * **The event stream is among them, and it is a second way to read the
 * same log, not a second source of truth.** The service's stream carries
 * events — facts about what happened — and never commands, so a reconnecting
 * client can ask for what it missed and cannot ask for anything to be done.
 * The workbench's state panel still reads `/task` on every render; the
 * events panel reads the stream and shows the cursor it resumed from, so a
 * reader can tell the two apart: one is the task as it stands, the other is
 * how it got there.
 */

import type { ApplyReviewBody, TaskSelectBody } from './generated'

/** The paths the workbench reads, keyed by what they are for. */
export const API_PATHS = {
  /** What the service is, and where it listens. */
  health: '/health',
  /** The token a client presents, and where the token was written. */
  session: '/session',
  /** The models the service's registry offers, as the picker reads them. */
  models: '/models',
  /** Every task in this workspace's store. */
  tasks: '/tasks',
  /** The task, its runs, its stages, its artefacts and its approvals. */
  task: '/task',
  /** The declared workflow and how far this task has got through it. */
  plan: '/plan',
  /** The runtime stages the store holds. */
  steps: '/steps',
  /** The material this task is bound to. */
  sources: '/sources',
  /** Whether a chart recipe can be read before consent is asked for it. */
  analysisRecipe: '/analysis/recipe',
  /** The artefacts this task has produced. */
  artifacts: '/artifacts',
  /** The task's events, delivered as a server-sent event stream. */
  eventsStream: '/events/stream',
  /** Bind the service to another task in this workspace. */
  taskSelect: '/task/select',
  /** The ledger's records for this task, each saying whose words it is. */
  records: '/records',
  /** One review round's opinions, with their suggestions and verdicts. */
  reviewOpinions: '/review/opinions',
  /** The revision rounds this workspace holds, newest first. */
  reviewRounds: '/review/rounds',
  /** The newest round's material address and whether this round was applied. */
  reviewRoundCurrent: '/review/round',
  /** Whether the workspace authorises a real-model suggestion run. */
  reviewAuthorisation: '/review/authorisation',
  /** One review round's manuscript, in the anchors' own numbering. */
  reviewManuscript: '/review/manuscript',
  /** The deterministic scientific assertions over one manuscript version. */
  reviewAssertions: '/review/assertions',
  /** Run the suggestion loop over one version's pending opinions. */
  reviewSuggest: '/review/suggest',
  /** What a crash left undone in one revision loop's publication, by the loop's receipt. */
  revisionInterrupted: '/revision/interrupted',
  /** The reviewer's verdict on one opinion's suggestion. */
  reviewDecision: '/review/decision',
  /** Apply the stored, approved set and close the round. */
  reviewApply: '/review/apply',
  /** Measure what the apply round would do, before anything is written. */
  reviewPreview: '/review/preview',
  /** The four deliverables of one closed binding, in one export. */
  reviewDeliverables: '/review/deliverables',
  /** The quality checks over one closed round's dossier manifest. */
  reviewQuality: '/review/quality',
  /** Ask the running apply round to stop at its next publication checkpoint. */
  reviewApplyCancel: '/review/apply/cancel',
  /** The signed-in organization's Skills library. */
  skills: '/skills',
  /** One skill, by the id a round selects. */
  skillDetail: '/skills/{skill_id}',
  /** Every version of the style one skill id belongs to, newest first. */
  skillVersions: '/skills/{skill_id}/versions',
  /** Archiving one skill: a change, so the token covers it. */
  skillArchive: '/skills/{skill_id}/archive',
  /** One skill as the portable file the service serves, named by its header. */
  skillDownload: '/skills/{skill_id}/download',
  /** The style one round selects, and the way to clear it. */
  roundSkill: '/review/round/skill',
  /** Every paper project as the home's project list draws it. */
  projectCards: '/projects/cards',
  /** The signed-in organization's workspaces: the home's group headings. */
  workspaces: '/workspaces',

  /** Whether the workspace configures a model a conversation can talk to. */
  agentConfiguration: '/agent/configuration',
  /** The conversations this workspace holds, and where one is opened. */
  conversations: '/conversations',
  /** One conversation, with the turns it holds. */
  conversationDetail: '/conversations/{conversation_id}',
  /** One conversation's turns. */
  conversationMessages: '/conversations/{conversation_id}/messages',
  /** What an approval for one conversation turn's reply would cover. */
  conversationApprovalUse: '/conversations/{conversation_id}/approval-use',
  /** One conversation's reply jobs, newest first. */
  conversationJobs: '/conversations/{conversation_id}/jobs',
  /** One reply job, by id. */
  conversationJob: '/conversations/{conversation_id}/jobs/{job_id}',
  /** Cancel a queued or running reply job. */
  conversationJobCancel: '/conversations/{conversation_id}/jobs/{job_id}/cancel',
  /** Retry a failed or cancelled reply job with a fresh approval. */
  conversationJobRetry: '/conversations/{conversation_id}/jobs/{job_id}/retry',

  /** Where an import will land, and whether the workspace is ready. */
  importContext: '/imports/context',
  /** The workspace's import jobs, newest first. */
  imports: '/imports',
  /** One import job, by id. */
  importJob: '/imports/{import_id}',
} as const

/** One skill, addressed by the id a round selects. */
export function skillDetailPath(skillId: string): string {
  return API_PATHS.skillDetail.replace('{skill_id}', encodeURIComponent(skillId))
}

/** One skill's archive, addressed the same way its detail is. */
export function skillArchivePath(skillId: string): string {
  return API_PATHS.skillArchive.replace('{skill_id}', encodeURIComponent(skillId))
}

/** One skill's download, addressed the same way the detail is. */
export function skillDownloadPath(skillId: string): string {
  return API_PATHS.skillDownload.replace('{skill_id}', encodeURIComponent(skillId))
}

/** The round whose selection is cleared, addressed by its two names. */
export function roundSkillClearPath(projectId: string, versionId: string): string {
  const query = new URLSearchParams({ project_id: projectId, version_id: versionId })
  return `${API_PATHS.roundSkill}?${query.toString()}`
}

/** One conversation, addressed by its id. */
export function conversationDetailPath(conversationId: string): string {
  return API_PATHS.conversationDetail.replace(
    '{conversation_id}',
    encodeURIComponent(conversationId),
  )
}

/** One conversation's turns, addressed by the conversation's id. */
export function conversationMessagesPath(conversationId: string): string {
  return API_PATHS.conversationMessages.replace(
    '{conversation_id}',
    encodeURIComponent(conversationId),
  )
}

/** The approval derivation for one conversation turn, by the thread's id. */
export function conversationApprovalUsePath(conversationId: string): string {
  return API_PATHS.conversationApprovalUse.replace(
    '{conversation_id}',
    encodeURIComponent(conversationId),
  )
}

/** One conversation's reply jobs, by the thread's id. */
export function conversationJobsPath(conversationId: string): string {
  return API_PATHS.conversationJobs.replace('{conversation_id}', encodeURIComponent(conversationId))
}

/** One reply job, by the thread's and the job's ids. */
export function conversationJobPath(conversationId: string, jobId: string): string {
  return API_PATHS.conversationJob
    .replace('{conversation_id}', encodeURIComponent(conversationId))
    .replace('{job_id}', encodeURIComponent(jobId))
}

/** One reply job's cancel route. */
export function conversationJobCancelPath(conversationId: string, jobId: string): string {
  return API_PATHS.conversationJobCancel
    .replace('{conversation_id}', encodeURIComponent(conversationId))
    .replace('{job_id}', encodeURIComponent(jobId))
}

/** One reply job's retry route. */
export function conversationJobRetryPath(conversationId: string, jobId: string): string {
  return API_PATHS.conversationJobRetry
    .replace('{conversation_id}', encodeURIComponent(conversationId))
    .replace('{job_id}', encodeURIComponent(jobId))
}

/** One review round's opinions, addressed by the round's two names. */
export function reviewOpinionsPath(projectId: string, versionId: string): string {
  const query = new URLSearchParams({ project_id: projectId, version_id: versionId })
  return `${API_PATHS.reviewOpinions}?${query.toString()}`
}

/** One review round's manuscript, addressed the same way its opinions are. */
export function reviewManuscriptPath(projectId: string, versionId: string): string {
  const query = new URLSearchParams({ project_id: projectId, version_id: versionId })
  return `${API_PATHS.reviewManuscript}?${query.toString()}`
}

/** One review round's scientific assertions, addressed the same way. */
export function reviewAssertionsPath(projectId: string, versionId: string): string {
  const query = new URLSearchParams({ project_id: projectId, version_id: versionId })
  return `${API_PATHS.reviewAssertions}?${query.toString()}`
}

/**
 * One closed binding's four deliverables, addressed by the dossier that binds
 * them.
 *
 * **The binding is named by its dossier, not remembered.** The apply's answer
 * carries the dossier's id, and the export is asked for by that id — so the
 * four files a panel draws are the four files *that round* bound, and not
 * whichever dossier happens to be the latest.
 */
export function reviewDeliverablesPath(projectId: string, dossierArtifactId: string): string {
  const query = new URLSearchParams({
    project_id: projectId,
    dossier_artifact_id: dossierArtifactId,
  })
  return `${API_PATHS.reviewDeliverables}?${query.toString()}`
}

/**
 * What the apply round is asked for, in the service's own words.
 *
 * The preview and the apply routes take **the same body**, because the
 * preview answers the apply's question about the same round — what these
 * addresses name. The fields are the service's (`ApplyReviewBody`, from the
 * generated types), so the client's spelling and the service's cannot drift:
 * a field renamed on one side fails the compile, not the round.
 */
export type ApplyReviewRequest = ApplyReviewBody

/** One review round's previews and writes, addressed by its two names. */
export function reviewApplyBody(
  projectId: string,
  inputVersionId: string,
  options: {
    readonly sourceRootId: string
    readonly sourceKey: string
    readonly outputLabel: string
    readonly windowEnd: string
  },
): ApplyReviewRequest {
  return {
    project_id: projectId,
    input_version_id: inputVersionId,
    source_root_id: options.sourceRootId,
    source_key: options.sourceKey,
    output_label: options.outputLabel,
    window_end: options.windowEnd,
  }
}

/**
 * The template of an artefact's bytes.
 *
 * The braces are the service's own parameter name, so that the drift check
 * can compare this with the route the service declares without either side
 * being rewritten to suit the other.
 */
export const ARTIFACT_CONTENT_PATH = '/artifacts/{artifact_id}/content'

/**
 * The template of one approval's grant.
 *
 * A change, so it needs the session token — which is why it is a POST and
 * why the client sends the token for it.
 */
export const APPROVAL_GRANT_PATH = '/approvals/{approval_id}/grant'

/**
 * The path of one artefact's bytes.
 *
 * The id is encoded, because a path segment that carries a slash would
 * address a different route — and an id that is not encoded is a path the
 * service reads as something else.
 */
export function artifactContentPath(receiptId: string): string {
  return ARTIFACT_CONTENT_PATH.replace('{artifact_id}', encodeURIComponent(receiptId))
}

/** The path of one approval's grant. */
export function approvalGrantPath(approvalId: string): string {
  return APPROVAL_GRANT_PATH.replace('{approval_id}', encodeURIComponent(approvalId))
}

/**
 * One event-stream request, resuming after *afterSeq*.
 *
 * **The cursor is the whole point.** A client that reconnects without one
 * either repeats events it already has or starts from zero and misses
 * nothing only by luck; the service's page carries `next_after_seq`, and
 * this is where the client says it. `poll_seconds` is the stream's own pace
 * and is left to the service's default when the caller does not say.
 */
export function eventsStreamPath(afterSeq: number, pollSeconds?: number): string {
  const query = [`after_seq=${afterSeq}`, 'follow=true']
  if (pollSeconds !== undefined) {
    query.push(`poll_seconds=${pollSeconds}`)
  }
  return `${API_PATHS.eventsStream}?${query.join('&')}`
}

/**
 * Which task the service should be bound to, and — when the selection was
 * made from a workspace — the workspace row that records it.
 *
 * **The field is omitted when there is no workspace.** An unnamed selection
 * keeps the service's own default rule (a body without `workspace_id`), so a
 * workbench with no workspace open posts exactly the body it always has.
 * The workspace id is the row the caller's current task was read from; it is
 * a label the service resolves from its store, never a path this client
 * composes.
 */
export function taskSelectBody(taskId: string, workspaceId?: string | null): TaskSelectBody {
  if (workspaceId === undefined || workspaceId === null || workspaceId === '') {
    return { task_id: taskId }
  }
  return { task_id: taskId, workspace_id: workspaceId }
}

/**
 * One closed round's quality checks, addressed by its dossier.
 *
 * **The round is named by the dossier the apply answered with**, the same
 * name the deliverables are asked by — so the checks measure the
 * manifest *that round* bound, and not whichever dossier is latest.
 */
export function reviewQualityPath(projectId: string, dossierArtifactId: string): string {
  const query = new URLSearchParams({
    project_id: projectId,
    dossier_artifact_id: dossierArtifactId,
  })
  return `${API_PATHS.reviewQuality}?${query.toString()}`
}

/**
 * The report render.
 *
 * A change, so it needs the session token: the service writes the report's four
 * forms into the task's own output area and records the revision. It is a POST
 * with a body rather than a read of an existing artefact because the plan's own
 * exit test says the **web produces** the same versioned report the CLI produces
 * — not that it displays one the CLI happened to write.
 *
 * The body carries the two claims the caller makes and the service takes no
 * default for either, so `reportRenderBody` is where this page states them.
 * `template_id` is `'default'` because exactly one template exists; asking for
 * another is a refusal that names it rather than a substitution.
 */
export const REPORT_RENDER_PATH = '/report'

/** What the workbench asks the service to render, and from which template. */
export function reportRenderBody(path = 'report', templateId = 'default'): Record<string, string> {
  return { path, template_id: templateId }
}

/**
 * The consent request, and the figure run it authorises.
 *
 * A figure needs **two** writes, not one: an approval that covers the material,
 * the operator, its parameters and the recipe's path (ADR-0012 constraint 7),
 * and the run that spends it. The service exposes both — `POST /approvals` asks
 * and `POST /analysis` runs — and this page calls them in that order. There is
 * deliberately no shortcut on this side either: a page that minted its own
 * consent would be the same bypass as a command that did.
 */
export const APPROVAL_REQUEST_PATH = '/approvals'
export const ANALYSIS_RUN_PATH = '/analysis'

/** The recipe precheck, before the consent question is put. */
export function analysisRecipePath(recipe: string): string {
  return `${API_PATHS.analysisRecipe}?${new URLSearchParams({ path: recipe })}`
}

/** The four fields the approval and the run must agree on, spelled once. */
export interface AnalysisArguments {
  readonly path: string
  readonly operatorId: string
  readonly recipe: string
  readonly parameters: Record<string, unknown>
}

/** The capability's arguments, in the one spelling the digest is taken over. */
interface AnalysisArgumentsBody {
  readonly path: string
  readonly operator_id: string
  readonly recipe: string
  readonly parameters: Record<string, unknown>
}

function analysisArguments(inputs: AnalysisArguments): AnalysisArgumentsBody {
  return {
    path: inputs.path,
    operator_id: inputs.operatorId,
    recipe: inputs.recipe,
    parameters: inputs.parameters,
  }
}

/**
 * What the workbench asks a human to consent to.
 *
 * `resource_key` is the material's key **inside its root**, because that is what
 * a policy rule is matched against and what the approval binds. `expires_at` is
 * passed in rather than read from the clock here, so the test can state the
 * moment and the page can choose its own window.
 */
export function analysisApprovalBody(inputs: {
  readonly rootId: string
  readonly expiresAt: string
  readonly arguments: AnalysisArguments
  /** The material hashes the approval is bound to; the run consumes it with the same. */
  readonly dependsOn?: readonly string[]
}): {
  capability: 'analysis.run'
  arguments: AnalysisArgumentsBody
  root_id: string
  resource_key: string
  depends_on: string[]
  expires_at: string
  stage_name: string
} {
  return {
    capability: 'analysis.run',
    arguments: analysisArguments(inputs.arguments),
    root_id: inputs.rootId,
    resource_key: inputs.arguments.path,
    depends_on: [...(inputs.dependsOn ?? [])],
    expires_at: inputs.expiresAt,
    stage_name: 'analysis',
  }
}

/** What the workbench asks the service to draw, under the approval it was given. */
export function analysisBody(
  inputs: { readonly rootId: string; readonly approvalId: string } & AnalysisArguments,
): {
  root_id: string
  path: string
  operator_id: string
  recipe: string
  parameters: Record<string, unknown>
  approval_id: string
} {
  return {
    root_id: inputs.rootId,
    ...analysisArguments(inputs),
    approval_id: inputs.approvalId,
  }
}

/**
 * How long a suggestion's question stays answerable.
 *
 * The same window the figure's ask carries: a consent that outlives the
 * session that asked it is a consent nobody can be said to have given.
 */
export const REVIEW_SUGGESTION_WINDOW_MINUTES = 10

/**
 * The purpose a suggestion's transmit is granted for.
 *
 * The consent layer's closed vocabulary's own word, and the one the
 * workspace's authorisation record is written with — the ask cannot drift
 * from the grant when both spell it the same word here.
 */
export const SUGGESTION_PURPOSE = 'transmit'

/**
 * The consent request for one opinion's suggestion, and the loop run it
 * authorises.
 *
 * A real suggestion run is **one approval per opinion**, not one for the run:
 * ADR-0006's consent is per request, and a batch of opinions is a batch of
 * requests. The desk therefore asks once per locatable opinion and presents
 * the ids it got back in `POST /review/suggest`'s `approval_ids`, keyed by the
 * opinion's `feedback_id` — the only key the service's loop looks the id up
 * by. There is deliberately no shortcut on this side either: a page that
 * minted its own consent would be the same bypass as a command that did.
 */
/**
 * What the desk asks a human to consent to, for one opinion's suggestion.
 *
 * **The four fields the approval and the request must agree on, spelled once
 * here.** The capability is the tree's only NETWORK capability
 * (`model.request`), the resource is the version's material addressed by its
 * key inside its root, and the arguments are the request the loop would send:
 * the provider, the model, the material's key and the desensitised excerpt
 * the person is consenting to send. The digest the service computes over
 * exactly these bytes is what makes the answer bind this request and not a
 * later one that happens to look alike.
 *
 * `purpose` is the consent layer's closed vocabulary's own word — the one the
 * workspace's authorisation record is written with — and it is passed in
 * rather than guessed here, so the ask cannot drift from the grant.
 */
export function suggestionApprovalBody(inputs: {
  readonly rootId: string
  readonly resourceKey: string
  readonly expiresAt: string
  readonly provider: string
  readonly model: string
  readonly excerpts: readonly string[]
  readonly purpose?: string
}): {
  capability: 'model.request'
  arguments: {
    provider: string
    model: string
    path: string
    excerpts: string[]
    purpose: string
  }
  root_id: string
  resource_key: string
  depends_on: string[]
  expires_at: string
  stage_name: string
} {
  return {
    capability: 'model.request',
    arguments: {
      provider: inputs.provider,
      model: inputs.model,
      path: inputs.resourceKey,
      excerpts: [...inputs.excerpts],
      purpose: inputs.purpose ?? 'transmit',
    },
    root_id: inputs.rootId,
    resource_key: inputs.resourceKey,
    depends_on: [],
    expires_at: inputs.expiresAt,
    stage_name: 'suggest',
  }
}

/**
 * What a crash left undone in one revision loop's publication.
 *
 * **The loop is named by its receipt.** The route refuses a read without one —
 * an interrupted publication belongs to the loop that opened it, and a loop is
 * addressed by its import receipt, so a read without the receipt is a read of
 * nothing. The receipt is the one required query parameter; the read is a
 * read, so it carries no token.
 */
export function revisionInterruptedPath(receiptId: string): string {
  return `${API_PATHS.revisionInterrupted}?${new URLSearchParams({
    receipt_id: receiptId,
  }).toString()}`
}

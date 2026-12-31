/**
 * The Skills library's routes, on the generated types and the session's two
 * credentials.
 *
 * **The organization is never an argument.** The service reads it from the
 * signed-in session, so the client asks for `/skills` and the answer is that
 * organization's. Asking for another organization's skill by id is answered
 * as a skill that is not there (`skill_not_found`) — the same answer a
 * nonexistent id gets — because the service's read is scoped to the session.
 *
 * **Why these requests do not go through the workbench's own client.** The
 * Skills routes act for a signed-in person wherever they are called, so they
 * carry the person's session — an `HttpOnly` cookie the page cannot read and
 * therefore cannot put in a header — and a change presents the service token
 * as well. The account client already sends exactly those two credentials, so
 * this module hands it the request and reads the answer itself: the API's
 * refusals are
 * `{reason, message}` and the account service's are `{reason, detail}`, and
 * a caller here branches on the reason and quotes the sentence whichever
 * field it arrived in.
 */

import { announceSessionExpired, SESSION_REASONS, signedInFetch } from '../accounts/client'
import { ApiFailure, ApiRefusal } from '../api/client'
import { TEXT } from '../app/strings'
import type { ModelChoice } from '../models/contract'
import type {
  AgentConfiguration,
  ApprovalRequested,
  ApprovalUseBody,
  ConversationApprovalUseBody,
  ConversationJob,
  ConversationJobList,
  ConversationListed,
  ConversationMessageBody,
  ConversationRead,
  ConversationRetryBody,
  ConversationStarted,
  ConversationStartBody,
  ConversationTurn,
  PaperProjectListed,
  ProjectCard,
  RoundSkillBody,
  RoundSkillSelection,
  SkillDetail,
  SkillSummary,
  SkillVersionEntry,
} from '../api/generated'
import {
  API_PATHS,
  APPROVAL_REQUEST_PATH,
  approvalGrantPath,
  conversationApprovalUsePath,
  conversationDetailPath,
  conversationJobCancelPath,
  conversationJobPath,
  conversationJobRetryPath,
  conversationJobsPath,
  conversationMessagesPath,
  roundSkillClearPath,
  skillArchivePath,
  skillDetailPath,
  skillDownloadPath,
} from '../api/paths'
import { saveSkillDownload, skillDownloadFileName } from './download'

/**
 * One of the organization's workspaces, as the home's workspace groups draw
 * it.
 *
 * **This is the backend contract the frontend card names and does not add.**
 * Design §4.2 (`docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`,
 * owner-decided 2026-12-14) settles `GET /workspaces` as the organization's
 * workspaces, each `{workspace_id, title, created_at, project_count}`. The
 * home reads only `workspace_id` and `title`: the id groups the cards and the
 * title is the heading. `created_at` and `project_count` are named here so
 * the shape matches the contract the backend card implements, and so this
 * file does not silently diverge from it. The generated type
 * (`web/src/api/generated.ts`) is what the backend card regenerates once the
 * route exists; this local type is the same shape until then.
 */
export interface WorkspaceListed {
  readonly workspace_id: string
  readonly title: string
  readonly created_at: string
  readonly project_count: number
  /**
   * The task this workspace's revision work is bound to, or `null`.
   *
   * **Design §4.4 names it; no route serves it yet.** The selection moves
   * from the organization's file to the workspace row
   * (`current_task_id`, nullable), and the revision frame binds through it:
   * a project entered from workspace B selects B's task, so the frame reads
   * B's material. The backend card has not moved the selection, so the
   * field is optional here and an answer without it leaves the frame as it
   * is. A fixture in the web tests supplies it until the route does.
   */
  readonly current_task_id?: string | null
}

/** The workspace a home should open when the reader has not chosen one. */
export function firstWorkspaceId(workspaces: readonly WorkspaceListed[]): string | null {
  return workspaces[0]?.workspace_id ?? null
}

/**
 * The workspace a home opens: the one the address names when the list holds
 * it, and the organization's default when it does not.
 *
 * **A stale address is not an empty home.** The id in the hash can name a
 * workspace another organization holds, one that was never created, or one
 * this reader can no longer see. Reading the scoped routes through it would
 * answer with a refusal or an empty list — a page that looks like an empty
 * organization rather than a stale bookmark. The screens resolve the id
 * against the list first, so the stale address lands where a stale screen
 * hash already lands: the default.
 */
export function resolveWorkspaceId(
  workspaces: readonly WorkspaceListed[],
  named: string | null,
): string | null {
  if (named !== null && workspaces.some((workspace) => workspace.workspace_id === named)) {
    return named
  }
  return firstWorkspaceId(workspaces)
}

/** The task a workspace names as current, or `null` when it names none. */
export function currentTaskOf(
  workspaces: readonly WorkspaceListed[],
  workspaceId: string | null,
): string | null {
  if (workspaceId === null) return null
  return (
    workspaces.find((workspace) => workspace.workspace_id === workspaceId)?.current_task_id ?? null
  )
}

/** What a refusal body can carry: the API's field and the account service's. */
interface RefusalShape {
  readonly reason?: unknown
  readonly message?: unknown
  readonly detail?: unknown
}

/** The sentence a refusal carried, whichever field it arrived in. */
function sentence(refusal: RefusalShape): string {
  if (typeof refusal.message === 'string') return refusal.message
  if (typeof refusal.detail === 'string') return refusal.detail
  return ''
}

/**
 * The reasons that mean nobody is signed in for this request.
 *
 * The account client's own set says a session is *over*; `session_missing`
 * says there was none to begin with. A surface that reads the library draws
 * the signed-out hint for either, because in both cases the library belongs
 * to an organization this page cannot name.
 */
export const SESSION_REFUSALS: ReadonlySet<string> = new Set([
  ...SESSION_REASONS,
  'session_missing',
])

/**
 * One answer, settled as the API's own: a refusal or a failure is thrown, a
 * success is handed back for the caller to read.
 */
async function answered(response: Response): Promise<Response> {
  if (response.status === 401) {
    const refusal = (await response.json().catch(() => ({}))) as RefusalShape
    const reason = typeof refusal.reason === 'string' ? refusal.reason : 'session_invalid'
    // A refused session is an event: the gate opens over the page, exactly as
    // it does for the account surfaces.
    announceSessionExpired(reason)
    throw new ApiRefusal({ reason, message: sentence(refusal) })
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as RefusalShape | null
    if (body !== null && typeof body.reason === 'string') {
      throw new ApiRefusal({ reason: body.reason, message: sentence(body) })
    }
    throw new ApiFailure(
      response.status,
      response.status === 500
        ? TEXT.frame.serviceFailed(response.status)
        : `the service answered ${response.status} and named no reason`,
      body,
    )
  }
  return response
}

/** One answer, read as the API's own: a refusal, a failure, or the body. */
async function read<T>(response: Response): Promise<T> {
  const settled = await answered(response)
  if (settled.status === 204) return undefined as T
  return (await settled.json()) as T
}

/**
 * The conversations this workspace holds, newest first.
 *
 * **The list carries no turn's words.** It names each thread by its id and
 * project, its title, its turn count and its two times; the words are the
 * detail read's, one conversation at a time.
 */
export async function listConversations(): Promise<ConversationListed[]> {
  return read<ConversationListed[]>(await signedInFetch('GET', API_PATHS.conversations))
}

/** One conversation with the turns it holds. */
export async function readConversation(conversationId: string): Promise<ConversationRead> {
  return read<ConversationRead>(await signedInFetch('GET', conversationDetailPath(conversationId)))
}

/**
 * Every skill the signed-in organization holds, newest version of each.
 *
 * The page asks for archived rows too, so a retired style stays reachable
 * in the sidebar and its detail sheet. The service omits them unless the
 * query names them.
 */
export async function listSkills(
  options: { readonly includeArchived?: boolean } = {},
): Promise<SkillSummary[]> {
  const path =
    options.includeArchived === true
      ? API_PATHS.skills + '?include_archived=true'
      : API_PATHS.skills
  return read<SkillSummary[]>(await signedInFetch('GET', path))
}

/** One skill in full, or a `skill_not_found` refusal for an id this
 * organization does not hold. */
export async function readSkill(skillId: string): Promise<SkillDetail> {
  return read<SkillDetail>(await signedInFetch('GET', skillDetailPath(skillId)))
}

/**
 * One version of one skill's name, as a history entry draws it.
 *
 * **The service serves this contract.** `GET /skills/{skill_id}/versions`
 * answers every version of the name the id belongs to, newest first, with:
 *
 * - `skill_id` — the version's own id, the id a round selects;
 * - `version` — 1, 2, ... (immutable per name);
 * - `status` — `draft`, `active` or `archived`;
 * - `summary` — the operator's note recorded with the version, or `null`
 *   when none was recorded;
 * - `distilled_by_role` — the role label of the account that distilled it
 *   (`owner`/`member`), or `null` when the service cannot name one. **A
 *   person's name is never drawn here**: the version history shows a role,
 *   not who held it;
 * - `created_at`, `archived_at` — the timestamps the detail already carries.
 *
 * The type is the generated one, so the client cannot drift from the
 * response model.
 */

/** One skill's version history, newest first. */
export async function listSkillVersions(skillId: string): Promise<SkillVersionEntry[]> {
  const path = API_PATHS.skillVersions.replace('{skill_id}', encodeURIComponent(skillId))
  return read<SkillVersionEntry[]>(await signedInFetch('GET', path))
}

/**
 * Download one server-provided skill.
 *
 * The route is the service's declared one (`download.ts` documents the
 * answer). The bytes are handed to the browser untouched and land under the
 * service's own name, because a file renamed by the page is a file the
 * service cannot be held to. A refusal is thrown as the API's own, so the
 * sheet quotes the service's sentence.
 */
export async function downloadSkill(skill: SkillDetail): Promise<void> {
  const settled = await answered(await signedInFetch('GET', skillDownloadPath(skill.skill_id)))
  saveSkillDownload(
    await settled.blob(),
    skillDownloadFileName(settled.headers.get('Content-Disposition'), skill),
  )
}

/** Archive one skill; the answer is the skill as it now stands. */
export async function archiveSkill(skillId: string): Promise<SkillDetail> {
  return read<SkillDetail>(await signedInFetch('POST', skillArchivePath(skillId)))
}

/** Select one skill for one round, replacing whatever that round selected. */
export async function selectRoundSkill(body: RoundSkillBody): Promise<RoundSkillSelection> {
  return read<RoundSkillSelection>(await signedInFetch('PUT', API_PATHS.roundSkill, body))
}

/** Clear one round's selection. The answer carries no body. */
export async function clearRoundSkill(projectId: string, versionId: string): Promise<void> {
  return read<void>(await signedInFetch('DELETE', roundSkillClearPath(projectId, versionId)))
}

/** Every paper project as the home's project list draws it. */
export async function listProjectCards(): Promise<ProjectCard[]> {
  return read<ProjectCard[]>(await signedInFetch('GET', API_PATHS.projectCards))
}

/**
 * The signed-in organization's workspaces, as the home's workspace groups
 * need them: each one's id and title.
 *
 * **The route is served, and it is organization-scoped by the store.** Design
 * §4.2 (`docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`)
 * settles `GET /workspaces` as `workspace_id`, `title`, `created_at` and a
 * project count; the backend card serves it as `API_PATHS.workspaces`. The
 * home still treats a refusal as *no workspace list* and groups by the
 * cards' own `workspace_id`, so a store whose read fails draws the same page
 * it drew before the route existed. The title falls back to the id.
 */
export async function listWorkspaces(): Promise<WorkspaceListed[]> {
  return read<WorkspaceListed[]>(await signedInFetch('GET', API_PATHS.workspaces))
}

/**
 * The per-workspace reads the home's open workspace and the revision frame
 * bind through (design §4.2, §4.4).
 *
 * **These are the backend card's routes, and they are served.** The sibling
 * card landed `GET /workspaces/{id}/projects/cards`, `/projects` and
 * `/conversations`, answering exactly what the unscoped reads answer,
 * narrowed to one workspace (design §4.2). The frontend asks for them where
 * the design says the home reads one workspace, and still falls back to the
 * unscoped read when the route refuses, so a service that serves no scoped
 * read draws the page it drew before them.
 */
async function workspaceRead<T>(
  workspaceId: string,
  tail: string,
  fallback: () => Promise<T>,
): Promise<T> {
  try {
    return await read<T>(
      await signedInFetch('GET', `/workspaces/${encodeURIComponent(workspaceId)}/${tail}`),
    )
  } catch {
    return fallback()
  }
}

/** The cards a scoped read answered, and whether they are that workspace's alone. */
export interface ProjectCardsRead {
  readonly papers: readonly ProjectCard[]
  readonly scoped: boolean
}

/**
 * One workspace's project cards, and whether the scoped route answered.
 *
 * **The flag is what tells the home its card list is one workspace's.** A
 * scoped answer holds only that workspace's cards, while the fallback is the
 * store-wide listing; grouping either one against every listed workspace
 * would draw the other workspaces' groups empty.
 */
export async function readWorkspaceProjectCards(workspaceId: string): Promise<ProjectCardsRead> {
  try {
    const papers = await read<ProjectCard[]>(
      await signedInFetch('GET', `/workspaces/${encodeURIComponent(workspaceId)}/projects/cards`),
    )
    return { papers, scoped: true }
  } catch {
    return { papers: await listProjectCards(), scoped: false }
  }
}

/** One workspace's project cards, oldest first, the home's own shape. */
export async function listWorkspaceProjectCards(workspaceId: string): Promise<ProjectCard[]> {
  return [...(await readWorkspaceProjectCards(workspaceId)).papers]
}

/** One workspace's project addresses, oldest first. The home draws cards,
 * and reads this one only when a surface needs the bare addresses. */
export async function listWorkspaceProjects(workspaceId: string): Promise<PaperProjectListed[]> {
  return workspaceRead(workspaceId, 'projects', async () =>
    read<PaperProjectListed[]>(await signedInFetch('GET', '/projects')),
  )
}

/** One workspace's conversations, newest first. */
export async function listWorkspaceConversations(
  workspaceId: string,
): Promise<ConversationListed[]> {
  return workspaceRead(workspaceId, 'conversations', listConversations)
}

/** Whether the workspace configures a model a conversation can talk to. */
export async function readAgentConfiguration(): Promise<AgentConfiguration> {
  return read<AgentConfiguration>(await signedInFetch('GET', API_PATHS.agentConfiguration))
}

/**
 * Open a conversation about one paper project, with the model the reader
 * chose.
 *
 * `model_id` names the model the registry gave the reader; the service
 * ignores it until the backend card makes it honour the choice.
 */
export async function startConversation(
  body: ConversationStartBody & ModelChoice,
): Promise<ConversationStarted> {
  return read<ConversationStarted>(await signedInFetch('POST', API_PATHS.conversations, body))
}

/**
 * Record the reader's turn, with the model they chose.
 *
 * **The answer carries the agent's turn, or a refusal.** A turn the gates
 * permitted comes back with `agent_reply` and `reply_deferred` false; one they
 * did not comes back with `agent_reply` null and `reply_refusal` naming the
 * reason, and the reader's row is kept either way.
 */
export async function sendConversationMessage(
  conversationId: string,
  body: ConversationMessageBody & ModelChoice,
): Promise<ConversationTurn> {
  return read<ConversationTurn>(
    await signedInFetch('POST', conversationMessagesPath(conversationId), body),
  )
}

/** The reply jobs one conversation holds, newest first. */
export async function listConversationJobs(conversationId: string): Promise<ConversationJobList> {
  return read<ConversationJobList>(await signedInFetch('GET', conversationJobsPath(conversationId)))
}

/** One reply job, with its elapsed time computed at read. */
export async function readConversationJob(
  conversationId: string,
  jobId: string,
): Promise<ConversationJob> {
  return read<ConversationJob>(
    await signedInFetch('GET', conversationJobPath(conversationId, jobId)),
  )
}

/** Cancel a queued or running reply job. */
export async function cancelConversationJob(
  conversationId: string,
  jobId: string,
): Promise<ConversationJob> {
  return read<ConversationJob>(
    await signedInFetch('POST', conversationJobCancelPath(conversationId, jobId)),
  )
}

/** Retry a failed or cancelled reply job with a fresh approval. */
export async function retryConversationJob(
  conversationId: string,
  jobId: string,
  body: ConversationRetryBody,
): Promise<ConversationJob> {
  return read<ConversationJob>(
    await signedInFetch('POST', conversationJobRetryPath(conversationId, jobId), body),
  )
}

/**
 * What an approval for one turn's reply covers.
 *
 * **The derivation is the service's, not this page's.** The reply path derives
 * an approval's four fields from the prompt it composed, the registry entry and
 * the reader's words; a page that spelled those itself would be a second
 * derivation, and the digest the reply spends would not cover the bytes it
 * sent. **The prompt is not sent**, for the same reason: it depends on the
 * project's newest round and the requesting organization's skill, so the
 * service composes the one the send will send.
 */
export async function conversationApprovalUse(
  conversationId: string,
  body: ConversationApprovalUseBody,
): Promise<ApprovalUseBody> {
  return read<ApprovalUseBody>(
    await signedInFetch('POST', conversationApprovalUsePath(conversationId), body),
  )
}

/**
 * Ask for consent for one turn's reply, and take the operator's grant.
 *
 * **No approval is minted here.** The ask is the service's own `POST
 * /approvals`, carrying the derivation `conversationApprovalUse` answered, and
 * the grant is `POST /approvals/{id}/grant` — the same pair the figure and the
 * suggestion desk walk. **The ask names no stage**: a conversation turn is not
 * a step of the revision round, and the service's own `approval` default is
 * the row it writes. The approval lapses on the session's own window, the
 * way a suggestion's does: a consent that outlives the question is one nobody
 * can be said to have given.
 *
 * **A gate that refuses is the turn's refusal, not the page's error.** A
 * workspace with no grant for this transmit refuses `POST /approvals` by its
 * reason; that error is handed back untouched, so the composer can say the
 * reader's question was kept and why no reply comes.
 */
export async function authorizeConversationReply(
  conversationId: string,
  body: ConversationApprovalUseBody,
  expiresAt: string,
): Promise<string> {
  const use = await conversationApprovalUse(conversationId, body)
  const requested = await read<ApprovalRequested>(
    await signedInFetch('POST', APPROVAL_REQUEST_PATH, {
      capability: use.capability,
      arguments: use.arguments ?? {},
      root_id: use.root_id,
      resource_key: use.resource_key,
      depends_on: use.depends_on ?? [],
      expires_at: expiresAt,
    }),
  )
  const approvalId = requested.approval.approval_id
  await answered(await signedInFetch('POST', approvalGrantPath(String(approvalId))))
  return String(approvalId)
}

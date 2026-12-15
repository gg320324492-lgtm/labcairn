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
 * workbench client presents the service token and *no cookie*, on purpose:
 * the workbench's reads are the local workspace's own. The Skills routes are
 * the first ones that act for a signed-in person, so they carry the person's
 * session — an `HttpOnly` cookie the page cannot read and therefore cannot
 * put in a header — and a change presents the service token as well. The
 * account client already sends exactly those two credentials, so this module
 * hands it the request and reads the answer itself: the API's refusals are
 * `{reason, message}` and the account service's are `{reason, detail}`, and
 * a caller here branches on the reason and quotes the sentence whichever
 * field it arrived in.
 */

import { announceSessionExpired, SESSION_REASONS, signedInFetch } from '../accounts/client'
import { ApiFailure, ApiRefusal } from '../api/client'
import type { ModelChoice } from '../models/contract'
import type {
  AgentConfiguration,
  ApprovalRequested,
  ApprovalUseBody,
  ConversationApprovalUseBody,
  ConversationListed,
  ConversationMessageBody,
  ConversationRead,
  ConversationStarted,
  ConversationStartBody,
  ConversationTurn,
  PaperProjectListed,
  ProjectCard,
  RoundSkillBody,
  RoundSkillSelection,
  SkillDetail,
  SkillSummary,
} from '../api/generated'
import {
  API_PATHS,
  APPROVAL_REQUEST_PATH,
  approvalGrantPath,
  conversationApprovalUsePath,
  conversationDetailPath,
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
      `the service answered ${response.status} and named no reason`,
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

/** Every skill the signed-in organization holds, newest version of each. */
export async function listSkills(): Promise<SkillSummary[]> {
  return read<SkillSummary[]>(await signedInFetch('GET', API_PATHS.skills))
}

/** One skill in full, or a `skill_not_found` refusal for an id this
 * organization does not hold. */
export async function readSkill(skillId: string): Promise<SkillDetail> {
  return read<SkillDetail>(await signedInFetch('GET', skillDetailPath(skillId)))
}

/**
 * One version of one skill's name, as a history entry draws it.
 *
 * **This names the backend contract the frontend card does not add.** The
 * design lists the newest version of each name (`GET /skills`) and makes an
 * older version reachable by id; the history needs the *chain*, so the sheet
 * reads `GET /skills/{skill_id}/versions`. The service is expected to answer
 * every version of the name the id belongs to, newest first, with:
 *
 * - `skill_id` — the version's own id, the id a round selects;
 * - `version` — 1, 2, ... (immutable per name);
 * - `status` — `draft`, `active` or `archived`;
 * - `summary` — the curator's note recorded with the version, or `null`
 *   when none was recorded (expected; the row holds no note column yet);
 * - `distilled_by_role` — the role label of the account that distilled it
 *   (`owner`/`member`), or `null` when the service cannot name one. **A
 *   person's name is never drawn here**: the version history shows a role,
 *   not who held it;
 * - `created_at`, `archived_at` — the timestamps the detail already carries.
 *
 * Until the route is served, the read fails and the sheet draws the current
 * version from the detail it already has (`kind: 'idle'` in the provider).
 * The generated type is regenerated by the backend card that serves it; this
 * local type is the same shape until then.
 */
export interface SkillVersionListed {
  readonly skill_id: string
  readonly version: number
  readonly status: string
  readonly summary: string | null
  readonly distilled_by_role: string | null
  readonly created_at: string
  readonly archived_at: string | null
}

/**
 * The version-history route, declared here rather than in `api/paths.ts`.
 *
 * `API_PATHS` is *the routes the service declares*, and a witness
 * (`src/api/paths.test.ts`) holds it to the service's own route decorators.
 * This route is the frontend card's contract and is not served yet, so it is
 * named here, next to the type it answers with, and it moves into
 * `API_PATHS` in the commit that serves it.
 */
const SKILL_VERSIONS_PATH = '/skills/{skill_id}/versions'

/** One skill's version history, newest first. */
export async function listSkillVersions(skillId: string): Promise<SkillVersionListed[]> {
  const path = SKILL_VERSIONS_PATH.replace('{skill_id}', encodeURIComponent(skillId))
  return read<SkillVersionListed[]>(await signedInFetch('GET', path))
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
 * **These are the backend card's routes, and they are not on this branch's
 * `main` yet.** The contract is settled — `GET /workspaces/{id}/projects/cards`,
 * `/projects` and `/conversations` answer exactly what the unscoped reads
 * answer, narrowed to one workspace — and the sibling card serves it. The
 * frontend asks for them where the design says the home reads one workspace,
 * and falls back to the unscoped read when the route refuses, so a store
 * whose service does not serve them draws the page it drew before.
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

/** One workspace's project cards, oldest first, the home's own shape. */
export async function listWorkspaceProjectCards(workspaceId: string): Promise<ProjectCard[]> {
  return workspaceRead(workspaceId, 'projects/cards', listProjectCards)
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

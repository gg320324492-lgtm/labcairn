/**
 * The home's rail: what sits around the styles group.
 *
 * **The approved prototype's sidebar, with the Skills group in the middle of
 * it.** The brand, the new-project button, the projects, the conversations
 * and the two entries at the foot are the prototype's own; the styles group
 * between them is `SkillsSidebar`, the library's, and draws its own three
 * states. The owner asked on 2026-12-11 for the rail to be the prototype's,
 * so the group sits where the prototype puts it rather than at the top of a
 * rail that held nothing else.
 *
 * **Everything drawn here is the service's answer.** The projects are the
 * paper projects `GET /projects/cards` names — the same read the composer's
 * project line uses — and the row of the frame's current round is the one
 * marked. The conversations are the open workspace's, read through
 * `GET /workspaces/{id}/conversations` when the service serves it and
 * through `GET /conversations` when it does not, then narrowed to the
 * frame's current project, because a conversation belongs to one project;
 * pressing one opens it in the composer, which reads its turns.
 *
 * **The workspaces are rows, and the projects are links.** The workspace
 * group is design §5.1's: each workspace is a row with its title and the
 * number of projects it holds, the open one carrying `aria-current`;
 * selecting one re-reads the home through that workspace's conversations
 * and, when the service serves the scoped route, its cards. The project
 * rows are links now that there is a way into a project: pressing one opens
 * that project's newest round in the revision frame, through the frame's
 * own `onEnterProject`, which also binds the frame to the workspace's
 * current task (§4.4). A row whose project has no round opens the import
 * screen, exactly as the card's way in does.
 *
 * **What the entry at the foot does is the frame's.** The new-project
 * button goes to the import screen, where a manuscript becomes a project;
 * the settings entry opens the frame's settings, exactly as the top bar's
 * own controls do.
 */

import { useEffect, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import type { ConversationListed, ProjectCard } from '../api/generated'
import {
  currentTaskOf,
  resolveWorkspaceId,
  listConversations,
  listWorkspaceConversations,
} from '../skills/api'
import { SkillsSidebar } from '../skills/SkillsSidebar'
import { useSkills } from '../skills/SkillsContext'
import { cx } from './classNames'
import { projectCardTitle } from './projectCardTitle'
import { screenHash } from './router'
import { TEXT } from './strings'

interface HomeRailProps {
  /** The conversation the composer has open, by id; its row is the marked one. */
  readonly openedConversation: string | null
  /** Changes whenever a conversation is opened or started, so the list is read again. */
  readonly refresh: number
  /** The workspace the home has open, or `null` for the first one listed. */
  readonly workspaceId: string | null
  readonly onSelectWorkspace: (workspaceId: string) => void
  /**
   * Enter a project in the revision frame, bound to the task its workspace
   * names as current (or `null` when it names none).
   */
  readonly onEnterProject: (card: ProjectCard, currentTask: string | null) => void
  readonly onOpenConversation: (conversationId: string) => void
  readonly onNewProject: () => void
  readonly onOpenSettings: () => void
  /** Whether the rail draws its own settings foot; the revision top bar has its own. */
  readonly showSettings?: boolean
}

export function HomeRail({
  openedConversation,
  refresh,
  workspaceId,
  onSelectWorkspace,
  onEnterProject,
  onOpenConversation,
  onNewProject,
  onOpenSettings,
  showSettings = true,
}: HomeRailProps): JSX.Element {
  const { signedIn, papers, workspaces, round } = useSkills()
  const [conversations, setConversations] = useState<readonly ConversationListed[]>([])
  const projectId = round?.projectId ?? null
  const workspaceList = workspaces.kind === 'ready' ? workspaces.workspaces : []
  const openWorkspace = resolveWorkspaceId(workspaceList, workspaceId)

  // The open workspace's conversations, read through the scoped route when
  // the service serves it and through the store-wide one when it does not.
  // A read that fails leaves the rail as it was — an empty list — because
  // the frame's own notice carries failures.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    const read =
      openWorkspace === null ? listConversations() : listWorkspaceConversations(openWorkspace)
    read
      .then((answer) => {
        if (live) setConversations(answer)
      })
      .catch(() => {
        if (live) setConversations([])
      })
    return () => {
      live = false
    }
  }, [signedIn, refresh, openWorkspace])

  const projects = papers.kind === 'ready' ? papers.papers : []
  // A conversation is named by a read that needs a session, so a rail whose
  // session has ended lists none — not the ones it read before it ended.
  const mine =
    !signedIn || projectId === null
      ? []
      : conversations.filter((conversation) => conversation.project_id === projectId)

  return (
    <div className="home-rail">
      <div className="home-rail__head">
        <div className="home-rail__brand">
          <span className="home-rail__mark" />
          <b>LabCairn</b>
          <span>{TEXT.home.workspace}</span>
        </div>
        <button type="button" className="home-rail__new" onClick={onNewProject}>
          <Icon name="plus" />
          {TEXT.home.newProject}
        </button>
      </div>

      <div className="home-rail__scroll">
        {workspaceList.length === 0 ? null : (
          <section>
            <h2 className="home-rail__title">{TEXT.home.workspace}</h2>
            <ul className="home-rail__nav">
              {workspaceList.map((workspace) => {
                const active = workspace.workspace_id === openWorkspace
                return (
                  <li key={workspace.workspace_id}>
                    <button
                      type="button"
                      className={cx('home-rail__row', active && 'home-rail__row--active')}
                      aria-current={active ? 'true' : undefined}
                      onClick={() => {
                        onSelectWorkspace(workspace.workspace_id)
                      }}
                    >
                      <Icon name="folder" />
                      <span className="home-rail__name">{workspace.title}</span>
                      <span className="home-rail__count">{workspace.project_count}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </section>
        )}

        <section>
          <h2 className="home-rail__title">{TEXT.home.projects}</h2>
          <ul className="home-rail__nav">
            {projects.map((card) => {
              const active = card.project_id === projectId
              return (
                <li key={card.project_id}>
                  <a
                    href={
                      card.latest_round === null
                        ? screenHash('import', card.workspace_id)
                        : '#/review'
                    }
                    className={cx('home-rail__row', active && 'home-rail__row--active')}
                    aria-current={active ? 'true' : undefined}
                    onClick={(event) => {
                      event.preventDefault()
                      onEnterProject(card, currentTaskOf(workspaceList, card.workspace_id))
                    }}
                  >
                    <Icon name="file" />
                    <span className="home-rail__name">{projectCardTitle(card)}</span>
                  </a>
                </li>
              )
            })}
          </ul>
        </section>

        <SkillsSidebar />

        {mine.length === 0 ? null : (
          <section>
            <h2 className="home-rail__title">{TEXT.home.conversations}</h2>
            <ul className="home-rail__nav">
              {mine.map((conversation) => {
                const active = conversation.conversation_id === openedConversation
                return (
                  <li key={conversation.conversation_id}>
                    <button
                      type="button"
                      className={cx('home-rail__row', active && 'home-rail__row--active')}
                      aria-current={active ? 'true' : undefined}
                      onClick={() => {
                        onOpenConversation(conversation.conversation_id)
                      }}
                    >
                      <Icon name="chat" />
                      <span className="home-rail__name">{conversation.title}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </section>
        )}
      </div>

      {showSettings ? (
        <div className="home-rail__foot">
          <button type="button" className="home-rail__row" onClick={onOpenSettings}>
            <Icon name="cog" />
            {TEXT.home.settings}
          </button>
        </div>
      ) : null}
    </div>
  )
}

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
 * paper projects `GET /projects/cards` names — the same read the distil
 * dialog's papers come from — and the row of the frame's current round is
 * the one marked. The conversations are `GET /conversations`, narrowed to
 * the frame's current project, because a conversation belongs to one
 * project; pressing one opens it in the composer, which reads its turns.
 *
 * **The projects are a list, not links.** The service has no route that
 * selects a project: the frame's round is the newest one the service names.
 * A row that looked like a link and moved nothing would be a promise the
 * service does not keep, so the rows are drawn as rows and the current one
 * carries `aria-current`.
 *
 * **What the two entries at the foot do is the frame's.** The new-project
 * button goes to the import screen, where a manuscript becomes a project;
 * the learning entry opens the multi-source workspace and the settings entry
 * opens the frame's settings, exactly as the top bar's own controls do.
 */

import { useEffect, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import type { ConversationListed } from '../api/generated'
import { listConversations } from '../skills/api'
import { SkillsSidebar } from '../skills/SkillsSidebar'
import { useSkills } from '../skills/SkillsContext'
import { cx } from './classNames'
import { TEXT } from './strings'

interface HomeRailProps {
  /** The conversation the composer has open, by id; its row is the marked one. */
  readonly openedConversation: string | null
  /** Changes whenever a conversation is opened or started, so the list is read again. */
  readonly refresh: number
  readonly onOpenConversation: (conversationId: string) => void
  readonly onNewProject: () => void
  readonly onOpenLearning: () => void
  readonly onOpenSettings: () => void
}

export function HomeRail({
  openedConversation,
  refresh,
  onOpenConversation,
  onNewProject,
  onOpenLearning,
  onOpenSettings,
}: HomeRailProps): JSX.Element {
  const { signedIn, papers, round } = useSkills()
  const [conversations, setConversations] = useState<readonly ConversationListed[]>([])
  const projectId = round?.projectId ?? null

  // The workspace's conversations. A read that fails leaves the rail as it
  // was — an empty list — because the frame's own notice carries failures.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    listConversations()
      .then((answer) => {
        if (live) setConversations(answer)
      })
      .catch(() => {
        if (live) setConversations([])
      })
    return () => {
      live = false
    }
  }, [signedIn, refresh])

  const projects = papers.kind === 'ready' ? papers.papers : []
  // A conversation is named by a read that needs a session, so a rail whose
  // session has ended lists none — not the ones it read before it ended.
  const mine =
    !signedIn || projectId === null
      ? []
      : conversations.filter((conversation) => conversation.project_id === projectId)

  return (
    <div className="home-rail">
      <div className="home-rail__brand">
        <span className="home-rail__mark" />
        <b>LabCairn</b>
        <span>{TEXT.home.workspace}</span>
      </div>
      <button type="button" className="home-rail__new" onClick={onNewProject}>
        <Icon name="plus" />
        {TEXT.home.newProject}
      </button>

      <section>
        <h2 className="home-rail__title">{TEXT.home.projects}</h2>
        <ul className="home-rail__nav">
          {projects.map((card) => {
            const active = card.project_id === projectId
            return (
              <li
                key={card.project_id}
                className={cx('home-rail__item', active && 'home-rail__item--active')}
                aria-current={active ? 'true' : undefined}
              >
                <Icon name="file" />
                <span className="home-rail__name">{card.title ?? card.subject_pseudonym}</span>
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

      <div className="home-rail__foot">
        <button type="button" className="home-rail__row" onClick={onOpenLearning}>
          <Icon name="book" />
          {TEXT.home.learning}
        </button>
        <button type="button" className="home-rail__row" onClick={onOpenSettings}>
          <Icon name="cog" />
          {TEXT.home.settings}
        </button>
      </div>
    </div>
  )
}

/**
 * The home's projects: the three prompts, the heading and its filter, and a
 * card per project.
 *
 * **A card per project, as the approved prototype draws them.** Each card
 * says what the project is and where it stands: the kind of thing it is, its
 * state, its title, the opinions on its newest round and how many are still
 * undecided, and when that round was recorded. A project with no round says
 * so rather than showing a zero.
 *
 * **Every word on a card is the project card's own.** The projects are
 * `GET /projects/cards` — the same read the rail's project rows and the
 * rail's projects come from — and nothing here is counted or summed: the
 * opinion count, the undecided count and the round's version and date are
 * printed as the service sent them.
 *
 * **The state is read from the round's own facts.** No round is *pending
 * import*; an unreadable source is *unreadable*; an applied round is
 * *applied*; a round with opinions still undecided is *in review*; a readable
 * round with no opinions is *no opinions*; and a round whose opinions are all
 * decided but which has not been applied is *not applied*.
 *
 * **The filter is a real control.** The prototype draws a chip beside the
 * heading that says *all*; a control that looked like one and did nothing
 * would be a promise the page does not keep, so the same chip is a select
 * over the states the cards show.
 *
 * **A prompt fills the composer.** The three questions are the prototype's
 * own; pressing one puts it in the box for the reader to send or to edit.
 *
 * **A page nobody is signed in to lists nothing.** The projects read needs a
 * session, so a page without one draws the heading and no cards, and does not
 * say it is still reading.
 */

import { useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import type { ProjectCard } from '../api/generated'
import { useModels } from '../models/ModelsContext'
import { currentTaskOf, resolveWorkspaceId } from '../skills/api'
import type { WorkspaceListed } from '../skills/api'
import { useSkills } from '../skills/SkillsContext'
import { cx } from './classNames'
import { projectCardSubtitle, projectCardTitle } from './projectCardTitle'
import { TEXT } from './strings'

/** The state a card shows, as the filter names it. */
type ProjectState =
  'review' | 'applied' | 'not_written' | 'pending' | 'not_applied' | 'no_opinions' | 'unreadable'

/** The states the filter offers, the first being every card. */
const FILTERS = [
  'all',
  'review',
  'applied',
  'not_written',
  'pending',
  'not_applied',
  'no_opinions',
  'unreadable',
] as const

/** The prompts, in the prototype's order. */
const PROMPTS = ['summarise', 'undecided', 'draft'] as const

/** Where a project stands, read from its round's own facts. */
function stateOf(card: ProjectCard): ProjectState {
  if (card.latest_round === null) return 'pending'
  if (card.source_unreadable) return 'unreadable'
  if (card.latest_round_applied) {
    // A closed round that wrote no edit is not an applied change: it was
    // either handed to a person or had nothing to write. A count we cannot
    // read is not evidence of a write either, so an unknown count is shown
    // as not written rather than claiming edits the record does not support.
    return card.latest_round_applied_count === 0 || card.latest_round_applied_count == null
      ? 'not_written'
      : 'applied'
  }
  if (card.undecided_count > 0) return 'review'
  if (card.opinion_count === 0) return 'no_opinions'
  return 'not_applied'
}

/** The day of a time the service sent, in the service's own spelling. */
function day(when: string): string {
  return when.slice(0, 10)
}

/** One project as a card. */
function ProjectView({
  card,
  workspaceList,
  onEnter,
}: {
  readonly card: ProjectCard
  /** The workspace list the card's current task is read from (design §4.4). */
  readonly workspaceList: readonly WorkspaceListed[]
  readonly onEnter: (card: ProjectCard, currentTask: string | null) => void
}): JSX.Element {
  const state = stateOf(card)
  const latest = card.latest_round
  const title = projectCardTitle(card)
  const contentTitle = projectCardSubtitle(card)
  const handoverCount = card.latest_round_handover_count ?? 0
  return (
    <article className="home-project">
      <div className="home-project__top">
        <span className="skills-chip">{card.kind === 'paper' ? TEXT.home.paper : card.kind}</span>
        <span
          className={cx(
            'skills-chip',
            'home-project__state',
            state === 'review' && 'skills-chip--accent',
            state === 'applied' && 'skills-chip--ok',
            (state === 'unreadable' || state === 'not_written') && 'skills-chip--warn',
          )}
        >
          {TEXT.home.filter[state]}
        </span>
      </div>
      <h4 className="home-project__title">{title}</h4>
      {contentTitle !== null ? <p className="home-project__subtitle">{contentTitle}</p> : null}
      <p className="home-project__facts">
        {latest === null
          ? TEXT.home.facts.none
          : card.source_unreadable
            ? TEXT.home.facts.unreadable
            : state === 'not_written' && handoverCount > 0
              ? TEXT.home.facts.handover(card.opinion_count, handoverCount)
              : card.opinion_count === 0
                ? TEXT.home.facts.noOpinions
                : card.undecided_count === 0
                  ? TEXT.home.facts.all(card.opinion_count)
                  : TEXT.home.facts.waiting(card.opinion_count, card.undecided_count)}
      </p>
      <p className="home-project__meta">
        {latest === null
          ? TEXT.home.created(day(card.created_at))
          : TEXT.home.recorded(latest.version_id, day(latest.created_at))}
      </p>
      <button
        type="button"
        className="home-project__open"
        onClick={() => {
          onEnter(card, currentTaskOf(workspaceList, card.workspace_id))
        }}
      >
        {TEXT.home.enterProject}
        <Icon name="send" />
      </button>
    </article>
  )
}

/**
 * The workspace with no project: what would make one, and the one way in.
 *
 * **It is the prototype's empty state, and it is drawn only for an empty
 * list.** A failed read draws its own message instead — the home holds no
 * sample data to stand in for either, because an empty list and a read that
 * failed are different things and neither is a fixture.
 */
function EmptyProjects({ onImport }: { readonly onImport: () => void }): JSX.Element {
  return (
    <div className="home-empty">
      <span className="home-empty__icon">
        <Icon name="file" />
      </span>
      <div className="home-empty__words">
        <b>{TEXT.home.emptyTitle}</b>
        <p>{TEXT.home.emptyBody}</p>
      </div>
      <button type="button" className="home-empty__import" onClick={onImport}>
        <Icon name="plus" />
        {TEXT.home.importFirst}
      </button>
    </div>
  )
}

/** One workspace's group: its heading, and the cards that belong to it. */
interface WorkspaceGroup {
  readonly workspaceId: string
  readonly title: string
  readonly cards: readonly ProjectCard[]
}

/**
 * The cards grouped by the workspace each belongs to (design D6,
 * `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`).
 *
 * **The grouping is by the card's own `workspace_id`, never by a guess.**
 * A card carries the workspace it belongs to as an id
 * (`ProjectCard.workspace_id`), so a group is every card with that id. The
 * order is the order the workspace list names them, and any workspace the
 * list does not name — or every group, when there is no list — follows the
 * order the cards first appear in.
 *
 * **A workspace with no projects is still a group.** The list names an
 * empty workspace as one with zero cards, so selecting it is a real place
 * the home can draw rather than a heading that vanishes.
 *
 * **The title comes from the list; the id is the fallback.** Until the
 * backend serves `GET /workspaces`, no card's id has a title, so the heading
 * is the id — a one-group home that names its workspace the way the service
 * already names it. The day the route answers, the title is the list's.
 */
function groupByWorkspace(
  cards: readonly ProjectCard[],
  workspaces: readonly WorkspaceListed[],
): WorkspaceGroup[] {
  const groups = new Map<string, { title: string; cards: ProjectCard[] }>()
  for (const workspace of workspaces) {
    groups.set(workspace.workspace_id, { title: workspace.title, cards: [] })
  }
  for (const card of cards) {
    const group = groups.get(card.workspace_id)
    if (group !== undefined) {
      group.cards.push(card)
    } else {
      groups.set(card.workspace_id, { title: card.workspace_id, cards: [card] })
    }
  }
  return [...groups].map(([workspaceId, group]) => ({
    workspaceId,
    title: group.title,
    cards: group.cards,
  }))
}

interface HomeProjectsProps {
  /** A prompt was pressed: its sentence goes into the composer. */
  readonly onPrompt: (sentence: string) => void
  /**
   * A card's way in was pressed: open that project's round in the revision
   * frame, bound to the task its workspace names as current.
   */
  readonly onEnter: (card: ProjectCard, currentTask: string | null) => void
  /** The empty state's way in was pressed: the import screen opens. */
  readonly onImport: () => void
  /** The workspace the home has open: its group is the marked one. */
  readonly openWorkspaceId?: string | null
}

export function HomeProjects({
  onPrompt,
  onEnter,
  onImport,
  openWorkspaceId = null,
}: HomeProjectsProps): JSX.Element {
  const { papers, workspaces, signedIn, papersScoped } = useSkills()
  const { selected: selectedModel } = useModels()
  // A prompt fills the composer, so it is offered only when the composer can
  // actually send: signed in and holding an available model. Without one the
  // chip would write into a disabled textarea and leave the reader stuck.
  const canPrompt = signedIn && selectedModel !== null
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>('all')
  const projects = papers.kind === 'ready' ? papers.papers : []
  const listed = workspaces.kind === 'ready' ? workspaces.workspaces : []
  const visible = projects.filter((card) => filter === 'all' || stateOf(card) === filter)
  const open = resolveWorkspaceId(listed, openWorkspaceId)
  // A scoped read answered only the open workspace's cards. Drawing every
  // listed workspace's group from that answer left the other groups with an
  // empty line even when their own project count was not zero; the open
  // workspace's group is the one this answer can speak for.
  const groupList =
    papersScoped && open !== null
      ? listed.filter((workspace) => workspace.workspace_id === open)
      : listed
  const groups = groupByWorkspace(visible, groupList)

  return (
    <>
      <div className="home-prompts">
        {PROMPTS.map((key) => (
          <button
            key={key}
            type="button"
            className="skills-chip"
            disabled={!canPrompt}
            title={!canPrompt && signedIn ? TEXT.models.none : undefined}
            onClick={() => {
              onPrompt(TEXT.home.prompts[key])
            }}
          >
            {TEXT.home.prompts[key]}
          </button>
        ))}
      </div>
      <div className="home-projects__head">
        <h3>{TEXT.home.projectsTitle}</h3>
        <select
          className="home-projects__filter"
          aria-label={TEXT.home.filter.label}
          value={filter}
          onChange={(event) => {
            setFilter(event.target.value as (typeof FILTERS)[number])
          }}
        >
          {FILTERS.map((key) => (
            <option key={key} value={key}>
              {TEXT.home.filter[key]}
            </option>
          ))}
        </select>
      </div>
      {!signedIn ? null : papers.kind === 'loading' ? (
        <p className="home-projects__hint">{TEXT.home.projectsLoading}</p>
      ) : papers.kind === 'failed' ? (
        <p className="home-projects__hint">{papers.message}</p>
      ) : projects.length === 0 ? (
        <EmptyProjects onImport={onImport} />
      ) : visible.length === 0 ? (
        <p className="home-projects__hint">{TEXT.home.projectsEmpty}</p>
      ) : (
        groups.map((group) => (
          <section
            key={group.workspaceId}
            className="home-workspace"
            aria-current={group.workspaceId === open ? 'true' : undefined}
          >
            <h4
              className="home-workspace__title"
              aria-label={TEXT.home.workspaceTitle(group.title)}
            >
              {group.title}
            </h4>
            {group.cards.length === 0 ? (
              <p className="home-projects__hint">{TEXT.home.workspaceEmpty}</p>
            ) : (
              <div className="home-projects stagger">
                {group.cards.map((card) => (
                  <ProjectView
                    key={card.project_id}
                    card={card}
                    workspaceList={listed}
                    onEnter={onEnter}
                  />
                ))}
              </div>
            )}
          </section>
        ))
      )}
    </>
  )
}

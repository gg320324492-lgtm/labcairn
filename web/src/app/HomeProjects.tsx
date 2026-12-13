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
 * `GET /projects/cards` — the same read the distil dialog's papers and the
 * rail's projects come from — and nothing here is counted or summed: the
 * opinion count, the undecided count and the round's version and date are
 * printed as the service sent them.
 *
 * **The state is read from the counts, because the card carries no state of
 * its own.** No round is *pending import*; a round with opinions still
 * undecided is *in review*; a round with none left undecided is *applied*.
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
import { useSkills } from '../skills/SkillsContext'
import { cx } from './classNames'
import { TEXT } from './strings'

/** The state a card shows, as the filter names it. */
type ProjectState = 'review' | 'applied' | 'pending'

/** The states the filter offers, the first being every card. */
const FILTERS = ['all', 'review', 'applied', 'pending'] as const

/** The prompts, in the prototype's order. */
const PROMPTS = ['summarise', 'undecided', 'draft'] as const

/** Where a project stands, read from its card's own counts. */
function stateOf(card: ProjectCard): ProjectState {
  if (card.latest_round === null) return 'pending'
  return card.undecided_count > 0 ? 'review' : 'applied'
}

/** The day of a time the service sent, in the service's own spelling. */
function day(when: string): string {
  return when.slice(0, 10)
}

/** One project as a card. */
function ProjectView({
  card,
  onEnter,
}: {
  readonly card: ProjectCard
  readonly onEnter: (card: ProjectCard) => void
}): JSX.Element {
  const state = stateOf(card)
  const latest = card.latest_round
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
          )}
        >
          {TEXT.home.filter[state]}
        </span>
      </div>
      <h4 className="home-project__title">{card.title ?? card.subject_pseudonym}</h4>
      <p className="home-project__facts">
        {latest === null
          ? TEXT.home.facts.none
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
          onEnter(card)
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

interface HomeProjectsProps {
  /** A prompt was pressed: its sentence goes into the composer. */
  readonly onPrompt: (sentence: string) => void
  /** A card's way in was pressed. */
  readonly onEnter: (card: ProjectCard) => void
  /** The empty state's way in was pressed: the import screen opens. */
  readonly onImport: () => void
}

export function HomeProjects({ onPrompt, onEnter, onImport }: HomeProjectsProps): JSX.Element {
  const { papers, signedIn } = useSkills()
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>('all')
  const projects = papers.kind === 'ready' ? papers.papers : []
  const shown = projects.filter((card) => filter === 'all' || stateOf(card) === filter)

  return (
    <>
      <div className="home-prompts">
        {PROMPTS.map((key) => (
          <button
            key={key}
            type="button"
            className="skills-chip"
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
      ) : shown.length === 0 ? (
        <p className="home-projects__hint">{TEXT.home.projectsEmpty}</p>
      ) : (
        <div className="home-projects stagger">
          {shown.map((card) => (
            <ProjectView key={card.project_id} card={card} onEnter={onEnter} />
          ))}
        </div>
      )}
    </>
  )
}

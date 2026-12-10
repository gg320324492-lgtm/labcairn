/**
 * The Skills sidebar: the home sidebar's styles group, in four of its states.
 *
 * **What it draws depends only on what it was told.** The list, the empty
 * shelf, the signed-out note and a failed read are four different answers and
 * are drawn as four different things. A failed read is never drawn as an
 * empty list: an empty list is information ("this organization has no
 * styles"), and a read that did not answer is not that.
 *
 * **Every skill is one button.** A row opens the skill's detail; the row that
 * is open carries `aria-current` and the active treatment. The trailing fact
 * is the papers it was distilled from and the tracked changes it counts. An
 * archived skill carries an *Archived* tag instead of the fact, so a long
 * pseudonym is never cut to make room for a number.
 */

import type { JSX } from 'react'

import type { SkillSummary } from '../api/generated'
import { SKILL_TEXT } from './copy'

/** The four states the sidebar can be in, and what each holds. */
export type SkillsListState =
  | { readonly kind: 'signed-out' }
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string }
  | { readonly kind: 'ready'; readonly skills: readonly SkillSummary[] }

interface SkillsSidebarProps {
  readonly state: SkillsListState
  /** The skill whose detail is open, or `null`. */
  readonly selectedSkillId?: string | null | undefined
  /** Open one skill's detail. */
  readonly onSelect?: ((skillId: string) => void) | undefined
  /** Open the distil dialog. When absent, the control is drawn disabled. */
  readonly onDistil?: (() => void) | undefined
}

/** One skill row: the pseudonym, and its fact or its archived tag. */
function SkillRow({
  skill,
  selected,
  onSelect,
}: {
  readonly skill: SkillSummary
  readonly selected: boolean
  readonly onSelect?: ((skillId: string) => void) | undefined
}): JSX.Element {
  function open(): void {
    onSelect?.(skill.skill_id)
  }
  return (
    <li>
      <button
        type="button"
        className={selected ? 'skills-nav__row skills-nav__row--active' : 'skills-nav__row'}
        aria-current={selected ? 'true' : undefined}
        onClick={open}
      >
        <svg
          className="skills-nav__icon"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M3 3h7l3 3v7H3z" />
          <path d="M10 3v3h3" />
        </svg>
        <span className="skills-nav__name">{skill.display_name}</span>
        {skill.status === 'archived' ? (
          <span className="skills-nav__tag">{SKILL_TEXT.sidebar.archived}</span>
        ) : (
          <span className="skills-nav__fact">
            {SKILL_TEXT.sidebar.count(skill.source_project_count, skill.revision_event_count)}
          </span>
        )}
      </button>
    </li>
  )
}

/** The sidebar's styles group. */
export function SkillsSidebar({
  state,
  selectedSkillId = null,
  onSelect,
  onDistil,
}: SkillsSidebarProps): JSX.Element {
  return (
    <section className="skills-nav" aria-label={SKILL_TEXT.sidebar.title}>
      <div className="skills-nav__title-row">
        <h2 className="skills-nav__title">{SKILL_TEXT.sidebar.title}</h2>
        <button
          type="button"
          className="skills-nav__add"
          aria-label={SKILL_TEXT.sidebar.add}
          title={SKILL_TEXT.sidebar.add}
          onClick={onDistil}
          disabled={onDistil === undefined}
        >
          +
        </button>
      </div>
      {state.kind === 'signed-out' ? (
        <p className="skills-nav__note">{SKILL_TEXT.sidebar.signedOut}</p>
      ) : state.kind === 'loading' ? (
        <p className="skills-nav__note">{SKILL_TEXT.sidebar.loading}</p>
      ) : state.kind === 'failed' ? (
        <p className="skills-nav__note skills-nav__note--error" role="alert">
          {SKILL_TEXT.sidebar.loadFailed(state.message)}
        </p>
      ) : state.skills.length === 0 ? (
        <div className="skills-nav__empty">
          <p className="skills-nav__note">{SKILL_TEXT.sidebar.empty}</p>
          <p className="skills-nav__note">{SKILL_TEXT.sidebar.emptyHint}</p>
        </div>
      ) : (
        <ul className="skills-nav__rows">
          {state.skills.map((skill) => (
            <SkillRow
              key={skill.skill_id}
              skill={skill}
              selected={skill.skill_id === selectedSkillId}
              onSelect={onSelect}
            />
          ))}
        </ul>
      )}
    </section>
  )
}

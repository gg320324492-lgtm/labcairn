/**
 * The Skills sidebar: the home's styles group, in its three drawn states.
 *
 * **What it draws depends only on what it was told.** The list, the empty
 * shelf and the signed-out hint are three different answers and are drawn as
 * three different things. A failed read is not drawn here at all: the
 * design's rule is that the frame's notice carries a failure, so this group
 * keeps its title and add button and adds no inline error and no
 * empty-looking list.
 *
 * **Every skill is one button.** A row opens the skill's detail; the row that
 * is open carries `aria-current` and the active treatment. The trailing fact
 * is the papers it was distilled from and the tracked changes it counts. An
 * archived skill carries an *Archived* tag instead of the fact, so a long
 * pseudonym is never cut to make room for a number.
 */

import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import { cx } from '../app/classNames'
import type { SkillSummary } from '../api/generated'
import { SKILL_TEXT } from './copy'
import { useSkills } from './SkillsContext'

/** One skill row: the pseudonym, and its fact or its archived tag. */
function SkillRow({ skill }: { readonly skill: SkillSummary }): JSX.Element {
  const { selectedId, openSkill } = useSkills()
  const active = skill.skill_id === selectedId
  return (
    <li>
      <button
        type="button"
        className={cx('skills-side__row', active && 'skills-side__row--active')}
        aria-current={active ? 'true' : undefined}
        onClick={() => {
          openSkill(skill.skill_id)
        }}
      >
        <Icon name="pen" />
        <span className="skills-side__name">{skill.display_name}</span>
        {skill.status === 'archived' ? (
          <span className="skills-chip skills-chip--warn">{SKILL_TEXT['sidebar.archived']}</span>
        ) : (
          <span className="skills-side__fact">
            {SKILL_TEXT['sidebar.count'](skill.source_project_count, skill.revision_event_count)}
          </span>
        )}
      </button>
    </li>
  )
}

/** The sidebar's styles group. */
export function SkillsSidebar(): JSX.Element {
  const { list, openDialog } = useSkills()
  return (
    <section className="skills-side">
      <h2 className="skills-side__title">
        {SKILL_TEXT['sidebar.title']}
        <button
          type="button"
          className="skills-side__add"
          aria-label={SKILL_TEXT['sidebar.add']}
          title={SKILL_TEXT['sidebar.add']}
          disabled={list.kind !== 'ready'}
          onClick={openDialog}
        >
          <Icon name="plus" />
        </button>
      </h2>
      {list.kind === 'signed-out' ? (
        <p className="skills-side__hint">
          <b>{SKILL_TEXT['sidebar.signedOutTitle']}</b>
          <br />
          {SKILL_TEXT['sidebar.signedOutBody']}
        </p>
      ) : list.kind === 'loading' ? (
        <p className="skills-side__hint">{SKILL_TEXT['sidebar.loading']}</p>
      ) : list.kind === 'failed' ? null : list.skills.length === 0 ? (
        <p className="skills-side__hint">
          <b>{SKILL_TEXT['sidebar.emptyTitle']}</b>
          <br />
          {SKILL_TEXT['sidebar.emptyBody']}
        </p>
      ) : (
        <nav aria-label={SKILL_TEXT['sidebar.title']}>
          <ul className="skills-side__rows">
            {list.skills.map((skill) => (
              <SkillRow key={skill.skill_id} skill={skill} />
            ))}
          </ul>
        </nav>
      )}
    </section>
  )
}

/**
 * The review desk's chip: the round's style, named in the top bar.
 *
 * **The round names the skill; the chip asks the library for the name.** A
 * round's own answer carries the id and nothing else, so a reader of the
 * desk sees a pseudonym the library vouches for and never another
 * organization's style. A round with no selection draws no chip at all: an
 * empty chip would say there is a style to open.
 *
 * **Pressing it opens the same detail sheet the sidebar opens**, with the
 * skill's own state — active or archived — deciding what that sheet offers.
 */

import type { JSX } from 'react'

import { SKILL_TEXT } from './copy'
import { useSkills } from './SkillsContext'

export function DeskStyleChip(): JSX.Element | null {
  const { roundSkill, openSkill } = useSkills()
  if (roundSkill === null) return null
  return (
    <button
      type="button"
      className="skills-desk-chip"
      aria-label={SKILL_TEXT['desk.label'](roundSkill.name)}
      onClick={() => {
        openSkill(roundSkill.skillId)
      }}
    >
      {SKILL_TEXT['composer.style']}{' '}
      <code className="skills-desk-chip__name">{roundSkill.name}</code>
    </button>
  )
}

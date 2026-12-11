/**
 * The style picker: one radio row per active style, and *not now*.
 *
 * **The same picker in three places, and one selection.** The upload card
 * and the composer's popover draw these rows; the review desk's chip names
 * the selection they write. Each row writes through the service and the
 * answer is read again, so the picker never shows a selection the round does
 * not hold.
 *
 * **Archived styles are not drawn.** An archived style cannot be selected,
 * so offering it would be offering a refusal. When the round's selection is
 * an archived style, none of the rows is checked: the round's own state is
 * not "not now", and the sheet that names it is reached from the desk's chip.
 *
 * **A refusal is quoted, not swallowed.** The reason the service gave —
 * a style that was archived since the list was read, a round that holds no
 * selection to clear — is drawn under the rows in the service's own words,
 * and the rows become usable again.
 */

import { useId, useState } from 'react'
import type { JSX } from 'react'

import { cx } from '../app/classNames'
import { describeError } from '../api/client'
import { SKILL_TEXT } from './copy'
import { useSkills } from './SkillsContext'

interface StylePickerProps {
  /** A selection was written; the host puts its popover away. */
  readonly onChosen?: (() => void) | undefined
}

export function StylePicker({ onChosen }: StylePickerProps): JSX.Element {
  const { list, round, writing, selectRoundSkill } = useSkills()
  const [refusal, setRefusal] = useState<string | null>(null)
  const group = useId()

  const active =
    list.kind === 'ready' ? list.skills.filter((skill) => skill.status === 'active') : []
  const selected = round?.skillId ?? null
  const noneSelected = selected === null

  const choose = (skillId: string | null): void => {
    setRefusal(null)
    selectRoundSkill(skillId).then(
      () => {
        onChosen?.()
      },
      (error: unknown) => {
        setRefusal(describeError(error).message)
      },
    )
  }

  return (
    <div className="skills-picker" role="radiogroup" aria-label={SKILL_TEXT['picker.title']}>
      {active.length === 0 ? <p className="skills-hint">{SKILL_TEXT['picker.noActive']}</p> : null}
      {active.map((skill) => {
        const on = skill.skill_id === selected
        return (
          <label key={skill.skill_id} className={cx('skills-pick', on && 'skills-pick--on')}>
            <input
              type="radio"
              className="skills-pick__control skills-pick__control--radio"
              name={group}
              checked={on}
              disabled={writing}
              onChange={() => {
                choose(skill.skill_id)
              }}
            />
            <span className="skills-pick__name">
              <code>{skill.display_name}</code>
            </span>
            <span className="skills-pick__fact">
              {SKILL_TEXT['picker.fact'](
                skill.source_project_count,
                skill.revision_event_count,
                skill.version,
              )}
            </span>
          </label>
        )
      })}
      <label className={cx('skills-pick', noneSelected && 'skills-pick--on')}>
        <input
          type="radio"
          className="skills-pick__control skills-pick__control--radio"
          name={group}
          checked={noneSelected}
          disabled={writing}
          onChange={() => {
            choose(null)
          }}
        />
        <span className="skills-pick__title">{SKILL_TEXT['picker.notNow']}</span>
        <span className="skills-pick__fact">{SKILL_TEXT['picker.chooseLater']}</span>
      </label>
      {refusal === null ? null : (
        <p className="skills-refusal" role="alert">
          {refusal}
        </p>
      )}
    </div>
  )
}

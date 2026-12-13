/**
 * The style picker: the active styles the member may use, then *not now*.
 *
 * **The same picker in three places, and one selection.** The upload card
 * and the composer's popover draw these rows; the review desk's chip names
 * the selection they write. Each row writes through the service and the
 * answer is read again, so the picker never shows a selection the round does
 * not hold.
 *
 * **Whose style a row is is said before it is offered.** The owner decided on
 * 2026-12-13 that members may select each other's styles, so the rows are
 * grouped into the two scopes — the signed-in member's own distillations,
 * then the organization's — and a group is drawn only when it has a row. A
 * teammate's row carries the teammate's display name under the pseudonym, so
 * the choice is between styles whose author the member can see. A scope that
 * is empty while the other is not gets one line saying so, because a group
 * that is not drawn must not read as "the organization has none". The author
 * fields are the contract `scope.ts` names; until the service sends them
 * every row is read as the member's own.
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
import type { SkillSummary } from '../api/generated'
import { SKILL_TEXT } from './copy'
import { carriesAuthor, scopeOf } from './scope'
import type { SkillScopeKind } from './scope'
import { useSkills } from './SkillsContext'

interface StylePickerProps {
  /** A selection was written; the host puts its popover away. */
  readonly onChosen?: (() => void) | undefined
}

/** One scope's rows, under its heading. */
function ScopeGroup({
  scope,
  skills,
  selected,
  writing,
  group,
  onChoose,
}: {
  readonly scope: SkillScopeKind
  readonly skills: readonly SkillSummary[]
  readonly selected: string | null
  readonly writing: boolean
  readonly group: string
  readonly onChoose: (skillId: string) => void
}): JSX.Element {
  const heading = scope === 'own' ? SKILL_TEXT['scope.own'] : SKILL_TEXT['scope.groupOrganization']
  return (
    <fieldset className="skills-picker__group">
      <legend className="skills-picker__legend">{heading}</legend>
      {skills.map((skill) => {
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
                onChoose(skill.skill_id)
              }}
            />
            <span className="skills-pick__name">
              <code>{skill.display_name}</code>
              {carriesAuthor(skill) ? (
                <small className="skills-pick__author">
                  {SKILL_TEXT['scope.organization'](skill.distilled_by_display_name)}
                </small>
              ) : null}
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
    </fieldset>
  )
}

export function StylePicker({ onChosen }: StylePickerProps): JSX.Element {
  const { list, me, round, writing, selectRoundSkill } = useSkills()
  const [refusal, setRefusal] = useState<string | null>(null)
  const group = useId()

  const active =
    list.kind === 'ready' ? list.skills.filter((skill) => skill.status === 'active') : []
  const groups: readonly { scope: SkillScopeKind; skills: readonly SkillSummary[] }[] = [
    { scope: 'own', skills: active.filter((skill) => scopeOf(skill, me).kind === 'own') },
    {
      scope: 'organization',
      skills: active.filter((skill) => scopeOf(skill, me).kind === 'organization'),
    },
  ]
  const drawn = groups.filter((entry) => entry.skills.length > 0)
  const only = drawn.length === 1 ? drawn[0]?.scope : undefined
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
      {drawn.length === 2 ? (
        <p className="skills-hint skills-picker__note">{SKILL_TEXT['scope.pickerLegend']}</p>
      ) : only === 'own' ? (
        <p className="skills-hint skills-picker__note">{SKILL_TEXT['scope.onlyOwn']}</p>
      ) : only === 'organization' ? (
        <p className="skills-hint skills-picker__note">{SKILL_TEXT['scope.onlyOrganization']}</p>
      ) : null}
      {drawn.map((entry) => (
        <ScopeGroup
          key={entry.scope}
          scope={entry.scope}
          skills={entry.skills}
          selected={selected}
          writing={writing}
          group={group}
          onChoose={choose}
        />
      ))}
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

/**
 * The mentor's consent, recorded before a style is distilled.
 *
 * **Four facts, and none of them about the person.** The mentor's role
 * pseudonym, what the consent covers, the day it was given and who records
 * it — the last is the signed-in account, and the service answers it, so
 * the form does not ask. The record's id comes from the service too; the
 * page never makes one up.
 *
 * **The page checks before sending, and the service checks again.** The
 * label follows the distillation's own pseudonym rule, so a name is refused
 * on the page with the sentence that says why — and the service refuses the
 * same way, because the rule is the service's, not the page's.
 *
 * **A refusal from the service is quoted, and the form stays open** with the
 * reader's answers intact. The page does not guess which field the service
 * disliked.
 *
 * **Who recorded it is shown, and it is a name.** The account's display name
 * is a fact about the person who pressed the button, not about the mentor,
 * and it is the record's own answer; the form draws it rather than asking
 * for it.
 */

import { useEffect, useId, useRef, useState } from 'react'
import type { JSX } from 'react'

import { cx } from '../app/classNames'
import { useAccountOptional } from '../accounts/AccountsRoot'
import { describeError } from '../api/client'
import type { ConsentBody } from './api'
import { CONSENT_SCOPES, consentProblem, isRecordDate, isRoleLabel } from './consent'
import type { ConsentProblem } from './consent'
import { SCOPE_LABELS, SKILL_TEXT } from './copy'
import { useSkills } from './SkillsContext'

/** The day as the page writes it into the date field: `YYYY-MM-DD`, today. */
function today(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${String(now.getFullYear())}-${month}-${day}`
}

interface ConsentFormProps {
  /** The papers the record is asked to cover. */
  readonly projectIds: readonly string[]
  /** The form's answer was recorded: the host reads the consent again. */
  readonly onRecorded: () => void
  /** Put the form away. */
  readonly onCancel: () => void
}

export function ConsentForm({ projectIds, onRecorded, onCancel }: ConsentFormProps): JSX.Element {
  const { recordConsent, writing } = useSkills()
  const account = useAccountOptional()
  const [roleLabel, setRoleLabel] = useState('')
  const [date, setDate] = useState(today())
  const [scope, setScope] = useState<string>(CONSENT_SCOPES[0])
  const [problem, setProblem] = useState<ConsentProblem | null>(null)
  const [refusal, setRefusal] = useState<string | null>(null)
  const roleField = useRef<HTMLInputElement | null>(null)
  const dateField = useRef<HTMLInputElement | null>(null)
  const roleId = useId()
  const dateId = useId()
  const scopeId = useId()

  const recordedBy = account?.account.display_name ?? ''

  // The caret starts in the label: it is the first fact the form asks.
  useEffect(() => {
    roleField.current?.focus()
  }, [])

  const submit = (): void => {
    const found = consentProblem({ roleLabel, date, scope })
    setProblem(found)
    setRefusal(null)
    if (found !== null) {
      if (found === 'role') roleField.current?.focus()
      else if (found === 'date') dateField.current?.focus()
      return
    }
    const body: ConsentBody = {
      role_label: roleLabel.trim(),
      scope,
      date: date.trim(),
      project_ids: projectIds,
    }
    recordConsent(body)
      .then(onRecorded)
      .catch((error: unknown) => {
        setRefusal(describeError(error).message)
      })
  }

  return (
    <div className="skills-consent-form">
      <h4 className="skills-dialog__heading" id={roleId}>
        {SKILL_TEXT['consent.role']}
      </h4>
      <input
        className={cx('skills-field', problem === 'role' && 'skills-field--error')}
        ref={roleField}
        type="text"
        value={roleLabel}
        placeholder={SKILL_TEXT['consent.roleExample']}
        aria-labelledby={roleId}
        aria-invalid={problem === 'role'}
        autoComplete="off"
        spellCheck={false}
        onChange={(event) => {
          setRoleLabel(event.target.value)
          if (isRoleLabel(event.target.value.trim()))
            setProblem((current) => (current === 'role' ? null : current))
        }}
      />
      <p className={cx('skills-hint', problem === 'role' && 'skills-hint--error')}>
        {problem === 'role' ? SKILL_TEXT['consent.roleNotARole'] : SKILL_TEXT['consent.roleRule']}
      </p>

      <h4 className="skills-dialog__heading" id={dateId}>
        {SKILL_TEXT['consent.date']}
      </h4>
      <input
        className={cx('skills-field', problem === 'date' && 'skills-field--error')}
        ref={dateField}
        type="text"
        inputMode="numeric"
        value={date}
        aria-labelledby={dateId}
        aria-invalid={problem === 'date'}
        autoComplete="off"
        spellCheck={false}
        onChange={(event) => {
          setDate(event.target.value)
          if (isRecordDate(event.target.value.trim()))
            setProblem((current) => (current === 'date' ? null : current))
        }}
      />
      <p className={cx('skills-hint', problem === 'date' && 'skills-hint--error')}>
        {problem === 'date' ? SKILL_TEXT['consent.dateNotADay'] : SKILL_TEXT['consent.dateRule']}
      </p>

      <fieldset className="skills-consent-form__scope">
        <legend className="skills-dialog__heading" id={scopeId}>
          {SKILL_TEXT['consent.scope']}
        </legend>
        {CONSENT_SCOPES.map((word) => (
          <label className="skills-pick" key={word}>
            <input
              type="radio"
              name={scopeId}
              className="skills-pick__control"
              value={word}
              checked={scope === word}
              onChange={() => {
                setScope(word)
              }}
            />
            <span className="skills-pick__title">{SCOPE_LABELS[word] ?? word}</span>
          </label>
        ))}
      </fieldset>

      <p className="skills-hint">
        {recordedBy === '' ? null : SKILL_TEXT['consent.recordedBy'](recordedBy)}
      </p>
      <p className="skills-hint">{SKILL_TEXT['consent.guard']}</p>
      {refusal !== null ? (
        <p className="skills-refusal" role="alert">
          {refusal}
        </p>
      ) : null}

      <div className="skills-dialog__actions">
        <button type="button" className="skills-btn" onClick={onCancel}>
          {SKILL_TEXT['consent.cancel']}
        </button>
        <button
          type="button"
          className="skills-btn skills-btn--primary"
          disabled={writing}
          onClick={submit}
        >
          {writing ? SKILL_TEXT['consent.recording'] : SKILL_TEXT['consent.record']}
        </button>
      </div>
    </div>
  )
}

/**
 * The distil dialog: which papers, and what to call the style.
 *
 * **It asks for two things and says what each is for.** A checkbox row per
 * paper project, with the facts the project card already shows — the newest
 * version and the opinions on it — and a field for the role pseudonym with
 * the rule under it. A paper with no round is listed and not selectable: the
 * service has nothing to distil from it yet.
 *
 * **A person's name is refused, and the refusal says so.** The service owns
 * the vocabulary, so the page does not check the name before sending it: the
 * refusal `skill_name_not_a_role` is what marks the field, and the rule
 * under the field turns into the error's own colour. Every other refusal —
 * a version's material missing, a policy that does not permit it, a project
 * that is no longer in the store — is quoted in the service's own words and
 * leaves the dialog open with the reader's choices intact.
 *
 * **Every eligible paper starts checked, and a new opening starts afresh.**
 * What the reader unchecked is held as the papers they removed, so the
 * checked set is derived from the papers the service names rather than kept
 * as a second list that could name a paper the service no longer holds.
 *
 * **The submit button is always there to press, and a press that has nothing
 * to send goes to what is missing.** The approved prototype draws the button
 * as it is drawn with both answers filled in, and a page that greyed it out
 * would be telling the reader what to do by withholding the control. So a
 * press with no name puts the caret in the name field, and a press with no
 * paper checked puts it on the first paper that can be checked; neither
 * sends anything.
 */

import { Fragment, useEffect, useId, useRef, useState } from 'react'
import type { JSX, MouseEvent } from 'react'

import { Icon } from '../accounts/Icons'
import { cx } from '../app/classNames'
import { describeError } from '../api/client'
import type { ProjectCard } from '../api/generated'
import { ConsentForm } from './ConsentForm'
import { coversAll } from './consent'
import { SKILL_NAME_EXAMPLE, SKILL_ROLE_WORDS, SKILL_TEXT, SCOPE_LABELS } from './copy'
import { useSkills } from './SkillsContext'

/** Why the dialog is still open after a refusal, by the reason's own name. */
interface Refusal {
  readonly reason: string
  readonly message: string
}

/** The dialog, drawn only while it is open and fresh at every opening. */
export function DistilDialog(): JSX.Element | null {
  const { dialogOpen, dialogGeneration } = useSkills()
  return dialogOpen ? <DistilDialogBody key={dialogGeneration} /> : null
}

function DistilDialogBody(): JSX.Element {
  const { closeDialog, papers, readPapers, removedPapers, togglePaper, consent, distil, writing } =
    useSkills()
  const [name, setName] = useState('')
  const [refusal, setRefusal] = useState<Refusal | null>(null)
  /** Whether the consent form is open under the gate's own heading. */
  const [formOpen, setFormOpen] = useState(false)
  const field = useRef<HTMLInputElement | null>(null)
  /** The first paper that can be checked: where a press with none chosen goes. */
  const firstPaper = useRef<HTMLInputElement | null>(null)
  /** The way back to the consent: where a press with no consent goes. */
  const consentButton = useRef<HTMLButtonElement | null>(null)
  const opener = useRef<HTMLElement | null>(null)
  const titleId = useId()
  const nameId = useId()
  const consentId = useId()

  // Remember what had the focus, put the caret in the field, and let Escape
  // put the dialog away and give the focus back.
  useEffect(() => {
    opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    field.current?.focus()
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        closeDialog()
        opener.current?.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
    }
  }, [closeDialog])

  const eligible: readonly ProjectCard[] =
    papers.kind === 'ready' ? papers.papers.filter((card) => card.latest_round !== null) : []
  const chosen = eligible.filter((card) => !removedPapers.has(card.project_id))
  const chosenIds = chosen.map((card) => card.project_id)

  /**
   * The record that lets this distillation go, or why none does.
   *
   * **All of the papers, one record.** The service answers the record that
   * covers the checked set; the page holds that answer's own list of papers
   * against the set it asked about, so a record for some of them is not a
   * record for this distillation.
   */
  const gate: 'open' | 'none' | 'missing' | 'loading' | 'failed' =
    consent.kind === 'ready'
      ? coversAll(consent.record, consent.coveredProjectIds, chosenIds)
        ? 'open'
        : 'missing'
      : consent.kind

  const close = (): void => {
    closeDialog()
    opener.current?.focus()
  }
  const onScrim = (event: MouseEvent<HTMLDivElement>): void => {
    if (event.target === event.currentTarget) close()
  }
  const submit = (): void => {
    const displayName = name.trim()
    if (displayName === '') {
      field.current?.focus()
      return
    }
    if (chosen.length === 0) {
      firstPaper.current?.focus()
      return
    }
    // A consent comes before the papers are read, so a press without one
    // goes to the record — or, when there is none to read, to the form that
    // records it — and sends nothing.
    if (gate !== 'open') {
      if (consent.kind === 'none' || gate === 'missing') setFormOpen(true)
      consentButton.current?.focus()
      return
    }
    setRefusal(null)
    distil({
      display_name: displayName,
      project_ids: chosenIds,
      record_id: consent.kind === 'ready' ? consent.record.record_id : '',
    }).catch((error: unknown) => {
      const described = describeError(error)
      setRefusal({ reason: described.reason ?? '', message: described.message })
      // A project the store no longer holds: the papers are read again and
      // every eligible one starts checked, so the row the reader unchecked
      // leaves rather than staying as a promise.
      if (described.reason === 'chain_project_not_found') {
        for (const card of chosen) togglePaper(card.project_id)
        readPapers()
      }
    })
  }
  const nameRefused = refusal !== null && refusal.reason === 'skill_name_not_a_role'
  const firstEligibleId = eligible[0]?.project_id ?? null

  return (
    <div className="skills-modal" onMouseDown={onScrim}>
      <div className="skills-dialog" role="dialog" aria-modal="true" aria-labelledby={titleId}>
        <h2 className="skills-dialog__title" id={titleId}>
          {SKILL_TEXT['distil.title']}
        </h2>
        <p className="skills-dialog__lead">{SKILL_TEXT['distil.lead']}</p>

        <h3 className="skills-dialog__heading" id={consentId}>
          {SKILL_TEXT['consent.heading']}
        </h3>
        <div className="skills-consent" role="group" aria-labelledby={consentId}>
          <p className="skills-hint">{SKILL_TEXT['consent.lead']}</p>
          {gate === 'loading' ? (
            <p className="skills-hint">{SKILL_TEXT['consent.state.loading']}</p>
          ) : consent.kind === 'failed' ? (
            <p className="skills-hint skills-hint--error">{consent.message}</p>
          ) : gate === 'open' && consent.kind === 'ready' ? (
            <>
              <p className="skills-consent__state skills-consent__state--ok" role="status">
                {SKILL_TEXT['consent.state.recorded'](
                  consent.record.role_label,
                  consent.record.date,
                  SCOPE_LABELS[consent.record.scope] ?? consent.record.scope,
                )}
              </p>
              <p className="skills-hint">
                {SKILL_TEXT['consent.recordedBy'](consent.record.recorded_by)}
              </p>
            </>
          ) : (
            <p className="skills-consent__state skills-consent__state--missing" role="status">
              {gate === 'missing'
                ? SKILL_TEXT['consent.state.missing']
                : SKILL_TEXT['consent.state.none']}
            </p>
          )}
          {formOpen ? (
            <ConsentForm
              projectIds={chosenIds}
              onRecorded={() => {
                setFormOpen(false)
              }}
              onCancel={() => {
                setFormOpen(false)
              }}
            />
          ) : (
            <button
              type="button"
              className="skills-btn"
              ref={consentButton}
              onClick={() => {
                setFormOpen(true)
              }}
            >
              <Icon name="shield" />
              {SKILL_TEXT['consent.open']}
            </button>
          )}
        </div>

        <h3 className="skills-dialog__heading">{SKILL_TEXT['distil.papers']}</h3>
        {papers.kind === 'loading' ? (
          <p className="skills-hint">{SKILL_TEXT['distil.loadingPapers']}</p>
        ) : papers.kind === 'failed' ? (
          <p className="skills-hint skills-hint--error">{papers.message}</p>
        ) : papers.papers.length === 0 ? (
          <p className="skills-hint">{SKILL_TEXT['distil.noPapers']}</p>
        ) : (
          papers.papers.map((card) => {
            const latest = card.latest_round
            const on = latest !== null && !removedPapers.has(card.project_id)
            return (
              <label
                key={card.project_id}
                className={cx(
                  'skills-pick',
                  on && 'skills-pick--on',
                  latest === null && 'skills-pick--off',
                )}
              >
                <input
                  type="checkbox"
                  className="skills-pick__control skills-pick__control--box"
                  ref={card.project_id === firstEligibleId ? firstPaper : null}
                  checked={on}
                  disabled={latest === null}
                  onChange={() => {
                    togglePaper(card.project_id)
                  }}
                />
                <span className="skills-pick__title">{card.title ?? card.subject_pseudonym}</span>
                <span className="skills-pick__fact">
                  {latest === null
                    ? SKILL_TEXT['distil.paperNoRound']
                    : SKILL_TEXT['distil.paperFact'](latest.version_id, card.opinion_count)}
                </span>
              </label>
            )
          })
        )}

        <h3 className="skills-dialog__heading" id={nameId}>
          {SKILL_TEXT['distil.name']}
        </h3>
        <input
          className={nameRefused ? 'skills-field skills-field--error' : 'skills-field'}
          ref={field}
          type="text"
          value={name}
          placeholder={SKILL_NAME_EXAMPLE}
          aria-labelledby={nameId}
          aria-invalid={nameRefused}
          autoComplete="off"
          spellCheck={false}
          onChange={(event) => {
            setName(event.target.value)
          }}
        />
        <p className={cx('skills-hint', nameRefused && 'skills-hint--error')}>
          {SKILL_TEXT['distil.ruleBefore']}
          {SKILL_ROLE_WORDS.map((word, index) => (
            <Fragment key={word}>
              <code>{word}</code>
              {index < SKILL_ROLE_WORDS.length - 1 ? '、' : null}
            </Fragment>
          ))}
          {SKILL_TEXT['distil.ruleAfter']}
        </p>
        <p className="skills-hint">{SKILL_TEXT['distil.kept']}</p>
        {refusal !== null ? (
          <p className="skills-refusal" role="alert">
            {refusal.message}
          </p>
        ) : null}

        <div className="skills-dialog__actions">
          <button type="button" className="skills-btn" onClick={close}>
            {SKILL_TEXT['distil.cancel']}
          </button>
          <button
            type="button"
            className="skills-btn skills-btn--primary"
            disabled={writing}
            onClick={submit}
          >
            <Icon name="pen" />
            {writing ? SKILL_TEXT['distil.submitting'] : SKILL_TEXT['distil.submit']}
          </button>
        </div>
      </div>
    </div>
  )
}

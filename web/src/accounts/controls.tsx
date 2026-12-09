/**
 * The controls the account surfaces are made of.
 *
 * **What is here.** The field, the password field with its reveal button and
 * its rules checklist, the account field, the verification-code field, the
 * notice, and the countdown a cooldown is drawn with. The sign-in, sign-up,
 * recovery and join sheets and the account screen all draw these, so a change
 * to one of them is a change to every form that has it.
 *
 * **What is not here.** No number. The minimum length, the maximum length,
 * the code's length and the cooldown are the service's, read from the policy
 * the root fetched, so a sentence here cannot disagree with the policy the
 * form is checked against.
 *
 * **A password is not held in state.** The input is uncontrolled: its value
 * is read from the node when the form is submitted and the node is cleared
 * again. What the checklist needs to know is how long what was typed is, and
 * that is the two rule states, not the password.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX, ReactNode, RefObject } from 'react'

import { t } from './copy'
import { Icon, Spinner } from './Icons'
import type { IconName } from './Icons'
import type { Policy } from './types'

// --------------------------------------------------------------------------- #
// notices
// --------------------------------------------------------------------------- #

/** The four tones a notice is drawn in. */
export type Tone = 'danger' | 'warn' | 'ok' | 'neutral'

/** What a notice says. */
export interface NoticeData {
  readonly tone: Tone
  readonly title: string
  readonly text: string | null
  /** The service's reason code, and its own sentence when it sent one. */
  readonly reason: string | null
}

/**
 * A notice: a shape, a sentence, and the service's own reason when it refused.
 *
 * A refusal and a warning are announced as alerts, because they interrupt; an
 * accepted or a neutral notice is a status.
 */
export function Notice({ notice }: { readonly notice: NoticeData | null }): JSX.Element | null {
  if (notice === null) return null
  const glyph: IconName =
    notice.tone === 'danger'
      ? 'x'
      : notice.tone === 'warn'
        ? 'clock'
        : notice.tone === 'ok'
          ? 'check'
          : 'info'
  return (
    <div
      className={
        notice.tone === 'danger'
          ? 'notice notice--danger'
          : notice.tone === 'warn'
            ? 'notice notice--warn'
            : notice.tone === 'ok'
              ? 'notice notice--ok'
              : 'notice'
      }
      role={notice.tone === 'danger' || notice.tone === 'warn' ? 'alert' : 'status'}
    >
      <span className="notice__glyph">
        <Icon name={glyph} />
      </span>
      <div className="notice__body">
        <p className="notice__title">{notice.title}</p>
        {notice.text !== null ? <p className="notice__text">{notice.text}</p> : null}
        {notice.reason !== null ? <p className="notice__reason">{notice.reason}</p> : null}
      </div>
    </div>
  )
}

// --------------------------------------------------------------------------- #
// the password rules
// --------------------------------------------------------------------------- #

/** What one rule is, for what has been typed: not judged yet, met, or unmet. */
export type RuleState = 'pending' | 'met' | 'unmet'

/** The two rules the interface states. */
export interface RuleStates {
  readonly min: RuleState
  readonly max: RuleState
}

/** The rules before anything has been typed. */
export const PENDING_RULES: RuleStates = { min: 'pending', max: 'pending' }

/**
 * The rules for a typed value. Length is counted in code points, so one Han
 * character or one emoji is one character, as the service counts it.
 */
export function rulesFor(value: string, policy: Policy): RuleStates {
  const length = [...value].length
  return {
    min: length >= policy.password_min_length ? 'met' : 'unmet',
    max: length <= policy.password_max_length ? 'met' : 'unmet',
  }
}

/** Whether both rules are met. */
export function rulesMet(rules: RuleStates): boolean {
  return rules.min === 'met' && rules.max === 'met'
}

/** The checklist: two rows, each a shape and the service's own number. */
export function RulesList({
  rules,
  policy,
}: {
  readonly rules: RuleStates
  readonly policy: Policy
}): JSX.Element {
  return (
    <ul className="rules">
      <li
        className={
          rules.min === 'met'
            ? 'rule rule--met'
            : rules.min === 'unmet'
              ? 'rule rule--unmet'
              : 'rule'
        }
      >
        <Icon name={rules.min === 'met' ? 'check' : rules.min === 'unmet' ? 'x' : 'ring'} />
        <span>{t('account.password.rule.min', { min: policy.password_min_length })}</span>
      </li>
      <li
        className={
          rules.max === 'met'
            ? 'rule rule--met'
            : rules.max === 'unmet'
              ? 'rule rule--unmet'
              : 'rule'
        }
      >
        <Icon name={rules.max === 'met' ? 'check' : rules.max === 'unmet' ? 'x' : 'ring'} />
        <span>{t('account.password.rule.max', { max: policy.password_max_length })}</span>
      </li>
    </ul>
  )
}

// --------------------------------------------------------------------------- #
// fields
// --------------------------------------------------------------------------- #

interface FieldProps {
  readonly id: string
  readonly label: string
  /** The refused message under the field, with the id the input describes. */
  readonly error?: string | null
  /** The service's reason code beside the refused message. */
  readonly code?: string | null
  readonly help?: string | null
  /** A control at the field's top right, after the field in the tab order. */
  readonly link?: ReactNode
  /** What the field says last: the rules checklist, under its help line. */
  readonly after?: ReactNode
  readonly children: ReactNode
}

/** One labelled field: the label, the control, and what the field says about itself. */
export function Field({
  id,
  label,
  error,
  code,
  help,
  link,
  after,
  children,
}: FieldProps): JSX.Element {
  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      {link}
      {children}
      {error != null ? (
        <p className="field__error" id={`${id}-error`}>
          <Icon name="x" />
          <span>{error}</span>
          {code != null ? <code className="field__code">{code}</code> : null}
        </p>
      ) : null}
      {help != null ? <p className="field__help">{help}</p> : null}
      {after}
    </div>
  )
}

interface AccountFieldProps {
  readonly id: string
  readonly value: string
  readonly onChange: (value: string) => void
  readonly inputRef: RefObject<HTMLInputElement | null>
  readonly autoFocus?: boolean
  readonly readOnly?: boolean
  readonly error?: string | null
  readonly link?: ReactNode
}

/** The account: an email or a phone number, so `type` is text and both are valid. */
export function AccountField({
  id,
  value,
  onChange,
  inputRef,
  autoFocus = false,
  readOnly = false,
  error,
  link,
}: AccountFieldProps): JSX.Element {
  const invalid = error != null
  return (
    <Field id={id} label={t('signin.field.account')} error={error ?? null} link={link}>
      <input
        className="input"
        id={id}
        name="account"
        type="text"
        autoComplete="username"
        autoCapitalize="none"
        spellCheck={false}
        value={value}
        readOnly={readOnly}
        autoFocus={autoFocus}
        aria-invalid={invalid ? true : undefined}
        aria-describedby={invalid ? `${id}-error` : undefined}
        ref={inputRef}
        onChange={(event) => onChange(event.currentTarget.value)}
      />
    </Field>
  )
}

interface PasswordFieldProps {
  readonly id: string
  readonly name: string
  readonly label: string
  readonly autoComplete: 'current-password' | 'new-password'
  readonly inputRef: RefObject<HTMLInputElement | null>
  readonly onTyped?: (value: string) => void
  readonly autoFocus?: boolean
  readonly readOnly?: boolean
  readonly invalid?: boolean
  readonly error?: string | null
  readonly help?: string | null
  readonly link?: ReactNode
  readonly rules?: ReactNode
}

/**
 * A password, its reveal button, and what the field says about itself.
 *
 * The reveal button is inside the field's right edge and switches the
 * input's `type`; its label says which way it will turn, and it is disabled
 * while the field is read-only, because a password that cannot be typed
 * should not be shown either.
 */
export function PasswordField({
  id,
  name,
  label,
  autoComplete,
  inputRef,
  onTyped,
  autoFocus = false,
  readOnly = false,
  invalid = false,
  error,
  help,
  link,
  rules,
}: PasswordFieldProps): JSX.Element {
  const [revealed, setRevealed] = useState(false)
  return (
    <Field
      id={id}
      label={label}
      error={error ?? null}
      help={help ?? null}
      link={link}
      after={rules}
    >
      <div className="field__control">
        <input
          className="input input--reveal"
          id={id}
          name={name}
          type={revealed ? 'text' : 'password'}
          autoComplete={autoComplete}
          readOnly={readOnly}
          autoFocus={autoFocus}
          aria-invalid={invalid ? true : undefined}
          aria-describedby={error != null ? `${id}-error` : undefined}
          ref={inputRef}
          onChange={(event) => onTyped?.(event.currentTarget.value)}
        />
        <button
          className="reveal"
          type="button"
          aria-pressed={revealed}
          aria-label={t(revealed ? 'signin.action.hide_password' : 'signin.action.show_password')}
          disabled={readOnly}
          onClick={() => setRevealed((current) => !current)}
        >
          <Icon name={revealed ? 'eyeOff' : 'eye'} />
        </button>
      </div>
    </Field>
  )
}

interface CodeFieldProps {
  readonly id: string
  readonly length: number
  readonly inputRef: RefObject<HTMLInputElement | null>
  readonly autoFocus?: boolean
  readonly readOnly?: boolean
  readonly error?: string | null
  readonly link?: ReactNode
}

/** The verification code: one field, and the resend control at its top right. */
export function CodeField({
  id,
  length,
  inputRef,
  autoFocus = false,
  readOnly = false,
  error,
  link,
}: CodeFieldProps): JSX.Element {
  const invalid = error != null
  return (
    <Field id={id} label={t('code.field')} error={error ?? null} link={link}>
      <div className="field__control">
        <input
          className="input input--code"
          id={id}
          name="code"
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={length}
          readOnly={readOnly}
          autoFocus={autoFocus}
          aria-invalid={invalid ? true : undefined}
          aria-describedby={invalid ? `${id}-error` : undefined}
          ref={inputRef}
        />
      </div>
    </Field>
  )
}

/** A control that reads as a link: it navigates within the page and sends nothing. */
export function LinkButton({
  onClick,
  children,
  disabled = false,
  autoFocus = false,
  fieldLink = false,
}: {
  readonly onClick: () => void
  readonly children: ReactNode
  readonly disabled?: boolean
  readonly autoFocus?: boolean
  /** Drawn at the top right of the field it belongs to. */
  readonly fieldLink?: boolean
}): JSX.Element {
  return (
    <button
      className={fieldLink ? 'link link--button field__link' : 'link link--button'}
      type="button"
      disabled={disabled}
      autoFocus={autoFocus}
      onClick={onClick}
    >
      {children}
    </button>
  )
}

/** The submit button: primary, full width, and it says what it is doing in flight. */
export function SubmitButton({
  label,
  busy,
  disabled = false,
}: {
  readonly label: string
  readonly busy: boolean
  readonly disabled?: boolean
}): JSX.Element {
  return (
    <button
      className="button button--primary button--block"
      type="submit"
      disabled={busy || disabled}
      aria-busy={busy ? true : undefined}
    >
      {busy ? <Spinner /> : null}
      {label}
    </button>
  )
}

/**
 * The seconds left on a cooldown, counted down in the page.
 *
 * The number the service gave is where the count starts; the page only
 * watches it run out, so a tab that slept does not shorten a cooldown.
 */
export function useCooldown(): [number, (seconds: number) => void] {
  const [left, setLeft] = useState(0)
  useEffect(() => {
    if (left <= 0) return
    const timer = window.setInterval(() => setLeft((value) => Math.max(0, value - 1)), 1000)
    return () => window.clearInterval(timer)
  }, [left])
  return [left, setLeft]
}

/** A ref to a field the page moves the focus to, and a way to read and clear it. */
export function useSecretField(): {
  readonly ref: RefObject<HTMLInputElement | null>
  readonly read: () => string
  readonly clear: () => void
  readonly focus: () => void
} {
  const ref = useRef<HTMLInputElement | null>(null)
  return {
    ref,
    read: () => ref.current?.value ?? '',
    clear: () => {
      if (ref.current !== null) ref.current.value = ''
    },
    focus: () => ref.current?.focus(),
  }
}

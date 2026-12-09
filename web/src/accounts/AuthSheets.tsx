/**
 * The signed-out surfaces: sign in, sign up, recovery, and the invite join.
 *
 * Each sheet is one form and its states -- at rest, in flight, refused and
 * waiting. The service's reason code is drawn under the sentence in the mono
 * face, because a reason the interface has not learned yet is still a fact
 * the reader can report, and the sentence is the interface's own.
 *
 * The numbers (minimum length, code lifetime, cooldown) arrive in the policy
 * the root reads. No sheet holds one of its own, so a change to the service's
 * policy reaches every form without an edit here.
 */

import { useEffect, useId, useState } from 'react'
import type { FormEvent, JSX } from 'react'

import { AccountError, accounts } from './client'
import { ACCOUNT_TEXT, refusedSentence } from './strings'
import type { Account, Challenge, Invite, Policy } from './types'

type View = 'signin' | 'signup' | 'recover' | 'join'

interface CommonProps {
  readonly policy: Policy
  readonly onSignedIn: (account: Account) => void
  readonly go: (view: View) => void
  readonly invite: Invite | null
}

function refusalOf(error: unknown): string {
  return error instanceof AccountError ? error.reason : 'network'
}

/** A refused notice: the sentence, then the service's reason in mono. */
function Refused({ reason }: { readonly reason: string }): JSX.Element {
  return (
    <p className="accounts-refused" role="alert">
      {refusedSentence(reason)}
      <code className="accounts-refused__code">{reason}</code>
    </p>
  )
}

function PasswordField({
  value,
  onChange,
  label,
  autoComplete,
  inputId,
  readOnly,
}: {
  readonly value: string
  readonly onChange: (value: string) => void
  readonly label: string
  readonly autoComplete: string
  readonly inputId: string
  readonly readOnly: boolean
}): JSX.Element {
  const [shown, setShown] = useState(false)
  return (
    <div className="accounts-field">
      <label className="accounts-field__label" htmlFor={inputId}>
        {label}
      </label>
      <div className="accounts-field__row">
        <input
          id={inputId}
          className="accounts-field__input"
          type={shown ? 'text' : 'password'}
          name="password"
          autoComplete={autoComplete}
          value={value}
          readOnly={readOnly}
          onChange={(event) => onChange(event.target.value)}
        />
        <button
          type="button"
          className="button accounts-field__reveal"
          onClick={() => setShown((current) => !current)}
        >
          {shown ? ACCOUNT_TEXT.signIn.hidePassword : ACCOUNT_TEXT.signIn.showPassword}
        </button>
      </div>
    </div>
  )
}

/** Seconds remaining on a cooldown, counted down in the page. */
function useCooldown(initial: number): [number, (seconds: number) => void] {
  const [left, setLeft] = useState(initial)
  useEffect(() => {
    setLeft(initial)
  }, [initial])
  useEffect(() => {
    if (left <= 0) return
    const timer = window.setInterval(() => setLeft((value) => Math.max(0, value - 1)), 1000)
    return () => window.clearInterval(timer)
  }, [left])
  return [left, (seconds: number) => setLeft(seconds)]
}

// --------------------------------------------------------------------------- #
// sign in
// --------------------------------------------------------------------------- #

interface SignInProps extends CommonProps {
  readonly notice?: string | null
  readonly prefill?: string | null
}

export function SignInSheet({ policy, onSignedIn, go, notice, prefill }: SignInProps): JSX.Element {
  const [destination, setDestination] = useState(prefill ?? '')
  const [password, setPassword] = useState('')
  const [stay, setStay] = useState(false)
  const [busy, setBusy] = useState(false)
  const [refused, setRefused] = useState<string | null>(null)
  const passwordId = useId()

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    setBusy(true)
    setRefused(null)
    try {
      const account = await accounts.signIn(destination.trim(), password, stay)
      onSignedIn(account)
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="accounts-sheet" aria-labelledby="accounts-signin-title">
      <p className="accounts-sheet__eyebrow">{ACCOUNT_TEXT.signIn.eyebrow}</p>
      <h1 className="accounts-sheet__title" id="accounts-signin-title">
        {ACCOUNT_TEXT.signIn.title}
      </h1>
      <p className="accounts-sheet__lead">{ACCOUNT_TEXT.signIn.lead}</p>
      {notice === null || notice === undefined ? null : <p className="accounts-notice">{notice}</p>}
      <form className="accounts-form" onSubmit={(event) => void submit(event)}>
        <div className="accounts-field">
          <label className="accounts-field__label" htmlFor="signin-account">
            {ACCOUNT_TEXT.signIn.account}
          </label>
          <input
            id="signin-account"
            className="accounts-field__input"
            type="text"
            name="username"
            autoComplete="username"
            placeholder={ACCOUNT_TEXT.signIn.accountPlaceholder}
            value={destination}
            readOnly={busy}
            onChange={(event) => setDestination(event.target.value)}
          />
        </div>
        <PasswordField
          inputId={passwordId}
          label={ACCOUNT_TEXT.signIn.password}
          autoComplete="current-password"
          value={password}
          readOnly={busy}
          onChange={setPassword}
        />
        <label className="accounts-check">
          <input
            type="checkbox"
            name="stay_signed_in"
            checked={stay}
            onChange={(event) => setStay(event.target.checked)}
          />
          {ACCOUNT_TEXT.signIn.stay}
        </label>
        <p className="accounts-hint">
          {ACCOUNT_TEXT.account.passwordRule(
            policy.password_min_length,
            policy.password_max_length,
          )}
        </p>
        {refused === null ? null : <Refused reason={refused} />}
        <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
          {busy ? ACCOUNT_TEXT.signIn.submitting : ACCOUNT_TEXT.signIn.submit}
        </button>
      </form>
      <div className="accounts-links">
        <span>{ACCOUNT_TEXT.signIn.noAccount}</span>
        <button type="button" className="accounts-link" onClick={() => go('signup')}>
          {ACCOUNT_TEXT.signIn.createAccount}
        </button>
        <button type="button" className="accounts-link" onClick={() => go('recover')}>
          {ACCOUNT_TEXT.signIn.forgot}
        </button>
        <button type="button" className="accounts-link" onClick={() => go('join')}>
          {ACCOUNT_TEXT.signIn.haveInvite}
        </button>
      </div>
      <p className="accounts-footer">{ACCOUNT_TEXT.signIn.footer}</p>
    </section>
  )
}

// --------------------------------------------------------------------------- #
// sign up
// --------------------------------------------------------------------------- #

type SignUpStep = 'account' | 'code' | 'organization'

export function SignUpSheet({ policy, onSignedIn, go, invite }: CommonProps): JSX.Element {
  const [step, setStep] = useState<SignUpStep>(invite === null ? 'account' : 'account')
  const [destination, setDestination] = useState('')
  const [password, setPassword] = useState('')
  const [stay, setStay] = useState(false)
  const [displayName, setDisplayName] = useState('')
  const [organizationName, setOrganizationName] = useState('')
  const [code, setCode] = useState('')
  const [challenge, setChallenge] = useState<Challenge | null>(null)
  const [busy, setBusy] = useState(false)
  const [refused, setRefused] = useState<string | null>(null)
  const passwordId = useId()
  const [cooldown, restartCooldown] = useCooldown(0)

  async function requestCode(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    if (password.length < policy.password_min_length) {
      setRefused('password_too_short')
      return
    }
    setBusy(true)
    setRefused(null)
    try {
      const issued = await accounts.requestCode(destination.trim(), 'signup')
      setChallenge(issued)
      restartCooldown(issued.resend_after_seconds)
      setStep('code')
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  async function resend(): Promise<void> {
    if (challenge === null || cooldown > 0) return
    setBusy(true)
    setRefused(null)
    try {
      const issued = await accounts.resendCode(challenge.challenge_id)
      setChallenge(issued)
      restartCooldown(issued.resend_after_seconds)
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  async function create(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    if (challenge === null) return
    setBusy(true)
    setRefused(null)
    try {
      const account = await accounts.signUp({
        challenge_id: challenge.challenge_id,
        code,
        display_name: displayName,
        password,
        organization_name: invite === null ? organizationName : null,
        invite_code: invite === null ? null : invite.code,
        stay_signed_in: stay,
      })
      onSignedIn(account)
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="accounts-sheet" aria-labelledby="accounts-signup-title">
      <p className="accounts-sheet__eyebrow">{ACCOUNT_TEXT.signUp.eyebrow}</p>
      <h1 className="accounts-sheet__title" id="accounts-signup-title">
        {ACCOUNT_TEXT.signUp.title}
      </h1>
      <ol className="accounts-steps" aria-label={ACCOUNT_TEXT.signUp.lead}>
        <li
          className={
            step === 'account'
              ? 'accounts-steps__item accounts-steps__item--current'
              : 'accounts-steps__item'
          }
        >
          {ACCOUNT_TEXT.signUp.stepAccount}
        </li>
        <li
          className={
            step === 'code'
              ? 'accounts-steps__item accounts-steps__item--current'
              : 'accounts-steps__item'
          }
        >
          {ACCOUNT_TEXT.signUp.stepCode}
        </li>
        <li
          className={
            step === 'organization'
              ? 'accounts-steps__item accounts-steps__item--current'
              : 'accounts-steps__item'
          }
        >
          {ACCOUNT_TEXT.signUp.stepOrganization}
        </li>
      </ol>

      {step === 'account' ? (
        <form className="accounts-form" onSubmit={(event) => void requestCode(event)}>
          {invite === null ? null : (
            <p className="accounts-notice">
              {ACCOUNT_TEXT.join.organization}：<strong>{invite.organization_display_name}</strong>
            </p>
          )}
          <div className="accounts-field">
            <label className="accounts-field__label" htmlFor="signup-account">
              {ACCOUNT_TEXT.signUp.account}
            </label>
            <input
              id="signup-account"
              className="accounts-field__input"
              type="text"
              name="username"
              autoComplete="username"
              value={destination}
              readOnly={busy}
              onChange={(event) => setDestination(event.target.value)}
            />
          </div>
          <PasswordField
            inputId={passwordId}
            label={ACCOUNT_TEXT.signUp.password}
            autoComplete="new-password"
            value={password}
            readOnly={busy}
            onChange={setPassword}
          />
          <p className="accounts-hint">
            {ACCOUNT_TEXT.signUp.passwordRule(
              policy.password_min_length,
              policy.password_max_length,
            )}
          </p>
          <label className="accounts-check">
            <input
              type="checkbox"
              name="stay_signed_in"
              checked={stay}
              onChange={(event) => setStay(event.target.checked)}
            />
            {ACCOUNT_TEXT.signUp.stay}
          </label>
          {refused === null ? null : <Refused reason={refused} />}
          <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
            {busy ? ACCOUNT_TEXT.signUp.creating : ACCOUNT_TEXT.signUp.next}
          </button>
        </form>
      ) : null}

      {step === 'code' && challenge !== null ? (
        <form
          className="accounts-form"
          onSubmit={(event) => {
            event.preventDefault()
            setRefused(null)
            setStep('organization')
          }}
        >
          <p className="accounts-sheet__lead">
            {ACCOUNT_TEXT.signUp.codeLead(challenge.destination, challenge.expires_in_minutes)}
          </p>
          <div className="accounts-field">
            <label className="accounts-field__label" htmlFor="signup-code">
              {ACCOUNT_TEXT.signUp.code}
            </label>
            <input
              id="signup-code"
              className="accounts-field__input accounts-field__input--code"
              type="text"
              name="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={challenge.code_length}
              value={code}
              onChange={(event) => setCode(event.target.value.replace(/\D/gu, ''))}
            />
          </div>
          <div className="accounts-inline">
            <button
              type="button"
              className="accounts-link"
              disabled={busy || cooldown > 0}
              onClick={() => void resend()}
            >
              {cooldown > 0 ? ACCOUNT_TEXT.signUp.resendIn(cooldown) : ACCOUNT_TEXT.signUp.resend}
            </button>
            <button type="button" className="accounts-link" onClick={() => setStep('account')}>
              {ACCOUNT_TEXT.signUp.otherAddress}
            </button>
          </div>
          {refused === null ? null : <Refused reason={refused} />}
          <button type="submit" className="button accounts-submit">
            {ACCOUNT_TEXT.signUp.verify}
          </button>
        </form>
      ) : null}

      {step === 'organization' ? (
        <form className="accounts-form" onSubmit={(event) => void create(event)}>
          {invite === null ? (
            <>
              <div className="accounts-field">
                <label className="accounts-field__label" htmlFor="signup-organization">
                  {ACCOUNT_TEXT.signUp.organizationName}
                </label>
                <input
                  id="signup-organization"
                  className="accounts-field__input"
                  type="text"
                  value={organizationName}
                  readOnly={busy}
                  onChange={(event) => setOrganizationName(event.target.value)}
                />
                <p className="accounts-hint">{ACCOUNT_TEXT.signUp.organizationNameHelp}</p>
              </div>
              <div className="accounts-field">
                <label className="accounts-field__label" htmlFor="signup-display">
                  {ACCOUNT_TEXT.signUp.displayName}
                </label>
                <input
                  id="signup-display"
                  className="accounts-field__input"
                  type="text"
                  autoComplete="nickname"
                  maxLength={40}
                  value={displayName}
                  readOnly={busy}
                  onChange={(event) => setDisplayName(event.target.value)}
                />
                <p className="accounts-hint">{ACCOUNT_TEXT.signUp.displayNameHelp}</p>
              </div>
            </>
          ) : (
            <div className="accounts-field">
              <label className="accounts-field__label" htmlFor="signup-display">
                {ACCOUNT_TEXT.signUp.displayName}
              </label>
              <input
                id="signup-display"
                className="accounts-field__input"
                type="text"
                autoComplete="nickname"
                maxLength={40}
                value={displayName}
                readOnly={busy}
                onChange={(event) => setDisplayName(event.target.value)}
              />
              <p className="accounts-hint">{ACCOUNT_TEXT.signUp.displayNameHelp}</p>
            </div>
          )}
          {refused === null ? null : <Refused reason={refused} />}
          <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
            {busy ? ACCOUNT_TEXT.signUp.creating : ACCOUNT_TEXT.signUp.create}
          </button>
          <button type="button" className="accounts-link" onClick={() => setStep('code')}>
            {ACCOUNT_TEXT.signUp.back}
          </button>
        </form>
      ) : null}

      <div className="accounts-links">
        <button type="button" className="accounts-link" onClick={() => go('signin')}>
          {ACCOUNT_TEXT.recovery.back}
        </button>
      </div>
    </section>
  )
}

// --------------------------------------------------------------------------- #
// recovery
// --------------------------------------------------------------------------- #

export function RecoverySheet({ policy, go }: CommonProps): JSX.Element {
  const [destination, setDestination] = useState('')
  const [challenge, setChallenge] = useState<Challenge | null>(null)
  const [code, setCode] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [refused, setRefused] = useState<string | null>(null)
  const [done, setDone] = useState(false)
  const passwordId = useId()
  const [cooldown, restartCooldown] = useCooldown(0)

  async function send(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    setBusy(true)
    setRefused(null)
    try {
      const issued = await accounts.requestCode(destination.trim(), 'recovery')
      setChallenge(issued)
      restartCooldown(issued.resend_after_seconds)
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  async function reset(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    if (challenge === null) return
    if (newPassword.length < policy.password_min_length) {
      setRefused('password_too_short')
      return
    }
    setBusy(true)
    setRefused(null)
    try {
      await accounts.recover(challenge.challenge_id, code, newPassword)
      setDone(true)
    } catch (error) {
      setRefused(refusalOf(error))
    } finally {
      setBusy(false)
    }
  }

  if (done) {
    return (
      <section className="accounts-sheet">
        <h1 className="accounts-sheet__title">{ACCOUNT_TEXT.recovery.title}</h1>
        <p className="accounts-notice">{ACCOUNT_TEXT.recovery.done}</p>
        <button type="button" className="button accounts-submit" onClick={() => go('signin')}>
          {ACCOUNT_TEXT.recovery.back}
        </button>
      </section>
    )
  }

  return (
    <section className="accounts-sheet" aria-labelledby="accounts-recover-title">
      <p className="accounts-sheet__eyebrow">{ACCOUNT_TEXT.recovery.eyebrow}</p>
      <h1 className="accounts-sheet__title" id="accounts-recover-title">
        {ACCOUNT_TEXT.recovery.title}
      </h1>
      <p className="accounts-sheet__lead">{ACCOUNT_TEXT.recovery.lead}</p>
      {challenge === null ? (
        <form className="accounts-form" onSubmit={(event) => void send(event)}>
          <div className="accounts-field">
            <label className="accounts-field__label" htmlFor="recover-account">
              {ACCOUNT_TEXT.recovery.destination}
            </label>
            <input
              id="recover-account"
              className="accounts-field__input"
              type="text"
              name="username"
              autoComplete="username"
              value={destination}
              readOnly={busy}
              onChange={(event) => setDestination(event.target.value)}
            />
          </div>
          {refused === null ? null : <Refused reason={refused} />}
          <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
            {busy ? ACCOUNT_TEXT.recovery.sending : ACCOUNT_TEXT.recovery.send}
          </button>
        </form>
      ) : (
        <form className="accounts-form" onSubmit={(event) => void reset(event)}>
          <p className="accounts-sheet__lead">
            {ACCOUNT_TEXT.signUp.codeLead(challenge.destination, challenge.expires_in_minutes)}
          </p>
          <div className="accounts-field">
            <label className="accounts-field__label" htmlFor="recover-code">
              {ACCOUNT_TEXT.recovery.code}
            </label>
            <input
              id="recover-code"
              className="accounts-field__input accounts-field__input--code"
              type="text"
              name="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={challenge.code_length}
              value={code}
              onChange={(event) => setCode(event.target.value.replace(/\D/gu, ''))}
            />
          </div>
          <PasswordField
            inputId={passwordId}
            label={ACCOUNT_TEXT.recovery.newPassword}
            autoComplete="new-password"
            value={newPassword}
            readOnly={busy}
            onChange={setNewPassword}
          />
          <div className="accounts-inline">
            <button
              type="button"
              className="accounts-link"
              disabled={busy || cooldown === 0}
              onClick={() => {
                if (challenge === null) return
                void accounts.resendCode(challenge.challenge_id).then((issued) => {
                  setChallenge(issued)
                  restartCooldown(issued.resend_after_seconds)
                })
              }}
            >
              {cooldown > 0 ? ACCOUNT_TEXT.signUp.resendIn(cooldown) : ACCOUNT_TEXT.signUp.resend}
            </button>
          </div>
          {refused === null ? null : <Refused reason={refused} />}
          <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
            {busy ? ACCOUNT_TEXT.recovery.resetting : ACCOUNT_TEXT.recovery.reset}
          </button>
        </form>
      )}
      <div className="accounts-links">
        <button type="button" className="accounts-link" onClick={() => go('signin')}>
          {ACCOUNT_TEXT.recovery.back}
        </button>
      </div>
    </section>
  )
}

// --------------------------------------------------------------------------- #
// invite join
// --------------------------------------------------------------------------- #

export function InviteJoinSheet({ invite, go }: CommonProps): JSX.Element {
  return (
    <section className="accounts-sheet" aria-labelledby="accounts-join-title">
      <p className="accounts-sheet__eyebrow">{ACCOUNT_TEXT.join.eyebrow}</p>
      <h1 className="accounts-sheet__title" id="accounts-join-title">
        {ACCOUNT_TEXT.join.title}
      </h1>
      {invite === null ? (
        <p className="accounts-refused" role="alert">
          {ACCOUNT_TEXT.join.invalid}
        </p>
      ) : (
        <>
          <p className="accounts-sheet__lead">{ACCOUNT_TEXT.join.lead}</p>
          <p className="accounts-notice">
            {ACCOUNT_TEXT.join.organization}：<strong>{invite.organization_display_name}</strong>
          </p>
          <p className="accounts-hint">
            {ACCOUNT_TEXT.join.role}：
            {invite.role === 'owner' ? ACCOUNT_TEXT.join.owner : ACCOUNT_TEXT.join.member}
          </p>
        </>
      )}
      <div className="accounts-links">
        <button type="button" className="button accounts-submit" onClick={() => go('signup')}>
          {ACCOUNT_TEXT.join.accept}
        </button>
        <button type="button" className="accounts-link" onClick={() => go('signin')}>
          {ACCOUNT_TEXT.join.haveAccount}
        </button>
      </div>
    </section>
  )
}

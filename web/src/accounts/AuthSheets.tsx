/**
 * The signed-out surfaces: sign in, sign up, password recovery, and the
 * sheet a signed-in reader meets an invite code on.
 *
 * **One sheet, drawn as the approved design draws it.** The desk is the
 * whole viewport; the sheet is 400px of paper, centred, with the product's
 * identity above the title, one lead sentence under it, a notice when there
 * is one, the fields, one full-width primary button, the footer line, and
 * the footnote under the sheet. Nothing else is on the page: there is no
 * account yet, so there is no workspace to draw.
 *
 * **Each step is one form with its own fields**, so the reader does one thing
 * at a time. Sign-up is three steps -- the account, the verification, the
 * organization -- and an invite code reorders them, so that a person holding
 * a code sees which organization it is for before typing anything about
 * themselves.
 *
 * **Where the account is created.** The service creates the account and its
 * organization in one request, so the account exists only when the last step
 * is submitted. In the standard order that is the organization step, and the
 * verification step says so by offering "next" rather than claiming to create
 * anything; a code the service refuses sends the reader back to the step the
 * code is typed on, with the refusal there. In the invite order the last step
 * is the verification, and its button says what it does.
 *
 * **The numbers are the service's.** The minimum length, the code's length
 * and lifetime, the resend cooldown and the days a session may last arrive in
 * the policy the root read and in the challenge the service answered; no
 * sheet holds one of its own.
 */

import { Fragment, useId, useRef, useState } from 'react'
import type { FormEvent, JSX, ReactNode } from 'react'

import { TEXT } from '../app/strings'
import { AccountError, accounts } from './client'
import {
  AccountField,
  CodeField,
  Field,
  LinkButton,
  Notice,
  PENDING_RULES,
  PasswordField,
  RulesList,
  SubmitButton,
  rulesFor,
  rulesMet,
  useCooldown,
  useSecretField,
} from './controls'
import type { NoticeData, RuleStates } from './controls'
import { BRAND, destination, t } from './copy'
import { Icon } from './Icons'
import type { Account, Challenge, Invite, Policy } from './types'

// --------------------------------------------------------------------------- #
// what a refusal says
// --------------------------------------------------------------------------- #

/** The service's reason code, with its own sentence beside it when it sent one. */
function quoted(error: unknown): string | null {
  if (!(error instanceof AccountError)) return null
  return error.detail === '' ? error.reason : `${error.reason} — ${error.detail}`
}

/** The notice for a refusal no sentence in the table names. */
function serviceNotice(error: unknown): NoticeData {
  if (error instanceof AccountError) {
    return {
      tone: 'danger',
      title: error.detail === '' ? error.reason : error.detail,
      text: null,
      reason: error.detail === '' ? null : error.reason,
    }
  }
  return {
    tone: 'danger',
    title: t('signin.error.unreachable.title'),
    text: t('signin.error.unreachable.body'),
    reason: null,
  }
}

/** The three ways a code is refused, each with its own sentence. */
function codeNotice(reason: string): NoticeData {
  if (reason === 'code_expired') {
    return {
      tone: 'danger',
      title: t('code.error.expired.title'),
      text: t('code.error.expired.body'),
      reason,
    }
  }
  if (reason === 'code_attempts_exceeded') {
    return {
      tone: 'danger',
      title: t('code.error.attempts.title'),
      text: t('code.error.attempts.body'),
      reason,
    }
  }
  return {
    tone: 'danger',
    title: t('code.error.invalid.title'),
    text: t('code.error.invalid.body'),
    reason,
  }
}

/** The reasons that mean the code is refused rather than the organization. */
function isCodeReason(reason: string): boolean {
  return (
    reason === 'code_invalid' ||
    reason === 'code_expired' ||
    reason === 'code_consumed' ||
    reason === 'code_attempts_exceeded'
  )
}

/**
 * The display name a new account starts with.
 *
 * The design asks for no display name at sign-up and the service requires
 * one, so the account's own local part is the name the reader starts with:
 * the part before an `@`, or the number itself. It is at most 40 characters,
 * which is the service's limit, and the reader changes it on the account
 * screen.
 */
export function initialDisplayName(account: string): string {
  const text = account.trim()
  const local = text.includes('@') ? (text.split('@')[0] ?? '') : text
  const name = local.trim() === '' ? text : local.trim()
  return [...name].slice(0, 40).join('')
}

// --------------------------------------------------------------------------- #
// the sheet every form is drawn in
// --------------------------------------------------------------------------- #

interface Step {
  readonly key: string
  readonly label: string
}

const STEP_ACCOUNT: Step = { key: 'account', label: t('signup.step.account') }
const STEP_VERIFY: Step = { key: 'verify', label: t('signup.step.verify') }
const STEP_ORGANIZATION: Step = { key: 'organization', label: t('signup.step.organization') }
const STANDARD_STEPS: readonly Step[] = [STEP_ACCOUNT, STEP_VERIFY, STEP_ORGANIZATION]
const INVITE_STEPS: readonly Step[] = [STEP_ORGANIZATION, STEP_ACCOUNT, STEP_VERIFY]
const RECOVER_STEPS: readonly Step[] = [
  { key: 'request', label: t('recover.step.request') },
  { key: 'reset', label: t('recover.step.reset') },
]

/** The rail under the identity line: three steps, the current one marked, a finished one checked. */
function StepRail({
  steps,
  current,
}: {
  readonly steps: readonly Step[]
  readonly current: number
}): JSX.Element {
  return (
    <ol className="rail rail--steps" aria-label="步骤">
      {steps.map((step, index) => (
        <Fragment key={step.key}>
          {index > 0 ? <li className="rail__sep" aria-hidden="true" /> : null}
          <li
            className={
              index < current
                ? 'rail__step rail__step--done'
                : index === current
                  ? 'rail__step rail__step--current'
                  : 'rail__step rail__step--pending'
            }
            aria-current={index === current ? 'step' : undefined}
          >
            <Icon name={index < current ? 'check' : index === current ? 'dot' : 'ring'} />
            <span>{step.label}</span>
          </li>
        </Fragment>
      ))}
    </ol>
  )
}

interface FrameProps {
  readonly id: string
  readonly title: string
  readonly lead: string
  readonly notice: NoticeData | null
  readonly onSubmit: (event: FormEvent<HTMLFormElement>) => void
  readonly gate?: boolean
  /** The step rail, drawn under the identity line and above the title. */
  readonly rail?: ReactNode
  readonly children: ReactNode
  readonly footer?: ReactNode
}

/**
 * The sheet and the desk around it.
 *
 * The form has no `action` and no `method`: it is submitted by script, so a
 * submit puts nothing in the address. The footnote under the sheet is the
 * one sentence the page can truthfully say about itself; the gate over a
 * page does not carry it, because the page it covers is not that sentence's.
 */
function AuthFrame({
  id,
  title,
  lead,
  notice,
  onSubmit,
  gate = false,
  rail,
  children,
  footer,
}: FrameProps): JSX.Element {
  return (
    <div className="auth-stack">
      <form
        className={gate ? 'auth-sheet auth-sheet--gate' : 'auth-sheet'}
        id={id}
        noValidate
        aria-labelledby={`${id}-title`}
        onSubmit={onSubmit}
      >
        <div className="auth-id">
          <span className="mark" aria-hidden="true" />
          <span className="auth-id__name">{BRAND}</span>
          <span className="auth-id__desc">{t('app.descriptor')}</span>
        </div>
        {rail}
        <h1 className="auth-title" id={`${id}-title`}>
          {title}
        </h1>
        <p className="auth-lead">{lead}</p>
        <Notice notice={notice} />
        {children}
        {footer}
      </form>
      {gate ? null : <p className="auth-footnote">{t('signin.footnote')}</p>}
    </div>
  )
}

/** The footer line of a step a reader can leave for the sign-in screen. */
function HaveAccount({ onSignIn }: { readonly onSignIn: () => void }): JSX.Element {
  return (
    <p className="auth-footer">
      {t('signin.footer.have_account')}{' '}
      <LinkButton onClick={onSignIn}>{t('signin.action.submit')}</LinkButton>
    </p>
  )
}

// --------------------------------------------------------------------------- #
// sign in
// --------------------------------------------------------------------------- #

/** Which sign-in screen this is: the first one, the returning one, or the gate over a page. */
export type SignInMode = 'first' | 'returning' | 'reauth'

interface SignInProps {
  readonly policy: Policy
  readonly onSignedIn: (account: Account, destination?: string) => void
  /** The ways out of the screen; the gate over a page has none. */
  readonly onCreateAccount?: () => void
  readonly onJoinWithCode?: () => void
  readonly onForgot?: () => void
  /** Leaving the returning screen for another account. */
  readonly onChangeAccount?: () => void
  readonly mode: SignInMode
  readonly prefill: string
  readonly notice: NoticeData | null
  /** The gate over an expired page, which can be dismissed for now. */
  readonly onLater?: () => void
}

/**
 * The sign-in screen, and the gate over an expired page.
 *
 * The account field is held, so that a remembered account can be drawn in
 * it; the password field is not: its value is read from the node at submit
 * and the node is cleared again, so the page holds no password after a
 * submit. A refusal keeps the account and returns the focus to the password.
 */
export function SignInSheet({
  policy,
  onSignedIn,
  onCreateAccount,
  onJoinWithCode,
  onForgot,
  onChangeAccount,
  mode,
  prefill,
  notice,
  onLater,
}: SignInProps): JSX.Element {
  const id = useId()
  const [account, setAccount] = useState(prefill)
  const [stay, setStay] = useState(false)
  const [accountError, setAccountError] = useState<string | null>(null)
  const [passwordError, setPasswordError] = useState<string | null>(null)
  const [refused, setRefused] = useState<NoticeData | null>(null)
  const [busy, setBusy] = useState(false)
  const [retryIn, startCooldown] = useCooldown()
  const accountRef = useRef<HTMLInputElement | null>(null)
  const password = useSecretField()
  const gate = onLater !== undefined
  const returning = mode === 'returning'

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy) return
    const typed = password.read()
    const missingAccount = account.trim() === ''
    const missingPassword = typed === ''
    if (missingAccount || missingPassword) {
      // Every empty field is told at once, so one attempt is one answer.
      setAccountError(missingAccount ? t('signin.error.account_required') : null)
      setPasswordError(missingPassword ? t('signin.error.password_required') : null)
      if (missingAccount) accountRef.current?.focus()
      else password.focus()
      return
    }
    setAccountError(null)
    setPasswordError(null)
    setRefused(null)
    setBusy(true)
    void accounts.signIn(account.trim(), typed, stay).then(
      (answer) => {
        setBusy(false)
        onSignedIn(answer, account.trim())
      },
      (error: unknown) => {
        setBusy(false)
        password.clear()
        if (error instanceof AccountError && error.status === 429) {
          setRefused({
            tone: 'danger',
            title: t('signin.error.rate_limited.title'),
            text: t('signin.error.rate_limited.body'),
            reason: error.reason,
          })
          if (error.retryAfter !== null) startCooldown(error.retryAfter)
        } else if (error instanceof AccountError && error.status === 401) {
          setRefused({
            tone: 'danger',
            title: t('signin.error.credentials.title'),
            text: t('signin.error.credentials.body'),
            reason: error.reason,
          })
        } else {
          setRefused(serviceNotice(error))
        }
        password.focus()
      },
    )
  }

  const shown = refused ?? notice
  return (
    <AuthFrame
      id={id}
      gate={gate}
      title={t(mode === 'first' ? 'signin.title' : 'signin.title.reauth')}
      lead={t(
        mode === 'first'
          ? 'signin.lead.first'
          : mode === 'returning'
            ? 'signin.lead.returning'
            : 'signin.lead.reauth',
      )}
      notice={shown}
      onSubmit={submit}
      footer={
        onCreateAccount === undefined || onJoinWithCode === undefined ? null : (
          <p className="auth-footer">
            {t('signin.footer.open_signup')}{' '}
            <LinkButton onClick={onCreateAccount}>{t('signin.action.create_account')}</LinkButton>
            <span className="auth-footer__sep" aria-hidden="true">
              ·
            </span>
            <LinkButton onClick={onJoinWithCode}>{t('signin.action.join_with_code')}</LinkButton>
          </p>
        )
      }
    >
      <AccountField
        id={`${id}-account`}
        value={account}
        onChange={setAccount}
        inputRef={accountRef}
        autoFocus={mode === 'first'}
        readOnly={busy || returning}
        error={accountError}
        link={
          returning && onChangeAccount !== undefined ? (
            <LinkButton fieldLink onClick={onChangeAccount}>
              {t('signin.action.change_account')}
            </LinkButton>
          ) : null
        }
      />
      <PasswordField
        id={`${id}-password`}
        name="password"
        label={t('signin.field.password')}
        autoComplete="current-password"
        inputRef={password.ref}
        autoFocus={mode !== 'first'}
        readOnly={busy}
        error={passwordError}
        link={
          onForgot !== undefined ? (
            <LinkButton fieldLink onClick={onForgot}>
              {t('signin.action.forgot_password')}
            </LinkButton>
          ) : null
        }
      />
      <div className="auth-row">
        <label className="check">
          <input
            type="checkbox"
            name="stay_signed_in"
            checked={stay}
            disabled={busy}
            onChange={(event) => setStay(event.currentTarget.checked)}
          />
          {t('signin.field.stay_signed_in', { days: policy.absolute_lifetime_days })}
        </label>
      </div>
      <SubmitButton
        label={
          busy
            ? t('signin.action.submitting')
            : retryIn > 0
              ? t('signin.action.retry_in', { seconds: retryIn })
              : t('signin.action.submit')
        }
        busy={busy}
        disabled={retryIn > 0}
      />
      {gate ? (
        <div className="auth-gate-later">
          <button className="button button--quiet" type="button" onClick={onLater}>
            {t('gate.action.later')}
          </button>
        </div>
      ) : null}
    </AuthFrame>
  )
}

// --------------------------------------------------------------------------- #
// sign up
// --------------------------------------------------------------------------- #

interface SignUpProps {
  readonly policy: Policy
  readonly onSignedIn: (account: Account, destination?: string) => void
  readonly onSignIn: () => void
  /** The invite order: the organization first, then the account, then the verification. */
  readonly inviteFirst: boolean
  /** The code a join link carried, already read. */
  readonly invite: Invite | null
  readonly inviteCode: string
}

/**
 * Sign-up: three steps in one sheet.
 *
 * Submitting the account step creates nothing -- it asks the service to send
 * a code. The code and the organization are sent together at the last step,
 * because that is the request the service answers.
 */
export function SignUpSheet({
  policy,
  onSignedIn,
  onSignIn,
  inviteFirst,
  invite,
  inviteCode,
}: SignUpProps): JSX.Element {
  const id = useId()
  const steps = inviteFirst ? INVITE_STEPS : STANDARD_STEPS
  const [index, setIndex] = useState(0)
  const step = steps[index]?.key ?? 'account'
  const [account, setAccount] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [displayNameError, setDisplayNameError] = useState<string | null>(null)
  const displayNameEdited = useRef(false)
  const [stay, setStay] = useState(false)
  const [challenge, setChallenge] = useState<Challenge | null>(null)
  const [cooldown, startCooldown] = useCooldown()
  const [rules, setRules] = useState<RuleStates>(PENDING_RULES)
  const [choice, setChoice] = useState<'create' | 'join'>(inviteFirst ? 'join' : 'create')
  const [organizationName, setOrganizationName] = useState('')
  const [inviteInput, setInviteInput] = useState(inviteCode)
  const [resolved, setResolved] = useState<Invite | null>(invite)
  const [notice, setNotice] = useState<NoticeData | null>(null)
  const [accountError, setAccountError] = useState<string | null>(null)
  const [passwordInvalid, setPasswordInvalid] = useState(false)
  const [codeError, setCodeError] = useState<string | null>(null)
  const [nameError, setNameError] = useState<{ text: string; code: string | null } | null>(null)
  const [inviteError, setInviteError] = useState<{ text: string; code: string | null } | null>(null)
  const [busy, setBusy] = useState(false)
  const [resending, setResending] = useState(false)
  const accountRef = useRef<HTMLInputElement | null>(null)
  const displayNameRef = useRef<HTMLInputElement | null>(null)
  const nameRef = useRef<HTMLInputElement | null>(null)
  const inviteRef = useRef<HTMLInputElement | null>(null)
  const password = useSecretField()
  const code = useSecretField()
  // The password and the code, between the step that asked for them and the
  // request that creates the account. They are not state: nothing re-renders
  // with them and nothing draws them.
  const held = useRef({ password: '', code: '' })

  function goTo(key: string): void {
    setIndex(steps.findIndex((candidate) => candidate.key === key))
  }

  function submitAccount(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy) return
    const typed = password.read()
    const missingAccount = account.trim() === ''
    const missingName = displayName.trim() === ''
    const next = rulesFor(typed, policy)
    setRules(next)
    if (missingAccount || missingName || !rulesMet(next)) {
      setAccountError(missingAccount ? t('signup.error.account_required') : null)
      setDisplayNameError(missingName ? t('account.error.name_required') : null)
      setPasswordInvalid(!rulesMet(next))
      if (missingAccount) accountRef.current?.focus()
      else if (missingName) displayNameRef.current?.focus()
      else password.focus()
      return
    }
    setAccountError(null)
    setDisplayNameError(null)
    setPasswordInvalid(false)
    setNotice(null)
    setBusy(true)
    void accounts.requestCode(account.trim(), 'signup').then(
      (answer) => {
        held.current.password = typed
        password.clear()
        setChallenge(answer)
        startCooldown(answer.resend_after_seconds)
        setBusy(false)
        goTo('verify')
      },
      (error: unknown) => {
        setBusy(false)
        setNotice(serviceNotice(error))
      },
    )
  }

  function submitVerify(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy || challenge === null) return
    const typed = code.read().trim()
    if (typed === '') {
      setCodeError(t('code.error.required'))
      code.focus()
      return
    }
    setCodeError(null)
    setNotice(null)
    if (!inviteFirst) {
      // The organization step comes next, and the code is sent with it.
      held.current.code = typed
      goTo('organization')
      return
    }
    void create(typed, null, resolved?.code ?? inviteInput.trim())
  }

  function submitOrganization(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy) return
    // In the invite order this step comes first, before any code has been
    // asked for: what it submits then is the choice itself, and the account
    // step is next. Only the request that creates the account needs a
    // challenge, and that request is the standard order's last step.
    const creating = !inviteFirst && challenge !== null
    if (choice === 'create') {
      if (organizationName.trim() === '') {
        setNameError({ text: t('signup.error.organization_name_required'), code: null })
        nameRef.current?.focus()
        return
      }
      setNameError(null)
      if (inviteFirst) {
        goTo('account')
        return
      }
      if (creating) void create(held.current.code, organizationName.trim(), null)
      return
    }
    const typed = inviteInput.trim()
    if (typed === '') {
      setInviteError({ text: t('signup.error.invite_code_required'), code: null })
      inviteRef.current?.focus()
      return
    }
    if (resolved === null) {
      // The code is checked first, so the reader sees which organization
      // they are joining before they confirm it.
      setBusy(true)
      void accounts.previewInvite(typed).then(
        (answer) => {
          setBusy(false)
          setResolved(answer)
          setInviteError(null)
        },
        (error: unknown) => {
          setBusy(false)
          setInviteError({ text: t('signup.error.invite_code_invalid.title'), code: quoted(error) })
          setInviteInput('')
          inviteRef.current?.focus()
        },
      )
      return
    }
    if (inviteFirst) {
      goTo('account')
      return
    }
    if (creating) void create(held.current.code, null, resolved.code)
  }

  function create(codeValue: string, name: string | null, inviteValue: string | null): void {
    if (challenge === null) return
    setBusy(true)
    void accounts
      .signUp({
        challenge_id: challenge.challenge_id,
        code: codeValue,
        display_name: displayName.trim() === '' ? initialDisplayName(account) : displayName.trim(),
        password: held.current.password,
        organization_name: name,
        invite_code: inviteValue,
        stay_signed_in: stay,
      })
      .then(
        (answer) => {
          held.current = { password: '', code: '' }
          setBusy(false)
          onSignedIn(answer, account.trim())
        },
        (error: unknown) => {
          setBusy(false)
          held.current.code = ''
          const reason = error instanceof AccountError ? error.reason : ''
          if (isCodeReason(reason)) {
            setIndex(steps.findIndex((candidate) => candidate.key === 'verify'))
            setNotice(codeNotice(reason))
            return
          }
          if (reason === 'organization_name_invalid') {
            setNameError({
              text: t('signup.error.organization_name_refused.title'),
              code: quoted(error),
            })
            nameRef.current?.focus()
            return
          }
          if (reason.startsWith('invite_')) {
            setResolved(null)
            setInviteError({
              text: t('signup.error.invite_code_invalid.title'),
              code: quoted(error),
            })
            setInviteInput('')
            inviteRef.current?.focus()
            return
          }
          setNotice(serviceNotice(error))
        },
      )
  }

  function resend(): void {
    if (resending || busy || challenge === null || cooldown > 0) return
    setResending(true)
    void accounts.resendCode(challenge.challenge_id).then(
      (answer) => {
        setResending(false)
        setChallenge(answer)
        startCooldown(answer.resend_after_seconds)
        setNotice({ tone: 'neutral', title: t('code.notice.resent'), text: null, reason: null })
        code.clear()
        code.focus()
      },
      (error: unknown) => {
        setResending(false)
        if (error instanceof AccountError && error.retryAfter !== null) {
          startCooldown(error.retryAfter)
        }
        setNotice(serviceNotice(error))
      },
    )
  }

  const resendLink = (
    <LinkButton fieldLink onClick={resend} disabled={cooldown > 0 || resending || busy}>
      {cooldown > 0 ? t('code.action.resend_in', { seconds: cooldown }) : t('code.action.resend')}
    </LinkButton>
  )

  if (step === 'account') {
    return (
      <AuthFrame
        id={id}
        title={t('signup.title.account')}
        lead={t('signup.lead.account')}
        notice={notice}
        onSubmit={submitAccount}
        footer={<HaveAccount onSignIn={onSignIn} />}
        rail={<StepRail steps={steps} current={index} />}
      >
        <AccountField
          id={`${id}-account`}
          value={account}
          onChange={(value) => {
            setAccount(value)
            if (!displayNameEdited.current) setDisplayName(initialDisplayName(value))
          }}
          inputRef={accountRef}
          autoFocus
          readOnly={busy}
          error={accountError}
        />
        <Field
          id={`${id}-display-name`}
          label={t('account.field.display_name')}
          error={displayNameError}
          help={displayNameError === null ? t('account.field.display_name.help') : null}
        >
          <input
            className="input"
            id={`${id}-display-name`}
            name="display_name"
            type="text"
            autoComplete="nickname"
            maxLength={40}
            value={displayName}
            readOnly={busy}
            aria-invalid={displayNameError !== null ? true : undefined}
            aria-describedby={displayNameError !== null ? `${id}-display-name-error` : undefined}
            ref={displayNameRef}
            onChange={(event) => {
              displayNameEdited.current = true
              setDisplayName(event.currentTarget.value)
              setDisplayNameError(null)
            }}
          />
        </Field>
        <PasswordField
          id={`${id}-password`}
          name="password"
          label={t('signin.field.password')}
          autoComplete="new-password"
          inputRef={password.ref}
          readOnly={busy}
          invalid={passwordInvalid}
          onTyped={(value) => {
            setRules(rulesFor(value, policy))
            setPasswordInvalid(false)
          }}
          rules={<RulesList rules={rules} policy={policy} />}
        />
        <div className="auth-row">
          <label className="check">
            <input
              type="checkbox"
              name="stay_signed_in"
              checked={stay}
              disabled={busy}
              onChange={(event) => setStay(event.currentTarget.checked)}
            />
            {t('signin.field.stay_signed_in', { days: policy.absolute_lifetime_days })}
          </label>
        </div>
        <SubmitButton
          label={busy ? t('signup.action.sending') : t('signup.action.next')}
          busy={busy}
        />
      </AuthFrame>
    )
  }

  if (step === 'verify') {
    return (
      <AuthFrame
        id={id}
        title={t('signup.title.verify')}
        lead={t('signup.lead.verify', {
          destination: destination(challenge?.destination ?? ''),
          minutes: challenge?.expires_in_minutes ?? policy.code_lifetime_minutes,
        })}
        notice={notice}
        onSubmit={submitVerify}
        rail={<StepRail steps={steps} current={index} />}
        footer={
          <p className="auth-footer">
            <LinkButton
              onClick={() => {
                setNotice(null)
                setCodeError(null)
                goTo('account')
              }}
            >
              {t('signup.action.change_account')}
            </LinkButton>
            <span className="auth-footer__sep" aria-hidden="true">
              ·
            </span>
            {t('signin.footer.have_account')}{' '}
            <LinkButton onClick={onSignIn}>{t('signin.action.submit')}</LinkButton>
          </p>
        }
      >
        <CodeField
          id={`${id}-code`}
          length={policy.code_length}
          inputRef={code.ref}
          autoFocus
          readOnly={busy}
          error={codeError}
          link={resendLink}
        />
        <SubmitButton
          label={
            busy
              ? t('signup.action.verifying')
              : inviteFirst
                ? t('signup.action.verify')
                : t('signup.action.next')
          }
          busy={busy}
        />
      </AuthFrame>
    )
  }

  const joining = choice === 'join'
  const organizationLabel = busy
    ? t('signup.action.entering')
    : joining
      ? resolved === null
        ? t('signup.action.join_organization')
        : inviteFirst
          ? t('signup.action.next')
          : t('signup.action.join_confirm')
      : t('signup.action.create_organization')
  return (
    <AuthFrame
      id={id}
      title={t('signup.title.organization')}
      lead={t('signup.lead.organization')}
      notice={notice}
      onSubmit={submitOrganization}
      footer={inviteFirst ? <HaveAccount onSignIn={onSignIn} /> : null}
      rail={<StepRail steps={steps} current={index} />}
    >
      <div className="choice" role="group" aria-label={t('signup.title.organization')}>
        <button
          className={joining ? 'choice__button' : 'choice__button choice__button--selected'}
          type="button"
          aria-pressed={!joining}
          onClick={() => {
            setChoice('create')
            setInviteError(null)
          }}
        >
          {t('signup.choice.create')}
        </button>
        <button
          className={joining ? 'choice__button choice__button--selected' : 'choice__button'}
          type="button"
          aria-pressed={joining}
          onClick={() => {
            setChoice('join')
            setNameError(null)
          }}
        >
          {t('signup.choice.join')}
        </button>
      </div>
      {joining ? (
        <>
          <Field
            id={`${id}-invite`}
            label={t('signup.field.invite_code')}
            error={inviteError?.text ?? null}
            code={inviteError?.code ?? null}
          >
            <input
              className="input"
              id={`${id}-invite`}
              name="invite_code"
              type="text"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck={false}
              maxLength={32}
              value={inviteInput}
              readOnly={busy}
              autoFocus
              aria-invalid={inviteError !== null ? true : undefined}
              aria-describedby={inviteError !== null ? `${id}-invite-error` : undefined}
              ref={inviteRef}
              onChange={(event) => {
                setInviteInput(event.currentTarget.value)
                setResolved(null)
                setInviteError(null)
              }}
            />
          </Field>
          {resolved !== null ? (
            <p className="resolved">
              <Icon name="check" />
              {t('signup.join.resolved', { organization: resolved.organization_display_name })}
            </p>
          ) : null}
        </>
      ) : (
        <Field
          id={`${id}-org`}
          label={t('signup.field.organization_name')}
          error={nameError?.text ?? null}
          code={nameError?.code ?? null}
          help={nameError === null ? t('signup.field.organization_name.help') : null}
        >
          <input
            className="input"
            id={`${id}-org`}
            name="organization_name"
            type="text"
            autoComplete="organization"
            maxLength={60}
            value={organizationName}
            readOnly={busy}
            autoFocus
            aria-invalid={nameError !== null ? true : undefined}
            aria-describedby={nameError !== null ? `${id}-org-error` : undefined}
            ref={nameRef}
            onChange={(event) => {
              setOrganizationName(event.currentTarget.value)
              setNameError(null)
            }}
          />
        </Field>
      )}
      <p className="field__help auth-sharing">{TEXT.accountMore.sharing}</p>
      <SubmitButton label={organizationLabel} busy={busy} />
    </AuthFrame>
  )
}

// --------------------------------------------------------------------------- #
// password recovery
// --------------------------------------------------------------------------- #

interface RecoveryProps {
  readonly policy: Policy
  /** The password was reset; every session has ended. */
  readonly onReset: (account: string) => void
  readonly onSignIn: () => void
}

/**
 * Password recovery: two steps.
 *
 * The first step answers the same way for every account, so the page cannot
 * be asked whether an account exists. A reset ends every session on every
 * device, which is why the reader signs in again afterwards.
 */
export function RecoverySheet({ policy, onReset, onSignIn }: RecoveryProps): JSX.Element {
  const id = useId()
  const [index, setIndex] = useState(0)
  const [account, setAccount] = useState('')
  const [challenge, setChallenge] = useState<Challenge | null>(null)
  const [cooldown, startCooldown] = useCooldown()
  const [rules, setRules] = useState<RuleStates>(PENDING_RULES)
  const [notice, setNotice] = useState<NoticeData | null>(null)
  const [accountError, setAccountError] = useState<string | null>(null)
  const [codeError, setCodeError] = useState<string | null>(null)
  const [passwordInvalid, setPasswordInvalid] = useState(false)
  const [busy, setBusy] = useState(false)
  const [resending, setResending] = useState(false)
  const accountRef = useRef<HTMLInputElement | null>(null)
  const password = useSecretField()
  const code = useSecretField()

  function submitRequest(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy) return
    if (account.trim() === '') {
      setAccountError(t('signin.error.account_required'))
      accountRef.current?.focus()
      return
    }
    setAccountError(null)
    setNotice(null)
    setBusy(true)
    void accounts.requestCode(account.trim(), 'recovery').then(
      (answer) => {
        setChallenge(answer)
        startCooldown(answer.resend_after_seconds)
        setBusy(false)
        setIndex(1)
      },
      (error: unknown) => {
        setBusy(false)
        setNotice(serviceNotice(error))
      },
    )
  }

  function submitReset(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy || challenge === null) return
    const typedCode = code.read().trim()
    const typed = password.read()
    const next = rulesFor(typed, policy)
    setRules(next)
    if (typedCode === '' || !rulesMet(next)) {
      setCodeError(typedCode === '' ? t('code.error.required') : null)
      setPasswordInvalid(!rulesMet(next))
      if (typedCode === '') code.focus()
      else password.focus()
      return
    }
    setCodeError(null)
    setPasswordInvalid(false)
    setNotice(null)
    setBusy(true)
    void accounts.recover(challenge.challenge_id, typedCode, typed).then(
      () => {
        setBusy(false)
        onReset(account.trim())
      },
      (error: unknown) => {
        setBusy(false)
        const reason = error instanceof AccountError ? error.reason : ''
        if (isCodeReason(reason)) {
          setNotice(codeNotice(reason))
          code.clear()
          password.clear()
          code.focus()
          return
        }
        setNotice(serviceNotice(error))
      },
    )
  }

  function resend(): void {
    if (resending || busy || challenge === null || cooldown > 0) return
    setResending(true)
    void accounts.resendCode(challenge.challenge_id).then(
      (answer) => {
        setResending(false)
        setChallenge(answer)
        startCooldown(answer.resend_after_seconds)
        setNotice({ tone: 'neutral', title: t('code.notice.resent'), text: null, reason: null })
        code.clear()
        code.focus()
      },
      (error: unknown) => {
        setResending(false)
        if (error instanceof AccountError && error.retryAfter !== null) {
          startCooldown(error.retryAfter)
        }
        setNotice(serviceNotice(error))
      },
    )
  }

  if (index === 0) {
    return (
      <AuthFrame
        id={id}
        title={t('recover.title.request')}
        lead={t('recover.lead.request')}
        notice={notice}
        onSubmit={submitRequest}
        footer={<HaveAccount onSignIn={onSignIn} />}
        rail={<StepRail steps={RECOVER_STEPS} current={0} />}
      >
        <AccountField
          id={`${id}-account`}
          value={account}
          onChange={setAccount}
          inputRef={accountRef}
          autoFocus
          readOnly={busy}
          error={accountError}
        />
        <SubmitButton
          label={busy ? t('signup.action.sending') : t('recover.action.send')}
          busy={busy}
        />
      </AuthFrame>
    )
  }

  return (
    <AuthFrame
      id={id}
      title={t('recover.title.reset')}
      lead={t('recover.lead.reset', {
        destination: destination(challenge?.destination ?? ''),
        minutes: challenge?.expires_in_minutes ?? policy.code_lifetime_minutes,
      })}
      notice={notice}
      onSubmit={submitReset}
      footer={<HaveAccount onSignIn={onSignIn} />}
      rail={<StepRail steps={RECOVER_STEPS} current={1} />}
    >
      <CodeField
        id={`${id}-code`}
        length={policy.code_length}
        inputRef={code.ref}
        autoFocus
        readOnly={busy}
        error={codeError}
        link={
          <LinkButton fieldLink onClick={resend} disabled={cooldown > 0 || resending || busy}>
            {cooldown > 0
              ? t('code.action.resend_in', { seconds: cooldown })
              : t('code.action.resend')}
          </LinkButton>
        }
      />
      <PasswordField
        id={`${id}-new`}
        name="new_password"
        label={t('account.field.new_password')}
        autoComplete="new-password"
        inputRef={password.ref}
        readOnly={busy}
        invalid={passwordInvalid}
        onTyped={(value) => {
          setRules(rulesFor(value, policy))
          setPasswordInvalid(false)
        }}
        rules={<RulesList rules={rules} policy={policy} />}
      />
      <SubmitButton
        label={busy ? t('recover.action.resetting') : t('recover.action.reset')}
        busy={busy}
      />
    </AuthFrame>
  )
}

// --------------------------------------------------------------------------- #
// an invite code, met while signed in
// --------------------------------------------------------------------------- #

interface JoinRefusedProps {
  /** The organization the code is for, when the service could read the code. */
  readonly organization: string | null
  /** The reader's own organization. */
  readonly own: string
  readonly reason: string
  readonly onClose: () => void
}

/**
 * The sheet a signed-in reader meets an invite code on.
 *
 * An account belongs to one organization, so a code for another one is
 * refused: the sheet says which organization the code is for, which one the
 * reader is already in, and the service's own reason. Nothing changes, and
 * closing the sheet leaves the page where it was.
 */
export function JoinRefusedSheet({
  organization,
  own,
  reason,
  onClose,
}: JoinRefusedProps): JSX.Element {
  const id = useId()
  const inOrganization = reason === 'already_member'
  return (
    <div className="gate-backdrop">
      <div className="auth-desk">
        <div className="auth-stack">
          <div
            className="auth-sheet auth-sheet--gate"
            role="dialog"
            aria-modal="true"
            aria-labelledby={`${id}-title`}
          >
            <div className="auth-id">
              <span className="mark" aria-hidden="true" />
              <span className="auth-id__name">{BRAND}</span>
              <span className="auth-id__desc">{t('app.descriptor')}</span>
            </div>
            <h1 className="auth-title" id={`${id}-title`}>
              {t('join.title')}
            </h1>
            <p className="auth-lead">
              {organization === null
                ? t('signup.error.invite_code_invalid.title')
                : t('join.lead', { organization })}
            </p>
            <Notice
              notice={{
                tone: 'danger',
                title: inOrganization
                  ? t('join.refused.title')
                  : t('signup.error.invite_code_invalid.title'),
                text: inOrganization ? t('join.refused.body', { organization: own }) : null,
                reason,
              }}
            />
            <button className="button button--block" type="button" autoFocus onClick={onClose}>
              {t('join.action.ok')}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

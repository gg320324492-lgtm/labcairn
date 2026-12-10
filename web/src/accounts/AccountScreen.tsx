/**
 * The account screen: the reader's own name, organization, password and
 * session.
 *
 * **Four tabs, one panel at a time.** The tab bar is a `tablist` with a
 * roving tabindex: the arrow keys move the selection, and the open tab is in
 * the page's address, so a reload and the back button keep it. With tabs the
 * longest panel fits the window without scrolling, and the reader does one
 * thing at a time.
 *
 * **What each tab holds is the design's.** The identity tab is the monogram,
 * the display name and the facts; the organization tab is three facts and one
 * rule, with no field on it; the password tab is the two password fields and
 * the checklist; the session tab is the current session and the way out.
 *
 * **A number is the service's.** The password's least and greatest length
 * come from the policy the root read, and the dates are the service's own
 * timestamps, drawn in the reader's own time.
 */

import { useId, useRef, useState } from 'react'
import type { FormEvent, JSX, KeyboardEvent, ReactNode } from 'react'

import { AccountError, accounts } from './client'
import {
  Notice,
  PENDING_RULES,
  PasswordField,
  RulesList,
  rulesFor,
  rulesMet,
  useSecretField,
} from './controls'
import type { NoticeData, RuleStates } from './controls'
import { t } from './copy'
import { Avatar } from './Avatar'
import { Icon, Spinner } from './Icons'
import type { Account, Policy } from './types'

/** The four tabs, in the order the bar draws them. */
export const ACCOUNT_TABS = ['identity', 'organization', 'password', 'session'] as const

/** One tab of the account screen. */
export type AccountTab = (typeof ACCOUNT_TABS)[number]

/** The tab an address names, or the first one. */
export function tabFromHash(hash: string): AccountTab {
  const named = hash.replace(/^#\/account\/?/, '')
  const found = ACCOUNT_TABS.find((tab) => tab === named)
  return found ?? 'identity'
}

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

/** A date the service sent, as the reader's own day. */
function day(iso: string): string {
  const date = new Date(iso)
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** A moment the service sent, as the reader's own day and minute. */
function moment(iso: string): string {
  const date = new Date(iso)
  return `${day(iso)} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** The service's reason code, with its own sentence beside it when it sent one. */
function quoted(error: unknown): string | null {
  if (!(error instanceof AccountError)) return null
  return error.detail === '' ? error.reason : `${error.reason} — ${error.detail}`
}

interface Message {
  readonly ok: boolean
  readonly text: string
  readonly code: string | null
}

interface AccountScreenProps {
  readonly account: Account
  readonly policy: Policy
  readonly tab: AccountTab
  readonly onTab: (tab: AccountTab) => void
  readonly onUpdated: (account: Account) => void
  readonly onSignedOut: () => void
  /** Where the reader came from, so the page can offer the way back. */
  readonly backHref: string
  /** The session banner, when the frame has one to show above the page head. */
  readonly banner: ReactNode
}

/** The account screen. */
export function AccountScreen({
  account,
  policy,
  tab,
  onTab,
  onUpdated,
  onSignedOut,
  backHref,
  banner,
}: AccountScreenProps): JSX.Element {
  const id = useId()
  const tabRefs = useRef(new Map<AccountTab, HTMLButtonElement>())

  function move(from: AccountTab, step: number): void {
    const index = ACCOUNT_TABS.indexOf(from)
    const next = ACCOUNT_TABS[(index + step + ACCOUNT_TABS.length) % ACCOUNT_TABS.length]
    if (next === undefined) return
    onTab(next)
    tabRefs.current.get(next)?.focus()
  }

  function onTabKey(event: KeyboardEvent<HTMLButtonElement>, current: AccountTab): void {
    if (event.key === 'ArrowRight') move(current, 1)
    else if (event.key === 'ArrowLeft') move(current, -1)
    else if (event.key === 'Home') move(current, -ACCOUNT_TABS.indexOf(current))
    else if (event.key === 'End')
      move(current, ACCOUNT_TABS.length - 1 - ACCOUNT_TABS.indexOf(current))
    else return
    event.preventDefault()
  }

  const labels: Readonly<Record<AccountTab, string>> = {
    identity: t('account.tab.identity'),
    organization: t('account.tab.organization'),
    password: t('account.tab.password'),
    session: t('account.tab.session'),
  }

  return (
    <main className="account-screen">
      <div className="account-screen__inner">
        {banner}
        <header className="page-head">
          <p className="page-head__eyebrow">{t('account.eyebrow')}</p>
          <h1 className="page-head__title">{t('account.title')}</h1>
          <p className="page-head__lead">{t('account.lead')}</p>
          <a className="back-link link" href={backHref}>
            <Icon name="back" />
            {t('account.action.back_to_project')}
          </a>
        </header>
        <div className="tabs" role="tablist" aria-label={t('account.title')}>
          {ACCOUNT_TABS.map((candidate) => (
            <button
              key={candidate}
              className={candidate === tab ? 'tabs__tab tabs__tab--selected' : 'tabs__tab'}
              role="tab"
              type="button"
              id={`${id}-tab-${candidate}`}
              aria-selected={candidate === tab}
              aria-controls={`${id}-panel-${candidate}`}
              tabIndex={candidate === tab ? 0 : -1}
              ref={(node) => {
                if (node !== null) tabRefs.current.set(candidate, node)
                else tabRefs.current.delete(candidate)
              }}
              onClick={() => onTab(candidate)}
              onKeyDown={(event) => onTabKey(event, candidate)}
            >
              {labels[candidate]}
            </button>
          ))}
        </div>
        <section
          className="panel"
          role="tabpanel"
          id={`${id}-panel-identity`}
          aria-labelledby={`${id}-tab-identity`}
          tabIndex={0}
          hidden={tab !== 'identity'}
        >
          <IdentityPanel account={account} onUpdated={onUpdated} />
        </section>
        <section
          className="panel"
          role="tabpanel"
          id={`${id}-panel-organization`}
          aria-labelledby={`${id}-tab-organization`}
          tabIndex={0}
          hidden={tab !== 'organization'}
        >
          <OrganizationPanel account={account} />
        </section>
        <section
          className="panel"
          role="tabpanel"
          id={`${id}-panel-password`}
          aria-labelledby={`${id}-tab-password`}
          tabIndex={0}
          hidden={tab !== 'password'}
        >
          <PasswordPanel policy={policy} />
        </section>
        <section
          className="panel"
          role="tabpanel"
          id={`${id}-panel-session`}
          aria-labelledby={`${id}-tab-session`}
          tabIndex={0}
          hidden={tab !== 'session'}
        >
          <div className="session-row">
            <div>
              <p className="session-row__title">{t('account.session.current')}</p>
              <p className="session-row__meta">
                {t('account.session.signed_in_at', { time: moment(account.session.created_at) })}
              </p>
            </div>
            <button className="button" type="button" onClick={onSignedOut}>
              {t('account.action.sign_out')}
            </button>
          </div>
        </section>
      </div>
    </main>
  )
}

// --------------------------------------------------------------------------- #
// identity
// --------------------------------------------------------------------------- #

function IdentityPanel({
  account,
  onUpdated,
}: {
  readonly account: Account
  readonly onUpdated: (account: Account) => void
}): JSX.Element {
  const id = useId()
  const [name, setName] = useState(account.display_name)
  const [savedName, setSavedName] = useState(account.display_name)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<Message | null>(null)
  const [waiting, setWaiting] = useState<NoticeData | null>(null)
  const field = useRef<HTMLInputElement | null>(null)

  // The account the screen draws changed under it -- a rename, or a sign-in
  // as another account -- so the field shows what is saved again. The
  // adjustment is made while rendering, before the field is drawn, so the old
  // name is never shown against the new account.
  if (account.display_name !== savedName) {
    setSavedName(account.display_name)
    setName(account.display_name)
  }

  function save(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (saving) return
    if (name.trim() === '') {
      setMessage({ ok: false, text: t('account.error.name_required'), code: null })
      field.current?.focus()
      return
    }
    setMessage(null)
    setWaiting(null)
    setSaving(true)
    void accounts.updateName(name.trim()).then(
      (answer) => {
        setSaving(false)
        setName(answer.display_name)
        setMessage({ ok: true, text: t('account.status.name_saved'), code: null })
        onUpdated(answer)
      },
      (error: unknown) => {
        setSaving(false)
        if (error instanceof AccountError) {
          setMessage({
            ok: false,
            text: t('account.error.name_refused.title'),
            code: quoted(error),
          })
        } else {
          // A name is not a credential, so what was typed is kept.
          setWaiting({
            tone: 'warn',
            title: t('account.error.unreachable.title'),
            text: t('account.error.unreachable.body'),
            reason: null,
          })
        }
        field.current?.focus()
      },
    )
  }

  return (
    <>
      <Notice notice={waiting} />
      <form className="identity" noValidate onSubmit={save}>
        <div>
          <Avatar displayName={account.display_name} account={account.destination} size="lg" />
        </div>
        <div className="field">
          <label className="field__label" htmlFor={`${id}-name`}>
            {t('account.field.display_name')}
          </label>
          <div className="field__row">
            <input
              className="input"
              id={`${id}-name`}
              name="display_name"
              type="text"
              autoComplete="nickname"
              maxLength={40}
              value={name}
              readOnly={saving}
              aria-invalid={message !== null && !message.ok ? true : undefined}
              aria-describedby={message !== null ? `${id}-name-message` : undefined}
              ref={field}
              onChange={(event) => {
                setName(event.currentTarget.value)
                setMessage(null)
              }}
              onKeyDown={(event) => {
                if (event.key === 'Escape') {
                  setName(account.display_name)
                  setMessage(null)
                }
              }}
            />
            <button
              className="button"
              type="submit"
              disabled={saving}
              aria-busy={saving ? true : undefined}
            >
              {saving ? <Spinner /> : null}
              {saving ? t('account.action.saving_name') : t('account.action.save_name')}
            </button>
          </div>
          {message !== null ? (
            <p
              className={message.ok ? 'field__message field__message--ok' : 'field__error'}
              id={`${id}-name-message`}
            >
              <Icon name={message.ok ? 'check' : 'x'} />
              <span>{message.text}</span>
              {message.code !== null ? <code className="field__code">{message.code}</code> : null}
            </p>
          ) : (
            <p className="field__help">{t('account.field.display_name.help')}</p>
          )}
        </div>
        <p className="identity__caption">{t('account.avatar.caption')}</p>
      </form>
      <dl className="facts">
        <dt>{t('account.field.account_name')}</dt>
        <dd>
          {account.destination}
          <span className="facts__note">{t('account.field.account_name.note')}</span>
        </dd>
        <dt>{t('account.field.created_at')}</dt>
        <dd>{day(account.created_at)}</dd>
        <dt>{t('account.field.password_changed_at')}</dt>
        <dd>{moment(account.password_changed_at)}</dd>
      </dl>
    </>
  )
}

// --------------------------------------------------------------------------- #
// organization
// --------------------------------------------------------------------------- #

function OrganizationPanel({ account }: { readonly account: Account }): JSX.Element {
  const role =
    account.organization.role === 'owner'
      ? t('account.organization.role.owner')
      : t('account.organization.role.member')
  return (
    <>
      <dl className="facts facts--plain">
        <dt>{t('account.organization.name')}</dt>
        <dd>{account.organization.display_name}</dd>
        <dt>{t('account.organization.role')}</dt>
        <dd>{role}</dd>
      </dl>
      <p className="panel__note">
        <Icon name="info" />
        {t('account.organization.rule')}
      </p>
    </>
  )
}

// --------------------------------------------------------------------------- #
// password
// --------------------------------------------------------------------------- #

function PasswordPanel({ policy }: { readonly policy: Policy }): JSX.Element {
  const id = useId()
  const [rules, setRules] = useState<RuleStates>(PENDING_RULES)
  const [currentError, setCurrentError] = useState<string | null>(null)
  const [newError, setNewError] = useState<string | null>(null)
  const [newInvalid, setNewInvalid] = useState(false)
  const [notice, setNotice] = useState<NoticeData | null>(null)
  const [busy, setBusy] = useState(false)
  const current = useSecretField()
  const next = useSecretField()

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    if (busy) return
    const typedCurrent = current.read()
    const typedNext = next.read()
    const judged = rulesFor(typedNext, policy)
    setRules(judged)
    if (typedCurrent === '' || !rulesMet(judged)) {
      // Both fields are told at once, so one attempt is one answer.
      setCurrentError(typedCurrent === '' ? t('account.error.current_password_required') : null)
      setNewError(typedNext === '' ? t('account.error.new_password_required') : null)
      setNewInvalid(!rulesMet(judged))
      if (typedCurrent === '') current.focus()
      else next.focus()
      return
    }
    setCurrentError(null)
    setNewError(null)
    setNewInvalid(false)
    setNotice(null)
    setBusy(true)
    void accounts.changePassword(typedCurrent, typedNext).then(
      () => {
        setBusy(false)
        current.clear()
        next.clear()
        setRules(PENDING_RULES)
        setNotice({
          tone: 'ok',
          title: t('account.status.password_changed'),
          text: null,
          reason: null,
        })
      },
      (error: unknown) => {
        setBusy(false)
        const reason = error instanceof AccountError ? error.reason : ''
        if (reason === 'current_password_invalid') {
          setNotice({
            tone: 'danger',
            title: t('account.error.current_password_wrong.title'),
            text: t('account.error.current_password_wrong.body'),
            reason,
          })
          current.clear()
          current.focus()
          return
        }
        if (reason === 'password_reused') {
          setNotice({
            tone: 'danger',
            title: t('account.error.password_same.title'),
            text: t('account.error.password_same.body'),
            reason,
          })
          next.clear()
          next.focus()
          return
        }
        if (reason === 'password_too_short' || reason === 'password_too_long') {
          setRules(rulesFor(typedNext, policy))
          setNewInvalid(true)
          next.focus()
          return
        }
        setNotice({
          tone: 'danger',
          title: t('account.error.unreachable.title'),
          text: t('account.error.unreachable.body'),
          reason: null,
        })
      },
    )
  }

  return (
    <>
      <p className="panel__lead">{t('account.password.lead')}</p>
      <Notice notice={notice} />
      <form noValidate onSubmit={submit}>
        <PasswordField
          id={`${id}-current`}
          name="current_password"
          label={t('account.field.current_password')}
          autoComplete="current-password"
          inputRef={current.ref}
          readOnly={busy}
          error={currentError}
        />
        <PasswordField
          id={`${id}-new`}
          name="new_password"
          label={t('account.field.new_password')}
          autoComplete="new-password"
          inputRef={next.ref}
          readOnly={busy}
          invalid={newInvalid}
          error={newError}
          help={t('account.password.help')}
          onTyped={(value) => {
            setRules(rulesFor(value, policy))
            setNewInvalid(false)
            setNewError(null)
          }}
          rules={<RulesList rules={rules} policy={policy} />}
        />
        <button
          className="button button--primary"
          type="submit"
          disabled={busy}
          aria-busy={busy ? true : undefined}
        >
          {busy ? <Spinner /> : null}
          {busy ? t('account.action.changing_password') : t('account.action.change_password')}
        </button>
      </form>
    </>
  )
}

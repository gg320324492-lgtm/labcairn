/**
 * The account screen: identity, organization, password, session.
 *
 * Four tabs, one thing to do at a time. The display name saves explicitly;
 * the password change asks for the current password and then says that the
 * other devices were signed out, which is what the service does. The
 * session tab reads its deadlines from the service, not from a clock this
 * page keeps.
 */

import { useEffect, useId, useState } from 'react'
import type { FormEvent, JSX } from 'react'

import { AccountError, accounts } from './client'
import { Avatar } from './Avatar'
import { ACCOUNT_TEXT, refusedSentence } from './strings'
import type { Account, Invite, Policy } from './types'

type Tab = 'identity' | 'organization' | 'password' | 'session'

interface AccountScreenProps {
  readonly account: Account
  readonly policy: Policy
  readonly onUpdated: (account: Account) => void
  readonly onSignedOut: () => void
  readonly onBack: () => void
}

function when(value: string): string {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(
    new Date(value),
  )
}

function reasonOf(error: unknown): string {
  return error instanceof AccountError ? error.reason : 'network'
}

export function AccountScreen({
  account,
  policy,
  onUpdated,
  onSignedOut,
  onBack,
}: AccountScreenProps): JSX.Element {
  const [tab, setTab] = useState<Tab>('identity')

  return (
    <main className="accounts-screen">
      <header className="accounts-screen__head">
        <p className="accounts-sheet__eyebrow">{ACCOUNT_TEXT.account.eyebrow}</p>
        <h1 className="accounts-screen__title">{ACCOUNT_TEXT.account.title}</h1>
        <p className="accounts-sheet__lead">{ACCOUNT_TEXT.account.lead}</p>
        <button type="button" className="accounts-link" onClick={onBack}>
          {ACCOUNT_TEXT.account.back}
        </button>
      </header>
      <div className="accounts-tabs" role="tablist" aria-label={ACCOUNT_TEXT.account.title}>
        {(
          [
            ['identity', ACCOUNT_TEXT.account.tabIdentity],
            ['organization', ACCOUNT_TEXT.account.tabOrganization],
            ['password', ACCOUNT_TEXT.account.tabPassword],
            ['session', ACCOUNT_TEXT.account.tabSession],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={tab === key}
            className={tab === key ? 'accounts-tab accounts-tab--current' : 'accounts-tab'}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>
      {tab === 'identity' ? <IdentityTab account={account} onUpdated={onUpdated} /> : null}
      {tab === 'organization' ? <OrganizationTab account={account} /> : null}
      {tab === 'password' ? <PasswordTab policy={policy} /> : null}
      {tab === 'session' ? <SessionTab account={account} onSignedOut={onSignedOut} /> : null}
    </main>
  )
}

// --------------------------------------------------------------------------- #
// identity
// --------------------------------------------------------------------------- #

function IdentityTab({
  account,
  onUpdated,
}: {
  readonly account: Account
  readonly onUpdated: (account: Account) => void
}): JSX.Element {
  const [name, setName] = useState(account.display_name)
  const [busy, setBusy] = useState(false)
  const [reason, setReason] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const inputId = useId()

  async function save(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    const trimmed = name.trim()
    if (trimmed.length < 1 || trimmed.length > 40) {
      setReason('display_name_invalid')
      return
    }
    setBusy(true)
    setReason(null)
    try {
      onUpdated(await accounts.updateName(trimmed))
      setSaved(true)
    } catch (error) {
      setReason(reasonOf(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="accounts-panel" aria-label={ACCOUNT_TEXT.account.tabIdentity}>
      <div className="accounts-identity">
        <Avatar displayName={account.display_name} size="large" />
        <p className="accounts-hint">{ACCOUNT_TEXT.account.avatarCaption}</p>
      </div>
      <form className="accounts-form" onSubmit={(event) => void save(event)}>
        <div className="accounts-field">
          <label className="accounts-field__label" htmlFor={inputId}>
            {ACCOUNT_TEXT.account.displayName}
          </label>
          <input
            id={inputId}
            className="accounts-field__input"
            type="text"
            autoComplete="nickname"
            maxLength={40}
            value={name}
            readOnly={busy}
            onChange={(event) => {
              setName(event.target.value)
              setSaved(false)
            }}
          />
          <p className="accounts-hint">{ACCOUNT_TEXT.account.nameHelp}</p>
        </div>
        {reason === null ? null : (
          <p className="accounts-refused" role="alert">
            {refusedSentence(reason)}
            <code className="accounts-refused__code">{reason}</code>
          </p>
        )}
        {saved ? <p className="accounts-accepted">{ACCOUNT_TEXT.account.saved}</p> : null}
        <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
          {busy ? ACCOUNT_TEXT.account.saving : ACCOUNT_TEXT.account.save}
        </button>
      </form>
      <dl className="accounts-facts">
        <dt>{ACCOUNT_TEXT.account.accountLabel}</dt>
        <dd>
          {account.destination}
          <span className="accounts-hint"> {ACCOUNT_TEXT.account.accountFixed}</span>
        </dd>
        <dt>{ACCOUNT_TEXT.account.created}</dt>
        <dd>{when(account.created_at)}</dd>
        <dt>{ACCOUNT_TEXT.account.passwordChanged}</dt>
        <dd>{when(account.password_changed_at)}</dd>
      </dl>
    </section>
  )
}

// --------------------------------------------------------------------------- #
// organization
// --------------------------------------------------------------------------- #

function OrganizationTab({ account }: { readonly account: Account }): JSX.Element {
  const [invites, setInvites] = useState<Invite[] | null>(null)
  const [role, setRole] = useState<'owner' | 'member'>('member')
  const [hours, setHours] = useState(168)
  const [busy, setBusy] = useState(false)
  const [reason, setReason] = useState<string | null>(null)
  const owner = account.organization.role === 'owner'

  useEffect(() => {
    if (!owner) return
    void accounts
      .listInvites()
      .then(setInvites)
      .catch((error: unknown) => setReason(reasonOf(error)))
  }, [owner])

  async function create(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    setBusy(true)
    setReason(null)
    try {
      const invite = await accounts.createInvite(role, hours)
      setInvites((current) => [invite, ...(current ?? [])])
    } catch (error) {
      setReason(reasonOf(error))
    } finally {
      setBusy(false)
    }
  }

  async function revoke(code: string): Promise<void> {
    try {
      await accounts.revokeInvite(code)
      setInvites((current) =>
        (current ?? []).map((invite) =>
          invite.code === code ? { ...invite, revoked: true } : invite,
        ),
      )
    } catch (error) {
      setReason(reasonOf(error))
    }
  }

  return (
    <section className="accounts-panel" aria-label={ACCOUNT_TEXT.account.tabOrganization}>
      <dl className="accounts-facts">
        <dt>{ACCOUNT_TEXT.account.organizationName}</dt>
        <dd>{account.organization.display_name}</dd>
        <dt>{ACCOUNT_TEXT.account.organizationRole}</dt>
        <dd>
          {account.organization.role === 'owner'
            ? ACCOUNT_TEXT.join.owner
            : ACCOUNT_TEXT.join.member}
        </dd>
      </dl>
      {owner ? (
        <>
          <h2 className="accounts-panel__title">{ACCOUNT_TEXT.account.invites}</h2>
          <p className="accounts-hint">{ACCOUNT_TEXT.account.inviteLead}</p>
          <form
            className="accounts-inline accounts-inline--form"
            onSubmit={(event) => void create(event)}
          >
            <label className="accounts-field__label" htmlFor="invite-role">
              {ACCOUNT_TEXT.account.inviteRole}
            </label>
            <select
              id="invite-role"
              className="accounts-field__input"
              value={role}
              onChange={(event) => setRole(event.target.value === 'owner' ? 'owner' : 'member')}
            >
              <option value="member">{ACCOUNT_TEXT.join.member}</option>
              <option value="owner">{ACCOUNT_TEXT.join.owner}</option>
            </select>
            <label className="accounts-field__label" htmlFor="invite-hours">
              {ACCOUNT_TEXT.account.inviteExpiry}
            </label>
            <input
              id="invite-hours"
              className="accounts-field__input accounts-field__input--short"
              type="number"
              min={1}
              max={168}
              value={hours}
              onChange={(event) => setHours(Number(event.target.value))}
            />
            <button type="submit" className="button" disabled={busy} aria-busy={busy}>
              {busy ? ACCOUNT_TEXT.account.inviteCreating : ACCOUNT_TEXT.account.inviteCreate}
            </button>
          </form>
          {reason === null ? null : (
            <p className="accounts-refused" role="alert">
              {refusedSentence(reason)}
              <code className="accounts-refused__code">{reason}</code>
            </p>
          )}
          {invites === null ? null : invites.length === 0 ? (
            <p className="accounts-hint">{ACCOUNT_TEXT.account.noInvites}</p>
          ) : (
            <ul className="accounts-list">
              {invites.map((invite) => (
                <li key={invite.code} className="accounts-list__item">
                  <code className="accounts-invite-code">{invite.code}</code>
                  <span>
                    {invite.role === 'owner' ? ACCOUNT_TEXT.join.owner : ACCOUNT_TEXT.join.member}
                    {' · '}
                    {ACCOUNT_TEXT.account.inviteExpires} {when(invite.expires_at)}
                  </span>
                  {invite.revoked ? (
                    <span className="accounts-hint">{ACCOUNT_TEXT.account.inviteRevoked}</span>
                  ) : (
                    <button
                      type="button"
                      className="accounts-link"
                      onClick={() => void revoke(invite.code)}
                    >
                      {ACCOUNT_TEXT.account.inviteRevoke}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      ) : null}
    </section>
  )
}

// --------------------------------------------------------------------------- #
// password
// --------------------------------------------------------------------------- #

function PasswordTab({ policy }: { readonly policy: Policy }): JSX.Element {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [busy, setBusy] = useState(false)
  const [reason, setReason] = useState<string | null>(null)
  const [changed, setChanged] = useState(false)
  const currentId = useId()
  const nextId = useId()

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    if (next.length < policy.password_min_length) {
      setReason('password_too_short')
      return
    }
    setBusy(true)
    setReason(null)
    setChanged(false)
    try {
      await accounts.changePassword(current, next)
      setChanged(true)
      setCurrent('')
      setNext('')
    } catch (error) {
      setReason(reasonOf(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="accounts-panel" aria-label={ACCOUNT_TEXT.account.tabPassword}>
      <form className="accounts-form" onSubmit={(event) => void submit(event)}>
        <div className="accounts-field">
          <label className="accounts-field__label" htmlFor={currentId}>
            {ACCOUNT_TEXT.account.currentPassword}
          </label>
          <input
            id={currentId}
            className="accounts-field__input"
            type="password"
            name="current-password"
            autoComplete="current-password"
            value={current}
            readOnly={busy}
            onChange={(event) => setCurrent(event.target.value)}
          />
        </div>
        <div className="accounts-field">
          <label className="accounts-field__label" htmlFor={nextId}>
            {ACCOUNT_TEXT.account.newPassword}
          </label>
          <input
            id={nextId}
            className="accounts-field__input"
            type="password"
            name="new-password"
            autoComplete="new-password"
            value={next}
            readOnly={busy}
            onChange={(event) => setNext(event.target.value)}
          />
          <p className="accounts-hint">
            {ACCOUNT_TEXT.account.passwordRule(
              policy.password_min_length,
              policy.password_max_length,
            )}
          </p>
        </div>
        {reason === null ? null : (
          <p className="accounts-refused" role="alert">
            {refusedSentence(reason)}
            <code className="accounts-refused__code">{reason}</code>
          </p>
        )}
        {changed ? (
          <p className="accounts-accepted">{ACCOUNT_TEXT.account.passwordChangedStatus}</p>
        ) : null}
        <button type="submit" className="button accounts-submit" disabled={busy} aria-busy={busy}>
          {busy ? ACCOUNT_TEXT.account.changingPassword : ACCOUNT_TEXT.account.changePassword}
        </button>
      </form>
    </section>
  )
}

// --------------------------------------------------------------------------- #
// session
// --------------------------------------------------------------------------- #

function SessionTab({
  account,
  onSignedOut,
}: {
  readonly account: Account
  readonly onSignedOut: () => void
}): JSX.Element {
  const [busy, setBusy] = useState(false)

  async function signOut(): Promise<void> {
    setBusy(true)
    try {
      await accounts.signOut()
    } finally {
      onSignedOut()
      setBusy(false)
    }
  }

  return (
    <section className="accounts-panel" aria-label={ACCOUNT_TEXT.account.tabSession}>
      <p className="accounts-hint">{ACCOUNT_TEXT.account.sessionLead}</p>
      <dl className="accounts-facts">
        <dt>{ACCOUNT_TEXT.account.sessionIdle}</dt>
        <dd>{when(account.session.idle_expires_at)}</dd>
        <dt>{ACCOUNT_TEXT.account.sessionAbsolute}</dt>
        <dd>{when(account.session.absolute_expires_at)}</dd>
        <dt>{ACCOUNT_TEXT.account.sessionStay}</dt>
        <dd>
          {account.session.stay_signed_in
            ? ACCOUNT_TEXT.account.sessionStayOn
            : ACCOUNT_TEXT.account.sessionStayOff}
        </dd>
      </dl>
      <button
        type="button"
        className="button accounts-submit"
        disabled={busy}
        onClick={() => void signOut()}
      >
        {busy ? ACCOUNT_TEXT.chip.signingOut : ACCOUNT_TEXT.account.signOut}
      </button>
    </section>
  )
}

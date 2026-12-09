/**
 * The account gate: who is signed in, and every surface that depends on it.
 *
 * The root reads the policy and the current account once, then decides what
 * the page is: a signed-out sheet, the account screen, or the workbench.
 * The workbench is a child, so it mounts only for a signed-in account and
 * its own reads are the account's.
 *
 * **Expiry is an event, not a clock the page trusts.** A refused session
 * anywhere in the account client calls the listener here; the gate opens
 * over the page and the page behind it stays mounted, so what a reader had
 * typed is still there when they sign in again. A warning five minutes
 * before the service's stated deadline is computed from that deadline and
 * recomputed when the tab becomes visible.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX, ReactNode } from 'react'

import { accounts, onSessionExpired } from './client'
import { AccountScreen } from './AccountScreen'
import { InviteJoinSheet, RecoverySheet, SignInSheet, SignUpSheet } from './AuthSheets'
import { ACCOUNT_TEXT } from './strings'
import type { Account, Invite, Policy } from './types'

type View = 'signin' | 'signup' | 'recover' | 'join'

export interface AccountContextValue {
  readonly account: Account
  readonly policy: Policy
  readonly signOut: () => Promise<void>
  readonly replaceAccount: (account: Account) => void
}

const AccountContext = createContext<AccountContextValue | null>(null)

/** The signed-in account, for a component that only mounts when one exists. */
export function useAccount(): AccountContextValue {
  const value = useContext(AccountContext)
  if (value === null) throw new Error('useAccount outside AccountsRoot')
  return value
}

/** The account when there is one, `null` while signed out. */
export function useAccountOptional(): AccountContextValue | null {
  return useContext(AccountContext)
}

function joinCodeFromHash(): string | null {
  const hash = window.location.hash
  const prefix = '#/join/'
  return hash.startsWith(prefix) ? decodeURIComponent(hash.slice(prefix.length)) : null
}

function warningMinutes(account: Account, now: number): number | null {
  const deadline = Math.min(
    new Date(account.session.idle_expires_at).getTime(),
    new Date(account.session.absolute_expires_at).getTime(),
  )
  const left = deadline - now
  if (left <= 0 || left > 5 * 60 * 1000) return null
  return Math.max(1, Math.ceil(left / 60000))
}

export function AccountsRoot({ children }: { readonly children: ReactNode }): JSX.Element {
  const [policy, setPolicy] = useState<Policy | null>(null)
  const [account, setAccount] = useState<Account | null>(null)
  const [booting, setBooting] = useState(true)
  const [view, setView] = useState<View>('signin')
  const [invite, setInvite] = useState<Invite | null>(null)
  const [expired, setExpired] = useState(false)
  const [accountRoute, setAccountRoute] = useState(window.location.hash === '#/account')
  const [minutes, setMinutes] = useState<number | null>(null)
  const warnedFor = useRef<string | null>(null)

  const loadInvite = useCallback(async (code: string) => {
    try {
      setInvite(await accounts.previewInvite(code))
    } catch {
      setInvite(null)
    }
    setView('join')
  }, [])

  useEffect(() => {
    let live = true
    void accounts
      .policy()
      .then((answer) => {
        if (live) setPolicy(answer)
      })
      .catch(() => {
        if (live) setPolicy(null)
      })
    void accounts
      .me()
      .then((answer) => {
        if (!live) return
        setAccount(answer)
        setBooting(false)
      })
      .catch(() => {
        if (!live) return
        setBooting(false)
        const code = joinCodeFromHash()
        if (code !== null) void loadInvite(code)
      })
    const stop = onSessionExpired(() => setExpired(true))
    function onHash(): void {
      setAccountRoute(window.location.hash === '#/account')
    }
    window.addEventListener('hashchange', onHash)
    return () => {
      live = false
      stop()
      window.removeEventListener('hashchange', onHash)
    }
  }, [loadInvite])

  // The warning is computed from the service's deadline, and the tab's
  // visibility is a reason to recompute: a sleeping laptop must not turn the
  // five-minute warning into none.
  useEffect(() => {
    if (account === null) {
      setMinutes(null)
      return
    }
    function tick(): void {
      if (account === null) return
      const remaining = warningMinutes(account, Date.now())
      if (remaining !== null && warnedFor.current !== account.session.session_id) {
        warnedFor.current = account.session.session_id
      }
      setMinutes(remaining)
    }
    tick()
    const timer = window.setInterval(tick, 30_000)
    document.addEventListener('visibilitychange', tick)
    return () => {
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', tick)
    }
  }, [account])

  const signOut = useCallback(async () => {
    try {
      await accounts.signOut()
    } catch {
      // The session may already be gone; forgetting it here is still right.
    }
    setAccount(null)
    setExpired(false)
    warnedFor.current = null
    window.location.hash = ''
  }, [])

  const context = useMemo<AccountContextValue | null>(
    () =>
      account === null
        ? null
        : {
            account,
            policy: policy ?? fallbackPolicy(),
            signOut,
            replaceAccount: setAccount,
          },
    [account, policy, signOut],
  )

  if (booting) {
    return (
      <main className="accounts-loading" aria-live="polite">
        {ACCOUNT_TEXT.loading}
      </main>
    )
  }

  if (policy === null) {
    return (
      <main className="accounts-loading" aria-live="polite">
        <p className="accounts-refused" role="alert">
          {ACCOUNT_TEXT.signIn.closed}
          <code className="accounts-refused__code">service_unreachable</code>
        </p>
      </main>
    )
  }

  if (account === null) {
    const common = {
      policy,
      go: setView,
      invite,
      onSignedIn: (next: Account) => {
        setAccount(next)
        setExpired(false)
        setView('signin')
        setInvite(null)
      },
    } as const
    return (
      <main className="accounts-auth">
        {view === 'signin' ? <SignInSheet {...common} /> : null}
        {view === 'signup' ? <SignUpSheet {...common} /> : null}
        {view === 'recover' ? <RecoverySheet {...common} /> : null}
        {view === 'join' ? <InviteJoinSheet {...common} /> : null}
      </main>
    )
  }

  const value = context ?? {
    account,
    policy,
    signOut,
    replaceAccount: setAccount,
  }

  return (
    <AccountContext.Provider value={value}>
      {accountRoute ? (
        <AccountScreen
          account={account}
          policy={policy}
          onUpdated={(next) => setAccount(next)}
          onSignedOut={() => void signOut()}
          onBack={() => {
            window.location.hash = ''
          }}
        />
      ) : (
        children
      )}
      {minutes !== null && !expired ? (
        <div className="accounts-banner" role="alert">
          <span>{ACCOUNT_TEXT.expiry.title(minutes)}</span>
          <span className="accounts-banner__body">{ACCOUNT_TEXT.expiry.body}</span>
          <button
            type="button"
            className="button"
            onClick={() => {
              void accounts
                .extend()
                .then((session) => {
                  setAccount((current) => (current === null ? current : { ...current, session }))
                  warnedFor.current = session.session_id
                  setMinutes(null)
                })
                .catch(() => setExpired(true))
            }}
          >
            {ACCOUNT_TEXT.expiry.continue}
          </button>
          <button type="button" className="accounts-link" onClick={() => void signOut()}>
            {ACCOUNT_TEXT.expiry.signOut}
          </button>
        </div>
      ) : null}
      {expired ? (
        <div
          className="accounts-gate"
          role="dialog"
          aria-modal="true"
          aria-label={ACCOUNT_TEXT.gate.title}
        >
          <div className="accounts-gate__panel">
            <p className="accounts-notice">{ACCOUNT_TEXT.gate.body}</p>
            <SignInSheet
              policy={policy}
              go={() => {
                setExpired(false)
                setAccount(null)
              }}
              invite={null}
              onSignedIn={(next) => {
                setAccount(next)
                setExpired(false)
                void accounts
                  .me()
                  .then(setAccount)
                  .catch(() => setAccount(null))
              }}
            />
          </div>
        </div>
      ) : null}
    </AccountContext.Provider>
  )
}

/** The policy a screen gets before the service answered; never a rule. */
function fallbackPolicy(): Policy {
  return {
    password_min_length: 12,
    password_max_length: 128,
    code_length: 6,
    code_lifetime_minutes: 10,
    resend_cooldown_seconds: 60,
    max_code_attempts: 5,
    idle_timeout_minutes: 120,
    absolute_lifetime_days: 30,
  }
}

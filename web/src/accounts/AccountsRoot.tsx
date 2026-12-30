/**
 * The account gate: who is signed in, and every surface that depends on it.
 *
 * **What the root decides.** It reads the policy and the current account
 * once, then decides what the page is: a signed-out sheet, the account
 * screen, or the workbench. The workbench is a child, so it mounts only for
 * a signed-in account and its own reads are the account's.
 *
 * **Expiry is an event, not a clock the page trusts.** A refused session
 * anywhere in the account client calls the listener here, and the gate opens
 * over the page; the page behind it stays mounted, so what a reader had
 * typed is still there when they sign in again. "Later" dismisses the gate
 * for now: the page is read-only, a banner says so, and the chip reopens the
 * gate. The warning five minutes before the service's stated deadline is
 * computed from that deadline and recomputed when the tab becomes visible.
 *
 * **Nothing is written to browser storage.** The account this tab last
 * signed in as is remembered in memory, so the sign-in screen after a
 * sign-out can offer it; a reload forgets it.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX, ReactNode } from 'react'

import { forgetSessionToken } from '../api/session'
import { AccountError, accounts, onSessionExpired } from './client'
import { AccountScreen, tabFromHash } from './AccountScreen'
import { JoinRefusedSheet, RecoverySheet, SignInSheet, SignUpSheet } from './AuthSheets'
import { Notice } from './controls'
import type { NoticeData } from './controls'
import { BRAND, t } from './copy'
import { Spinner } from './Icons'
import { ExpiredBanner, ExpiryBanner } from './SessionNotice'
import type { Account, Invite, Policy } from './types'

type View = 'signin' | 'signup' | 'recover'

/** What an ended session looks like: the gate is open, or it was dismissed for now. */
type Expired = 'no' | 'gate' | 'later'

export interface AccountContextValue {
  readonly account: Account
  readonly policy: Policy
  readonly signOut: () => Promise<void>
  readonly replaceAccount: (account: Account) => void
  /** The session has ended: the gate is open, or it was dismissed and the page is read-only. */
  readonly expired: boolean
  /** Open the gate again over the read-only page. */
  readonly reopenGate: () => void
}

export const AccountContext = createContext<AccountContextValue | null>(null)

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

const JOIN_PREFIX = '#/join/'
const WARNING_MS = 5 * 60 * 1000

function isAccountHash(hash: string): boolean {
  return hash === '#/account' || hash.startsWith('#/account/')
}

/** The invite code a join link carries, or `null` when the address is not one. */
function joinCodeFromHash(hash: string): string | null {
  if (!hash.startsWith(JOIN_PREFIX)) return null
  try {
    const code = decodeURIComponent(hash.slice(JOIN_PREFIX.length))
    return code === '' ? null : code
  } catch {
    return null
  }
}

/** The workbench screen an address names, or `null` when it names an account surface. */
function workbenchHash(hash: string): string | null {
  if (isAccountHash(hash) || hash.startsWith(JOIN_PREFIX)) return null
  return hash === '' ? '#/manuscripts' : hash
}

function deadlineOf(account: Account): number {
  return Math.min(
    new Date(account.session.idle_expires_at).getTime(),
    new Date(account.session.absolute_expires_at).getTime(),
  )
}

/** The minutes the warning names, or `null` when it is not time to warn. */
function warningMinutes(account: Account, now: number): number | null {
  const left = deadlineOf(account) - now
  if (left <= 0 || left > WARNING_MS) return null
  return Math.max(1, Math.ceil(left / 60000))
}

/**
 * What the gate, and the sign-in screen, say about a session that has ended.
 *
 * The gate carries the one sentence: its own lead already says what happens
 * next. The sign-in screen, which has no such lead, carries the second.
 */
function sessionNotice(reason: string | null, withBody: boolean): NoticeData {
  if (reason === 'session_revoked') {
    return { tone: 'neutral', title: t('signin.notice.revoked'), text: null, reason: null }
  }
  return {
    tone: 'warn',
    title: t('signin.notice.expired.title'),
    text: withBody ? t('signin.notice.expired.body') : null,
    reason: null,
  }
}

/** The product's identity, at the top left of every sheet. */
function Identity(): JSX.Element {
  return (
    <div className="auth-id">
      <span className="mark" aria-hidden="true" />
      <span className="auth-id__name">{BRAND}</span>
      <span className="auth-id__desc">{t('app.descriptor')}</span>
    </div>
  )
}

/** The sheet while the page is still finding out who is signed in. */
function Checking(): JSX.Element {
  return (
    <main className="auth-desk">
      <div className="auth-stack">
        <div className="auth-sheet">
          <Identity />
          <p className="auth-checking" role="status">
            <Spinner />
            {t('signin.action.checking')}
          </p>
        </div>
      </div>
    </main>
  )
}

/** The sheet when the service could not be reached at all. */
function Unreachable(): JSX.Element {
  return (
    <main className="auth-desk">
      <div className="auth-stack">
        <div className="auth-sheet">
          <Identity />
          <h1 className="auth-title">{t('signin.title')}</h1>
          <p className="auth-lead">{t('signin.lead.first')}</p>
          <Notice
            notice={{
              tone: 'danger',
              title: t('signin.error.unreachable.title'),
              text: t('signin.error.unreachable.body'),
              reason: null,
            }}
          />
        </div>
        <p className="auth-footnote">{t('signin.footnote')}</p>
      </div>
    </main>
  )
}

export function AccountsRoot({ children }: { readonly children: ReactNode }): JSX.Element {
  const [policy, setPolicy] = useState<Policy | null>(null)
  const [account, setAccount] = useState<Account | null>(null)
  const [booting, setBooting] = useState(true)
  const [view, setView] = useState<View>('signin')
  const [inviteFirst, setInviteFirst] = useState(false)
  const [invite, setInvite] = useState<Invite | null>(null)
  const [inviteCode, setInviteCode] = useState('')
  const [remembered, setRemembered] = useState('')
  const [returning, setReturning] = useState(false)
  // The full account identifier is only known when this tab typed it; the
  // service masks it in every response. It is kept in memory, beside the id
  // it belongs to, so a returning sign-in submits the real identifier and a
  // masked display value is never sent as one.
  const [rememberedAccountId, setRememberedAccountId] = useState<string | null>(null)
  const [signInNotice, setSignInNotice] = useState<NoticeData | null>(null)
  const [expired, setExpired] = useState<Expired>('no')
  const [expiredReason, setExpiredReason] = useState<string | null>(null)
  const [hash, setHash] = useState(() => window.location.hash)
  const [minutes, setMinutes] = useState<number | null>(null)
  const [extending, setExtending] = useState(false)
  const [joinRefusal, setJoinRefusal] = useState<{
    readonly organization: string | null
    readonly reason: string
  } | null>(null)
  const accountRef = useRef<Account | null>(null)
  // The workbench screen to come back to. It is state, because the account
  // screen draws it as the back link; the ref holds the same value for the
  // callbacks that navigate, which are not re-created when it changes.
  const [backHref, setBackHref] = useState(
    () => workbenchHash(window.location.hash) ?? '#/manuscripts',
  )
  const lastScreen = useRef(backHref)
  const pageTitle = useRef(document.title)

  const replaceAccount = useCallback((next: Account) => {
    accountRef.current = next
    setAccount(next)
  }, [])

  /** A join link: the invite order of sign-up when signed out, the refusal when signed in. */
  const openJoin = useCallback((code: string, signedIn: boolean) => {
    if (!signedIn) {
      setInviteCode(code)
      setInviteFirst(true)
      setView('signup')
      void accounts.previewInvite(code).then(
        (found) => setInvite(found),
        () => setInvite(null),
      )
      return
    }
    // An account belongs to one organization, so the service is asked and
    // its refusal is what the sheet quotes. The code is read first, so the
    // sheet can say which organization the code is for. A refusal is drawn
    // over the organization tab, where the rule it breaks is written.
    const refuse = (organization: string | null, error: unknown): void => {
      window.location.hash = '#/account/organization'
      setJoinRefusal({
        organization,
        reason: error instanceof AccountError ? error.reason : 'network',
      })
    }
    void accounts.previewInvite(code).then(
      (found) => {
        void accounts.join(code).then(
          (answer) => {
            accountRef.current = answer
            setAccount(answer)
            window.location.hash = lastScreen.current
          },
          (error: unknown) => refuse(found.organization_display_name, error),
        )
      },
      (error: unknown) => refuse(null, error),
    )
  }, [])

  // The first read: the policy, the current account, and a join link.
  useEffect(() => {
    let live = true
    void accounts.policy().then(
      (answer) => {
        if (live) setPolicy(answer)
      },
      () => {
        if (live) setPolicy(null)
      },
    )
    void accounts.me().then(
      (answer) => {
        if (!live) return
        accountRef.current = answer
        setAccount(answer)
        setBooting(false)
        const code = joinCodeFromHash(window.location.hash)
        if (code !== null) openJoin(code, true)
      },
      (error: unknown) => {
        if (!live) return
        setBooting(false)
        // A session that has ended is not a reader who was never signed in:
        // the sign-in screen says the session expired rather than nothing.
        if (
          error instanceof AccountError &&
          error.status === 401 &&
          error.reason !== 'session_missing'
        ) {
          setSignInNotice(sessionNotice(error.reason, true))
        }
        const code = joinCodeFromHash(window.location.hash)
        if (code !== null) openJoin(code, false)
      },
    )
    const stop = onSessionExpired((reason) => {
      setExpiredReason(reason)
      setExpired('gate')
    })
    return () => {
      live = false
      stop()
    }
  }, [openJoin])

  // The address: the account screen, a join link, or a workbench screen to
  // come back to.
  useEffect(() => {
    function onHash(): void {
      const next = window.location.hash
      setHash(next)
      const screen = workbenchHash(next)
      if (screen !== null) {
        lastScreen.current = screen
        setBackHref(screen)
        return
      }
      const code = joinCodeFromHash(next)
      if (code !== null) openJoin(code, accountRef.current !== null)
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [openJoin])

  // The warning is computed from the service's deadline, and the tab's
  // visibility is a reason to recompute: a sleeping laptop must not turn the
  // five-minute warning into none.
  //
  // The effect's own body sets no state. The first tick is a task of its own,
  // so the minutes are computed right after the render that mounted the
  // effect, and every later tick is the interval's or the visibility event's.
  // A stale value is never drawn: the banner is only drawn while a session is
  // live, and signing in clears what the last one left.
  useEffect(() => {
    if (account === null || expired !== 'no') return
    let asking = false
    function tick(): void {
      if (account === null) return
      const now = Date.now()
      setMinutes(warningMinutes(account, now))
      if (deadlineOf(account) > now || asking) return
      // The page's clock says the session is over. The service is asked, so
      // that a clock running fast does not draw a gate over a live session,
      // and a network that is merely down does not draw one either.
      asking = true
      void accounts.me().then(
        (answer) => {
          asking = false
          replaceAccount(answer)
        },
        (error: unknown) => {
          asking = false
          if (error instanceof AccountError && error.status === 401) {
            setExpiredReason(error.reason)
            setExpired('gate')
          }
        },
      )
    }
    const first = window.setTimeout(tick, 0)
    const timer = window.setInterval(tick, 30_000)
    document.addEventListener('visibilitychange', tick)
    return () => {
      window.clearTimeout(first)
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', tick)
    }
  }, [account, expired, replaceAccount])

  // The page's title names the screen and the product while an account
  // surface is drawn, and goes back to what it was for the workbench.
  const accountRoute = isAccountHash(hash)
  useEffect(() => {
    let surface: string | null = null
    if (!booting) {
      if (account === null) {
        surface =
          view === 'signup'
            ? t('signup.title.account')
            : view === 'recover'
              ? t('recover.title.request')
              : t('signin.title')
      } else if (accountRoute) {
        surface = t('account.title')
      }
    }
    document.title = surface === null ? pageTitle.current : `${surface} · ${BRAND}`
  }, [booting, account, view, accountRoute])

  const signedIn = useCallback(
    (next: Account, destination?: string) => {
      // A new account may be a different organization; the service token and
      // the session path are read again for it rather than reused.
      forgetSessionToken()
      accountRef.current = next
      setAccount(next)
      setExpired('no')
      setExpiredReason(null)
      setMinutes(null)
      setSignInNotice(null)
      setReturning(false)
      const typed = destination?.trim() ?? ''
      if (typed !== '') {
        setRememberedAccountId(next.account_id)
        setRemembered(typed)
      } else if (rememberedAccountId !== next.account_id) {
        setRememberedAccountId(null)
        setRemembered('')
      }
      setView('signin')
      setInvite(null)
      setInviteFirst(false)
      setInviteCode('')
      if (workbenchHash(window.location.hash) === null) window.location.hash = lastScreen.current
    },
    [rememberedAccountId],
  )

  const signOut = useCallback(async () => {
    const current = accountRef.current
    const destination =
      current !== null && rememberedAccountId === current.account_id ? remembered : ''
    try {
      await accounts.signOut()
    } catch {
      // The session may already be gone; forgetting it here is still right.
    }
    forgetSessionToken()
    accountRef.current = null
    setAccount(null)
    setExpired('no')
    setMinutes(null)
    setJoinRefusal(null)
    if (destination === '') {
      setRememberedAccountId(null)
      setRemembered('')
    } else {
      setRemembered(destination)
    }
    setReturning(destination !== '')
    setSignInNotice({
      tone: 'neutral',
      title: t('signin.notice.signed_out'),
      text: null,
      reason: null,
    })
    setView('signin')
    if (window.location.hash !== '') window.location.hash = ''
  }, [remembered, rememberedAccountId])

  const extend = useCallback(async () => {
    const current = accountRef.current
    if (current === null) return
    setExtending(true)
    try {
      const session = await accounts.extend()
      replaceAccount({ ...current, session })
    } catch {
      // A refused extension is a refused session, and the client has already
      // announced it; anything else leaves the warning where it is.
    }
    setExtending(false)
  }, [replaceAccount])

  const value = useMemo<AccountContextValue | null>(
    () =>
      account === null || policy === null
        ? null
        : {
            account,
            policy,
            signOut,
            replaceAccount,
            expired: expired !== 'no',
            reopenGate: () => setExpired('gate'),
          },
    [account, policy, signOut, replaceAccount, expired],
  )

  if (booting || (account !== null && policy === null)) return <Checking />
  if (policy === null) return <Unreachable />

  // Below this line the account and the policy are both set, so the memo's value
  // is the context's.
  if (account === null) {
    return (
      <main className="auth-desk">
        {view === 'signin' ? (
          <SignInSheet
            key={returning ? 'returning' : 'first'}
            policy={policy}
            mode={returning ? 'returning' : 'first'}
            prefill={returning ? remembered : ''}
            notice={signInNotice}
            onSignedIn={signedIn}
            onCreateAccount={() => {
              setInviteFirst(false)
              setInvite(null)
              setInviteCode('')
              setView('signup')
            }}
            onJoinWithCode={() => {
              setInviteFirst(true)
              setInvite(null)
              setInviteCode('')
              setView('signup')
            }}
            onForgot={() => setView('recover')}
            onChangeAccount={() => {
              setRememberedAccountId(null)
              setRemembered('')
              setReturning(false)
            }}
          />
        ) : null}
        {view === 'signup' ? (
          <SignUpSheet
            policy={policy}
            inviteFirst={inviteFirst}
            invite={invite}
            inviteCode={inviteCode}
            onSignedIn={signedIn}
            onSignIn={() => setView('signin')}
          />
        ) : null}
        {view === 'recover' ? (
          <RecoverySheet
            policy={policy}
            onSignIn={() => setView('signin')}
            onReset={(destination) => {
              setReturning(false)
              setRemembered(destination)
              setSignInNotice({
                tone: 'ok',
                title: t('signin.notice.password_reset'),
                text: null,
                reason: null,
              })
              setView('signin')
            }}
          />
        ) : null}
      </main>
    )
  }

  const banner =
    expired === 'later' ? (
      <ExpiredBanner onSignIn={() => setExpired('gate')} />
    ) : expired === 'no' && minutes !== null ? (
      <ExpiryBanner
        minutes={minutes}
        busy={extending}
        onContinue={() => void extend()}
        onSignOut={() => void signOut()}
      />
    ) : null

  return (
    <AccountContext.Provider value={value}>
      <div inert={expired === 'gate'}>
        {accountRoute ? (
          <AccountScreen
            account={account}
            policy={policy}
            tab={tabFromHash(hash)}
            onTab={(next) => {
              window.location.hash = `#/account/${next}`
            }}
            onUpdated={replaceAccount}
            onSignedOut={() => void signOut()}
            backHref={backHref}
            banner={banner}
          />
        ) : (
          children
        )}
      </div>
      {accountRoute ? null : banner}
      {joinRefusal !== null ? (
        <JoinRefusedSheet
          organization={joinRefusal.organization}
          own={account.organization.display_name}
          reason={joinRefusal.reason}
          onClose={() => {
            setJoinRefusal(null)
            window.location.hash = lastScreen.current
          }}
        />
      ) : null}
      {expired === 'gate' ? (
        <div className="gate-backdrop">
          <div className="auth-desk">
            <SignInSheet
              key="gate"
              policy={policy}
              mode="reauth"
              prefill={rememberedAccountId === account.account_id ? remembered : ''}
              notice={sessionNotice(expiredReason, false)}
              onSignedIn={signedIn}
              onLater={() => setExpired('later')}
            />
          </div>
        </div>
      ) : null}
    </AccountContext.Provider>
  )
}

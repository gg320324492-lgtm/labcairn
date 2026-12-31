/**
 * The account chip and its menu: the signed-in state in the top bar.
 *
 * **The chip** is the leftmost of the three controls on the top bar's right:
 * a 24px monogram, the display name, and a chevron. Below a viewport width
 * of 1100px the name is hidden and the chip is the monogram alone; its
 * accessible name is the display name followed by "account menu" either way.
 *
 * **The menu** is a `menu` with a header and two items. Escape closes it and
 * returns the focus to the chip; a press or a focus outside it closes it; and
 * opening it closes the record sheet and the settings popover, because the
 * frame opens one overlay at a time.
 *
 * **Sign out is immediate when the page holds no unsent draft.** When it
 * does, the item is replaced in place by the question and two buttons, and
 * the default focus is on "cancel".
 *
 * **When the session has ended** the chip says so, in the waiting tone, and
 * pressing it reopens the gate.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { TEXT } from '../app/strings'
import { Avatar } from './Avatar'
import { useAccountOptional } from './AccountsRoot'
import { t } from './copy'
import { holdsUnsentDraft } from './drafts'
import { Icon } from './Icons'

export function Chip({
  onOpen,
  onOpenSettings,
}: {
  readonly onOpen: () => void
  readonly onOpenSettings?: () => void
}): JSX.Element | null {
  const session = useAccountOptional()
  const [open, setOpen] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const root = useRef<HTMLDivElement | null>(null)
  const chip = useRef<HTMLButtonElement | null>(null)
  const firstItem = useRef<HTMLButtonElement | null>(null)
  const expired = session?.expired ?? false
  const accountId = session?.account.account_id ?? ''
  const identity = `${expired}:${accountId}`
  const [closedFor, setClosedFor] = useState(identity)

  function close(): void {
    setOpen(false)
    setConfirming(false)
  }

  // A session that ends, or another account that signs in, closes the menu:
  // the menu belongs to the account it was opened for. The adjustment is made
  // while rendering, before the menu is drawn for the new account.
  if (closedFor !== identity) {
    setClosedFor(identity)
    setOpen(false)
    setConfirming(false)
  }

  useEffect(() => {
    if (!open) return
    function onPress(event: MouseEvent): void {
      const target = event.target
      if (root.current !== null && target instanceof Node && !root.current.contains(target)) {
        close()
      }
    }
    function onFocus(event: FocusEvent): void {
      const target = event.target
      if (root.current !== null && target instanceof Node && !root.current.contains(target)) {
        close()
      }
    }
    function onKey(event: KeyboardEvent): void {
      if (event.key === 'Escape') {
        close()
        chip.current?.focus()
      }
    }
    document.addEventListener('mousedown', onPress)
    document.addEventListener('focusin', onFocus)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onPress)
      document.removeEventListener('focusin', onFocus)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  if (session === null) return null
  const { account, signOut } = session

  async function leave(): Promise<void> {
    setBusy(true)
    try {
      await signOut()
    } finally {
      setBusy(false)
      close()
    }
  }

  if (expired) {
    return (
      <div className="account-chip-root">
        <button
          className="account-chip account-chip--expired"
          type="button"
          onClick={session.reopenGate}
        >
          <Icon name="clock" />
          <span>{t('chip.expired')}</span>
        </button>
      </div>
    )
  }

  if (busy) {
    return (
      <div className="account-chip-root">
        <button className="account-chip" type="button" disabled aria-busy="true">
          <Avatar displayName={account.display_name} account={account.destination} size="sm" />
          <span className="account-chip__name">{t('chip.signing_out')}</span>
        </button>
      </div>
    )
  }

  return (
    <div className="account-chip-root" ref={root}>
      <button
        className="account-chip"
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`${account.display_name}，${t('menu.aria')}`}
        ref={chip}
        onClick={() => {
          if (open) {
            close()
            return
          }
          onOpen()
          setOpen(true)
          setConfirming(false)
          window.requestAnimationFrame(() => firstItem.current?.focus())
        }}
      >
        <Avatar displayName={account.display_name} account={account.destination} size="sm" />
        <span className="account-chip__name">{account.display_name}</span>
        <svg
          className="icon account-chip__chevron"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M6 8l4 4 4-4" />
        </svg>
      </button>
      {open ? (
        <div className="account-menu" role="menu" aria-label={t('menu.aria')}>
          <div className="account-menu__head">
            <Avatar displayName={account.display_name} account={account.destination} size="md" />
            <div>
              <div className="account-menu__name">{account.display_name}</div>
              <div className="account-menu__account">{account.destination}</div>
              <div className="account-menu__org">{account.organization.display_name}</div>
            </div>
          </div>
          {confirming ? (
            <div className="menu-confirm">
              <p>{t('menu.sign_out_confirm')}</p>
              <div className="menu-confirm__actions">
                <button
                  className="button button--sm"
                  type="button"
                  autoFocus
                  onClick={() => setConfirming(false)}
                >
                  {t('menu.action.cancel')}
                </button>
                <button className="button button--sm" type="button" onClick={() => void leave()}>
                  {t('menu.action.sign_out_confirm')}
                </button>
              </div>
            </div>
          ) : (
            <>
              <button
                className="menu-item"
                role="menuitem"
                type="button"
                ref={firstItem}
                onClick={() => {
                  close()
                  window.location.hash = '#/account'
                }}
              >
                <span className="menu-item__glyph">
                  <Icon name="user" />
                </span>
                {t('menu.account_settings')}
              </button>
              <button
                className="menu-item"
                role="menuitem"
                type="button"
                onClick={() => {
                  close()
                  window.location.hash = '#/account/organization'
                }}
              >
                <span className="menu-item__glyph">
                  <Icon name="book" />
                </span>
                {TEXT.accountMore.menu.organization}
              </button>
              {onOpenSettings === undefined ? null : (
                <button
                  className="menu-item"
                  role="menuitem"
                  type="button"
                  onClick={() => {
                    close()
                    onOpenSettings()
                  }}
                >
                  <span className="menu-item__glyph">
                    <Icon name="cog" />
                  </span>
                  {TEXT.accountMore.menu.settings}
                </button>
              )}
              <button
                className="menu-item"
                role="menuitem"
                type="button"
                onClick={() => {
                  if (holdsUnsentDraft()) setConfirming(true)
                  else void leave()
                }}
              >
                <span className="menu-item__glyph">
                  <Icon name="exit" />
                </span>
                {t('menu.sign_out')}
              </button>
            </>
          )}
        </div>
      ) : null}
    </div>
  )
}

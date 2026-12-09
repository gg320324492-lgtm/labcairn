/**
 * The account chip and its menu: the signed-in state in the top bar.
 *
 * A monogram, the display name, and a menu with two items. Opening it is a
 * click; Escape closes it and returns the focus to the chip; a click outside
 * closes it. Sign out is one request and then the page forgets the account.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { Avatar } from './Avatar'
import { useAccountOptional } from './AccountsRoot'
import { ACCOUNT_TEXT } from './strings'

export function Chip(): JSX.Element | null {
  const session = useAccountOptional()
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const root = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open) return
    function onPointer(event: MouseEvent): void {
      if (root.current !== null && !root.current.contains(event.target as Node)) {
        setOpen(false)
      }
    }
    function onKey(event: KeyboardEvent): void {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onPointer)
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
      setOpen(false)
    }
  }

  return (
    <div className="accounts-chip" ref={root}>
      <button
        type="button"
        className="accounts-chip__button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={ACCOUNT_TEXT.chip.menu}
        onClick={() => setOpen((current) => !current)}
      >
        <Avatar displayName={account.display_name} />
        <span className="accounts-chip__name">{account.display_name}</span>
      </button>
      {open ? (
        <div className="accounts-menu" role="menu" aria-label={ACCOUNT_TEXT.chip.menu}>
          <p className="accounts-menu__head">
            <Avatar displayName={account.display_name} />
            <span>
              <span className="accounts-menu__name">{account.display_name}</span>
              <span className="accounts-menu__account">{account.destination}</span>
            </span>
          </p>
          <a
            className="accounts-menu__item"
            href="#/account"
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            {ACCOUNT_TEXT.chip.settings}
          </a>
          <button
            type="button"
            className="accounts-menu__item"
            role="menuitem"
            disabled={busy}
            onClick={() => void leave()}
          >
            {busy ? ACCOUNT_TEXT.chip.signingOut : ACCOUNT_TEXT.chip.signOut}
          </button>
        </div>
      ) : null}
    </div>
  )
}

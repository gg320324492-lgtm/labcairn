import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { TEXT } from '../app/strings'
import { AccountContext } from './AccountsRoot'
import type { AccountContextValue } from './AccountsRoot'
import { Chip } from './Chip'
import { t } from './copy'
import { watchUnsentDraft } from './drafts'
import type { Account, Policy } from './types'

/**
 * The chip's menu: one overlay at a time, and a sign-out that asks first when
 * the page holds something unsent.
 *
 * The confirmation is driven by a registered probe, because none of the
 * frame's work-area screens holds a text field today; the probe is what a
 * surface that does hold a draft registers, and this test stands in for it.
 */

const POLICY: Policy = {
  password_min_length: 12,
  password_max_length: 128,
  code_length: 6,
  code_lifetime_minutes: 10,
  resend_cooldown_seconds: 60,
  max_code_attempts: 5,
  idle_timeout_minutes: 120,
  absolute_lifetime_days: 30,
}

const ACCOUNT: Account = {
  account_id: 'acct_1',
  display_name: 'Lin Xiao',
  destination: 'linxiao@example.com',
  created_at: '2026-12-10T09:00:00Z',
  password_changed_at: '2026-12-10T09:12:00Z',
  organization: { organization_id: 'org_1', display_name: 'Star Lab', role: 'owner' },
  session: {
    session_id: 'sess_1',
    stay_signed_in: false,
    created_at: '2026-12-10T09:12:00Z',
    idle_expires_at: '2026-12-10T11:12:00Z',
    absolute_expires_at: '2027-01-09T09:12:00Z',
  },
}

function renderChip(overrides: Partial<AccountContextValue> = {}): void {
  const value: AccountContextValue = {
    account: ACCOUNT,
    policy: POLICY,
    signOut: () => Promise.resolve(),
    replaceAccount: () => undefined,
    expired: false,
    reopenGate: () => undefined,
    ...overrides,
  }
  render(
    <AccountContext.Provider value={value}>
      <Chip onOpen={() => undefined} />
    </AccountContext.Provider>,
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the account chip', () => {
  it('closes the frame overlays when its menu opens', async () => {
    const onOpen = vi.fn()
    render(
      <AccountContext.Provider
        value={{
          account: ACCOUNT,
          policy: POLICY,
          signOut: () => Promise.resolve(),
          replaceAccount: () => undefined,
          expired: false,
          reopenGate: () => undefined,
        }}
      >
        <Chip onOpen={onOpen} />
      </AccountContext.Provider>,
    )
    fireEvent.click(
      screen.getByRole('button', { name: `${ACCOUNT.display_name}，${t('menu.aria')}` }),
    )
    expect(onOpen).toHaveBeenCalledTimes(1)
    expect(await screen.findByRole('menu', { name: t('menu.aria') })).toBeInTheDocument()
  })

  it('offers the organization and settings entries, and closes before opening settings', async () => {
    const onOpenSettings = vi.fn()
    render(
      <AccountContext.Provider
        value={{
          account: ACCOUNT,
          policy: POLICY,
          signOut: () => Promise.resolve(),
          replaceAccount: () => undefined,
          expired: false,
          reopenGate: () => undefined,
        }}
      >
        <Chip onOpen={() => undefined} onOpenSettings={onOpenSettings} />
      </AccountContext.Provider>,
    )
    fireEvent.click(
      screen.getByRole('button', { name: `${ACCOUNT.display_name}，${t('menu.aria')}` }),
    )
    expect(await screen.findByText(ACCOUNT.organization.display_name)).toBeInTheDocument()
    expect(
      screen.getByRole('menuitem', { name: TEXT.accountMore.menu.organization }),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('menuitem', { name: TEXT.accountMore.menu.settings }))
    expect(onOpenSettings).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('menu', { name: t('menu.aria') })).toBeNull()
  })

  it('signs out at once when the page holds nothing unsent', async () => {
    const signOut = vi.fn(() => Promise.resolve())
    renderChip({ signOut })
    fireEvent.click(
      screen.getByRole('button', { name: `${ACCOUNT.display_name}，${t('menu.aria')}` }),
    )
    fireEvent.click(await screen.findByRole('menuitem', { name: t('menu.sign_out') }))
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1))
  })

  it('asks first when a surface reports an unsent draft, and cancel keeps the menu', async () => {
    const signOut = vi.fn(() => Promise.resolve())
    const stop = watchUnsentDraft(() => true)
    try {
      renderChip({ signOut })
      fireEvent.click(
        screen.getByRole('button', { name: `${ACCOUNT.display_name}，${t('menu.aria')}` }),
      )
      fireEvent.click(await screen.findByRole('menuitem', { name: t('menu.sign_out') }))
      expect(screen.getByText(t('menu.sign_out_confirm'))).toBeInTheDocument()
      expect(signOut).not.toHaveBeenCalled()
      fireEvent.click(screen.getByRole('button', { name: t('menu.action.cancel') }))
      expect(screen.getByRole('menuitem', { name: t('menu.sign_out') })).toBeInTheDocument()
      fireEvent.click(screen.getByRole('menuitem', { name: t('menu.sign_out') }))
      fireEvent.click(screen.getByRole('button', { name: t('menu.action.sign_out_confirm') }))
      await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1))
    } finally {
      stop()
    }
  })
})

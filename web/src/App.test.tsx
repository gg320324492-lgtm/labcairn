import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from './App'
import { forgetSessionToken } from './api/session'
import { TEXT } from './app/strings'
import { FakeApi } from './test/fakeApi'

/**
 * The shell.
 *
 * The frame's own behaviour is checked in `app/workbench.test.tsx`, which
 * goes through the same network boundary; this file checks only that the
 * shell is the frame and that it stands on its own.
 */

beforeEach(() => {
  // The page opens on the home workbench (`#/`); this file is about the
  // frame, so its tests start on a revision screen (ui-spec §4.5).
  window.history.replaceState(null, '', '#/manuscripts')
  vi.stubGlobal('fetch', new FakeApi().fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('App', () => {
  it('is the workbench once the account is read', async () => {
    render(<App />)

    await waitFor(() => expect(screen.getByRole('main')).toHaveClass('workbench'), {
      timeout: 5000,
    })
  })

  it('does not say where its session token lives', async () => {
    render(<App />)

    await waitFor(() => expect(screen.getByRole('main')).toHaveClass('workbench'), {
      timeout: 5000,
    })
    // The record sheet's closing note carried three paragraphs: where the
    // session token is kept, that the page talks to nothing but the local
    // service, and what the panels read. The first two are gone
    // (`docs/acceptance/interface-locality-copy-2026-12-10.md`); the third
    // is the note, and it is the only one a reader meets.
    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.record }))

    expect(await screen.findByText(TEXT.frame.readAgain)).toBeInTheDocument()
    const footer = document.querySelector('.workbench__footer')
    expect(footer?.textContent).not.toMatch(/本地|会话令牌|远程/)
  })
})

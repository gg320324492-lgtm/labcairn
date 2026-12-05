import { fireEvent, render, screen } from '@testing-library/react'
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
  vi.stubGlobal('fetch', new FakeApi().fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('App', () => {
  it('is the workbench', () => {
    render(<App />)

    expect(screen.getByRole('main')).toHaveClass('workbench')
  })

  it('says what it is', async () => {
    render(<App />)

    // What the page is and is not is the closing note of the record sheet,
    // so a reader meets it where the page's own record is.
    fireEvent.click(screen.getByRole('button', { name: TEXT.topBar.record }))

    expect(await screen.findByText(TEXT.frame.localOnly)).toBeInTheDocument()
  })
})

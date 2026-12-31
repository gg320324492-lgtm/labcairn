/**
 * The open workspace as an address.
 *
 * **The workspace the home has open is named by the hash, not held only in
 * state.** Design §4.1 says the address is what the frame is *about*; the
 * home's hash carries the workspace (`#/?workspace=…`) and the import
 * screen's address carries it across the handoff, so a reload, a bookmark,
 * the back button and the new-project button all land on the same
 * workspace. Before this file the selection was frame state: a reload
 * dropped it and the import screen could not say which one it was opening
 * from.
 *
 * **Each case names the mutation that would make it red.** A router that
 * dropped the query before matching, a `navigate` that forgot the suffix, a
 * resolution that trusted a stale id — each turns a different case red, and
 * a change that took the query off *every* address turns cases 2 and 4 red
 * while leaving the round trip in case 1 green.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'
import { screenFromHash, screenHash, workspaceFromHash } from './router'
import { TEXT } from './strings'

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

/** Two listed workspaces, the store's oldest first. */
function twoWorkspaces(): void {
  fake.state.workspaces = [
    {
      workspace_id: 'ws-core',
      title: '主研究',
      created_at: '2026-10-01T08:00:00+00:00',
      project_count: 2,
    },
    {
      workspace_id: 'ws-second',
      title: '第二研究',
      created_at: '2026-10-02T08:00:00+00:00',
      project_count: 1,
    },
  ]
}

/** The rail's workspace rows, in the order the list named them. */
async function workspaceRows(): Promise<HTMLElement[]> {
  const heading = await screen.findByRole('heading', { name: TEXT.home.workspace })
  const section = heading.closest('section')
  if (section === null) throw new Error('the workspace heading is in no section')
  return within(section).getAllByRole('button')
}

/** One row, when the list holds it. */
function rowAt(rows: readonly HTMLElement[], index: number): HTMLElement {
  const row = rows[index]
  if (row === undefined) throw new Error(`the workspace list holds no row at ${index}`)
  return row
}

describe('the workspace in the address', () => {
  it('round-trips a workspace through a screen’s address', () => {
    // Red when `screenFromHash` matches the whole hash rather than the route
    // before the query: `#/?workspace=…` would stop being the home.
    expect(screenHash('home', 'ws-second')).toBe('#/?workspace=ws-second')
    expect(screenFromHash('#/?workspace=ws-second')).toBe('home')
    expect(workspaceFromHash('#/?workspace=ws-second')).toBe('ws-second')

    expect(screenHash('import', 'ws-second')).toBe('#/import?workspace=ws-second')
    expect(screenFromHash('#/import?workspace=ws-second')).toBe('import')
    expect(workspaceFromHash('#/import?workspace=ws-second')).toBe('ws-second')

    // No workspace named is the address that was there before this card.
    expect(screenHash('import')).toBe('#/import')
    expect(workspaceFromHash('#/import')).toBeNull()
    expect(workspaceFromHash('')).toBeNull()

    // A stale screen is still a stale screen, query or not.
    expect(screenFromHash('#/nonsense?workspace=ws-second')).toBe('manuscripts')
  })

  it('opens on the workspace the address names, and selecting one moves the address', async () => {
    twoWorkspaces()
    window.history.replaceState(null, '', '#/?workspace=ws-second')
    render(<App />)

    // Red when the frame keeps the selection in its own state: the hash the
    // page was reloaded at would leave the first workspace marked.
    let rows = await workspaceRows()
    expect(rows[0]).not.toHaveAttribute('aria-current')
    expect(rows[1]).toHaveAttribute('aria-current', 'true')
    // The scoped reads are the named workspace's, not the default's.
    expect(
      fake.requests.some((request) => request.url.includes('/workspaces/ws-second/projects/cards')),
    ).toBe(true)

    fireEvent.click(rowAt(rows, 0))
    await waitFor(() => {
      expect(window.location.hash).toBe('#/?workspace=ws-core')
    })
    rows = await workspaceRows()
    expect(rows[0]).toHaveAttribute('aria-current', 'true')
    expect(rows[1]).not.toHaveAttribute('aria-current')
  })

  it('opens the import screen in the open workspace, and keeps it there', async () => {
    twoWorkspaces()
    window.history.replaceState(null, '', '#/?workspace=ws-second')
    render(<App />)
    await workspaceRows()

    fireEvent.click(screen.getByRole('button', { name: TEXT.home.newProject }))

    // Red when the new-project button navigates by screen alone: the import
    // screen would forget which workspace opened it.
    await waitFor(() => {
      expect(window.location.hash).toBe('#/import?workspace=ws-second')
    })
    expect(screenFromHash(window.location.hash)).toBe('import')
    expect(workspaceFromHash(window.location.hash)).toBe('ws-second')

    // And leaving the import screen for the home lands on that workspace.
    window.location.hash = screenHash('home', workspaceFromHash(window.location.hash))
    await waitFor(async () => {
      const rows = await workspaceRows()
      expect(rows[1]).toHaveAttribute('aria-current', 'true')
    })
  })

  it('imports into the workspace the address names, end to end', async () => {
    twoWorkspaces()
    window.history.replaceState(null, '', '#/import?workspace=ws-second')
    render(<App />)
    await waitFor(() => {
      expect(
        fake.requests.some((request) => {
          const path = request.url.replace(/^\/api/, '')
          if (!path.startsWith('/imports/context?')) return false
          return new URLSearchParams(path.split('?')[1] ?? '').get('workspace_id') === 'ws-second'
        }),
      ).toBe(true)
    })

    const input = screen.getByLabelText(TEXT.import.choose)
    fireEvent.change(input, {
      target: {
        files: [
          new File(['# Synthetic\n\nParagraph one.\n'], 'synthetic.md', {
            type: 'text/markdown',
          }),
        ],
      },
    })
    await waitFor(() => {
      expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    expect(await screen.findByText(TEXT.import.jobSucceeded('synthetic'))).toBeInTheDocument()
    const post = fake.requests.find(
      (request) => request.method === 'POST' && request.url.replace(/^\/api/, '') === '/imports',
    )
    expect(JSON.parse(post?.body ?? '{}')).toMatchObject({ workspace_id: 'ws-second' })
    expect(fake.state.imports[0]?.workspace_id).toBe('ws-second')

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.openReview }))
    await waitFor(() => {
      expect(window.location.hash).toBe('#/review?workspace=ws-second')
    })
    const selection = fake.requests.find(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === '/task/select',
    )
    expect(JSON.parse(selection?.body ?? '{}')).toEqual({
      task_id: fake.state.imports[0]?.task_id,
      workspace_id: 'ws-second',
    })
  })

  it('lands on the organization’s default when the address names no listed workspace', async () => {
    twoWorkspaces()
    window.history.replaceState(null, '', '#/?workspace=ws-ghost')
    render(<App />)

    // Red when the screens trust the id in the hash: no row would be marked,
    // and the scoped reads would stay on a workspace that is not listed
    // rather than the default's. (The first read can still be the address's
    // — the list is not in hand yet — so what this checks is where the page
    // lands once the list is.)
    const rows = await workspaceRows()
    expect(rows[0]).toHaveAttribute('aria-current', 'true')
    expect(rows[1]).not.toHaveAttribute('aria-current')
    // The rows arrive in the commit that resolves the default; the scoped
    // read is a passive effect behind it, so wait for the request rather
    // than assuming it was recorded by the time the rows were found. (The
    // sibling witness in `HomeProjects.test.tsx` waits the same way.)
    await waitFor(() => {
      expect(
        fake.requests.some((request) => request.url.includes('/workspaces/ws-core/projects/cards')),
      ).toBe(true)
    })
  })
})

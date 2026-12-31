import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import type { Task } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { FakeApi, TASK_ID } from '../test/fakeApi'
import { packageRoot } from '../test/sourceFiles'
import { TEXT } from './strings'

/**
 * The product's top bar, as a delivered product draws it.
 *
 * **The owner's three problems, of 2026-12-12.** The bar printed the local
 * service's address ("本地服务：http://127.0.0.1:…") and a "已连接" chip, and
 * a delivered product must print neither. This file is the witness: the
 * header carries no address, no port and no connection word, in the bar or
 * anywhere under it, and the bar is still the product's own control (the
 * manuscript switcher, the record sheet and the theme toggle).
 *
 * **Why it reads the drawn page.** The property is "nothing a reader sees
 * prints the address". The stylesheets and the source could both be right
 * while a rendered string still carried it — a fixture, a title, an
 * aria-label — so the place to read is the page.
 */

let fake: FakeApi

beforeEach(() => {
  // The top bar is the revision frame's, and the home draws none; the page
  // opens on the home, so this file starts on a revision screen.
  window.history.replaceState(null, '', '#/manuscripts')
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

/** The drawn header element. */
function header(): HTMLElement {
  const bar = document.querySelector('.top-bar')
  if (!(bar instanceof HTMLElement)) throw new Error('the top bar is not drawn')
  return bar
}

/** Every string the page currently prints, plus every accessible name. */
function visibleText(): string {
  return `${document.body.textContent ?? ''} ${document.body.innerHTML}`
}

describe('the top bar is a product bar', () => {
  it('prints no local address and no connection chip', async () => {
    render(<App />)
    await waitFor(() => expect(header()).toBeInTheDocument())

    // Open the sheet and the popover too: an address inside an overlay is
    // still an address a reader can see.
    fireEvent.click(within(header()).getByRole('button', { name: TEXT.topBar.record }))
    await waitFor(() => expect(document.querySelector('.sheet')).not.toBeNull())

    const text = visibleText()
    expect(text).not.toMatch(/127\.0\.0\.1/)
    expect(text).not.toMatch(/localhost/i)
    expect(text).not.toMatch(/http:\/\//i)
    expect(text).not.toMatch(/本地服务/)
    // `已连接` is not a forbidden word — the event stream legitimately says
    // its stream is connected — but the top bar must not claim it as a
    // service status. The bar's own text is where the chip used to be.
    expect(header().textContent ?? '').not.toMatch(/已连接/)
    expect(text).not.toMatch(/5060\d|:8000\b/)
  })

  it('keeps the controls the bar exists for', async () => {
    render(<App />)
    await waitFor(() => expect(header()).toBeInTheDocument())
    const bar = header()

    // The manuscript's name opens the manuscript list.
    const switcher = bar.querySelector('.switcher__button')
    expect(switcher).not.toBeNull()
    fireEvent.click(switcher as HTMLElement)
    await waitFor(() => expect(bar.querySelector('.switcher__list')).not.toBeNull())
    expect(screen.getByRole('list', { name: TEXT.topBar.switcher })).toBeInTheDocument()

    // The record sheet opens from the bar, and closes back to it.
    fireEvent.click(within(bar).getByRole('button', { name: TEXT.topBar.record }))
    await waitFor(() => expect(document.querySelector('.sheet')).not.toBeNull())
    fireEvent.click(within(header()).getByRole('button', { name: TEXT.topBar.record }))
    await waitFor(() => expect(document.querySelector('.sheet')).toBeNull())

    // The bar's last control is the theme toggle: it flips the page between
    // the two schemes.
    const theme = document.documentElement.dataset.theme
    fireEvent.click(within(bar).getByRole('button', { name: TEXT.settings.theme.label }))
    await waitFor(() => expect(document.documentElement.dataset.theme).not.toBe(theme))

    // The settings popover opens from the bar's own settings control and
    // closes on Escape; the revision screen's rail does not repeat the foot.
    expect(screen.getAllByRole('button', { name: TEXT.home.settings })).toHaveLength(1)
    fireEvent.click(within(bar).getByRole('button', { name: TEXT.topBar.settings }))
    await waitFor(() => expect(document.querySelector('.popover')).not.toBeNull())
    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(document.querySelector('.popover')).toBeNull())
  })

  it('pins the current manuscript, keeps the all-manuscripts command fixed, searches, and tells duplicates apart', async () => {
    const listed = (index: number, title: string): Task => ({
      task_id: `0193f0a1-0000-7000-8000-${String(index).padStart(12, '0')}`,
      title,
      display_title: title,
      goal: { objective: 'Hold the switcher.', success_criterion: 'Every row is reachable.' },
      created_at: `2026-10-${String((index % 28) + 1).padStart(2, '0')}T08:00:00+00:00`,
      updated_at: `2026-10-${String((index % 28) + 1).padStart(2, '0')}T08:00:00+00:00`,
    })
    const current: Task = {
      ...listed(0, 'Same paper'),
      task_id: TASK_ID,
      created_at: '2026-10-20T08:00:00+00:00',
      updated_at: '2026-10-20T08:00:00+00:00',
    }
    fake.state.tasks = [
      current,
      ...Array.from({ length: 22 }, (_, offset) =>
        listed(offset + 1, offset < 3 ? 'Same paper' : `Paper ${offset + 1}`),
      ),
    ]
    render(<App />)
    await waitFor(() => expect(header()).toBeInTheDocument())
    const switcher = document.querySelector('.switcher__button')
    if (!(switcher instanceof HTMLElement)) throw new Error('the switcher is not drawn')
    fireEvent.click(switcher)

    const pinned = document.querySelector('.switcher__pinned')
    if (!(pinned instanceof HTMLElement)) throw new Error('the current row is not pinned')
    const currentButton = within(pinned).getByRole('button')
    expect(currentButton).toHaveAttribute('aria-current', 'true')
    expect(currentButton.textContent).toContain('0193f0a1')
    expect(currentButton.textContent).toContain('2026-10-20')

    const list = screen.getByRole('list', { name: TEXT.topBar.switcher })
    expect(within(list).queryAllByRole('button', { name: /Same paper/ }).length).toBeGreaterThan(0)
    expect(within(list).queryAllByRole('button')).toHaveLength(22)
    expect(list.querySelector('[aria-current="true"]')).toBeNull()

    const command = document.querySelector('.switcher__command')
    expect(command?.textContent).toContain(TEXT.topBar.allManuscripts)
    expect(list.contains(command)).toBe(false)

    const duplicates = within(list)
      .getAllByRole('button')
      .filter((button) => button.textContent?.includes('Same paper'))
    expect(duplicates.length).toBeGreaterThan(1)
    const metas = duplicates.map(
      (button) => button.querySelector('.switcher__item-meta')?.textContent ?? '',
    )
    expect(new Set(metas).size).toBe(metas.length)
    expect(metas[0]).toContain('0193f0a1')

    const search = screen.getByLabelText(TEXT.topBar.searchPlaceholder)
    fireEvent.change(search, { target: { value: 'Paper 22' } })
    expect(within(list).getAllByRole('button')).toHaveLength(1)
    fireEvent.change(search, { target: { value: 'no such manuscript' } })
    expect(within(list).getByText(TEXT.topBar.noMatches)).toBeInTheDocument()
    fireEvent.change(search, { target: { value: '' } })
    expect(within(list).getAllByRole('button')).toHaveLength(22)
  })

  it('shows the new project name on the import screen, not the bound task title', async () => {
    window.history.replaceState(null, '', '#/import')
    render(<App />)
    await waitFor(() => expect(header()).toBeInTheDocument())
    expect(header().textContent ?? '').not.toContain(
      'What the sediment record says about the winter',
    )
    const input = screen.getByLabelText(TEXT.import.choose)
    fireEvent.change(input, {
      target: { files: [new File(['# New paper\n'], 'new-paper.md', { type: 'text/markdown' })] },
    })
    await waitFor(() => expect(header().textContent ?? '').toContain('new-paper'))
  })

  it('does not read a shell address off the bridge', async () => {
    // The page's bridge carries the dev switch as a boolean, and no URL: a
    // product page has nothing to print even if it wanted to.
    const stub = { status: () => 'connected', dev: () => false, guard: () => 'not-run' }
    vi.stubGlobal('labcairnShell', stub)
    render(<App />)
    await waitFor(() => expect(header()).toBeInTheDocument())
    expect(Object.keys(stub).sort()).toEqual(['dev', 'guard', 'status'])
    expect(visibleText()).not.toMatch(/127\.0\.0\.1/)
  })
})

describe('the top bar stacks above the work area', () => {
  it('gives the bar a stacking level above the composer layers inside it', () => {
    // Red when the bar is left at `z-index: auto`: its backdrop-filter
    // still made a stacking context, and the account menu inside it painted
    // under the work area's composer (z-index 5/10), which covered it.
    const frame = readFileSync(resolve(packageRoot, 'src/styles/views/frame.css'), 'utf8')
    const start = frame.indexOf('.top-bar {')
    expect(start).toBeGreaterThanOrEqual(0)
    const block = frame.slice(start, frame.indexOf('}', start))
    expect(block).toMatch(/position:\s*(relative|absolute|fixed|sticky)/)
    const level = /z-index:\s*(\d+)/.exec(block)
    expect(level).not.toBeNull()
    expect(Number(level?.[1])).toBeGreaterThan(10)
  })
})

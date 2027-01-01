import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'
import { TEXT } from './strings'

/**
 * The revision frame's global sidebar and breadcrumb.
 *
 * **Every revision screen keeps the same rail at its left, with the current
 * screen marked `aria-current="page"`.** The rail's links keep the open
 * workspace, its settings and record buttons open the frame's overlays, and
 * the breadcrumb names the workspace, the screen and on the import screen the
 * stage inside it. The home has its own frame and draws neither.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

describe('the workbench rail', () => {
  it.each([
    ['#/manuscripts', TEXT.workbenchRail.projects],
    ['#/import', TEXT.workbenchRail.import],
    ['#/review', TEXT.workbenchRail.review],
    ['#/apply', TEXT.workbenchRail.apply],
  ])('marks the current screen on %s', async (hash, current) => {
    window.history.replaceState(null, '', hash)
    render(<App />)

    const nav = await screen.findByRole('navigation', { name: TEXT.workbenchRail.navLabel })
    const links = within(nav).getAllByRole('link')
    const active = links.filter((link) => link.getAttribute('aria-current') === 'page')
    expect(active).toHaveLength(1)
    expect(active[0]).toHaveAccessibleName(current)
    expect(active[0]).toHaveClass('workbench-rail__item--active')
    for (const link of links) {
      expect(link).toHaveAttribute('title')
      expect(link).toHaveAttribute('data-tip')
    }
  })

  it('keeps the open workspace on every rail link and names it in the breadcrumb', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-one',
        title: 'Study one',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 0,
      },
    ]
    window.history.replaceState(null, '', '#/import?workspace=ws-one')
    render(<App />)

    const nav = await screen.findByRole('navigation', { name: TEXT.workbenchRail.navLabel })
    expect(within(nav).getByRole('link', { name: TEXT.workbenchRail.import })).toHaveAttribute(
      'href',
      '#/import?workspace=ws-one',
    )
    expect(within(nav).getByRole('link', { name: TEXT.workbenchRail.review })).toHaveAttribute(
      'href',
      '#/review?workspace=ws-one',
    )
    expect(within(nav).getByRole('link', { name: TEXT.workbenchRail.apply })).toHaveAttribute(
      'href',
      '#/apply?workspace=ws-one',
    )
    expect(within(nav).getByRole('link', { name: TEXT.workbenchRail.projects })).toHaveAttribute(
      'href',
      '#/manuscripts?workspace=ws-one',
    )
    const crumbs = await screen.findByRole('navigation', {
      name: TEXT.workbenchRail.crumbsLabel,
    })
    expect(crumbs).toHaveTextContent(TEXT.workbenchRail.workspaceCrumb)
    expect(crumbs).toHaveTextContent('Study one')
    expect(crumbs).toHaveTextContent(TEXT.workbenchRail.screens.import)
  })

  it('opens settings and the record from the rail, one overlay at a time', async () => {
    window.history.replaceState(null, '', '#/import')
    render(<App />)

    const nav = await screen.findByRole('navigation', { name: TEXT.workbenchRail.navLabel })
    fireEvent.click(within(nav).getByRole('button', { name: TEXT.workbenchRail.openSettings }))
    expect(await screen.findByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()

    const record = within(nav).getByRole('button', { name: TEXT.workbenchRail.openRecord })
    fireEvent.click(record)
    expect(await screen.findByRole('dialog', { name: TEXT.sheet.title })).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: TEXT.settings.title })).toBeNull()
    expect(record).toHaveAttribute('aria-expanded', 'true')
  })

  it('tracks the import stage in the breadcrumb as the reader moves through it', async () => {
    window.history.replaceState(null, '', '#/import')
    render(<App />)

    const crumbs = await screen.findByRole('navigation', {
      name: TEXT.workbenchRail.crumbsLabel,
    })
    await waitFor(() => {
      expect(crumbs).toHaveTextContent(TEXT.import.stageLabels.choose)
    })
    const input = await screen.findByLabelText(TEXT.import.choose)
    fireEvent.change(input, {
      target: {
        files: [
          new File(['# Benchmark\n\nParagraph.\n'], 'benchmark.md', { type: 'text/markdown' }),
        ],
      },
    })
    await waitFor(() => {
      expect(crumbs).toHaveTextContent(TEXT.import.stageLabels.confirm)
    })
    await waitFor(() => {
      expect(screen.getByRole('button', { name: TEXT.import.start })).toBeEnabled()
    })
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.start }))
    await waitFor(() => {
      expect(crumbs).toHaveTextContent(TEXT.import.stageLabels.done)
    })
  })

  it('draws no rail and no breadcrumb on the home', async () => {
    window.history.replaceState(null, '', '#/')
    render(<App />)

    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })
    expect(screen.queryByRole('navigation', { name: TEXT.workbenchRail.navLabel })).toBeNull()
    expect(screen.queryByRole('navigation', { name: TEXT.workbenchRail.crumbsLabel })).toBeNull()
  })
})

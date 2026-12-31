import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { SKILL_TEXT } from '../skills/copy'
import { FakeApi, SECOND_PROJECT_ID } from '../test/fakeApi'
import { packageRoot } from '../test/sourceFiles'
import { ENGLISH_ATTRIBUTE, ENGLISH_STORAGE_KEY } from './englishState'
import { TEXT } from './strings'

/**
 * The home's own frame.
 *
 * **`#/` is the home workbench, and the home draws its own frame.** The
 * 2026-12-10 specification's §2 frame note is the target: the revision
 * frame's top bar and six-phase rail belong to a round, and a project
 * chooser is not in one. The home landed inside the revision frame on
 * 2026-12-13 and was moved to its own frame the next day; this file is the
 * witness of that move (ui-spec §4.5).
 *
 * **Each case says what would make it red**, and the pairs are what make
 * the file worth running: the home has no top bar, and the revision screens
 * still have one — a change that took the bar away from everyone would pass
 * the first case and fail the second.
 */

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
  window.localStorage.clear()
  document.documentElement.removeAttribute(ENGLISH_ATTRIBUTE)
})

/** The project card whose heading is the given title. */
async function cardNamed(title: string): Promise<HTMLElement> {
  const heading = await screen.findByRole('heading', { name: title })
  const card = heading.closest('article')
  if (card === null) throw new Error(`the heading ${title} is in no card`)
  return card
}

/** The home's heading, which is drawn only by the home body. */
function homeHeading(): HTMLElement {
  return screen.getByRole('heading', { name: TEXT.home.projectsTitle })
}

describe('the home frame', () => {
  it('opens on the home, and draws no top bar and no phase rail', async () => {
    // The empty hash is the first launch. Red when `#/` falls back to the
    // manuscript list, or when the home is drawn under the revision frame's
    // top bar: the record button and the phase rail are the bar's, and a
    // project chooser is not in a round.
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.topBar.record })).toBeNull()
    expect(screen.queryByRole('navigation', { name: TEXT.rail.label })).toBeNull()
    // The home's own settings entry is still drawn: the frame changed, not the screen.
    expect(screen.getByRole('button', { name: TEXT.home.settings })).toBeInTheDocument()
  })

  it('opens the settings from its own sidebar, since it has no top bar', async () => {
    // Red when the settings are reachable only from the top bar's button:
    // the home draws none, and its settings would be unreachable there.
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))
    expect(await screen.findByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.settings.close }))
    await waitFor(() => {
      expect(screen.queryByRole('dialog', { name: TEXT.settings.title })).toBeNull()
    })
  })

  it('opens the skill detail sheet from the home styles sidebar', async () => {
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    const sidebar = await screen.findByRole('navigation', { name: SKILL_TEXT['sidebar.title'] })
    fireEvent.click(within(sidebar).getByRole('button', { name: /advisor-2/ }))
    const sheet = await screen.findByRole('dialog', { name: /advisor-2/ })
    const header = sheet.querySelector('.skills-sheet__header') as HTMLElement
    expect(within(header).getByText(SKILL_TEXT['detail.status.active'])).toBeInTheDocument()
    expect(
      within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.use'] }),
    ).toBeInTheDocument()

    // The archived row is reachable too, and opens its record with the banner.
    fireEvent.click(within(sidebar).getByRole('button', { name: /advisor-1/ }))
    const archived = await screen.findByRole('dialog', { name: /advisor-1/ })
    expect(within(archived).getByText(SKILL_TEXT['detail.banner.archived'])).toBeInTheDocument()
  })

  it('disables the prompt chips when no model can answer', async () => {
    fake.state.models = fake.state.models.map((model) => ({ ...model, available: false }))
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    const prompt = screen.getByRole('button', { name: TEXT.home.prompts.summarise })
    await waitFor(() => {
      expect(prompt).toBeDisabled()
    })
    fireEvent.click(prompt)
    const box = screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    expect(box).toBeDisabled()
    expect(box).toHaveValue('')
  })

  it('restores the remembered English layer on a reload', async () => {
    window.localStorage.setItem(ENGLISH_STORAGE_KEY, 'on')
    document.documentElement.removeAttribute(ENGLISH_ATTRIBUTE)
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })
    await waitFor(() => {
      expect(document.documentElement.getAttribute(ENGLISH_ATTRIBUTE)).toBe('on')
    })
  })

  it('keeps the revision frame for the screens a project is entered into', async () => {
    // Red when the bar is dropped for every screen rather than the home's:
    // the review desk is in a round, and its bar names the manuscript, the
    // six phases and the record.
    window.history.replaceState(null, '', '#/review')
    render(<App />)

    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: TEXT.rail.label })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: TEXT.home.projectsTitle })).toBeNull()
  })

  it('moves the frame when a card is entered, and brings it back on the way home', async () => {
    // Red when the frame is decided once and held in state rather than read
    // from the address: entering a project would keep the home's frame over
    // the review desk, or the way back would keep the revision bar over the
    // home.
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    const heading = await screen.findByRole('heading', {
      name: 'A second paper the mentor marked up',
    })
    const card = heading.closest('article')
    if (card === null) throw new Error('no project card to enter')

    fireEvent.click(within(card).getByRole('button', { name: TEXT.home.enterProject }))
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()

    window.history.replaceState(null, '', '#/')
    await waitFor(() => {
      expect(homeHeading()).toBeInTheDocument()
    })
    expect(screen.queryByRole('button', { name: TEXT.topBar.record })).toBeNull()
  })

  it.each(['#/review', '#/apply', '#/import', '#/manuscripts'])(
    'offers a way home from %s in one step',
    async (hash) => {
      // Red when the revision frame has no way back to the home: a reader
      // who entered #/review from a project card was stuck there.
      window.history.replaceState(null, '', hash)
      render(<App />)

      const home = await screen.findByRole('button', { name: TEXT.topBar.home })
      fireEvent.click(home)

      await waitFor(() => expect(window.location.hash).toBe('#/'))
      expect(
        await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
      ).toBeInTheDocument()
    },
  )

  it('keeps the open workspace when the way home is taken', async () => {
    // Red when the home link drops the workspace the revision screen was
    // bound to: the home would reopen on the organization's first one.
    window.history.replaceState(null, '', '#/review?workspace=ws-1')
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: TEXT.topBar.home }))
    await waitFor(() => expect(window.location.hash).toBe('#/?workspace=ws-1'))
  })

  it('draws no six-phase rail on the manuscript list', async () => {
    // Red when `#/manuscripts` draws the revision rail over the home body:
    // the list is not in a round, and the 2026-12-25 trial saw the six
    // phases lingering over a page that looked like the home.
    window.history.replaceState(null, '', '#/manuscripts')
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.topBar.home })).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: TEXT.rail.label })).toBeNull()
  })

  it('opens the settings beside the sidebar foot, not at the top right', async () => {
    // Red when the home's settings popover hangs from the top bar's corner:
    // its trigger is the sidebar's foot at the bottom-left.
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))
    const dialog = await screen.findByRole('dialog', { name: TEXT.settings.title })
    expect(dialog).toHaveClass('popover--bottom-left')
  })

  it('draws the account entry on the home, with the organization and settings entries in its menu', async () => {
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })
    const account = fake.account
    if (account === null) throw new Error('the fake is signed out')
    const chip = screen.getByRole('button', {
      name: `${account.display_name}，${TEXT.accounts['menu.aria']}`,
    })
    fireEvent.click(chip)
    const menu = await screen.findByRole('menu', { name: TEXT.accounts['menu.aria'] })
    expect(within(menu).getByText(account.organization.display_name)).toBeInTheDocument()
    expect(
      within(menu).getByRole('menuitem', { name: TEXT.accounts['menu.account_settings'] }),
    ).toBeInTheDocument()
    expect(
      within(menu).getByRole('menuitem', { name: TEXT.accountMore.menu.organization }),
    ).toBeInTheDocument()
    fireEvent.click(within(menu).getByRole('menuitem', { name: TEXT.accountMore.menu.settings }))
    expect(await screen.findByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()
  })

  it('opens the workspace rail as a drawer from the home header and closes it again', async () => {
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })
    const open = screen.getByRole('button', { name: TEXT.home.openRail })
    fireEvent.click(open)
    expect(open).toHaveAttribute('aria-expanded', 'true')
    expect(open).toHaveAttribute('aria-label', TEXT.home.closeRail)
    expect(document.querySelector('.home')).toHaveClass('home--rail-open')
    fireEvent.click(open)
    expect(open).toHaveAttribute('aria-expanded', 'false')
    expect(document.querySelector('.home')).not.toHaveClass('home--rail-open')
  })

  it('keeps the entered round across a refresh, and never falls back to the sample', async () => {
    // Red when a refresh forgets the round the reader entered: the frame
    // would ask for the newest round, and a failed answer would swap the
    // project for the sample. The entered round is remembered, so the
    // refresh addresses it directly even while the round list fails.
    fake.reviewReadsAnswer = true
    fake.reviewOpinions = {
      ...fake.reviewOpinions,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    fake.reviewManuscript = {
      ...fake.reviewManuscript,
      project_id: SECOND_PROJECT_ID,
      version_id: 'ver-second-02',
    }
    const first = render(<App />)
    const card = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(card).getByRole('button', { name: TEXT.home.enterProject }))
    await waitFor(() => {
      expect(screen.getByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    })

    first.unmount()
    fake.reviewRoundsFail = true
    window.history.replaceState(null, '', '#/review')
    render(<App />)

    const note = await screen.findByText(/实时数据/)
    expect(note.textContent).toContain(SECOND_PROJECT_ID)
    expect(note.textContent).toContain('ver-second-02')
    expect(screen.queryByText(/样例数据/)).toBeNull()
  })
})

describe('the home rail fills its frame', () => {
  it('is told the height of the area, so its foot sits at the foot of the window', () => {
    // The 2026-12-14 page walk found 设置 floating mid-column: the home laid
    // itself out with `height: 100%`, and the screen wrapper it hangs from
    // had no height, so the percentage resolved against the content. jsdom
    // computes no layout, so this reads the rule that was missing rather
    // than a box. Red when `.workbench__screen` stops declaring a height —
    // the revision screens are laid out in percentages too, and would end
    // where their content does for the same reason.
    const css = readFileSync(
      resolve(packageRoot, 'src', 'styles', 'views', 'workbench.css'),
      'utf8',
    ).replace(/\/\*[\s\S]*?\*\//g, '')
    const rule = /\.workbench__screen\s*\{([^}]*)\}/.exec(css)
    expect(rule).not.toBeNull()
    expect(rule?.[1]).toMatch(/height:\s*100%/)
    expect(rule?.[1]).toMatch(/min-height:\s*0/)
  })
})

describe('the home scroller', () => {
  it('keeps the scrollbar at the window edge: the scroller has no max-width, the column inside does', () => {
    // Red when the max-width and centring return to the scroll container:
    // the scrollbar then hangs beside the centred column instead of at the
    // window's right edge.
    const css = readFileSync(resolve(packageRoot, 'src', 'styles', 'views', 'home.css'), 'utf8')
    const main = /\.home__main\s*\{([^}]*)\}/.exec(css)?.[1] ?? ''
    expect(main).not.toMatch(/max-width/)
    expect(main).toMatch(/overflow-y:\s*auto/)
    const column = /\.home__column\s*\{([^}]*)\}/.exec(css)?.[1] ?? ''
    expect(column).toMatch(/max-width:\s*1180px/)
    expect(column).toMatch(/margin:\s*0 auto/)
  })
})

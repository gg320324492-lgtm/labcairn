/**
 * The Skills library's read surfaces, tested against a fake of the API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so the whole path is real**: the client, the
 * paths, the session scheme and the component. What each test breaks is the
 * property its state names, and each is checked by reading what was drawn.
 *
 * **One test per state.** A list (state 1), a detail sheet (state 2), an empty
 * shelf (state 4), a signed-out sidebar (state 5), an archived detail (state
 * 9), and the `skill_not_found` a request for another organization's skill
 * gets. A failed read is a seventh test, because a failed read is not an
 * empty list and the surface must say so through the frame's notice rather
 * than draw the empty hint.
 *
 * The copy the assertions read is imported, not typed: a Han literal in this
 * file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `app/strings.ts`.
 */

import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { SKILL_ACTIVE_ID, SKILL_ARCHIVED_ID, FakeApi } from '../test/fakeApi'
import { SKILL_PHRASING_MOVE_LABELS, SKILL_TEXT } from './copy'
import { SkillsLibrary } from './SkillsLibrary'

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** Open the active skill's detail and wait for the settled sheet. */
async function openActiveSkill(): Promise<HTMLElement> {
  fireEvent.click(await screen.findByRole('button', { name: /advisor-2/ }))
  return screen.findByRole('dialog', { name: /advisor-2/ })
}

describe('state 1 - the sidebar list', () => {
  it('draws each skill by its pseudonym, with its counts and its archived tag', async () => {
    render(<SkillsLibrary signedIn />)

    // The list is a navigation region named by the section title.
    const list = await screen.findByRole('navigation', {
      name: SKILL_TEXT['sidebar.title'],
    })
    expect(list).toBeInTheDocument()

    const active = await screen.findByRole('button', { name: new RegExp('advisor-2') })
    expect(active).toHaveTextContent(SKILL_TEXT['sidebar.count'](2, 208))

    const archived = screen.getByRole('button', { name: /advisor-1/ })
    expect(archived).toHaveTextContent(SKILL_TEXT['sidebar.archived'])

    // The archived row draws the tag instead of the count, never both.
    expect(archived).not.toHaveTextContent(SKILL_TEXT['sidebar.count'](2, 208))
  })
})

describe('state 2 - the active skill detail', () => {
  it('draws the three count families with zeros, the provenance and the prompt verbatim', async () => {
    render(<SkillsLibrary signedIn onArchive={vi.fn()} onUse={vi.fn()} />)
    const dialog = await openActiveSkill()

    // Six stats, drawn from the skill row's own counts.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.stat.papers'])
    expect(dialog).toHaveTextContent('208')

    // Each family names its unit, so a count can be checked against a text.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.family.editKindsUnit'])
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.family.phrasingMovesUnit'])
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.family.decisionPatternsUnit'])

    // A zero count is information: `reorder` was counted and is zero, so the
    // row is drawn, not hidden.
    const reorder = screen.getByText(SKILL_PHRASING_MOVE_LABELS.reorder ?? 'reorder')
    expect(reorder.closest('.skill-bar')?.textContent).toContain('0')

    // The provenance chips name the four counts they feed.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.provenance.changes'](208))
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.provenance.comments'](41))
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.provenance.decisions'](33))
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.provenance.edits'](120))

    // The prompt is the service's own line, shown verbatim.
    expect(
      screen.getByText(/Style advisor-2, distilled from 2 papers the mentor marked up\./),
    ).toBeInTheDocument()

    // An active skill carries both footer actions.
    expect(screen.getByRole('button', { name: SKILL_TEXT['detail.action.archive'] })).toBeEnabled()
    expect(screen.getByRole('button', { name: SKILL_TEXT['detail.action.use'] })).toBeEnabled()
    expect(dialog).not.toHaveTextContent(SKILL_TEXT['detail.banner.archived'])
  })

  it('sends the skill id when the round-use action is pressed', async () => {
    const onUse = vi.fn()
    render(<SkillsLibrary signedIn onUse={onUse} />)
    await openActiveSkill()

    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['detail.action.use'] }))

    expect(onUse).toHaveBeenCalledWith(SKILL_ACTIVE_ID)
  })

  it('moves focus into the sheet and closes on Escape back to the row', async () => {
    render(<SkillsLibrary signedIn />)
    const row = await screen.findByRole('button', { name: /advisor-2/ })
    row.focus()
    fireEvent.click(row)

    const dialog = await screen.findByRole('dialog', { name: /advisor-2/ })
    const close = screen.getByRole('button', { name: SKILL_TEXT['detail.close'] })
    await waitFor(() => expect(close).toHaveFocus())

    fireEvent.keyDown(dialog, { key: 'Escape' })

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(row).toHaveFocus()
  })
})

describe('state 4 - the sidebar with no skills yet', () => {
  it('says there are none, and how the first one comes to exist', async () => {
    fake.state.skills = []
    render(<SkillsLibrary signedIn />)

    expect(await screen.findByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['sidebar.emptyBody'])).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /advisor/ })).not.toBeInTheDocument()
  })
})

describe('state 5 - the sidebar when not signed in', () => {
  it('says the library belongs to an organization and asks the service nothing', async () => {
    render(<SkillsLibrary signedIn={false} />)

    expect(await screen.findByText(SKILL_TEXT['sidebar.signedOutTitle'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['sidebar.signedOutBody'])).toBeInTheDocument()
    // It is not the empty state: the library has not been read, not found empty.
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyTitle'])).not.toBeInTheDocument()
    expect(fake.requestsTo('/skills')).toHaveLength(0)
  })
})

describe('state 9 - the archived skill detail', () => {
  it('keeps the record, banners it as archived, and offers no round use', async () => {
    render(<SkillsLibrary signedIn />)

    fireEvent.click(await screen.findByRole('button', { name: /advisor-1/ }))
    const dialog = await screen.findByRole('dialog', { name: /advisor-1/ })

    // The record is kept: the counts are drawn.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.stat.papers'])
    // The state is said, not only coloured.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.banner.archived'])
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.status.archived'])

    // An archived skill is not consulted; the prompt section keeps its
    // heading and holds the sentence that says so.
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.prompt.title'])
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.prompt.archived'])

    // It cannot be selected or archived again.
    expect(
      screen.queryByRole('button', { name: SKILL_TEXT['detail.action.use'] }),
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: SKILL_TEXT['detail.action.archive'] }),
    ).not.toBeInTheDocument()
    expect(dialog).toHaveTextContent(SKILL_TEXT['detail.footer.archivedNote'])
  })
})

describe('skill_not_found', () => {
  it('answers for another organization’s skill as one that is not there', async () => {
    // The list names a skill whose detail this organization does not hold —
    // exactly what a request for another organization's skill looks like.
    delete fake.state.skillDetails[SKILL_ARCHIVED_ID]
    render(<SkillsLibrary signedIn />)

    fireEvent.click(await screen.findByRole('button', { name: /advisor-1/ }))

    expect(await screen.findByText(SKILL_TEXT['detail.notFound'])).toBeInTheDocument()
    // The record was not drawn from another organization's answer.
    expect(screen.queryByText(SKILL_TEXT['detail.stat.papers'])).not.toBeInTheDocument()
  })
})

describe('a failed list read', () => {
  it('reports the failure to the frame instead of drawing an empty shelf', async () => {
    fake.failSkillList = true
    const onReadFailed = vi.fn()
    render(<SkillsLibrary signedIn onReadFailed={onReadFailed} />)

    await waitFor(() => expect(onReadFailed).toHaveBeenCalledTimes(1))
    expect(onReadFailed.mock.calls[0]?.[0]).toContain('skills listing')

    // The hint belongs to "no styles yet", which is a different fact.
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyTitle'])).not.toBeInTheDocument()
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyBody'])).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /advisor/ })).not.toBeInTheDocument()
  })
})

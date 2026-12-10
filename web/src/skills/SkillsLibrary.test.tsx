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
 * gets. A failed read is a sixth test, because a failed read is not an empty
 * list and the sheet must say so.
 *
 * The copy the assertions read is imported, not typed: a Han literal in this
 * file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `copy.ts`.
 */

import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import {
  SKILL_ACTIVE_ID,
  SKILL_ARCHIVED_ID,
  FakeApi,
} from '../test/fakeApi'
import {
  SKILL_PHRASING_MOVE_LABELS,
  SKILL_STAT_LABELS,
  SKILL_TEXT,
} from './copy'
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

/** Open the active skill's detail and wait for the sheet. */
async function openActiveSkill(): Promise<void> {
  fireEvent.click(await screen.findByRole('button', { name: /advisor-2/ }))
  await screen.findByRole('dialog')
}

describe('state 1 - the sidebar list', () => {
  it('draws each skill by its pseudonym, with its counts and its archived tag', async () => {
    render(<SkillsLibrary signedIn />)

    const active = await screen.findByRole('button', { name: new RegExp('advisor-2') })
    expect(active).toHaveTextContent(SKILL_TEXT.sidebar.count(2, 208))

    const archived = screen.getByRole('button', { name: /advisor-1/ })
    expect(archived).toHaveTextContent(SKILL_TEXT.sidebar.archived)

    // The archived row draws the tag instead of the count, never both.
    expect(archived).not.toHaveTextContent(SKILL_TEXT.sidebar.count(2, 208))
  })
})

describe('state 2 - the active skill detail', () => {
  it('draws the three count families with zeros, the provenance and the prompt verbatim', async () => {
    render(<SkillsLibrary signedIn />)
    await openActiveSkill()

    const dialog = screen.getByRole('dialog')
    // Six stats, drawn from the skill row's own counts.
    expect(dialog).toHaveTextContent(SKILL_STAT_LABELS.papers)
    expect(dialog).toHaveTextContent('208')

    // A zero count is information: `reorder` was counted and is zero, so the
    // row is drawn, not hidden.
    const reorder = screen.getByText(SKILL_PHRASING_MOVE_LABELS.reorder ?? 'reorder')
    expect(reorder.closest('.skill-bar')?.textContent).toContain('0')

    // The prompt is the service's own line, shown verbatim.
    expect(
      screen.getByText(/Style advisor-2, distilled from 2 papers the mentor marked up\./),
    ).toBeInTheDocument()
  })

  it('sends the skill id when the round-use action is pressed', async () => {
    const onUse = vi.fn()
    render(<SkillsLibrary signedIn onUse={onUse} />)
    await openActiveSkill()

    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT.detail.use }))

    expect(onUse).toHaveBeenCalledWith(SKILL_ACTIVE_ID)
  })
})

describe('state 4 - the sidebar with no skills yet', () => {
  it('says there are none rather than drawing nothing', async () => {
    fake.state.skills = []
    render(<SkillsLibrary signedIn />)

    expect(await screen.findByText(SKILL_TEXT.sidebar.empty)).toBeInTheDocument()
  })
})

describe('state 5 - the sidebar when not signed in', () => {
  it('says a session is needed and asks the service nothing', async () => {
    render(<SkillsLibrary signedIn={false} />)

    expect(await screen.findByText(SKILL_TEXT.sidebar.signedOut)).toBeInTheDocument()
    expect(fake.requestsTo('/skills')).toHaveLength(0)
  })
})

describe('state 9 - the archived skill detail', () => {
  it('keeps the record, shows no prompt, and offers no round use', async () => {
    render(<SkillsLibrary signedIn />)

    fireEvent.click(await screen.findByRole('button', { name: /advisor-1/ }))
    await screen.findByRole('dialog')

    // The record is kept: the counts are drawn.
    expect(screen.getByText(SKILL_STAT_LABELS.papers)).toBeInTheDocument()
    // An archived skill is not consulted, so there is no prompt.
    expect(screen.queryByText(SKILL_TEXT.detail.promptTitle)).not.toBeInTheDocument()
    // It cannot be selected for a round.
    expect(screen.queryByRole('button', { name: SKILL_TEXT.detail.use })).not.toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT.detail.archivedNote)).toBeInTheDocument()
  })
})

describe('skill_not_found', () => {
  it('answers for another organization’s skill as one that is not there', async () => {
    // The list names a skill whose detail this organization does not hold —
    // exactly what a request for another organization's skill looks like.
    delete fake.state.skillDetails[SKILL_ARCHIVED_ID]
    render(<SkillsLibrary signedIn />)

    fireEvent.click(await screen.findByRole('button', { name: /advisor-1/ }))

    expect(await screen.findByText(SKILL_TEXT.detail.notFound)).toBeInTheDocument()
  })

  it('says a failed read is a failure, never an empty shelf', async () => {
    fake.state.skills = []
    vi.stubGlobal('fetch', () =>
      Promise.resolve(
        new Response(JSON.stringify({ reason: 'service_unavailable', message: 'offline' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    )
    render(<SkillsLibrary signedIn />)

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('offline'))
  })
})

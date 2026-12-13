/**
 * The Skills library's nine states, tested against a fake of the API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so the whole path is real**: the client, the
 * paths, the two credentials and the components. What each test breaks is the
 * property its state names, and each is checked by reading what was drawn.
 *
 * **One describe per state.** The sidebar list (1), the active detail (2),
 * the distil dialog (3), the empty shelf (4), the signed-out sidebar (5), the
 * choice at upload (6), the composer's chip and popover (7), the review
 * desk's chip (8) and the archived detail (9). The consent gate is its own
 * describe (10) because it is its own rule — the owner's decision of
 * 2026-12-13 — and each of its tests breaks one way of the gate. The last two
 * describes are the service's own answers — a read that failed, and the
 * refusals the design branches on — because a failed read is not an empty
 * list and a refusal is not a failure.
 *
 * The copy the assertions read is imported, not typed: a Han literal in this
 * file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `app/strings.ts`.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useCallback, useEffect, useState } from 'react'
import type { JSX, ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AccountsRoot } from '../accounts/AccountsRoot'
import { api } from '../api/client'
import type { ReviewRoundCurrent } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { TEXT } from '../app/strings'
import { ModelsProvider } from '../models/ModelsProvider'
import { resetModelSelection } from '../models/selection'
import { FAKE_TOKEN, FakeApi, SECOND_PROJECT_ID, SKILL_ACTIVE_ID } from '../test/fakeApi'
import type { ConsentRecord } from './consent'
import { consentFixture } from './consentFixtures'
import type { RoundCurrentData } from '../views/rounds'
import { SKILL_NAME_EXAMPLE, SKILL_TEXT, shortProjectName } from './copy'
import { DeskStyleChip } from './DeskStyleChip'
import { DistilDialog } from './DistilDialog'
import { HomeComposer } from './HomeComposer'
import { SkillSheet } from './SkillSheet'
import { SkillsProvider } from './SkillsProvider'
import type { SkillsRound } from './SkillsProvider'
import { SkillsSidebar } from './SkillsSidebar'
import { UploadStyleCard } from './UploadStyleCard'

let fake: FakeApi
/** What the library told the frame a failed read said. */
let notices: string[] = []

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  notices = []
  resetModelSelection()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/**
 * The frame's round, as the library needs it: the service's own answer to
 * `GET /review/round`, read again whenever a write asks for it.
 */
function useTestRound(): SkillsRound {
  const [current, setCurrent] = useState<RoundCurrentData | null>(null)
  const readAgain = useCallback((): void => {
    void api
      .get<ReviewRoundCurrent>(API_PATHS.reviewRoundCurrent)
      .then((answer) => {
        setCurrent({
          projectId: answer.project_id,
          versionId: answer.version_id,
          sourceRootId: answer.source_root_id,
          sourceKey: answer.source_key,
          applied: answer.applied,
          skillId: answer.skill_id,
        })
      })
      .catch(() => {
        setCurrent(null)
      })
  }, [])
  useEffect(() => {
    readAgain()
  }, [readAgain])
  return { current, readAgain }
}

/**
 * The frame the surfaces are drawn in: the account gate, the provider, and
 * whatever is mounted. The gate is the real one, so a surface is drawn for
 * the account the fake service says is signed in.
 */
function Harness({ children }: { readonly children: ReactNode }): JSX.Element {
  const round = useTestRound()
  return (
    <AccountsRoot>
      <SkillsProvider
        round={round}
        onReadFailed={(message) => {
          notices.push(message)
        }}
      >
        <ModelsProvider>{children}</ModelsProvider>
      </SkillsProvider>
    </AccountsRoot>
  )
}

/** The same frame with no account gate at all: a page that has no session. */
function Bare({ children }: { readonly children: ReactNode }): JSX.Element {
  const round = useTestRound()
  return <SkillsProvider round={round}>{children}</SkillsProvider>
}

/** The sidebar's rows, once the list read has landed. */
async function sidebarRows(): Promise<HTMLElement[]> {
  const list = await screen.findByRole('navigation', { name: SKILL_TEXT['sidebar.title'] })
  return within(list).getAllByRole('button')
}

/** Open one skill's detail and wait for the settled sheet. */
async function openSkill(name: RegExp): Promise<HTMLElement> {
  fireEvent.click(await screen.findByRole('button', { name }))
  return screen.findByRole('dialog', { name })
}

/**
 * Seed a consent record covering the two papers with rounds.
 *
 * **Seeded in the service's store, not handed to the component.** The page
 * still reads it through `GET /skills/consents`, so a test that seeds this
 * exercises the same read a recorded consent would.
 */
function seedConsent(): void {
  const record: ConsentRecord = { ...consentFixture(), record_id: 'consent-fixture' }
  fake.state.consents[record.record_id] = {
    record,
    projectIds: [fake.reviewCurrentRound.project_id, SECOND_PROJECT_ID],
  }
}

/** Give the round a selection, as the service would answer it. */
function roundSelects(skillId: string | null): void {
  fake.reviewCurrentRound = { ...fake.reviewCurrentRound, skill_id: skillId }
  fake.reviewRounds = fake.reviewRounds.map((round) => ({ ...round, skill_id: skillId }))
}

describe('state 1 - the sidebar list', () => {
  it('draws each skill by its pseudonym and its count, and tags the archived one', async () => {
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    const rows = await sidebarRows()
    expect(rows).toHaveLength(2)
    expect(rows[0]).toHaveTextContent('advisor-2')
    expect(rows[0]).toHaveTextContent(SKILL_TEXT['sidebar.count'](2, 208))
    expect(rows[1]).toHaveTextContent('advisor-1')
    expect(rows[1]).toHaveTextContent(SKILL_TEXT['sidebar.archived'])
    expect(rows[1]).not.toHaveTextContent(SKILL_TEXT['sidebar.count'](2, 208))
  })

  it('marks the row whose detail is open, and carries the session on the read', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const rows = await sidebarRows()
    fireEvent.click(rows[0] as HTMLElement)
    await screen.findByRole('dialog', { name: /advisor-2/ })
    expect(rows[0]).toHaveAttribute('aria-current', 'true')
    expect(rows[1]).not.toHaveAttribute('aria-current')

    // The organization is the session's: the read carries the cookie the
    // browser holds, and no token, because a read changes nothing.
    const read = fake.requestsTo('/skills')[0]
    expect(read?.credentials).toBe('same-origin')
    expect(read?.headers['authorization']).toBeUndefined()
  })
})

describe('state 2 - the detail of an active skill', () => {
  it('draws the six counts, every label with its zero, the provenance and the prompt verbatim', async () => {
    const detail = fake.state.skillDetails[SKILL_ACTIVE_ID]
    expect(detail).toBeDefined()
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    const papers = within(sheet).getByText(SKILL_TEXT['detail.stat.papers']).parentElement
    expect(papers).toHaveTextContent(String(detail?.source_project_count))
    const edits = within(sheet).getByText(SKILL_TEXT['detail.stat.edits']).parentElement
    expect(edits).toHaveTextContent(String(detail?.edit_action_count))

    // A label the marker never reached is drawn with its zero.
    const reorder = within(sheet).getByText(SKILL_TEXT['phrasingMove.reorder'])
    expect(reorder.parentElement).toHaveTextContent('0')
    const undecided = within(sheet).getByText(SKILL_TEXT['decisionPattern.undecided'])
    expect(undecided.parentElement).toHaveTextContent(
      String(detail?.decision_patterns.at(-1)?.count),
    )

    expect(within(sheet).getByText(SKILL_TEXT['detail.provenance.note'])).toBeInTheDocument()
    const prompt = within(sheet).getByText(SKILL_TEXT['detail.prompt.title']).nextElementSibling
    expect(prompt).toHaveTextContent(detail?.prompt_summary.join(' ') ?? '')
    expect(within(sheet).getByText(SKILL_TEXT['detail.guard'])).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['detail.status.active'])).toBeInTheDocument()
  })

  it('draws the phrasing moves largest first, and the provenance in its fixed order', async () => {
    const detail = fake.state.skillDetails[SKILL_ACTIVE_ID]
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)

    // The service sends the moves in the vocabulary's own order; the sheet
    // draws them by how often the marker made them, so the fixture's
    // 61, 28, 19, 12, 35, 0 is drawn 61, 35, 28, 19, 12, 0.
    const moves = within(sheet).getByText(SKILL_TEXT['phrasingMove.add']).closest('.skills-family')
    expect(moves).not.toBeNull()
    const drawn = Array.from(moves?.querySelectorAll('.skills-bars > span:first-child') ?? []).map(
      (node) => node.textContent,
    )
    expect(drawn).toEqual([
      SKILL_TEXT['phrasingMove.add'],
      SKILL_TEXT['phrasingMove.reword'],
      SKILL_TEXT['phrasingMove.cut'],
      SKILL_TEXT['phrasingMove.compress'],
      SKILL_TEXT['phrasingMove.expand'],
      SKILL_TEXT['phrasingMove.reorder'],
    ])

    // The provenance rows are stored by kind; the line is drawn changes,
    // comments, decisions, edits.
    const provenance = within(sheet).getByText(SKILL_TEXT['detail.provenance.label']).parentElement
    const chips = Array.from(provenance?.querySelectorAll('.skills-chip') ?? []).map(
      (node) => node.textContent,
    )
    expect(chips).toEqual([
      SKILL_TEXT['detail.provenance.changes'](detail?.revision_event_count ?? 0),
      SKILL_TEXT['detail.provenance.comments'](detail?.feedback_event_count ?? 0),
      SKILL_TEXT['detail.provenance.decisions'](detail?.decision_count ?? 0),
      SKILL_TEXT['detail.provenance.edits'](detail?.edit_action_count ?? 0),
    ])
  })

  it('moves the focus to the close control, and Escape gives it back to the row', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const rows = await sidebarRows()
    // A press focuses the row it lands on; the library remembers that element
    // as the one the focus returns to.
    rows[0]?.focus()
    const sheet = await openSkill(/advisor-2/)
    const close = within(sheet).getByRole('button', { name: SKILL_TEXT['detail.close'] })
    await waitFor(() => {
      expect(close).toHaveFocus()
    })

    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).toBeNull()
    })
    expect(rows[0]).toHaveFocus()
  })

  it('archives from the footer, and the sheet then draws the service’s own answer', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    fireEvent.click(
      within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.archive'] }),
    )

    await within(sheet).findByText(SKILL_TEXT['detail.banner.archived'])
    expect(fake.state.skillDetails[SKILL_ACTIVE_ID]?.status).toBe('archived')
    expect(
      within(sheet).queryByRole('button', { name: SKILL_TEXT['detail.action.use'] }),
    ).toBeNull()
  })

  it('selects the skill for the frame’s round, and the header’s round count moves', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    const before = fake.state.skillDetails[SKILL_ACTIVE_ID]?.selected_round_count ?? 0
    fireEvent.click(within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.use'] }))

    await waitFor(() => {
      expect(fake.roundSkillWrites).toBe(1)
    })
    expect(fake.reviewCurrentRound.skill_id).toBe(SKILL_ACTIVE_ID)
    await within(sheet).findByText(SKILL_TEXT['detail.rounds'](before + 1))
    const write = fake.requests.find((request) => request.method === 'PUT')
    expect(write?.headers['authorization']).toBe(`Bearer ${FAKE_TOKEN}`)
  })
})

describe('state 3 - the distil dialog', () => {
  /** Open the dialog and wait for its papers. */
  async function openDialog(): Promise<HTMLElement> {
    const add = await screen.findByRole('button', { name: SKILL_TEXT['sidebar.add'] })
    await waitFor(() => {
      expect(add).toBeEnabled()
    })
    fireEvent.click(add)
    const dialog = await screen.findByRole('dialog', { name: SKILL_TEXT['distil.title'] })
    await within(dialog).findAllByRole('checkbox')
    return dialog
  }

  it('checks every paper with a round, lists the one without, and sends nothing until both answers are there', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDialog()
    const boxes = within(dialog).getAllByRole('checkbox')
    expect(boxes).toHaveLength(3)
    expect(boxes[0]).toBeChecked()
    expect(boxes[1]).toBeChecked()
    expect(boxes[2]).toBeDisabled()
    expect(boxes[2]).not.toBeChecked()
    expect(within(dialog).getByText(SKILL_TEXT['distil.paperNoRound'])).toBeInTheDocument()

    const submit = within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] })
    const nameField = within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE)

    // The button is there to press from the start. A press with no name
    // sends nothing and puts the caret where the page still needs an answer.
    expect(submit).toBeEnabled()
    fireEvent.click(submit)
    expect(fake.distillations).toBe(0)
    expect(nameField).toHaveFocus()

    // With a name and no paper checked, the press goes to the first paper
    // that can be checked, and still sends nothing.
    fireEvent.change(nameField, { target: { value: 'reviewer-c' } })
    fireEvent.click(boxes[0] as HTMLElement)
    fireEvent.click(boxes[1] as HTMLElement)
    fireEvent.click(submit)
    expect(fake.distillations).toBe(0)
    expect(boxes[0]).toHaveFocus()
  })

  it('sends the name and the papers under the recorded consent, then opens the new skill', async () => {
    seedConsent()
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
        <SkillSheet />
      </Harness>,
    )

    const dialog = await openDialog()
    fireEvent.change(within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE), {
      target: { value: 'reviewer-c' },
    })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))

    await screen.findByRole('dialog', { name: /reviewer-c/ })
    expect(fake.distillations).toBe(1)
    const posted = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/skills'),
    )
    expect(JSON.parse(posted?.body ?? '{}')).toEqual({
      display_name: 'reviewer-c',
      project_ids: [fake.reviewCurrentRound.project_id, SECOND_PROJECT_ID],
      record_id: 'consent-fixture',
    })
  })

  it('marks the field when the service says the name is not a role', async () => {
    seedConsent()
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDialog()
    const field = within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE)
    fireEvent.change(field, { target: { value: 'Lin' } })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))

    await waitFor(() => {
      expect(field).toHaveAttribute('aria-invalid', 'true')
    })
    expect(within(dialog).getByRole('alert')).toHaveTextContent('not a role pseudonym')
    expect(fake.state.skills.map((skill) => skill.display_name)).not.toContain('Lin')
  })

  it('quotes another refusal and reads the papers again when one of them is gone', async () => {
    seedConsent()
    fake.refuseDistil = {
      reason: 'chain_project_not_found',
      message: 'one of the named projects is not in the store.',
    }
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDialog()
    fireEvent.change(within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE), {
      target: { value: 'reviewer-c' },
    })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))

    await within(dialog).findByText('one of the named projects is not in the store.')
    await waitFor(() => {
      expect(fake.requestsTo('/projects/cards').length).toBeGreaterThan(1)
    })
  })
})

describe('state 10 - the mentor’s consent gates a distillation', () => {
  /** Open the dialog and wait for its papers. */
  async function openDistilDialog(): Promise<HTMLElement> {
    const add = await screen.findByRole('button', { name: SKILL_TEXT['sidebar.add'] })
    await waitFor(() => {
      expect(add).toBeEnabled()
    })
    fireEvent.click(add)
    const dialog = await screen.findByRole('dialog', { name: SKILL_TEXT['distil.title'] })
    await within(dialog).findAllByRole('checkbox')
    return dialog
  }

  /** The form's fields, as the consent form draws them. */
  async function openForm(dialog: HTMLElement): Promise<{
    readonly role: HTMLElement
    readonly date: HTMLElement
    readonly record: HTMLElement
  }> {
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['consent.open'] }))
    return {
      role: await within(dialog).findByPlaceholderText(SKILL_TEXT['consent.roleExample']),
      date: within(dialog).getByDisplayValue(/^\d{4}-\d{2}-\d{2}$/),
      record: within(dialog).getByRole('button', { name: SKILL_TEXT['consent.record'] }),
    }
  }

  it('refuses to distil with no record, says why, and goes to the form', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDistilDialog()
    // The gate says which fact is missing before anything is pressed.
    expect(await within(dialog).findByText(SKILL_TEXT['consent.state.none'])).toBeInTheDocument()
    fireEvent.change(within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE), {
      target: { value: 'reviewer-c' },
    })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))

    // Nothing was sent, and the form that records a consent is open.
    expect(fake.distillations).toBe(0)
    expect(fake.requestsTo('/skills').filter((r) => r.method === 'POST')).toHaveLength(0)
    expect(
      await within(dialog).findByPlaceholderText(SKILL_TEXT['consent.roleExample']),
    ).toHaveFocus()
  })

  it('records a consent for the checked papers, then distils under it', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
        <SkillSheet />
      </Harness>,
    )

    const dialog = await openDistilDialog()
    const form = await openForm(dialog)
    // A name is refused on the page, with the sentence that says why, and
    // nothing is sent to the service.
    fireEvent.change(form.role, { target: { value: 'Lin' } })
    fireEvent.click(form.record)
    expect(within(dialog).getByText(SKILL_TEXT['consent.roleNotARole'])).toBeInTheDocument()
    expect(fake.requestsTo('/skills/consents').filter((r) => r.method === 'POST')).toHaveLength(0)

    // A role pseudonym and a real day record it, for the papers checked.
    fireEvent.change(form.role, { target: { value: 'mentor-lab' } })
    fireEvent.change(form.date, { target: { value: '2026-12-13' } })
    fireEvent.click(form.record)

    // The gate reads again and says the record is there, with who recorded
    // it; the distillation then goes under that record.
    expect(
      await within(dialog).findByText(
        SKILL_TEXT['consent.state.recorded'](
          'mentor-lab',
          '2026-12-13',
          SKILL_TEXT['consent.scope.styleDistillation'],
        ),
      ),
    ).toBeInTheDocument()
    expect(
      within(dialog).getByText(SKILL_TEXT['consent.recordedBy'](fake.account?.display_name ?? '')),
    ).toBeInTheDocument()
    const posted = fake.requestsTo('/skills/consents').find((r) => r.method === 'POST')
    expect(JSON.parse(posted?.body ?? '{}')).toEqual({
      role_label: 'mentor-lab',
      scope: 'style_distillation',
      date: '2026-12-13',
      project_ids: [fake.reviewCurrentRound.project_id, SECOND_PROJECT_ID],
    })

    fireEvent.change(within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE), {
      target: { value: 'reviewer-c' },
    })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))
    await screen.findByRole('dialog', { name: /reviewer-c/ })
    expect(fake.distillations).toBe(1)
    const sent = fake.requests.find((r) => r.method === 'POST' && r.url.endsWith('/skills'))
    expect((JSON.parse(sent?.body ?? '{}') as { record_id?: string }).record_id).toBe('consent-01')
  })

  it('keeps the gate shut when the record covers only some of the checked papers', async () => {
    const record: ConsentRecord = { ...consentFixture(), record_id: 'consent-partial' }
    fake.state.consents[record.record_id] = {
      record,
      projectIds: [fake.reviewCurrentRound.project_id],
    }
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDistilDialog()
    expect(await within(dialog).findByText(SKILL_TEXT['consent.state.missing'])).toBeInTheDocument()
    fireEvent.change(within(dialog).getByPlaceholderText(SKILL_NAME_EXAMPLE), {
      target: { value: 'reviewer-c' },
    })
    fireEvent.click(within(dialog).getByRole('button', { name: SKILL_TEXT['distil.submit'] }))
    expect(fake.distillations).toBe(0)
  })

  it('opens the gate when the paper the record did not cover is taken out of the distillation', async () => {
    const record: ConsentRecord = { ...consentFixture(), record_id: 'consent-partial' }
    fake.state.consents[record.record_id] = {
      record,
      projectIds: [fake.reviewCurrentRound.project_id],
    }
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDistilDialog()
    expect(await within(dialog).findByText(SKILL_TEXT['consent.state.missing'])).toBeInTheDocument()
    // The second paper is the one the record does not cover.
    fireEvent.click(within(dialog).getAllByRole('checkbox')[1] as HTMLElement)
    expect(
      await within(dialog).findByText(
        SKILL_TEXT['consent.state.recorded'](
          record.role_label,
          record.date,
          SKILL_TEXT['consent.scope.styleDistillation'],
        ),
      ),
    ).toBeInTheDocument()
  })

  it('quotes the service’s refusal of a record and leaves the form open', async () => {
    fake.refuseConsent = {
      reason: 'consent_store_unavailable',
      message: 'the consent store is not answering.',
    }
    render(
      <Harness>
        <SkillsSidebar />
        <DistilDialog />
      </Harness>,
    )

    const dialog = await openDistilDialog()
    const form = await openForm(dialog)
    fireEvent.change(form.role, { target: { value: 'mentor-lab' } })
    fireEvent.click(form.record)
    expect(
      await within(dialog).findByText('the consent store is not answering.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByPlaceholderText(SKILL_TEXT['consent.roleExample'])).toHaveValue(
      'mentor-lab',
    )
  })

  it('shows the record a style was distilled under, and says when there is none', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const active = await openSkill(/advisor-2/)
    expect(
      within(active).getByText(SKILL_TEXT['detail.consent.recorded']('mentor-lab', '2026-11-27')),
    ).toBeInTheDocument()
    expect(
      within(active).getByText(SKILL_TEXT['detail.consent.recordId']('consent-2026-11-27-01')),
    ).toBeInTheDocument()
    // The one name the sheet draws is the account that recorded the consent,
    // in the line beside the record's scope and id.
    const line = within(active)
      .getByText(SKILL_TEXT['detail.consent.recordId']('consent-2026-11-27-01'))
      .closest('p')
    expect(line).toHaveTextContent(SKILL_TEXT['consent.recordedBy'](consentFixture().recorded_by))

    // The archived fixture carries no record: the sheet says so.
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['detail.close'] }))
    const archived = await openSkill(/advisor-1/)
    expect(within(archived).getByText(SKILL_TEXT['detail.consent.none'])).toBeInTheDocument()
  })
})

describe('state 4 - no skills yet', () => {
  it('says how the first one comes to exist, and draws no row', async () => {
    fake.state.skills = []
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    expect(await screen.findByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['sidebar.emptyBody'])).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: SKILL_TEXT['sidebar.title'] })).toBeNull()
  })
})

describe('state 5 - not signed in', () => {
  it('says the library belongs to an organization, and reads nothing', async () => {
    render(
      <Bare>
        <SkillsSidebar />
      </Bare>,
    )

    expect(await screen.findByText(SKILL_TEXT['sidebar.signedOutTitle'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['sidebar.signedOutBody'])).toBeInTheDocument()
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeNull()
    expect(fake.requestsTo('/skills')).toHaveLength(0)
  })

  it('draws the same hint when the service refuses the read for want of a session', async () => {
    fake.refuseSkillsSession = 'session_missing'
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    expect(await screen.findByText(SKILL_TEXT['sidebar.signedOutTitle'])).toBeInTheDocument()
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeNull()
    expect(notices).toEqual([])
  })
})

describe('state 6 - the choice at upload', () => {
  it('draws one row per active style and not now, with the round’s own choice checked', async () => {
    roundSelects(SKILL_ACTIVE_ID)
    render(
      <Harness>
        <UploadStyleCard />
      </Harness>,
    )

    const card = await screen.findByRole('region', { name: SKILL_TEXT['picker.importTitle'] })
    const radios = within(card).getAllByRole('radio')
    expect(radios).toHaveLength(2)
    expect(radios[0]).toBeChecked()
    expect(radios[1]).not.toBeChecked()
    expect(within(card).getByText(SKILL_TEXT['picker.notNow'])).toBeInTheDocument()
    // The archived style is not offered.
    expect(within(card).queryByText('advisor-1')).toBeNull()
  })

  it('writes the selection for the frame’s round, and clears it for not now', async () => {
    render(
      <Harness>
        <UploadStyleCard />
      </Harness>,
    )

    const card = await screen.findByRole('region', { name: SKILL_TEXT['picker.importTitle'] })
    fireEvent.click(within(card).getAllByRole('radio')[0] as HTMLElement)
    await waitFor(() => {
      expect(fake.roundSkillWrites).toBe(1)
    })
    await waitFor(() => {
      expect(within(card).getAllByRole('radio')[0]).toBeChecked()
    })

    fireEvent.click(within(card).getAllByRole('radio')[1] as HTMLElement)
    await waitFor(() => {
      expect(fake.roundSkillClears).toBe(1)
    })
    await waitFor(() => {
      expect(within(card).getAllByRole('radio')[1]).toBeChecked()
    })
    expect(fake.reviewCurrentRound.skill_id).toBeNull()
  })

  it('draws no card when the library could not be read', async () => {
    fake.failSkillList = true
    render(
      <Harness>
        <UploadStyleCard />
      </Harness>,
    )

    await waitFor(() => {
      expect(notices).toHaveLength(1)
    })
    expect(screen.queryByRole('region', { name: SKILL_TEXT['picker.importTitle'] })).toBeNull()
  })
})

describe('state 7 - the composer’s style chip', () => {
  it('carries the label alone with no selection, and names the round’s style once there is one', async () => {
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await screen.findByRole('button', { name: SKILL_TEXT['composer.styleLabel'] })
    expect(chip).toHaveTextContent(SKILL_TEXT['composer.style'])

    roundSelects(SKILL_ACTIVE_ID)
    // The round is read again by the frame; the chip follows the service.
    await waitFor(() => {
      expect(chip).toBeEnabled()
    })
    fireEvent.click(chip)
    const group = await screen.findByRole('radiogroup', { name: SKILL_TEXT['picker.title'] })
    fireEvent.click(within(group).getAllByRole('radio')[0] as HTMLElement)
    await waitFor(() => {
      expect(fake.roundSkillWrites).toBe(1)
    })
    expect(screen.queryByRole('radiogroup')).toBeNull()
    await waitFor(() => {
      expect(chip).toHaveTextContent(SKILL_TEXT['composer.styleWith']('advisor-2'))
    })
  })

  it('says which project the picker acts on', async () => {
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await screen.findByRole('button', { name: SKILL_TEXT['composer.styleLabel'] })
    await waitFor(() => {
      expect(chip).toBeEnabled()
    })
    fireEvent.click(chip)
    expect(
      await screen.findByText(
        SKILL_TEXT['picker.actsOn'](
          shortProjectName('What the sediment record says about the winter'),
        ),
      ),
    ).toBeInTheDocument()
  })

  it('sends the question, and says the reply is deferred with the style the prompt carried', async () => {
    roundSelects(SKILL_ACTIVE_ID)
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const box = await screen.findByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    await waitFor(() => {
      expect(box).toBeEnabled()
    })
    const send = screen.getByRole('button', { name: SKILL_TEXT['composer.send'] })

    // A press with an empty box sends nothing and puts the caret in the box.
    fireEvent.click(send)
    expect(fake.conversationSends).toBe(0)
    expect(box).toHaveFocus()

    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(send)

    expect(
      await screen.findByText(
        SKILL_TEXT['composer.deferred'] + SKILL_TEXT['composer.withSkill']('advisor-2', 2),
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Why is this paragraph marked?')).toBeInTheDocument()
    expect(fake.conversationSends).toBe(1)
  })

  it('is off, and says so, when the registry holds no available model', async () => {
    fake.state.models = fake.state.models.map((model) => ({ ...model, available: false }))
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    expect(await screen.findByText(TEXT.models.none)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])).toBeDisabled()
  })
})

describe('state 8 - the review desk’s chip', () => {
  it('is not drawn when the round selected nothing', async () => {
    render(
      <Harness>
        <DeskStyleChip />
      </Harness>,
    )

    await waitFor(() => {
      expect(fake.requestsTo('/review/round')).toHaveLength(1)
    })
    expect(screen.queryByRole('button', { name: SKILL_TEXT['desk.label']('advisor-2') })).toBeNull()
  })

  it('names the round’s style, and pressing it opens that style’s detail', async () => {
    roundSelects(SKILL_ACTIVE_ID)
    render(
      <Harness>
        <DeskStyleChip />
        <SkillSheet />
      </Harness>,
    )

    const chip = await screen.findByRole('button', { name: SKILL_TEXT['desk.label']('advisor-2') })
    expect(chip).toHaveTextContent(SKILL_TEXT['composer.style'])
    expect(within(chip).getByText('advisor-2')).toBeInTheDocument()
    fireEvent.click(chip)
    await screen.findByRole('dialog', { name: /advisor-2/ })
  })

  it('is not drawn when the round’s skill is one this organization does not hold', async () => {
    roundSelects('skill-of-another-organization')
    render(
      <Harness>
        <DeskStyleChip />
      </Harness>,
    )

    await waitFor(() => {
      expect(fake.requestsTo('/skills/skill-of-another-organization')).toHaveLength(1)
    })
    expect(screen.queryByRole('button')).toBeNull()
  })
})

describe('state 9 - the detail of an archived skill', () => {
  it('draws the banner, keeps the record, and offers no way to select it', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-1/)
    expect(within(sheet).getByText(SKILL_TEXT['detail.banner.archived'])).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['detail.status.archived'])).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['detail.prompt.archived'])).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['detail.footer.archivedNote'])).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['detail.stat.papers'])).toBeInTheDocument()
    expect(
      within(sheet).queryByRole('button', { name: SKILL_TEXT['detail.action.archive'] }),
    ).toBeNull()
    expect(
      within(sheet).queryByRole('button', { name: SKILL_TEXT['detail.action.use'] }),
    ).toBeNull()
  })
})

describe('the service did not answer', () => {
  it('tells the frame rather than drawing an empty shelf', async () => {
    fake.failSkillList = true
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    await waitFor(() => {
      expect(notices).toEqual(['the service is not answering the skills listing.'])
    })
    expect(screen.queryByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeNull()
    expect(screen.queryByRole('navigation', { name: SKILL_TEXT['sidebar.title'] })).toBeNull()
  })
})

describe('the service refused', () => {
  it('says a skill that is not there, and reads the list again', async () => {
    delete fake.state.skillDetails[SKILL_ACTIVE_ID]
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    fireEvent.click(await screen.findByRole('button', { name: /advisor-2/ }))
    expect(await screen.findByText(SKILL_TEXT['detail.notFound'])).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.requestsTo('/skills').length).toBeGreaterThan(1)
    })
  })

  it('quotes an archived style’s refusal to be selected, and reads the list again', async () => {
    fake.refuseRoundSkill = {
      reason: 'skill_not_active',
      message: 'the skill is archived, and an archived skill is not selected.',
    }
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    fireEvent.click(within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.use'] }))

    expect(
      await within(sheet).findByText(
        'the skill is archived, and an archived skill is not selected.',
      ),
    ).toBeInTheDocument()
    await waitFor(() => {
      expect(fake.requestsTo('/skills').length).toBeGreaterThan(1)
    })
    expect(fake.reviewCurrentRound.skill_id).toBeNull()
  })

  it('quotes a refused archive in the sheet', async () => {
    fake.refuseArchive = {
      reason: 'permission_denied',
      message: 'the policy does not permit archiving this skill.',
    }
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    fireEvent.click(
      within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.archive'] }),
    )

    expect(
      await within(sheet).findByText('the policy does not permit archiving this skill.'),
    ).toBeInTheDocument()
    expect(fake.state.skillDetails[SKILL_ACTIVE_ID]?.status).toBe('active')
  })
})

describe("the project's short name", () => {
  it('keeps a short name, and draws a long one by its head and its tail', () => {
    expect(shortProjectName('abcdefgh')).toBe('abcdefgh')
    expect(shortProjectName('abcdefghijklmnop')).toBe('abcde…op')
    expect(shortProjectName('What the sediment record says about the winter')).toBe(
      'What the sediment…',
    )
  })
})

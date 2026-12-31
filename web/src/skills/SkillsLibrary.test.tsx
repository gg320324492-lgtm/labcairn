/**
 * The Skills library's nine states, tested against a fake of the API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so the whole path is real**: the client, the
 * paths, the two credentials and the components. What each test breaks is the
 * property its state names, and each is checked by reading what was drawn.
 *
 * **One describe per state.** The sidebar list (1), the active detail (2),
 * the download (3), the empty shelf (4), the signed-out sidebar (5), the
 * choice at upload (6), the composer's chip and popover (7), the review
 * desk's chip (8) and the archived detail (9), plus the version history
 * (10), which is drawn from the live `GET /skills/{id}/versions` route. The
 * last two describes are the service's own answers — a read that failed, and
 * the refusals the design branches on — because a failed read is not an
 * empty list and a refusal is not a failure. **No state offers to create a
 * skill**: the owner decided on 2026-12-13 that the app does not distil, and
 * the empty shelf is the one that would have offered it.
 *
 * The copy the assertions read is imported, not typed: a Han literal in this
 * file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `app/strings.ts`.
 */

import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useCallback, useEffect, useState } from 'react'
import type { JSX, ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AccountsRoot } from '../accounts/AccountsRoot'
import { api } from '../api/client'
import type { ReviewRoundCurrent } from '../api/generated'
import { API_PATHS, skillDownloadPath } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { TEXT } from '../app/strings'
import { ModelsProvider } from '../models/ModelsProvider'
import { resetModelSelection } from '../models/selection'
import { packageRoot } from '../test/sourceFiles'
import {
  FAKE_TOKEN,
  FakeApi,
  SKILL_ACTIVE_ID,
  SKILL_OWN_AUTHOR_NAME,
  SKILL_SHARED_AUTHOR_NAME,
  SKILL_SHARED_ID,
  SKILL_VERSION_SUMMARY,
  sharedSkillLibrary,
} from '../test/fakeApi'
import type { RoundCurrentData } from '../views/rounds'
import { SKILL_TEXT, shortProjectName } from './copy'
import { DeskStyleChip } from './DeskStyleChip'
import { SKILL_DOWNLOAD_FORMAT } from './download'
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
/** The words a permitted reply carries — the fake's synthetic answer. */
const A_REPLY_TEXT = 'A suggested revision in the selected style, with its evidence cited.'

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
    const read = fake.requestsTo('/skills?include_archived=true')[0]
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
    // The status chip in the header; the version history draws the same word
    // for the current row, so the header is named rather than the whole sheet.
    const header = sheet.querySelector('.skills-sheet__header')
    expect(header).not.toBeNull()
    expect(
      within(header as HTMLElement).getByText(SKILL_TEXT['detail.status.active']),
    ).toBeInTheDocument()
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

  it('keeps the archived row and the round selection after archiving', async () => {
    roundSelects(SKILL_ACTIVE_ID)
    render(
      <Harness>
        <SkillsSidebar />
        <HomeComposer />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    fireEvent.click(
      within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.archive'] }),
    )
    await within(sheet).findByText(SKILL_TEXT['detail.banner.archived'])

    // Archiving retires the style from selection; it does not clear what the
    // round already selected, and the row stays reachable with its tag.
    expect(fake.reviewCurrentRound.skill_id).toBe(SKILL_ACTIVE_ID)
    const rows = await sidebarRows()
    const archivedRow = rows.find((row) => row.textContent?.includes('advisor-2'))
    expect(archivedRow).toBeDefined()
    expect(archivedRow).toHaveTextContent(SKILL_TEXT['sidebar.archived'])
    const chip = await screen.findByRole('button', { name: SKILL_TEXT['composer.styleLabel'] })
    expect(chip).toHaveTextContent(SKILL_TEXT['composer.styleWith']('advisor-2'))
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

describe('state 3 - the download of a server-provided skill', () => {
  /**
   * Open the active skill's sheet, as a member does from the sidebar, and
   * hand back the download button once its detail has answered.
   */
  async function openActiveSheet(): Promise<{ sheet: HTMLElement; button: HTMLElement }> {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )
    const rows = await sidebarRows()
    fireEvent.click(rows[0] as HTMLElement)
    const sheet = await screen.findByRole('dialog', { name: /advisor-2/ })
    const button = await within(sheet).findByRole('button', {
      name: SKILL_TEXT['detail.action.download'],
    })
    return { sheet, button }
  }

  /** Capture the anchor a save appends, and the blob it points at. */
  function watchSaves(): {
    anchors: { download: string; href: string }[]
    revoked: string[]
    blob: () => Blob | null
    restore: () => void
  } {
    const anchors: { download: string; href: string }[] = []
    const revoked: string[] = []
    let saved: Blob | null = null
    const realAppend = document.body.appendChild.bind(document.body)
    const realRemove = document.body.removeChild.bind(document.body)
    URL.createObjectURL = (blob: Blob): string => {
      saved = blob
      return 'blob:skill'
    }
    URL.revokeObjectURL = (url: string): void => {
      revoked.push(url)
    }
    document.body.appendChild = <T extends Node>(node: T): T => {
      const anchor = node as unknown as HTMLAnchorElement
      if (anchor.tagName === 'A') {
        anchors.push({ download: anchor.download, href: anchor.href })
      }
      return realAppend(node)
    }
    document.body.removeChild = <T extends Node>(node: T): T => realRemove(node)
    return {
      anchors,
      revoked,
      blob: () => saved,
      restore: () => {
        URL.createObjectURL = (blob: Blob): string => URL.createObjectURL(blob)
        URL.revokeObjectURL = (url: string): void => URL.revokeObjectURL(url)
        document.body.appendChild = realAppend
        document.body.removeChild = realRemove
      },
    }
  }

  it('saves the service’s bytes under the service’s own name', async () => {
    const saves = watchSaves()
    try {
      const { button } = await openActiveSheet()
      fireEvent.click(button)

      await waitFor(() => {
        expect(saves.anchors).toHaveLength(1)
      })
      expect(saves.anchors[0]?.download).toBe('advisor-2-v2.skill.json')
      expect(saves.anchors[0]?.href).toContain('blob:skill')
      expect(saves.revoked).toEqual(['blob:skill'])
      expect(fake.downloads).toBe(1)

      // The bytes are the service's document, not a page rendering of it.
      const body = JSON.parse(await (saves.blob() as Blob).text()) as {
        format: string
        skill: { skill_id: string }
      }
      expect(body.format).toBe(SKILL_DOWNLOAD_FORMAT)
      expect(body.skill.skill_id).toBe(SKILL_ACTIVE_ID)

      // A read changes nothing, so it carries the session and no token. The
      // address is the route table's, which `paths.test.ts` holds against the
      // route the service declares.
      const read = fake.requests.find(
        (request) => request.url === skillDownloadPath(SKILL_ACTIVE_ID),
      )
      expect(read?.method).toBe('GET')
      expect(read?.credentials).toBe('same-origin')
      expect(read?.headers['authorization']).toBeUndefined()
    } finally {
      saves.restore()
    }
  })

  it('falls back to the pseudonym and version when the service names no file', async () => {
    fake.downloadWithoutName = true
    const saves = watchSaves()
    try {
      const { button } = await openActiveSheet()
      fireEvent.click(button)
      await waitFor(() => {
        expect(saves.anchors).toHaveLength(1)
      })
      expect(saves.anchors[0]?.download).toBe('advisor-2-v2.skill.json')
    } finally {
      saves.restore()
    }
  })

  it('quotes the service’s refusal and saves nothing', async () => {
    fake.refuseDownload = {
      reason: 'skill_not_found',
      message: 'the store holds no skill with the id "skill-advisor-2" for this organization.',
    }
    const saves = watchSaves()
    try {
      const { sheet, button } = await openActiveSheet()
      fireEvent.click(button)

      expect(await within(sheet).findByRole('alert')).toHaveTextContent(
        'the store holds no skill with the id "skill-advisor-2" for this organization.',
      )
      expect(saves.anchors).toHaveLength(0)
      expect(fake.downloads).toBe(1)
    } finally {
      saves.restore()
    }
  })
})

describe('state 4 - no skills yet', () => {
  it('says the styles will appear here, draws no row, and offers no way to make one', async () => {
    fake.state.skills = []
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    expect(await screen.findByText(SKILL_TEXT['sidebar.emptyTitle'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['sidebar.emptyBody'])).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: SKILL_TEXT['sidebar.title'] })).toBeNull()
    // The library is the operator's: no control in the group creates a
    // style, so the empty shelf is text and not a prompt to start one.
    expect(screen.queryAllByRole('button')).toHaveLength(0)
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
    expect(fake.requestsTo('/skills?include_archived=true')).toHaveLength(0)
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

  it('asks for the consent, sends the turn with the approval, and draws the answer', async () => {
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

    // **The door, the ask, the grant, the turn — in that order.** The turn was
    // presented with the id the service minted, and the derivation was asked
    // with no prompt: the service composes the one the send will send.
    expect(await screen.findByText('Why is this paragraph marked?')).toBeInTheDocument()
    expect(await screen.findByText(A_REPLY_TEXT)).toBeInTheDocument()
    expect(fake.conversationSends).toBe(1)
    expect(fake.conversationApprovalUses).toBe(1)
    expect(fake.conversationGrants).toBe(1)
    const derived = fake.requests.find((request) => request.url.includes('/approval-use'))
    expect(derived?.body).not.toContain('"prompt"')
    const sent = fake.requests.find((request) => request.url.includes('/messages'))
    const sentBody = JSON.parse(sent?.body ?? '{}') as { approval_id?: string | null }
    expect(sentBody.approval_id).toBeTruthy()
    // The answer's turn is drawn under the agent's name, with the style the
    // prompt carried; the reader's own turn carries no note.
    expect(screen.getByText(SKILL_TEXT['composer.agent'])).toBeInTheDocument()
    expect(screen.getByText(SKILL_TEXT['composer.withSkill']('advisor-2', 2))).toBeInTheDocument()
  })

  it('keeps the question and says why no reply came when a gate refuses the reply', async () => {
    fake.conversationReplyRefusal = 'model_suggestion_no_provider'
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
    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))

    expect(
      await screen.findByText(
        SKILL_TEXT['composer.refusal.noProvider'] +
          SKILL_TEXT['composer.withSkill']('advisor-2', 2),
      ),
    ).toBeInTheDocument()
    // The reader's words are kept in the turn and in the box, and no agent's
    // turn is drawn.
    expect(screen.getAllByText('Why is this paragraph marked?').length).toBeGreaterThan(0)
    expect(box).toHaveValue('Why is this paragraph marked?')
    expect(screen.queryByText(A_REPLY_TEXT)).toBeNull()
    expect(screen.queryAllByText(SKILL_TEXT['composer.agent'])).toHaveLength(0)
  })

  it('shows a running reply with elapsed time, and cancels it while keeping the question', async () => {
    fake.conversationJobPending = true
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
    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))

    expect(
      await screen.findByText(
        `${SKILL_TEXT['composer.job.running']} ${SKILL_TEXT['composer.job.elapsed'](1)}`,
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: SKILL_TEXT['composer.job.cancel'] })).toBeEnabled()
    expect(box).toHaveValue('Why is this paragraph marked?')

    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.job.cancel'] }))
    expect(await screen.findByText(SKILL_TEXT['composer.job.cancelled'])).toBeInTheDocument()
    expect(
      screen.getByText(
        SKILL_TEXT['composer.refusal.cancelled'] + SKILL_TEXT['composer.withSkill']('advisor-2', 2),
      ),
    ).toBeInTheDocument()
    expect(box).toHaveValue('Why is this paragraph marked?')
    expect(screen.queryByText(A_REPLY_TEXT)).toBeNull()
  })

  it('records a provider timeout as a retryable failed turn, and retries with a fresh approval', async () => {
    fake.conversationJobFailure = {
      error_class: 'timeout',
      error_reason: 'provider_timeout',
      reply_refusal: 'conversation_provider_timeout',
    }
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
    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))

    expect(await screen.findByText(SKILL_TEXT['composer.job.failed'])).toBeInTheDocument()
    expect(
      screen.getByText(
        SKILL_TEXT['composer.refusal.timeout'] + SKILL_TEXT['composer.withSkill']('advisor-2', 2),
      ),
    ).toBeInTheDocument()
    expect(box).toHaveValue('Why is this paragraph marked?')
    expect(screen.queryByText(A_REPLY_TEXT)).toBeNull()

    fake.conversationJobFailure = null
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.job.retry'] }))
    expect(await screen.findByText(A_REPLY_TEXT)).toBeInTheDocument()
    expect(screen.queryByText(SKILL_TEXT['composer.job.failed'])).toBeNull()
    expect(box).toHaveValue('')
    expect(fake.conversationApprovalUses).toBe(2)
    expect(fake.conversationGrants).toBe(2)
  })

  it('restores a failed reply job when the conversation is opened again', async () => {
    fake.conversationJobFailure = {
      error_class: 'transport',
      error_reason: 'provider_transport_error',
      reply_refusal: 'conversation_transport_error',
    }
    roundSelects(SKILL_ACTIVE_ID)
    const first = render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const box = await screen.findByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    await waitFor(() => {
      expect(box).toBeEnabled()
    })
    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))
    expect(await screen.findByText(SKILL_TEXT['composer.job.failed'])).toBeInTheDocument()
    const conversationId = fake.lastConversationId
    expect(conversationId).not.toBeNull()
    first.unmount()

    render(
      <Harness>
        <HomeComposer opened={conversationId} />
      </Harness>,
    )
    expect(await screen.findByText(SKILL_TEXT['composer.job.failed'])).toBeInTheDocument()
    expect(
      await screen.findByText(
        SKILL_TEXT['composer.refusal.transport'] + SKILL_TEXT['composer.withSkill']('advisor-2', 2),
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: SKILL_TEXT['composer.job.retry'] })).toBeEnabled()
  })

  it('does not send the turn when the workspace refuses the consent ask', async () => {
    fake.refuseConversationApproval = true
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
    fireEvent.change(box, { target: { value: 'Why is this paragraph marked?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))

    // **No turn is recorded against a reply nobody may send.** The ask was
    // refused with the gate's own reason, and the composer says it in the
    // reader's words.
    expect(await screen.findByText(SKILL_TEXT['composer.refusal.noConsent'])).toBeInTheDocument()
    expect(fake.conversationSends).toBe(0)
    expect(fake.conversationGrants).toBe(0)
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
    // The header chip, not the history entry that carries the same word.
    const header = sheet.querySelector('.skills-sheet__header')
    expect(header).not.toBeNull()
    expect(
      within(header as HTMLElement).getByText(SKILL_TEXT['detail.status.archived']),
    ).toBeInTheDocument()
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

describe('state 10 - the version history', () => {
  it('draws every version of the name, newest first, with its date, note and role label', async () => {
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    const history = await within(sheet).findByRole('region', {
      name: SKILL_TEXT['detail.history.title'],
    })
    const entries = await within(history).findAllByRole('listitem')
    expect(entries).toHaveLength(2)

    // The history was read from the live versions route, not derived from
    // the detail the sheet already holds.
    expect(fake.requestsTo(`/skills/${SKILL_ACTIVE_ID}/versions`)).toHaveLength(1)

    // The newest version first: its number, its date, its note and the
    // role label the service named — never the person who held the role.
    expect(entries[0]).toHaveTextContent('v2')
    expect(entries[0]).toHaveTextContent('2026-11-28')
    expect(entries[0]).toHaveTextContent(SKILL_VERSION_SUMMARY)
    expect(entries[0]).toHaveTextContent(
      SKILL_TEXT['detail.history.actor'](SKILL_TEXT['detail.history.role.member']),
    )
    expect(within(history).queryByText(SKILL_OWN_AUTHOR_NAME)).toBeNull()

    // The older version follows, with its archived chip and no actor line
    // because the service named no role for it.
    expect(entries[1]).toHaveTextContent('v1')
    expect(entries[1]).toHaveTextContent('2026-11-10')
    expect(entries[1]).toHaveTextContent(SKILL_TEXT['detail.status.archived'])
    expect(entries[1]?.querySelector('.skills-history__actor')).toBeNull()
  })

  it('draws the service’s own refusal, not a one-entry history, when the versions read fails', async () => {
    delete fake.state.skillVersions[SKILL_ACTIVE_ID]
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    const history = await within(sheet).findByRole('region', {
      name: SKILL_TEXT['detail.history.title'],
    })
    expect(
      await within(history).findByText(/the store holds no skill with the id/),
    ).toBeInTheDocument()
    expect(within(history).queryAllByRole('listitem')).toHaveLength(0)
    expect(within(history).queryByText('v2')).toBeNull()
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
      expect(fake.requestsTo('/skills?include_archived=true').length).toBeGreaterThan(1)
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
      expect(fake.requestsTo('/skills?include_archived=true').length).toBeGreaterThan(1)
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

describe('the organization-shared scope', () => {
  /** The service as it will answer once the author contract is wired. */
  function withSharedLibrary(): void {
    const library = sharedSkillLibrary()
    fake.state.skills = library.skills
    fake.state.skillDetails = library.skillDetails
  }

  it('says the library is shared, and leaves every row the member’s own when no author is sent', async () => {
    // The default fake sends no author fields: the contract is not wired
    // yet, and a row nobody attributed is not credited to a guessed name.
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    const rows = await sidebarRows()
    expect(screen.getByText(SKILL_TEXT['scope.listNote'])).toBeInTheDocument()
    expect(rows).toHaveLength(2)
    for (const row of rows) {
      // No row carries a teammate's tag: a row nobody attributed is drawn
      // as the member's own, chip and all.
      expect(row.querySelector('.skills-chip--shared')).toBeNull()
    }
  })

  it('names the teammate on the row that carries their author, and tags nothing else', async () => {
    withSharedLibrary()
    render(
      <Harness>
        <SkillsSidebar />
      </Harness>,
    )

    const rows = await sidebarRows()
    expect(rows).toHaveLength(3)
    const shared = rows.find((row) => row.textContent?.includes('reviewer-2'))
    expect(shared).toBeDefined()
    expect(shared).toHaveTextContent(SKILL_TEXT['scope.organization'](SKILL_SHARED_AUTHOR_NAME))
    // The member's own row keeps its fact and names no teammate.
    const own = rows.find((row) => row.textContent?.includes('advisor-2'))
    expect(own).toHaveTextContent(SKILL_TEXT['sidebar.count'](2, 208))
    expect(own).not.toHaveTextContent(SKILL_TEXT['scope.organization'](SKILL_SHARED_AUTHOR_NAME))
  })

  it('groups the picker’s rows by scope, and a member selects the teammate’s style', async () => {
    withSharedLibrary()
    render(
      <Harness>
        <UploadStyleCard />
      </Harness>,
    )

    const card = await screen.findByRole('region', { name: SKILL_TEXT['picker.importTitle'] })
    const groups = within(card).getAllByRole('group')
    expect(groups).toHaveLength(2)
    expect(groups[0]).toHaveTextContent(SKILL_TEXT['scope.own'])
    expect(groups[1]).toHaveTextContent(SKILL_TEXT['scope.groupOrganization'])
    expect(groups[1]).toHaveTextContent(SKILL_TEXT['scope.organization'](SKILL_SHARED_AUTHOR_NAME))
    // The member's own row does not carry the teammate's name.
    expect(groups[0]).not.toHaveTextContent(
      SKILL_TEXT['scope.organization'](SKILL_SHARED_AUTHOR_NAME),
    )
    expect(within(card).getByText(SKILL_TEXT['scope.pickerLegend'])).toBeInTheDocument()

    const sharedRadio = within(groups[1] as HTMLElement).getByRole('radio')
    fireEvent.click(sharedRadio)
    await waitFor(() => {
      expect(fake.roundSkillWrites).toBe(1)
    })
    expect(fake.reviewCurrentRound.skill_id).toBe(SKILL_SHARED_ID)
  })

  it('says which scope is empty when only one is drawn', async () => {
    withSharedLibrary()
    // Drop the member's own active skill, leaving the teammate's alone.
    fake.state.skills = fake.state.skills.filter((skill) => skill.skill_id !== SKILL_ACTIVE_ID)
    delete fake.state.skillDetails[SKILL_ACTIVE_ID]
    render(
      <Harness>
        <UploadStyleCard />
      </Harness>,
    )

    const card = await screen.findByRole('region', { name: SKILL_TEXT['picker.importTitle'] })
    expect(within(card).getAllByRole('group')).toHaveLength(1)
    expect(within(card).getByText(SKILL_TEXT['scope.onlyOrganization'])).toBeInTheDocument()
    expect(within(card).queryByText(SKILL_TEXT['scope.pickerLegend'])).toBeNull()
  })

  it('says so on the sheet of a teammate’s style, and offers the same use button', async () => {
    withSharedLibrary()
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/reviewer-2/)
    expect(
      within(sheet).getByText(SKILL_TEXT['scope.organization'](SKILL_SHARED_AUTHOR_NAME)),
    ).toBeInTheDocument()
    expect(within(sheet).getByText(SKILL_TEXT['scope.sheet'])).toBeInTheDocument()
    fireEvent.click(within(sheet).getByRole('button', { name: SKILL_TEXT['detail.action.use'] }))
    await waitFor(() => {
      expect(fake.reviewCurrentRound.skill_id).toBe(SKILL_SHARED_ID)
    })
  })

  it('draws no sharing line on the member’s own sheet', async () => {
    withSharedLibrary()
    render(
      <Harness>
        <SkillsSidebar />
        <SkillSheet />
      </Harness>,
    )

    const sheet = await openSkill(/advisor-2/)
    expect(within(sheet).queryByText(SKILL_TEXT['scope.sheet'])).toBeNull()
  })
})

describe('the style popover stays inside the viewport', () => {
  function rect(left: number, right: number, width: number): DOMRect {
    return {
      x: left,
      y: 0,
      left,
      top: 0,
      right,
      bottom: 300,
      width,
      height: 300,
      toJSON: () => ({}),
    }
  }

  it('flips to the start side when the end side would cross the left edge', async () => {
    const originalWidth = Object.getOwnPropertyDescriptor(window, 'innerWidth')
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 600 })
    const spy = vi
      .spyOn(HTMLElement.prototype, 'getBoundingClientRect')
      .mockImplementation(function (this: HTMLElement): DOMRect {
        return this.classList.contains('skills-popover') ? rect(0, 400, 400) : rect(0, 0, 0)
      })
    try {
      render(
        <Harness>
          <HomeComposer />
        </Harness>,
      )
      const chip = await screen.findByRole('button', { name: SKILL_TEXT['composer.styleLabel'] })
      await waitFor(() => {
        expect(chip).toBeEnabled()
      })
      const anchor = chip.closest('.skills-composer__style') as HTMLElement
      anchor.getBoundingClientRect = () => rect(50, 150, 100)
      fireEvent.click(chip)
      const title = await screen.findByText(SKILL_TEXT['picker.title'])
      const popover = title.closest('.skills-popover') as HTMLElement
      await waitFor(() => {
        expect(popover).toHaveAttribute('data-placement', 'start')
      })
    } finally {
      spy.mockRestore()
      if (originalWidth) Object.defineProperty(window, 'innerWidth', originalWidth)
      else delete (window as { innerWidth?: number }).innerWidth
    }
  })

  it('keeps the end side when it fits, and caps the box to the viewport', async () => {
    const originalWidth = Object.getOwnPropertyDescriptor(window, 'innerWidth')
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 1440 })
    const spy = vi
      .spyOn(HTMLElement.prototype, 'getBoundingClientRect')
      .mockImplementation(function (this: HTMLElement): DOMRect {
        return this.classList.contains('skills-popover') ? rect(0, 400, 400) : rect(0, 0, 0)
      })
    try {
      render(
        <Harness>
          <HomeComposer />
        </Harness>,
      )
      const chip = await screen.findByRole('button', { name: SKILL_TEXT['composer.styleLabel'] })
      await waitFor(() => {
        expect(chip).toBeEnabled()
      })
      const anchor = chip.closest('.skills-composer__style') as HTMLElement
      anchor.getBoundingClientRect = () => rect(1000, 1100, 100)
      fireEvent.click(chip)
      const title = await screen.findByText(SKILL_TEXT['picker.title'])
      const popover = title.closest('.skills-popover') as HTMLElement
      await waitFor(() => {
        expect(popover).toHaveAttribute('data-placement', 'end')
      })
    } finally {
      spy.mockRestore()
      if (originalWidth) Object.defineProperty(window, 'innerWidth', originalWidth)
      else delete (window as { innerWidth?: number }).innerWidth
    }

    const css = readFileSync(resolve(packageRoot, 'src', 'styles', 'views', 'skills.css'), 'utf8')
    const start = css.indexOf('.skills-popover {')
    const rule = start === -1 ? '' : css.slice(start, css.indexOf('}', start))
    expect(rule).toContain('width: min(400px')
    expect(rule).toContain('max-height:')
    expect(rule).toContain('overflow-y: auto')
    expect(css).toContain('@media (max-width: 45rem)')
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

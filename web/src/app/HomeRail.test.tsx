/**
 * The home's rail, against a fake of the API at the network boundary.
 *
 * **The fake answers `fetch`, so the whole path is real**: the clients, the
 * paths, the two credentials and the components. What each test breaks is the
 * property its name states, and each is checked by reading what was drawn or
 * by what the fake was asked.
 *
 * **The rail is drawn beside the composer**, as the frame draws it, because
 * the two share one piece of state: the conversation that is open. A rail
 * tested alone could mark a row the composer never opened.
 *
 * The copy the assertions read is imported, not typed: a Han literal in this
 * file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `app/strings.ts`.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useCallback, useEffect, useState } from 'react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AccountsRoot } from '../accounts/AccountsRoot'
import { api } from '../api/client'
import type { ProjectCard, ReviewRoundCurrent } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { ModelsProvider } from '../models/ModelsProvider'
import { resetModelSelection } from '../models/selection'
import { SKILL_TEXT } from '../skills/copy'
import { HomeComposer } from '../skills/HomeComposer'
import { SkillsProvider } from '../skills/SkillsProvider'
import type { SkillsRound } from '../skills/SkillsProvider'
import { FAKE_TOKEN, FakeApi, SECOND_PROJECT_ID } from '../test/fakeApi'
import { FIXTURE_PROJECT_ID } from '../views/deliveryFixture'
import type { RoundCurrentData } from '../views/rounds'
import { HomeRail } from './HomeRail'
import { TEXT } from './strings'

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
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

/** What the frame's own controls were asked to do. */
interface Presses {
  readonly newProject: () => void
  readonly settings: () => void
  readonly selectWorkspace?: (workspaceId: string) => void
  readonly enterProject?: (card: ProjectCard, currentTask: string | null) => void
}

/** The rail and the composer, sharing the conversation that is open. */
function RailHarness({
  newProject,
  settings,
  selectWorkspace = () => {},
  enterProject = () => {},
}: Presses): JSX.Element {
  const round = useTestRound()
  const [opened, setOpened] = useState<string | null>(null)
  const [cycle, setCycle] = useState(0)
  const [workspace, setWorkspace] = useState<string | null>(null)
  return (
    <AccountsRoot>
      <SkillsProvider round={round}>
        <ModelsProvider>
          <HomeRail
            openedConversation={opened}
            refresh={cycle}
            workspaceId={workspace}
            onSelectWorkspace={(workspaceId) => {
              setWorkspace(workspaceId)
              selectWorkspace(workspaceId)
            }}
            onEnterProject={enterProject}
            onOpenConversation={setOpened}
            onNewProject={newProject}
            onOpenSettings={settings}
          />
          <HomeComposer
            opened={opened}
            onConversation={(conversationId) => {
              setOpened(conversationId)
              setCycle((current) => current + 1)
            }}
          />
        </ModelsProvider>
      </SkillsProvider>
    </AccountsRoot>
  )
}

/** The section a heading names. */
function sectionOf(name: string): HTMLElement {
  const heading = screen.getByRole('heading', { name })
  const section = heading.closest('section')
  if (section === null) throw new Error(`the heading ${name} is in no section`)
  return section
}

/** The conversation rows the rail lists, by their titles. */
async function conversationRows(): Promise<HTMLElement[]> {
  return waitFor(() => {
    const rows = within(sectionOf(TEXT.home.conversations)).getAllByRole('button')
    expect(rows.length).toBeGreaterThan(0)
    return rows
  })
}

describe('the home rail', () => {
  it('draws the brand, the projects with the open one marked, the styles group, the conversations and the foot', async () => {
    const pressed: string[] = []
    render(
      <RailHarness
        newProject={() => pressed.push('new')}
        settings={() => pressed.push('settings')}
      />,
    )

    // The new-project button goes to the import screen, and the brand sits
    // above it. The button is what is waited for: the gate's own loading
    // screen carries the product's name too, and would answer a wait for it.
    const newProject = await screen.findByRole('button', { name: TEXT.home.newProject })
    expect(screen.getByText('LabCairn')).toBeInTheDocument()
    expect(screen.getByText(TEXT.home.workspace)).toBeInTheDocument()
    fireEvent.click(newProject)
    expect(pressed).toEqual(['new'])

    // The projects are the cards the service names, drawn as links, and the
    // one the frame's round is about is the marked one.
    const projects = await waitFor(() => {
      const rows = within(sectionOf(TEXT.home.projects)).getAllByRole('link')
      expect(rows).toHaveLength(fake.state.projectCards.length)
      return rows
    })
    expect(projects.map((row) => row.textContent)).toEqual(
      fake.state.projectCards.map((card) => card.title ?? card.subject_pseudonym),
    )
    expect(projects[0]).toHaveAttribute('aria-current', 'true')
    expect(projects[1]).not.toHaveAttribute('aria-current')

    // The styles group is the library's own, in the middle of the rail.
    expect(screen.getByRole('heading', { name: SKILL_TEXT['sidebar.title'] })).toBeInTheDocument()

    // The conversations are the workspace's, newest first, and the foot's
    // entry does what the frame's own controls do.
    const conversations = await conversationRows()
    expect(conversations.map((row) => row.textContent)).toEqual([
      'Why is this paragraph marked?',
      'Spell out the control experiment in section 9',
    ])
    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))
    expect(pressed).toEqual(['new', 'settings'])
  })

  it('keeps the settings foot fixed outside the scrolling project list', async () => {
    const base = fake.state.projectCards[0]
    if (base === undefined) throw new Error('the fake holds no project card')
    fake.state.projectCards = Array.from({ length: 21 }, (_, index) => ({
      ...base,
      project_id: `proj-many-${index}`,
      title: `Paper ${index + 1}`,
    }))
    render(<RailHarness newProject={() => {}} settings={() => {}} />)
    await screen.findByRole('button', { name: TEXT.home.newProject })

    const scroll = document.querySelector('.home-rail__scroll')
    const foot = document.querySelector('.home-rail__foot')
    if (!(scroll instanceof HTMLElement) || !(foot instanceof HTMLElement)) {
      throw new Error('the rail scroll region or its foot is missing')
    }
    await waitFor(() => {
      expect(within(scroll).getAllByRole('link')).toHaveLength(21)
    })
    expect(scroll.contains(foot)).toBe(false)
    expect(within(foot).getByRole('button', { name: TEXT.home.settings })).toBeInTheDocument()
  })

  it('lists no conversation of another project', async () => {
    // The workspace holds one more conversation, about the second project.
    await fake.fetch('/conversations', {
      method: 'POST',
      headers: { Authorization: `Bearer ${FAKE_TOKEN}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        project_id: SECOND_PROJECT_ID,
        title: 'A question about another paper',
      }),
    })
    render(<RailHarness newProject={() => {}} settings={() => {}} />)

    const conversations = await conversationRows()
    expect(conversations.map((row) => row.textContent)).toEqual([
      'Why is this paragraph marked?',
      'Spell out the control experiment in section 9',
    ])
  })

  it('opens a conversation in the composer, and the next question goes to it', async () => {
    render(<RailHarness newProject={() => {}} settings={() => {}} />)

    const conversations = await conversationRows()
    fireEvent.click(conversations[1] as HTMLElement)

    // Its turns are drawn as they were said: the reader's, then the agent's.
    expect(
      await screen.findByText('Spell out the control experiment in section 9.'),
    ).toBeInTheDocument()
    expect(
      await screen.findByText('Section 9 names the control, but not the temperature it ran at.'),
    ).toBeInTheDocument()
    expect(screen.getAllByText(SKILL_TEXT['composer.agent'])).toHaveLength(1)
    await waitFor(() => {
      expect(conversations[1]).toHaveAttribute('aria-current', 'true')
    })

    // The next question is recorded in that conversation, not in a new one.
    const box = await screen.findByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    await waitFor(() => {
      expect(box).toBeEnabled()
    })
    fireEvent.change(box, { target: { value: 'And at what temperature?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))
    await waitFor(() => {
      expect(fake.conversationSends).toBe(1)
    })
    const recorded = fake.requests.find(
      (request) => request.method === 'POST' && request.url.endsWith('/messages'),
    )
    expect(recorded?.url).toBe('/conversations/conv-seed-2/messages')
    expect(screen.getAllByText('And at what temperature?')).toHaveLength(1)
  })

  it('lists a conversation the composer started, under the question that opened it', async () => {
    render(<RailHarness newProject={() => {}} settings={() => {}} />)
    await conversationRows()

    const box = await screen.findByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    await waitFor(() => {
      expect(box).toBeEnabled()
    })
    fireEvent.change(box, { target: { value: 'Why is the core dated to 1487?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))

    // The rail reads the list again, so the conversation the send opened is
    // listed beside the two the workspace already held, and it is the one
    // the composer has open.
    const conversations = await waitFor(() => {
      const rows = within(sectionOf(TEXT.home.conversations)).getAllByRole('button')
      expect(rows).toHaveLength(3)
      return rows
    })
    expect(conversations[0]).toHaveTextContent('Why is the core dated to 1487?')
    expect(conversations[0]).toHaveAttribute('aria-current', 'true')
  })

  it('draws the workspaces with their project counts, marks the open one, and reports the one pressed', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 2,
      },
      {
        workspace_id: 'ws-second',
        title: 'Second studies',
        created_at: '2026-10-02T08:00:00+00:00',
        project_count: 1,
      },
    ]
    const selected: string[] = []
    render(
      <RailHarness
        newProject={() => {}}
        settings={() => {}}
        selectWorkspace={(workspaceId) => selected.push(workspaceId)}
      />,
    )

    const rows = await waitFor(() => {
      const found = within(sectionOf(TEXT.home.workspace)).getAllByRole('button')
      expect(found).toHaveLength(2)
      return found
    })
    // Each row is its title and the number of projects the list counts.
    expect(rows[0]).toHaveTextContent('Core studies')
    expect(rows[0]).toHaveTextContent('2')
    expect(rows[1]).toHaveTextContent('Second studies')
    // The first listed workspace is the open one until the reader chooses.
    expect(rows[0]).toHaveAttribute('aria-current', 'true')
    expect(rows[1]).not.toHaveAttribute('aria-current')

    fireEvent.click(rows[1] as HTMLElement)
    expect(selected).toEqual(['ws-second'])
  })

  it('offers each project as a link that enters it with its workspace’s current task', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 2,
        current_task_id: 'task-ws-core',
      },
    ]
    const entered: Array<[string, string | null]> = []
    render(
      <RailHarness
        newProject={() => {}}
        settings={() => {}}
        enterProject={(card, currentTask) => entered.push([card.project_id, currentTask])}
      />,
    )

    const links = await waitFor(() => {
      const found = within(sectionOf(TEXT.home.projects)).getAllByRole('link')
      expect(found).toHaveLength(fake.state.projectCards.length)
      return found
    })
    // The row is a link, not a row that only looks like one (design §5.3).
    expect(links[0]?.tagName).toBe('A')
    fireEvent.click(links[0] as HTMLElement)
    expect(entered).toEqual([[FIXTURE_PROJECT_ID, 'task-ws-core']])
  })

  it('asks for the open workspace’s conversations through the scoped read when the service serves it', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 2,
      },
      {
        workspace_id: 'ws-second',
        title: 'Second studies',
        created_at: '2026-10-02T08:00:00+00:00',
        project_count: 1,
      },
    ]
    fake.state.workspaceScopesServed = true
    render(<RailHarness newProject={() => {}} settings={() => {}} />)

    const rows = await waitFor(() => {
      const found = within(sectionOf(TEXT.home.workspace)).getAllByRole('button')
      expect(found).toHaveLength(2)
      return found
    })
    await waitFor(() => {
      expect(
        fake.requests.some((request) => request.url.endsWith('/workspaces/ws-core/conversations')),
      ).toBe(true)
    })

    // Selecting the other workspace re-reads that workspace's conversations
    // rather than the store-wide list.
    fireEvent.click(rows[1] as HTMLElement)
    await waitFor(() => {
      expect(
        fake.requests.some((request) =>
          request.url.endsWith('/workspaces/ws-second/conversations'),
        ),
      ).toBe(true)
    })
  })
})

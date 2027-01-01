/**
 * The home's project cards, against a fake of the API at the network
 * boundary, and the way a card's way in moves the frame.
 *
 * **The fake answers `fetch`, so the whole path is real.** What each test
 * breaks is the property its name states, and each is checked by reading
 * what was drawn or by what the fake was asked.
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
import { App } from '../App'
import { api } from '../api/client'
import type { ProjectCard, ReviewRoundCurrent, Task } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { ModelsProvider } from '../models/ModelsProvider'
import { resetModelSelection } from '../models/selection'
import { SkillsProvider } from '../skills/SkillsProvider'
import type { SkillsRound } from '../skills/SkillsProvider'
import {
  FakeApi,
  projectCardsFixture,
  SECOND_PROJECT_ID,
  TASK_ID,
  THIRD_PROJECT_ID,
  urlOf,
} from '../test/fakeApi'
import type { RoundCurrentData } from '../views/rounds'
import { HomeProjects } from './HomeProjects'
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
  window.history.replaceState(null, '', '/')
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

/** The frame the cards are drawn in: the account gate and the provider. */
function Harness({ children }: { readonly children: ReactNode }): JSX.Element {
  const round = useTestRound()
  return (
    <AccountsRoot>
      <SkillsProvider round={round}>
        <ModelsProvider>{children}</ModelsProvider>
      </SkillsProvider>
    </AccountsRoot>
  )
}

/** The same frame without the account gate, for a page nobody is signed in to. */
function Bare({ children }: { readonly children: ReactNode }): JSX.Element {
  const round = useTestRound()
  return <SkillsProvider round={round}>{children}</SkillsProvider>
}

/** The card whose title is the one named. */
async function cardNamed(title: string): Promise<HTMLElement> {
  const heading = await screen.findByRole('heading', { name: title })
  const card = heading.closest('article')
  if (card === null) throw new Error(`the heading ${title} is in no card`)
  return card
}

/** The cards once the projects have been read. */
async function cards(): Promise<HTMLElement[]> {
  return waitFor(() => {
    const found = screen.getAllByRole('article')
    expect(found).toHaveLength(fake.state.projectCards.length)
    return found
  })
}

describe('the project cards', () => {
  it('draw one per project, with the state, the facts and the day the card itself carries', async () => {
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )

    const found = await cards()
    const [first, second, third] = fake.state.projectCards
    expect(found).toHaveLength(3)

    // The first: a round with opinions still undecided, so in review.
    const firstCard = await cardNamed(first?.title ?? '')
    expect(within(firstCard).getByText(TEXT.home.paper)).toBeInTheDocument()
    expect(within(firstCard).getByText(TEXT.home.filter.review)).toHaveClass('skills-chip--accent')
    expect(
      within(firstCard).getByText(
        TEXT.home.facts.waiting(first?.opinion_count ?? 0, first?.undecided_count ?? 0),
      ),
    ).toBeInTheDocument()
    expect(
      within(firstCard).getByText(
        TEXT.home.recorded(first?.latest_round?.version_id ?? '', '2026-11-23'),
      ),
    ).toBeInTheDocument()

    // The second: a round with none left undecided, so applied.
    const secondCard = await cardNamed(second?.title ?? '')
    expect(within(secondCard).getByText(TEXT.home.filter.applied)).toHaveClass('skills-chip--ok')
    expect(
      within(secondCard).getByText(TEXT.home.facts.all(second?.opinion_count ?? 0)),
    ).toBeInTheDocument()
    expect(
      within(secondCard).getByText(TEXT.home.recorded('ver-second-02', '2026-11-20')),
    ).toBeInTheDocument()

    // The third: no round, so nothing to count and nothing to review.
    const thirdCard = await cardNamed(third?.title ?? '')
    expect(within(thirdCard).getByText(TEXT.home.filter.pending)).toBeInTheDocument()
    expect(within(thirdCard).getByText(TEXT.home.facts.none)).toBeInTheDocument()
    expect(within(thirdCard).getByText(TEXT.home.created('2026-10-22'))).toBeInTheDocument()
  })

  it('narrow to one state through the filter beside the heading', async () => {
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const filter = screen.getByRole('combobox', { name: TEXT.home.filter.label })
    expect(
      within(filter)
        .getAllByRole('option')
        .map((option) => option.textContent),
    ).toEqual([
      TEXT.home.filter.all,
      TEXT.home.filter.review,
      TEXT.home.filter.applied,
      TEXT.home.filter.not_written,
      TEXT.home.filter.pending,
      TEXT.home.filter.not_applied,
      TEXT.home.filter.no_opinions,
      TEXT.home.filter.unreadable,
    ])

    fireEvent.change(filter, { target: { value: 'pending' } })
    const pending = screen.getAllByRole('article')
    expect(pending).toHaveLength(1)
    expect(within(pending[0] as HTMLElement).getByText(TEXT.home.facts.none)).toBeInTheDocument()
  })

  it('tells an unapplied round, a round with no opinions and an unreadable source apart', async () => {
    const fixtures = projectCardsFixture()
    const base = fixtures[1]
    if (base === undefined) throw new Error('the fixture has no second card')
    fake.state.projectCards = [
      { ...base, title: 'All opinions decided but not applied', latest_round_applied: false },
      {
        ...base,
        project_id: 'proj-no-opinions',
        title: 'A clean import with no comments',
        latest_round: {
          project_id: 'proj-no-opinions',
          version_id: 'ver-no-opinions',
          created_at: '2026-11-21T08:00:00+00:00',
          skill_id: null,
        },
        latest_round_applied: false,
        opinion_count: 0,
        undecided_count: 0,
      },
      {
        ...base,
        project_id: 'proj-unreadable',
        title: 'A broken word document',
        latest_round: {
          project_id: 'proj-unreadable',
          version_id: 'ver-unreadable',
          created_at: '2026-11-22T08:00:00+00:00',
          skill_id: null,
        },
        latest_round_applied: false,
        source_unreadable: true,
        opinion_count: 0,
        undecided_count: 0,
      },
    ]
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const notApplied = await cardNamed('All opinions decided but not applied')
    expect(within(notApplied).getByText(TEXT.home.filter.not_applied)).toBeInTheDocument()
    expect(within(notApplied).getByText(TEXT.home.facts.all(9))).toBeInTheDocument()

    const noOpinions = await cardNamed('A clean import with no comments')
    expect(within(noOpinions).getByText(TEXT.home.filter.no_opinions)).toBeInTheDocument()
    expect(within(noOpinions).getByText(TEXT.home.facts.noOpinions)).toBeInTheDocument()

    const unreadable = await cardNamed('A broken word document')
    expect(within(unreadable).getByText(TEXT.home.filter.unreadable)).toHaveClass(
      'skills-chip--warn',
    )
    expect(within(unreadable).getByText(TEXT.home.facts.unreadable)).toBeInTheDocument()

    fireEvent.change(screen.getByRole('combobox', { name: TEXT.home.filter.label }), {
      target: { value: 'unreadable' },
    })
    const shown = screen.getAllByRole('article')
    expect(shown).toHaveLength(1)
    expect(
      within(shown[0] as HTMLElement).getByText(TEXT.home.filter.unreadable),
    ).toBeInTheDocument()
  })

  it('shows a closed zero-write round as not written, and keeps applied for real writes', async () => {
    const fixtures = projectCardsFixture()
    const base = fixtures[1]
    if (base === undefined) throw new Error('the fixture has no second card')
    fake.state.projectCards = [
      {
        ...base,
        project_id: 'proj-zero-write',
        display_name: 'Custom XML manuscript',
        title: 'A manuscript that needed handover',
        latest_round_applied: true,
        latest_round_applied_count: 0,
        latest_round_handover_count: 3,
        opinion_count: 8,
        undecided_count: 4,
      },
      {
        ...base,
        project_id: 'proj-real-write',
        display_name: 'Clean manuscript',
        title: 'A manuscript with real edits',
        latest_round_applied: true,
        latest_round_applied_count: 2,
        latest_round_handover_count: 0,
        opinion_count: 2,
        undecided_count: 0,
      },
    ]
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const zero = await cardNamed('Custom XML manuscript')
    expect(within(zero).getByText(TEXT.home.filter.not_written)).toHaveClass('skills-chip--warn')
    expect(within(zero).getByText(TEXT.home.facts.handover(8, 3))).toBeInTheDocument()
    expect(within(zero).queryByText(TEXT.home.filter.applied)).toBeNull()

    const real = await cardNamed('Clean manuscript')
    expect(within(real).getByText(TEXT.home.filter.applied)).toHaveClass('skills-chip--ok')
    expect(within(real).getByText(TEXT.home.facts.all(2))).toBeInTheDocument()

    fireEvent.change(screen.getByRole('combobox', { name: TEXT.home.filter.label }), {
      target: { value: 'not_written' },
    })
    const shown = screen.getAllByRole('article')
    expect(shown).toHaveLength(1)
    expect(
      within(shown[0] as HTMLElement).getByText(TEXT.home.filter.not_written),
    ).toBeInTheDocument()
  })

  it('does not call a closed round applied when its applied count is unknown', async () => {
    const fixtures = projectCardsFixture()
    const base = fixtures[1]
    if (base === undefined) throw new Error('the fixture has no second card')
    fake.state.projectCards = [
      {
        ...base,
        project_id: 'proj-unknown-handover',
        display_name: 'Unreadable dossier with handover',
        title: 'A closed round whose dossier could not be read',
        latest_round_applied: true,
        latest_round_applied_count: null,
        latest_round_handover_count: 2,
        opinion_count: 4,
        undecided_count: 0,
      },
      {
        ...base,
        project_id: 'proj-unknown-count',
        display_name: 'Unreadable dossier without handover',
        title: 'A closed round with no handover recorded',
        latest_round_applied: true,
        latest_round_applied_count: null,
        latest_round_handover_count: 0,
        opinion_count: 3,
        undecided_count: 1,
      },
    ]
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const withHandover = await cardNamed('Unreadable dossier with handover')
    expect(within(withHandover).getByText(TEXT.home.filter.not_written)).toHaveClass(
      'skills-chip--warn',
    )
    expect(within(withHandover).queryByText(TEXT.home.filter.applied)).toBeNull()
    expect(within(withHandover).getByText(TEXT.home.facts.handover(4, 2))).toBeInTheDocument()

    const withoutHandover = await cardNamed('Unreadable dossier without handover')
    expect(within(withoutHandover).getByText(TEXT.home.filter.not_written)).toHaveClass(
      'skills-chip--warn',
    )
    expect(within(withoutHandover).queryByText(TEXT.home.filter.applied)).toBeNull()
    expect(within(withoutHandover).getByText(TEXT.home.facts.waiting(3, 1))).toBeInTheDocument()
  })

  it('uses the project name as the main title and the content title beneath it', async () => {
    const fixtures = projectCardsFixture()
    const base = fixtures[0]
    if (base === undefined) throw new Error('the fixture has no first card')
    fake.state.projectCards = [
      {
        ...base,
        display_name: 'My benchmark project',
        title: 'sample_id',
        subject_pseudonym: 'My benchmark project',
      },
      {
        ...base,
        project_id: 'proj-content-fallback',
        display_name: null,
        title: 'ARCS: Towards Precise Text-to-SQL via Structured Disambiguation',
        subject_pseudonym: 'subject-fallback',
      },
    ]
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const named = await cardNamed('My benchmark project')
    expect(within(named).getByText('sample_id')).toBeInTheDocument()
    expect(within(named).getByText('sample_id')).toHaveClass('home-project__subtitle')

    const fallback = await cardNamed(
      'ARCS: Towards Precise Text-to-SQL via Structured Disambiguation',
    )
    expect(
      within(fallback).getByRole('heading', {
        name: 'ARCS: Towards Precise Text-to-SQL via Structured Disambiguation',
      }),
    ).toBeInTheDocument()
    expect(fallback.querySelector('.home-project__subtitle')).toBeNull()
  })

  it('offer the three prompts, and a press hands its sentence over', async () => {
    const prompts: string[] = []
    render(
      <Harness>
        <HomeProjects
          onPrompt={(sentence) => {
            prompts.push(sentence)
          }}
          onEnter={() => {}}
          onImport={() => {}}
        />
      </Harness>,
    )
    await cards()

    for (const sentence of Object.values(TEXT.home.prompts)) {
      fireEvent.click(screen.getByRole('button', { name: sentence }))
    }
    expect(prompts).toEqual(Object.values(TEXT.home.prompts))
  })

  it('disables the prompts when no model is available to answer them', async () => {
    fake.state.models = fake.state.models.map((model) => ({ ...model, available: false }))
    const prompts: string[] = []
    render(
      <Harness>
        <HomeProjects
          onPrompt={(sentence) => {
            prompts.push(sentence)
          }}
          onEnter={() => {}}
          onImport={() => {}}
        />
      </Harness>,
    )
    await cards()

    for (const sentence of Object.values(TEXT.home.prompts)) {
      const chip = screen.getByRole('button', { name: sentence })
      await waitFor(() => {
        expect(chip).toBeDisabled()
      })
      fireEvent.click(chip)
    }
    expect(prompts).toEqual([])
  })

  it('hand the card over when its way in is pressed', async () => {
    const entered: ProjectCard[] = []
    render(
      <Harness>
        <HomeProjects
          onPrompt={() => {}}
          onEnter={(card) => {
            entered.push(card)
          }}
          onImport={() => {}}
        />
      </Harness>,
    )
    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    expect(entered).toHaveLength(1)
    expect(entered[0]).toEqual(fake.state.projectCards[1])
  })

  it('list nothing while nobody is signed in', async () => {
    // The projects read needs a session, so a page without one has nothing
    // to show and does not say it is still reading.
    fake.account = null
    render(
      <Bare>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Bare>,
    )

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.queryByText(TEXT.home.projectsLoading)).toBeNull()
    expect(screen.queryAllByRole('article')).toHaveLength(0)
  })

  it('quote the service when the projects could not be read', async () => {
    // A double that answers the projects read with a refusal and everything
    // else with the fake.
    const refusing = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
      if (url.replace(/^\/api/, '').startsWith(API_PATHS.projectCards)) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ reason: 'store_unavailable', message: 'the store did not answer.' }),
            { status: 503, headers: { 'Content-Type': 'application/json' } },
          ),
        )
      }
      return fake.fetch(input, init)
    }
    vi.stubGlobal('fetch', refusing)
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )

    expect(await screen.findByText('the store did not answer.')).toBeInTheDocument()
    expect(screen.queryAllByRole('article')).toHaveLength(0)
  })

  it('draws the empty workspace only for an empty list, and hands the import over', async () => {
    // An empty list and a read that failed are different things: the empty
    // state says what would make a project, and the failed read above draws
    // its own message with no such card. This test holds the first half.
    fake.state.projectCards = []
    const imported: number[] = []
    render(
      <Harness>
        <HomeProjects
          onPrompt={() => {}}
          onEnter={() => {}}
          onImport={() => {
            imported.push(1)
          }}
        />
      </Harness>,
    )

    expect(await screen.findByText(TEXT.home.emptyTitle)).toBeInTheDocument()
    expect(screen.getByText(TEXT.home.emptyBody)).toBeInTheDocument()
    expect(screen.queryByText(TEXT.home.projectsEmpty)).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: TEXT.home.importFirst }))
    expect(imported).toEqual([1])
  })

  it('says nothing is shown rather than that nothing exists, when the filter hides every card', async () => {
    // Two cards with a round, so the workspace is not empty; filtering to
    // the state only the third card has empties the grid, and that is a
    // filter's doing, not the workspace's.
    fake.state.projectCards = projectCardsFixture().filter((card) => card.latest_round !== null)
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()
    fireEvent.change(screen.getByRole('combobox', { name: TEXT.home.filter.label }), {
      target: { value: 'pending' },
    })

    expect(screen.getByText(TEXT.home.projectsEmpty)).toBeInTheDocument()
    expect(screen.queryByText(TEXT.home.emptyTitle)).toBeNull()
  })
})

/** The group whose heading reads out the named workspace title. */
async function groupNamed(title: string): Promise<HTMLElement> {
  const heading = await screen.findByRole('heading', { name: TEXT.home.workspaceTitle(title) })
  const group = heading.closest('section')
  if (group === null) throw new Error(`the workspace heading ${title} is in no group`)
  return group
}

describe('the workspace groups (design D6)', () => {
  it('groups each workspace’s cards under the workspace list’s own title', async () => {
    // Two workspaces, and the cards the fixture already holds split between
    // them. The list names both; the home draws a group per workspace, and
    // each group holds only its own workspace's cards.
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
    const fixtures = projectCardsFixture()
    // The third card moves to the second workspace.
    fake.state.projectCards = fixtures.map((card) =>
      card.project_id === THIRD_PROJECT_ID ? { ...card, workspace_id: 'ws-second' } : card,
    )

    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    // The heading is the list's title, not the id.
    const first = await groupNamed('主研究')
    const second = await groupNamed('第二研究')
    expect(within(first).getAllByRole('article')).toHaveLength(2)
    expect(
      within(second).getByRole('heading', { name: 'A paper with no round yet' }),
    ).toBeInTheDocument()
    // The card the fixture puts in the second workspace is not in the first.
    expect(within(first).queryByRole('heading', { name: 'A paper with no round yet' })).toBeNull()
  })

  it('reads the open workspace’s cards through the scoped route, and re-reads them when the reader chooses another', async () => {
    // The scoped reads are the sibling backend card's; this branch's service
    // does not serve them, so the fake serves them only when asked.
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
    const fixtures = projectCardsFixture()
    fake.state.projectCards = fixtures.map((card) =>
      card.project_id === THIRD_PROJECT_ID ? { ...card, workspace_id: 'ws-second' } : card,
    )
    render(<App />)

    await waitFor(() => {
      expect(
        fake.requests.some((request) => request.url.endsWith('/workspaces/ws-core/projects/cards')),
      ).toBe(true)
    })
    await waitFor(() => {
      expect(screen.getAllByRole('article')).toHaveLength(2)
    })

    const rail = (await screen.findByRole('heading', { name: TEXT.home.workspace })).closest(
      'section',
    )
    if (rail === null) throw new Error('the workspace group is in no section')
    fireEvent.click(within(rail).getByRole('button', { name: /Second studies/ }))

    await waitFor(() => {
      expect(
        fake.requests.some((request) =>
          request.url.endsWith('/workspaces/ws-second/projects/cards'),
        ),
      ).toBe(true)
    })
    await waitFor(() => {
      const articles = screen.getAllByRole('article')
      expect(articles).toHaveLength(1)
      expect(
        within(articles[0] as HTMLElement).getByRole('heading', {
          name: 'A paper with no round yet',
        }),
      ).toBeInTheDocument()
    })
  })

  it('uses the open workspace’s scoped cards for its empty state, not another workspace’s', async () => {
    // The audit’s second-workspace case: ws-second holds two projects and
    // ws-core is the default workspace with none. The scoped read answers
    // ws-second’s two cards; drawing the default group from that answer used
    // to show "My workspace / this workspace has no projects" above them.
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'My workspace',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 0,
      },
      {
        workspace_id: 'ws-second',
        title: 'Second studies',
        created_at: '2026-10-02T08:00:00+00:00',
        project_count: 2,
      },
    ]
    fake.state.workspaceScopesServed = true
    fake.state.projectCards = projectCardsFixture()
      .slice(0, 2)
      .map((card) => ({ ...card, workspace_id: 'ws-second' }))
    window.history.replaceState(null, '', '#/?workspace=ws-second')
    render(<App />)

    await waitFor(() => {
      expect(screen.getAllByRole('article')).toHaveLength(2)
    })
    expect(screen.queryByText(TEXT.home.emptyTitle)).toBeNull()
    expect(screen.queryByText(TEXT.home.workspaceEmpty)).toBeNull()
    expect(
      screen.queryByRole('heading', { name: TEXT.home.workspaceTitle('My workspace') }),
    ).toBeNull()
    expect(
      screen.getByRole('heading', { name: TEXT.home.workspaceTitle('Second studies') }),
    ).toBeInTheDocument()
  })

  it('updates the cards and empty state together when the reader switches workspace', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'My workspace',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 0,
      },
      {
        workspace_id: 'ws-second',
        title: 'Second studies',
        created_at: '2026-10-02T08:00:00+00:00',
        project_count: 2,
      },
    ]
    fake.state.workspaceScopesServed = true
    fake.state.projectCards = projectCardsFixture()
      .slice(0, 2)
      .map((card) => ({ ...card, workspace_id: 'ws-second' }))
    let release = (): void => {}
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    const realFetch = fake.fetch
    vi.stubGlobal(
      'fetch',
      async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        if (urlOf(input).endsWith('/workspaces/ws-second/projects/cards')) {
          await gate
        }
        return realFetch(input, init)
      },
    )
    window.history.replaceState(null, '', '#/?workspace=ws-core')
    render(<App />)

    expect(await screen.findByText(TEXT.home.emptyTitle)).toBeInTheDocument()
    const rail = (await screen.findByRole('heading', { name: TEXT.home.workspace })).closest(
      'section',
    )
    if (rail === null) throw new Error('the workspace group is in no section')
    fireEvent.click(within(rail).getByRole('button', { name: /Second studies/ }))

    await waitFor(() => {
      expect(screen.getByText(TEXT.home.projectsLoading)).toBeInTheDocument()
    })
    expect(screen.queryByText(TEXT.home.emptyTitle)).toBeNull()
    expect(screen.queryByText(TEXT.home.workspaceEmpty)).toBeNull()

    release()
    await waitFor(() => {
      expect(screen.getAllByRole('article')).toHaveLength(2)
    })
    expect(screen.queryByText(TEXT.home.emptyTitle)).toBeNull()
    expect(screen.queryByText(TEXT.home.workspaceEmpty)).toBeNull()
    expect(
      screen.getByRole('heading', { name: TEXT.home.workspaceTitle('Second studies') }),
    ).toBeInTheDocument()
  })

  it('falls back to one group named by the cards’ workspace_id when the list is absent', async () => {
    // The route is not served (`state.workspaces` is empty), so the home has
    // no list. Every fixture card is `ws-core`, so there is one group, its
    // heading is the id the card carries, and all three cards are in it.
    expect(fake.state.workspaces).toHaveLength(0)
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const group = await groupNamed('ws-core')
    expect(within(group).getAllByRole('article')).toHaveLength(3)
  })

  it('draws a listed workspace that holds no project as a group with its empty line', async () => {
    // A workspace the list names but no card belongs to is still a group:
    // selecting it is a place the home can draw, not a heading that vanishes.
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: '主研究',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 3,
      },
      {
        workspace_id: 'ws-empty',
        title: '空研究',
        created_at: '2026-10-03T08:00:00+00:00',
        project_count: 0,
      },
    ]
    render(
      <Harness>
        <HomeProjects onPrompt={() => {}} onEnter={() => {}} onImport={() => {}} />
      </Harness>,
    )
    await cards()

    const empty = await groupNamed('空研究')
    expect(within(empty).queryAllByRole('article')).toHaveLength(0)
    expect(within(empty).getByText(TEXT.home.workspaceEmpty)).toBeInTheDocument()
  })
})

/** A task the store can bind to, named by a workspace's current_task_id. */
function withWorkspaceTask(taskId: string, title: string): void {
  const task: Task = { ...fake.state.task.task, task_id: taskId, title }
  fake.state.tasks = [...fake.state.tasks, task]
  fake.taskStates.set(taskId, { ...fake.state.task, task })
}

describe("a card's way in", () => {
  it('addresses that project and version, opens the review desk, and marks the project in the rail', async () => {
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    // The frame asked for that round by its pair, not for the newest one.
    await waitFor(() => {
      expect(
        fake.requests.some(
          (request) =>
            request.url.replace(/^\/api/, '') ===
            `${API_PATHS.reviewRoundCurrent}?project_id=${SECOND_PROJECT_ID}&version_id=ver-second-02`,
        ),
      ).toBe(true)
    })
    expect(window.location.hash).toBe('#/review')

    // Back on the home, the rail's marked project is the one entered, not
    // the newest one.
    window.location.hash = '#/manuscripts'
    await waitFor(() => {
      const marked = screen
        .getAllByRole('link')
        .filter((item) => item.getAttribute('aria-current') === 'true')
      expect(marked).toHaveLength(1)
      expect(marked[0]).toHaveTextContent('A second paper the mentor marked up')
    })
  })

  it('binds the revision frame to the current task its workspace names', async () => {
    // Design §4.4: the workspace row names its current task, and entering a
    // project from that workspace selects it together with the workspace id,
    // so the service records the task on the row it was read from.
    withWorkspaceTask('task-ws-core', 'The workspace task')
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 3,
        current_task_id: 'task-ws-core',
      },
    ]
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    await waitFor(() => {
      const post = fake.requests.find(
        (request) =>
          request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
      )
      expect(post).toBeDefined()
      expect(JSON.parse(post?.body ?? '{}')).toEqual({
        task_id: 'task-ws-core',
        workspace_id: 'ws-core',
      })
    })
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe('task-ws-core')
    })
  })

  it('binds the project’s own task even when the workspace names another', async () => {
    withWorkspaceTask('task-ws-core', 'The workspace task')
    withWorkspaceTask('task-project-second', 'The second project task')
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 3,
        current_task_id: 'task-ws-core',
      },
    ]
    fake.state.projectCards = fake.state.projectCards.map((card) =>
      card.project_id === SECOND_PROJECT_ID ? { ...card, task_id: 'task-project-second' } : card,
    )
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    await waitFor(() => {
      const post = fake.requests.find(
        (request) =>
          request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
      )
      expect(post).toBeDefined()
      expect(JSON.parse(post?.body ?? '{}')).toEqual({
        task_id: 'task-project-second',
        workspace_id: 'ws-core',
      })
    })
    await waitFor(() => {
      expect(fake.state.health.task_id).toBe('task-project-second')
    })
    expect(
      await screen.findByRole('button', { name: 'The second project task' }),
    ).toBeInTheDocument()
  })

  it('names the card’s own workspace rather than the home’s open one', async () => {
    // The home has ws-core open, and the entered card belongs to ws-second.
    // The selection follows the workspace whose row named the task, not the
    // workspace the home happens to be showing.
    withWorkspaceTask('task-ws-second', 'The second workspace task')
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
        current_task_id: 'task-ws-second',
      },
    ]
    fake.state.projectCards = projectCardsFixture().map((card) =>
      card.project_id === SECOND_PROJECT_ID ? { ...card, workspace_id: 'ws-second' } : card,
    )
    window.location.hash = '#/?workspace=ws-core'
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    await waitFor(() => {
      const post = fake.requests.find(
        (request) =>
          request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
      )
      expect(post).toBeDefined()
      expect(JSON.parse(post?.body ?? '{}')).toEqual({
        task_id: 'task-ws-second',
        workspace_id: 'ws-second',
      })
    })
  })

  it('shows the refusal and leaves the binding alone when the named workspace is unknown', async () => {
    withWorkspaceTask('task-ws-core', 'The workspace task')
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 3,
        current_task_id: 'task-ws-core',
      },
    ]
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    // The workspace list the home read is now stale: the store no longer
    // holds the workspace the card's row named.
    fake.state.workspaces = []
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    expect(await screen.findByText(new RegExp(TEXT.frame.serviceRefused))).toBeInTheDocument()
    expect(screen.getByText(/this store holds no workspace named/)).toBeInTheDocument()
    expect(fake.state.health.task_id).toBe(TASK_ID)
    const post = fake.requests.find(
      (request) =>
        request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
    )
    expect(JSON.parse(post?.body ?? '{}')).toEqual({
      task_id: 'task-ws-core',
      workspace_id: 'ws-core',
    })
  })

  it('leaves the selection alone when the workspace names no current task', async () => {
    fake.state.workspaces = [
      {
        workspace_id: 'ws-core',
        title: 'Core studies',
        created_at: '2026-10-01T08:00:00+00:00',
        project_count: 3,
      },
    ]
    render(<App />)

    const second = await cardNamed('A second paper the mentor marked up')
    fireEvent.click(within(second).getByRole('button', { name: TEXT.home.enterProject }))

    await waitFor(() => {
      expect(window.location.hash).toBe('#/review')
    })
    expect(
      fake.requests.some(
        (request) =>
          request.method === 'POST' && request.url.replace(/^\/api/, '') === API_PATHS.taskSelect,
      ),
    ).toBe(false)
  })

  it('goes to the import screen for a project with no round', async () => {
    render(<App />)

    const third = await cardNamed('A paper with no round yet')
    fireEvent.click(within(third).getByRole('button', { name: TEXT.home.enterProject }))

    // The import screen the project has no round on opens in the project's
    // own workspace, carried in the address, so the reader brings the
    // version in where the project lives rather than wherever they were.
    await waitFor(() => {
      expect(window.location.hash).toBe('#/import?workspace=ws-core')
    })
    expect(
      fake.requests.some((request) => request.url.includes(`project_id=${THIRD_PROJECT_ID}`)),
    ).toBe(false)
  })
})

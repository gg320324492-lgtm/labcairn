import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi, ISSUE_KEY, PROJECT_ID } from '../test/fakeApi'
import { TrajectoryView } from './TrajectoryView'

/**
 * The trajectory panel, tested against a fake of the local API at the
 * network boundary.
 *
 * **The fake answers `fetch`, so everything between the screen and the wire
 * is the real thing**: the client, the paths, the session scheme and the
 * panel. What is checked here is the properties the work order states, and
 * each one is checked by breaking it.
 */

let fake: FakeApi

englishLayerOn()

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/**
 * The text of each span a row drew.
 *
 * **The rows are what the panel drew, so the rows are what is checked.** A
 * panel that added a field the contract does not carry would add a span
 * here, and the list would no longer be the one the contract produced.
 */
function drawn(node: HTMLElement): string[] {
  return Array.from(node.children)
    .filter((child): child is HTMLSpanElement => child.tagName === 'SPAN')
    .map((span) => span.textContent ?? '')
}

/** The row a text sits in. */
function rowOf(text: Element): HTMLElement {
  const row = text.closest('li')
  expect(row).not.toBeNull()
  return row as HTMLElement
}

/** Name an issue and a project, and ask for the trajectory. */
async function nameTheIssue(issue = ISSUE_KEY, project = PROJECT_ID): Promise<void> {
  const issueField = await screen.findByLabelText('Issue key')
  fireEvent.change(issueField, { target: { value: issue } })
  const projectField = screen.getByLabelText('Project id')
  fireEvent.change(projectField, { target: { value: project } })
  fireEvent.click(screen.getByRole('button', { name: 'Draw the trajectory' }))
}

/** Name a project, and ask for the issue keys it holds. */
async function nameTheProject(project = PROJECT_ID): Promise<void> {
  const projectField = await screen.findByLabelText('Project id')
  fireEvent.change(projectField, { target: { value: project } })
  fireEvent.click(screen.getByRole('button', { name: 'List the issues' }))
}

/** The text of the issues panel. */
async function issuesPanelText(): Promise<string> {
  const heading = await screen.findByRole('heading', { name: 'Issues' })
  const panel = heading.closest('section')
  return panel?.textContent ?? ''
}

/**
 * The key names the issues panel drew, in the order it drew them.
 *
 * **The names are what the panel drew, so the names are what is checked.**
 * A panel that added a key of its own would add a name here, and the list
 * would no longer be the one the contract produced.
 */
async function drawnKeyNames(): Promise<string[]> {
  const heading = await screen.findByRole('heading', { name: 'Issues' })
  const panel = heading.closest('section')
  return Array.from(panel?.querySelectorAll('span.record__name') ?? []).map(
    (span) => span.textContent ?? '',
  )
}

describe('the issues it lists', () => {
  it('asks the service for the chain’s issue keys, because a panel that cannot list what there is to look at has no way in', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()

    await waitFor(() => {
      expect(fake.requestsTo(`/trajectory/issue-keys?project_id=${PROJECT_ID}`)).toHaveLength(1)
    })
  })

  it('asks for nothing until a project is named', async () => {
    render(<TrajectoryView cycle={0} />)

    expect(
      await screen.findByText(/No project has been named, so no issue key is listed/),
    ).toBeInTheDocument()
    expect(
      fake.requests.filter((request) => request.url.includes('/trajectory/issue-keys')),
    ).toHaveLength(0)
  })

  it('draws the key the answer carried, and calls it a key', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()

    const key = await screen.findByText(ISSUE_KEY)
    expect(drawn(rowOf(key))).toEqual([ISSUE_KEY, 'issue key'])
  })

  it('draws the keys the answer carried, and none it did not', async () => {
    // The panel keeps no list of its own: it draws what the contract
    // carried, and a key it invented would be a second spelling of the
    // chain that a reader would believe.
    fake.state.issueKeys = { project_id: PROJECT_ID, issue_keys: ['issue-only-one'] }
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()

    await screen.findByText('issue-only-one')
    expect(screen.queryByText(ISSUE_KEY)).not.toBeInTheDocument()
    expect(await drawnKeyNames()).toEqual(['issue-only-one'])
  })

  it('draws the order the service answered in, and no order of its own', async () => {
    // The contract carries an order for the keys — the service keeps it
    // stable — so the panel draws the order it was given. A panel that
    // sorted the list itself would be keeping a second rule about order,
    // and the reader would be looking at the panel's rule and not the
    // service's.
    fake.state.issueKeys = { project_id: PROJECT_ID, issue_keys: ['zzz-last', 'aaa-first'] }
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()

    await screen.findByText('zzz-last')
    expect(await drawnKeyNames()).toEqual(['zzz-last', 'aaa-first'])
  })

  it('says where the order came from, because the chain carries none', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()
    await screen.findByText(ISSUE_KEY)

    expect(await issuesPanelText()).toMatch(/order is the service/i)
  })

  it('draws no comment’s words, because the contract carries none', async () => {
    // A key says which problem, not what the advisor wrote. The contract's
    // body carries the keys and the project and nothing else, so a panel
    // that drew a comment's words here would be drawing a second spelling
    // of the chain — **and the words are on the screen, in the other
    // panel**, so the temptation is real.
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()
    await nameTheIssue()
    await screen.findByText('Name the method before its result.')
    await screen.findByText(ISSUE_KEY)

    expect(await issuesPanelText()).not.toContain('Name the method before its result.')
  })

  it('draws the way into an issue, and the way in draws it', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheProject()

    const key = await screen.findByText(ISSUE_KEY)
    const button = within(rowOf(key)).getByRole('button', { name: 'Draw this issue' })
    fireEvent.click(button)

    await waitFor(() => {
      expect(fake.requestsTo(`/trajectory?issue_key=${ISSUE_KEY}`)).toHaveLength(1)
    })
  })
})

describe('the panel it asks', () => {
  it('says the issue keys are listed, because the gap is closed', async () => {
    render(<TrajectoryView cycle={0} />)

    // The service serves the chain's issue keys now, so the panel says
    // where they are rather than claiming it cannot list them. A reader
    // who found a claim that is no longer true would believe the panel.
    expect(await screen.findByText(/issue keys are listed above/i)).toBeInTheDocument()
  })

  it('says that the chain carries no time, because a reader would ask', async () => {
    render(<TrajectoryView cycle={0} />)

    // The chain's rows carry no timestamp and no sequence, so the panel
    // shows none. A reader who found a comment with no date and no note
    // about it would assume the panel had dropped one. **The note is the
    // trajectory panel's**, and it is found there: the issues panel says
    // the same thing about the list, and a reader of the screen must be
    // able to tell the two panels apart.
    const heading = await screen.findByRole('heading', { name: 'Trajectory' })
    const panel = heading.closest('section')
    expect(
      await within(panel as HTMLElement).findByText(/carry no time and no sequence/),
    ).toBeInTheDocument()
  })

  it('asks for nothing until an issue is named', async () => {
    render(<TrajectoryView cycle={0} />)

    expect(await screen.findByText(/No issue has been named/)).toBeInTheDocument()
    expect(fake.requests.filter((request) => request.url.includes('/trajectory'))).toHaveLength(0)
  })

  it('asks the service for the issue the caller named', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    await waitFor(() => {
      expect(fake.requestsTo(`/trajectory?issue_key=${ISSUE_KEY}`)).toHaveLength(1)
    })
  })
})

describe('the trajectory it draws', () => {
  it('draws the comment, its anchor, its version and its states', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    const comment = await screen.findByText('Name the method before its result.')
    expect(drawn(rowOf(comment))).toEqual([
      'Name the method before its result.',
      'comment fb-method',
      'issue issue-method',
      'version v1',
      'anchor: the method was not named',
      'states: addressed',
    ])
  })

  it('draws the edits that answered the comment, with their own fields', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    const edit = await screen.findByText('student')
    expect(drawn(rowOf(edit))).toEqual([
      'student',
      'grade observed',
      'edge edge-1',
      'edit edit-method',
    ])
  })

  it('draws a comment no edit answers, as one no edit answers', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    const comment = await screen.findByText('Say which core the depth came from.')
    expect(drawn(rowOf(comment))).toContain('no edit answers this comment')
  })

  it('draws a change that answers no comment when the contract carries one', async () => {
    // The service reads its changes by the comments it read, so it cannot
    // send one that answers no comment. The contract says the field may be
    // null, so the panel's handling of it is watched rather than assumed.
    fake.serveLooseEdits = true
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    expect(await screen.findByText('Changes the answer ties to no comment')).toBeInTheDocument()
    expect(screen.getByText('advisor')).toBeInTheDocument()
  })
})

describe('the versions it draws', () => {
  it('asks the project graph about the versions the comments name', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    await waitFor(() => {
      const asked = fake.requests.filter((request) => request.url.includes('/trajectory/graph'))
      expect(asked).toHaveLength(1)
      expect(asked[0]?.url).toContain(`project_id=${PROJECT_ID}`)
      expect(asked[0]?.url).toContain('version_id=v1')
      expect(asked[0]?.url).toContain('version_id=v2')
    })
  })

  it('does not present the versions as a chronology', async () => {
    // The contract carries the versions as a frozenset, so the array has no
    // stable order. Two answers that differ only in that order must draw the
    // same panel: a panel that read an order out of the array would be
    // drawing a chronology the contract does not carry.
    //
    // **The graph is held back on purpose.** This test compares two finished
    // panels, and a helper that resolved on a string the trajectory panel
    // also draws read the graph's pending state on a slow runner. The delay
    // makes the race the test's own, and the helper's scoped wait is what
    // carries it: with the wait unscoped, this test is red.
    fake.graphDelayMs = 60
    try {
      const first = await versionsDrawn(['v1', 'v2'])
      const second = await versionsDrawn(['v2', 'v1'])

      expect(first).toEqual(second)
    } finally {
      fake.graphDelayMs = 0
    }
  })

  it('says the versions are a set and the edges are the only order', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    const panel = (await screen.findByRole('heading', { name: 'Version graph' })).closest('section')
    expect(panel).not.toBeNull()
    expect(await within(panel as HTMLElement).findByText(/as a set/)).toBeInTheDocument()
  })

  it('draws the accepted edges as the pairs the contract carries', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()

    const edge = await screen.findByText('v1 \u2192 v2')
    expect(drawn(rowOf(edge))).toEqual(['v1 \u2192 v2', 'edge edge-1'])
  })
})

describe('the workbench cycle', () => {
  it('reads again when the workbench reads again', async () => {
    // A comment the advisor wrote after the panel last looked must be on
    // the screen when the page refreshes, and not only after a reload.
    const view = render(<TrajectoryView cycle={0} />)
    await nameTheIssue()
    await screen.findByText('Name the method before its result.')
    const readsBefore = fake.requestsTo(`/trajectory?issue_key=${ISSUE_KEY}`).length

    view.rerender(<TrajectoryView cycle={1} />)

    await waitFor(() => {
      expect(fake.requestsTo(`/trajectory?issue_key=${ISSUE_KEY}`).length).toBeGreaterThan(
        readsBefore,
      )
    })
  })
})

describe('what it does not draw', () => {
  it('draws no time, because no row of the chain carries one', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()
    await screen.findByText('Name the method before its result.')

    const panel = (await screen.findByRole('heading', { name: 'Trajectory' })).closest('section')
    const drawnText = (panel as HTMLElement).textContent ?? ''
    // A date on this panel would be a fact the contract does not carry.
    expect(drawnText).not.toMatch(/\d{4}-\d{2}-\d{2}/)
  })

  it('draws no record the contract did not carry', async () => {
    render(<TrajectoryView cycle={0} />)
    await nameTheIssue()
    await screen.findByText('Name the method before its result.')

    const panel = (await screen.findByRole('heading', { name: 'Trajectory' })).closest('section')
    const comments = within(panel as HTMLElement).getAllByText(/comment fb-/)
    // The contract carried two comments and two changes that answer them.
    expect(comments).toHaveLength(2)
    expect(within(panel as HTMLElement).getAllByText(/^edit edit-/)).toHaveLength(2)
  })
})

/** The text the version panel draws, for one order of the contract's array. */
async function versionsDrawn(versionIds: string[]): Promise<string> {
  fake.state.trajectoryGraph = {
    version_ids: versionIds,
    edges: [{ edge_id: 'edge-1', parent_version_id: 'v1', child_version_id: 'v2' }],
  }
  const view = render(<TrajectoryView cycle={0} />)
  await nameTheIssue()
  // The answer, not the panel's pending state: two reads that differ only
  // in the order of the array must draw the same thing.
  //
  // **The wait is scoped to the graph's own panel.** The trajectory panel
  // above draws `version v1` for the comment that names it, so a page-wide
  // `findByText` resolves as soon as *that* read lands — and on a slow
  // runner it did, leaving this helper to read "Version graphReading…"
  // while the graph was still pending. That is the panel's pending state
  // being compared, which is the one thing this helper exists to avoid.
  const heading = await screen.findByRole('heading', { name: 'Version graph' })
  const panel = heading.closest('section') as HTMLElement
  await within(panel).findByText('version v1')
  const text = panel.textContent ?? ''
  // **The answer, and not the panel's pending state.** Without this the
  // comparison below passes vacuously: two pending panels are equal too.
  expect(text).not.toContain('Reading…')
  view.unmount()
  return text
}

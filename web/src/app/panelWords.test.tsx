import { act, fireEvent, render, screen, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ArtifactView, TaskPlan } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { FakeApi, initialState, TASK_ID } from '../test/fakeApi'
import { ApprovalView } from '../views/ApprovalView'
import { ArtefactsView } from '../views/ArtefactsView'
import { ArtifactPreview } from '../views/ArtifactPreview'
import { EvidenceView } from '../views/EvidenceView'
import { EventsView } from '../views/EventsView'
import { FigureView } from '../views/FigureView'
import { GuidanceView } from '../views/GuidanceView'
import { IssuesView } from '../views/IssuesView'
import { MultiSourceSearchView } from '../views/MultiSourceSearchView'
import { PlanView } from '../views/PlanView'
import { ProposalsView } from '../views/ProposalsView'
import { ReviewView } from '../views/ReviewView'
import { RevisionsView } from '../views/RevisionsView'
import { SourcesView } from '../views/SourcesView'
import { StepsView } from '../views/StepsView'
import { TrajectoryView } from '../views/TrajectoryView'
import { VersionSelect } from '../views/VersionSelect'
import { applyEnglishChoice } from './englishState'
import { PANELS, PANELS_EN } from './strings'
import type { ApiRead } from './useWorkbench'

/**
 * The English second layer over the reused panels: what a reader sees by
 * default, and what the switch changes.
 *
 * **The property.** Chinese is what the panels show by default; turning
 * 英文对照 on shows the English table and turning it off shows the Chinese
 * again — on the panels that are mounted, with no reload.
 *
 * **Why the panels' own tests do not hold this.** They read the English
 * layer (`test/englishLayer.ts`): they were written against the panels'
 * English sentences, and each is a witness of behaviour rather than of
 * language. This file is the witness of language, so it draws every panel
 * the record sheet mounts — and the five the frame does not mount, which
 * are still in the tree — in the default mode, switches, and switches back.
 * The panel titles are literals here; the sentences under them are read
 * from the tables, whose own languages are held by `strings.test.ts`.
 *
 * **And what the layer does not touch.** The service's own words are
 * quoted: the reason and the message a refused confirmation answered with
 * are the same text in both modes, and only the label around them changes.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.state.artefactContent = MANIFEST
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  applyEnglishChoice('off')
})

/** A read that has landed. */
function answered<T>(data: T): ApiRead<T> {
  return { data, error: null }
}

/**
 * Turn the layer on or off, and let the panels re-read.
 *
 * The attribute's observer fires in a microtask, so the act callback yields
 * once: every mounted panel re-reads inside act rather than after it.
 */
async function switchLayer(choice: 'on' | 'off'): Promise<void> {
  await act(async () => {
    applyEnglishChoice(choice)
    await Promise.resolve()
  })
}

const PLAN: TaskPlan = {
  task_id: TASK_ID,
  skill_id: 'research-report',
  skill_digest: 'a'.repeat(64),
  steps: [],
}

/** The binding's dossier manifest, as the binding wrote it. */
const MANIFEST = JSON.stringify({
  input_version_id: 'v-in',
  output_version_id: 'v-out',
  marked_receipt_id: 'mark-1',
  clean_receipt_id: 'clean-1',
  opinions: [],
  decisions: [],
  unresolved: [],
  handovers: [],
})

/** One dossier receipt, produced by the binding: what the review panel looks for. */
const DOSSIER: ArtifactView = {
  receipt: {
    receipt_id: '0193f0a1-0000-7000-8000-0000000000d1',
    task_id: TASK_ID,
    kind: 'manifest',
    relative_path: 'revisions/mark-1/binding-dossier.json',
    content_sha256: 'd'.repeat(64),
    size_bytes: 2048,
    revision: 1,
    produced_by: 'stage',
    producer_id: 'labcairn.papers.binding',
    staleness: 'current',
    media_type: 'application/json',
    created_at: '2026-10-20T08:00:00+00:00',
  },
  resource_key: 'revisions/mark-1/binding-dossier.json',
}

/** One panel, and the words that say which table it drew from. */
interface Drawn {
  readonly name: string
  readonly panel: JSX.Element
  /** The panel's title in each table. */
  readonly zh: readonly [string, ...string[]]
  readonly en: readonly [string, ...string[]]
  /** A sentence under the title in each table; the read lands before it shows. */
  readonly zhNote: string
  readonly enNote: string
}

const drawn: readonly Drawn[] = [
  {
    name: 'the events panel',
    panel: <EventsView />,
    zh: ['事件'],
    en: ['Events'],
    zhNote: PANELS.events.liveNone,
    enNote: PANELS_EN.events.liveNone,
  },
  {
    name: 'the approval panel',
    panel: (
      <ApprovalView
        state={answered({ ...initialState().task, approvals: [] })}
        onGrant={() => {}}
        granting={false}
      />
    ),
    zh: ['审批'],
    en: ['Approval'],
    zhNote: PANELS.approval.nothingWaiting,
    enNote: PANELS_EN.approval.nothingWaiting,
  },
  {
    name: 'the plan panel',
    panel: <PlanView plan={answered(PLAN)} />,
    zh: ['计划'],
    en: ['Plan'],
    zhNote: PANELS.plan.note(PLAN.skill_id, PLAN.skill_digest),
    enNote: PANELS_EN.plan.note(PLAN.skill_id, PLAN.skill_digest),
  },
  {
    name: 'the steps panel',
    panel: <StepsView steps={answered([])} />,
    zh: ['步骤'],
    en: ['Steps'],
    zhNote: PANELS.steps.note,
    enNote: PANELS_EN.steps.note,
  },
  {
    name: 'the source anchors panel',
    panel: <SourcesView sources={answered([])} />,
    zh: ['素材锚点'],
    en: ['Source anchors'],
    zhNote: PANELS.sources.note,
    enNote: PANELS_EN.sources.note,
  },
  {
    name: 'the artefacts panel',
    panel: <ArtefactsView artifacts={answered([])} />,
    zh: ['产物'],
    en: ['Artefacts'],
    zhNote: PANELS.artefacts.note,
    enNote: PANELS_EN.artefacts.note,
  },
  {
    name: 'the version panel',
    panel: <VersionSelect artifacts={answered([])} />,
    zh: ['版本选择'],
    en: ['Version select'],
    zhNote: PANELS.versionSelect.note,
    enNote: PANELS_EN.versionSelect.note,
  },
  {
    name: 'the revisions panel',
    panel: <RevisionsView artifacts={answered([])} />,
    zh: ['修订历史'],
    en: ['Revisions'],
    zhNote: PANELS.revisions.note,
    enNote: PANELS_EN.revisions.note,
  },
  {
    name: 'the binding review panel',
    panel: <ReviewView artifacts={[DOSSIER]} cycle={0} />,
    zh: ['绑定审阅'],
    en: ['Binding review'],
    zhNote: PANELS.review.binding,
    enNote: PANELS_EN.review.binding,
  },
  {
    name: 'the evidence panel',
    panel: <EvidenceView plan={answered(PLAN)} steps={answered([])} verdict={{ kind: 'none' }} />,
    zh: ['依据'],
    en: ['Evidence'],
    zhNote: PANELS.evidence.note,
    enNote: PANELS_EN.evidence.note,
  },
  {
    name: 'the figure panel',
    panel: <FigureView sources={answered([])} onChanged={() => {}} />,
    zh: ['图表'],
    en: ['Figure'],
    zhNote: PANELS.figure.note,
    enNote: PANELS_EN.figure.note,
  },
  {
    name: 'the trajectory panel',
    panel: <TrajectoryView cycle={0} />,
    zh: ['问题', '轨迹', '版本图'],
    en: ['Issues', 'Trajectory', 'Version graph'],
    zhNote: PANELS.trajectory.issuesNote,
    enNote: PANELS_EN.trajectory.issuesNote,
  },
  {
    name: 'the guidance panel',
    panel: <GuidanceView cycle={0} onChanged={() => {}} />,
    zh: ['指导'],
    en: ['Guidance'],
    zhNote: PANELS.guidance.note,
    enNote: PANELS_EN.guidance.note,
  },
  {
    name: 'the multi-source search panel',
    panel: <MultiSourceSearchView cycle={0} />,
    zh: ['多来源搜索'],
    en: ['Multi-source search'],
    zhNote: PANELS.multiSource.note,
    enNote: PANELS_EN.multiSource.note,
  },
  {
    name: 'the proposals panel',
    panel: <ProposalsView cycle={0} />,
    zh: ['提案'],
    en: ['Proposals'],
    zhNote: PANELS.proposals.howTo,
    enNote: PANELS_EN.proposals.howTo,
  },
  {
    name: 'the issue record panel',
    panel: <IssuesView cycle={0} onChanged={() => {}} />,
    zh: ['问题记录', '记录一个问题'],
    en: ['Issue record', 'Record an issue'],
    zhNote: PANELS.issues.recordNote,
    enNote: PANELS_EN.issues.recordNote,
  },
]

describe.each(drawn)('$name', ({ panel, zh, en, zhNote, enNote }) => {
  it('shows the Chinese by default', async () => {
    render(panel)

    for (const title of zh) {
      expect(await screen.findByRole('heading', { name: title })).toBeInTheDocument()
    }
    expect(await screen.findByText(zhNote)).toBeInTheDocument()
  })

  it('shows the English, and not the Chinese, when the layer is switched on without a reload', async () => {
    render(panel)
    const first = await screen.findByRole('heading', { name: zh[0] })
    expect(await screen.findByText(zhNote)).toBeInTheDocument()

    await switchLayer('on')

    for (const title of en) {
      expect(screen.getByRole('heading', { name: title })).toBeInTheDocument()
    }
    expect(screen.getByText(enNote)).toBeInTheDocument()
    for (const title of zh) {
      expect(screen.queryByRole('heading', { name: title })).toBeNull()
    }
    expect(screen.queryByText(zhNote)).toBeNull()
    // The same element, drawn again: the panel was not remounted.
    expect(screen.getByRole('heading', { name: en[0] })).toBe(first)

    await switchLayer('off')

    for (const title of zh) {
      expect(screen.getByRole('heading', { name: title })).toBeInTheDocument()
    }
    expect(screen.getByText(zhNote)).toBeInTheDocument()
  })
})

describe('the frame and the preview', () => {
  it('says a read in flight in the layer’s words', async () => {
    render(<PlanView plan={{ data: null, error: null }} />)
    expect(screen.getByText('正在读取…')).toBeInTheDocument()

    await switchLayer('on')

    expect(screen.getByText('Reading…')).toBeInTheDocument()
  })

  it('names an artefact’s preview in the layer’s words', async () => {
    const figure: ArtifactView = {
      ...DOSSIER,
      receipt: { ...DOSSIER.receipt, media_type: 'image/svg+xml' },
    }
    render(<ArtifactPreview receipt={figure.receipt} />)
    expect(screen.getByAltText(`预览：${figure.receipt.relative_path}`)).toBeInTheDocument()

    await switchLayer('on')

    expect(screen.getByAltText(`Preview of ${figure.receipt.relative_path}`)).toBeInTheDocument()
  })
})

describe('the service’s own words', () => {
  /** The fake's refusal, in the service's words: the proposer cannot confirm. */
  const REASON = 'guidance_confirmer_is_proposer'
  const MESSAGE =
    'the person who proposed a rule cannot be the one who confirms it: one person ' +
    'reading twice is one person reading once with extra steps.'

  it('are drawn as they arrived in both modes, and only the label changes', async () => {
    render(<GuidanceView cycle={0} onChanged={() => {}} />)
    const field = await screen.findByLabelText(PANELS.guidance.whoseWord)
    fireEvent.change(field, { target: { value: 'alice' } })
    // The statement stands in the memory's list and in the retrieval's, and
    // the verdict is offered in the memory's: the artefact row.
    const statements = await screen.findAllByText('Name the method before its result.')
    const block = statements
      .map((found) => found.closest('li.record--artefact'))
      .find((row): row is HTMLElement => row !== null)
    expect(block).toBeDefined()
    fireEvent.click(within(block as HTMLElement).getByRole('button', { name: '确认' }))

    const quoted = `${REASON} — ${MESSAGE}`
    expect(
      await screen.findByText(`${PANELS.guidance.labels.service}${quoted}`),
    ).toBeInTheDocument()

    await switchLayer('on')

    expect(screen.getByText(`${PANELS_EN.guidance.labels.service}${quoted}`)).toBeInTheDocument()
    expect(screen.queryByText(`${PANELS.guidance.labels.service}${quoted}`)).toBeNull()
  })
})

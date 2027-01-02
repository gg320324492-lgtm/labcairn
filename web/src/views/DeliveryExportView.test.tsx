import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type {
  DeliverableFileWire,
  PreviewEditSummary,
  ReviewHandover,
  RoundQualityReport,
} from '../api/generated'
import { TEXT } from '../app/strings'
import { DeliveryExportView } from './DeliveryExportView'
import type { DeliveryExportViewProps } from './DeliveryExportView'
import { fixtureDeliverablesExport } from './deliveryFixture'
import type { ReviewOpinion, ReviewVerdict } from './reviewContract'

const outputVersionId = 'ver-applied-05'
const deliverables = fixtureDeliverablesExport.deliverables

const handovers: readonly ReviewHandover[] = [
  {
    feedback_id: 'fb-1',
    reason: 'package_outside_support_matrix',
    detail: 'the package carries custom-xml in customXml/item1.xml',
    handover: 'hand the file to a person and record the change as a remark',
  },
  {
    feedback_id: 'fb-2',
    reason: 'package_outside_support_matrix',
    detail: 'the package carries custom-xml in customXml/item2.xml',
    handover: 'hand the file to a person and record the change as a remark',
  },
  {
    feedback_id: 'fb-3',
    reason: 'package_outside_support_matrix',
    detail: 'the package carries custom-xml in customXml/item3.xml',
    handover: 'hand the file to a person and record the change as a remark',
  },
]

const changes: readonly PreviewEditSummary[] = [
  {
    feedback_id: 'fb-5',
    part: 'word/document.xml',
    paragraph: 5,
    old_text: '第一句。第二句。最后一句。',
    new_text: '第一句。第二句。最后一句。（依据审稿意见改写：请补充样本量。）',
    author: 'substitute-model',
  },
  {
    feedback_id: 'fb-8',
    part: 'word/document.xml',
    paragraph: 8,
    old_text: '旧段落。',
    new_text: '新段落。改写后的最后一句。',
    author: 'model:labcairn-suggest-01',
  },
]

function opinionFor(edit: PreviewEditSummary, verdict: ReviewVerdict): ReviewOpinion {
  return {
    feedback_id: edit.feedback_id,
    issue_key: '',
    version_id: 'ver-baseline-04',
    comment_text: '',
    author: null,
    anchor_status: 'resolved',
    anchor_reason: null,
    anchor_paragraph: edit.paragraph,
    anchor_start: 0,
    anchor_end: 0,
    anchor_text: null,
    comment_locator: null,
    location_state: 'located',
    suggestion: null,
    decision: {
      verdict,
      operator: 'owner',
      decided_at: '2026-12-12T00:00:00Z',
      needs_evidence: false,
    },
    response_states: [],
  }
}

const opinions: readonly ReviewOpinion[] = [
  opinionFor(changes[0]!, 'accepted'),
  opinionFor(changes[1]!, 'partly_accepted'),
]

const passedReport: RoundQualityReport = {
  project_id: 'proj-lc-p4-cap',
  input_version_id: 'ver-baseline-04',
  output_version_id: outputVersionId,
  dossier_artifact_id: 'dossier-1',
  checks: [
    { check: 'opinion_coverage', passed: true, facts: [] },
    { check: 'suggestion_correspondence', passed: true, facts: [] },
    { check: 'edit_scope', passed: true, facts: [] },
    { check: 'evidence_complete', passed: true, facts: [] },
    { check: 'response_table_consistency', passed: true, facts: [] },
    { check: 'report_binding', passed: true, facts: [] },
    { check: 'edit_delivery', passed: true, facts: [] },
  ],
}

const failedReport: RoundQualityReport = {
  ...passedReport,
  checks: passedReport.checks.map((check) =>
    check.check === 'edit_delivery'
      ? {
          check: 'edit_delivery',
          passed: false,
          facts: handovers.map((entry) => ({
            check: 'edit_delivery',
            detail: entry.detail,
            feedback_id: entry.feedback_id,
            expected: 'an applied edit',
            actual: 'package_outside_support_matrix',
          })),
        }
      : check,
  ),
}

const editScopeReport: RoundQualityReport = {
  ...passedReport,
  checks: passedReport.checks.map((check) =>
    check.check === 'edit_scope'
      ? {
          check: 'edit_scope',
          passed: false,
          facts: [
            {
              check: 'edit_scope',
              detail: 'An edit landed outside the paragraphs the round anchored.',
              feedback_id: 'fb-method',
              paragraph: 9,
              expected: '4',
              actual: '9',
            },
          ],
        }
      : check,
  ),
}

function props(overrides: Partial<DeliveryExportViewProps> = {}): DeliveryExportViewProps {
  return {
    written: true,
    outputVersionId,
    appliedCount: 2,
    paragraphs: [5, 8],
    handovers: [],
    deliverables,
    deliverablesLoaded: true,
    changes,
    opinions,
    actions: [],
    quality: { kind: 'done', report: passedReport },
    byteIdentical: false,
    markedSha: 'a'.repeat(64),
    cleanSha: 'b'.repeat(64),
    sourceNote: { tone: 'live', text: TEXT.apply.dataSource.live('proj-1', 'ver-baseline-04') },
    downloadingKind: null,
    downloadError: null,
    onOpenReview: vi.fn(),
    onDownload: vi.fn(),
    ...overrides,
  }
}

function zeroProps(overrides: Partial<DeliveryExportViewProps> = {}): DeliveryExportViewProps {
  return props({
    written: false,
    appliedCount: 0,
    paragraphs: [],
    handovers,
    changes: [],
    opinions: [],
    quality: { kind: 'done', report: failedReport },
    byteIdentical: true,
    markedSha: 'c'.repeat(64),
    cleanSha: 'c'.repeat(64),
    ...overrides,
  })
}

describe('DeliveryExportView', () => {
  it('draws the applied result, the four deliverables and the collapsed quality bar', () => {
    render(<DeliveryExportView {...props()} />)

    expect(screen.getByRole('heading', { name: TEXT.apply.heroAppliedTitle })).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.resultWrittenMeta)).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.heroAppliedBody)).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.changedParagraphs(2, [5, 8]))).toBeInTheDocument()
    expect(screen.getByText(outputVersionId)).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.writtenCount(2))).toBeInTheDocument()

    const files = screen.getByRole('region', { name: TEXT.apply.deliverables })
    expect(files.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    for (const file of deliverables) {
      const card = files.querySelector(`[data-deliverable-kind="${file.kind}"]`) as HTMLElement
      expect(card).toHaveTextContent(TEXT.apply.bytes(file.size_bytes))
      expect(within(card).getByText(TEXT.apply.toExport)).toBeInTheDocument()
    }
    expect(screen.getByRole('note')).toHaveTextContent(/实时数据/)

    const quality = screen.getByRole('region', { name: TEXT.apply.quality })
    expect(quality).toHaveTextContent(TEXT.apply.qualityAllPassedTitle(7))
    expect(quality).toHaveTextContent(TEXT.apply.qualityPassedChip(7, 7))
    const toggle = quality.querySelector('.delivery-export__quality-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(quality.querySelectorAll('[data-check]')).toHaveLength(0)
    fireEvent.click(toggle as Element)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const checks = quality.querySelectorAll('li[data-check]')
    expect(checks).toHaveLength(7)
    for (const check of checks) {
      const key = check.getAttribute('data-check') as keyof typeof TEXT.apply.qualityChecks
      expect(check).toHaveAttribute('data-passed', 'true')
      expect(check).toHaveTextContent(TEXT.apply.qualityChecks[key])
      expect(check).toHaveTextContent(TEXT.apply.checkPassed)
    }
    fireEvent.click(toggle as Element)
    expect(quality.querySelectorAll('[data-check]')).toHaveLength(0)
  })

  it('opens the change panel with the last sentence, the remark and the full rewrite', () => {
    render(<DeliveryExportView {...props()} />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.apply.viewChanges(2) }))
    const panel = screen.getByRole('region', { name: TEXT.apply.changesLabel })
    const items = panel.querySelectorAll('.delivery-export__change-item')
    expect(items).toHaveLength(2)

    const first = items[0] as HTMLElement
    expect(first).toHaveTextContent(TEXT.apply.paragraph(5))
    expect(first).toHaveTextContent(TEXT.apply.whole)
    expect(first).toHaveTextContent(TEXT.review.sourcePlaceholder)
    expect(first).toHaveTextContent('……最后一句。（依据审稿意见改写：请补充样本量。）')
    const details = first.querySelector('details')
    expect(details).not.toHaveAttribute('open')
    fireEvent.click(within(first).getByText(TEXT.apply.expandFullChange))
    expect(details).toHaveAttribute('open')
    const full = first.querySelector('.delivery-export__change-full') as HTMLElement
    expect(full).toHaveTextContent('第一句。第二句。最后一句。')
    expect(within(full).getByText('（依据审稿意见改写：请补充样本量。）').tagName).toBe('STRONG')

    const second = items[1] as HTMLElement
    expect(second).toHaveTextContent(TEXT.apply.paragraph(8))
    expect(second).toHaveTextContent(TEXT.apply.part)
    expect(second).toHaveTextContent(TEXT.review.sourceExternal)
    expect(second).toHaveTextContent('……改写后的最后一句。')

    fireEvent.click(screen.getByRole('button', { name: TEXT.apply.hideChanges }))
    expect(screen.queryByRole('region', { name: TEXT.apply.changesLabel })).toBeNull()
  })

  it('draws the zero-edit result without calling it applied and keeps long details folded', () => {
    render(<DeliveryExportView {...zeroProps()} />)

    expect(screen.queryByText(TEXT.apply.applied)).toBeNull()
    expect(screen.getByRole('heading', { name: TEXT.apply.heroZeroTitle })).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.heroZeroBody(3))).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.resultZeroMeta(3))).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.exportLeadOriginal)).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.byteIdentical)).toBeInTheDocument()

    const files = screen.getByRole('region', { name: TEXT.apply.deliverables })
    expect(files).toHaveTextContent(TEXT.apply.deliverablesSubOriginal)
    expect(files).toHaveTextContent(TEXT.apply.zeroUses.marked)
    expect(files).toHaveTextContent(TEXT.apply.zeroUses.clean)
    for (const card of files.querySelectorAll('[data-deliverable-kind]')) {
      expect(within(card as HTMLElement).getByText(TEXT.apply.zeroChip)).toBeInTheDocument()
    }

    const manual = screen.getByRole('region', { name: TEXT.apply.manualTitle(3) })
    const cards = manual.querySelectorAll('.delivery-export__manual-card')
    expect(cards).toHaveLength(3)
    for (const [index, card] of [...cards].entries()) {
      const entry = handovers[index]!
      expect(card).toHaveTextContent(TEXT.apply.opinion(entry.feedback_id))
      expect(card).toHaveTextContent(TEXT.apply.manualChip)
      expect(card).toHaveTextContent(TEXT.apply.handoverReasons.package_outside_support_matrix)
      const details = card.querySelector('details')
      expect(details).not.toHaveAttribute('open')
      expect(details).toHaveTextContent(TEXT.apply.reasonCode)
      expect(details).toHaveTextContent(entry.reason)
      expect(details).toHaveTextContent(entry.detail)
      expect(details).toHaveTextContent(entry.handover)
    }

    const quality = screen.getByRole('region', { name: TEXT.apply.quality })
    expect(quality).toHaveTextContent(TEXT.apply.qualityFailedTitle(6, 7, 1))
    const toggle = quality.querySelector('.delivery-export__quality-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(toggle as Element)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const failure = quality.querySelector('[data-check="edit_delivery"]')
    expect(failure).not.toBeNull()
    expect(failure).toHaveAttribute('data-passed', 'false')
    expect(failure).toHaveTextContent(TEXT.apply.qualityChecks.edit_delivery)
    expect(failure).toHaveTextContent(
      TEXT.apply.failureSummary(3, TEXT.apply.failureReasons.package_outside_support_matrix),
    )
    for (const entry of handovers) {
      expect(failure).toHaveTextContent(entry.feedback_id)
    }
    const qualityDetails = failure?.querySelector('details')
    expect(qualityDetails).not.toHaveAttribute('open')
    expect(qualityDetails).toHaveTextContent(handovers[0]!.detail)
    expect(qualityDetails).toHaveTextContent(handovers[0]!.handover)
    fireEvent.click(within(qualityDetails as HTMLElement).getByText(TEXT.apply.qualityTechnical))
    expect(qualityDetails).toHaveAttribute('open')
  })

  it('opens a written round’s failed quality card by default and folds its service detail', () => {
    render(
      <DeliveryExportView {...props({ quality: { kind: 'done', report: editScopeReport } })} />,
    )

    const quality = screen.getByRole('region', { name: TEXT.apply.quality })
    const toggle = quality.querySelector('.delivery-export__quality-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const failure = quality.querySelector('[data-check="edit_scope"]')
    expect(failure).not.toBeNull()
    expect(failure).toHaveAttribute('data-passed', 'false')
    expect(failure).toHaveTextContent(TEXT.apply.qualityChecks.edit_scope)
    expect(failure).toHaveTextContent(TEXT.apply.opinion('fb-method'))
    expect(failure).toHaveTextContent(TEXT.apply.paragraph(9))
    expect(failure).toHaveTextContent(TEXT.apply.expected('4'))
    expect(failure).toHaveTextContent(TEXT.apply.actual('9'))
    const details = failure?.querySelector('details')
    expect(details).not.toHaveAttribute('open')
    expect(details).toHaveTextContent('An edit landed outside the paragraphs the round anchored.')
  })

  it('focuses and scrolls to the manual cards from the hero action', () => {
    const scrollIntoView = vi.fn()
    const original = Object.getOwnPropertyDescriptor(Element.prototype, 'scrollIntoView')
    Object.defineProperty(Element.prototype, 'scrollIntoView', {
      configurable: true,
      writable: true,
      value: scrollIntoView,
    })
    try {
      render(<DeliveryExportView {...zeroProps()} />)
      const manual = screen.getByRole('region', { name: TEXT.apply.manualTitle(3) })
      fireEvent.click(screen.getByRole('button', { name: TEXT.apply.viewManual(3) }))
      expect(document.activeElement).toBe(manual)
      expect(scrollIntoView).toHaveBeenCalledWith({ behavior: 'smooth', block: 'start' })

      const originalMatchMedia = Object.getOwnPropertyDescriptor(window, 'matchMedia')
      Object.defineProperty(window, 'matchMedia', {
        configurable: true,
        writable: true,
        value: vi.fn().mockReturnValue({ matches: true }),
      })
      try {
        fireEvent.click(screen.getByRole('button', { name: TEXT.apply.viewManual(3) }))
        expect(scrollIntoView).toHaveBeenLastCalledWith({ behavior: 'auto', block: 'start' })
      } finally {
        if (originalMatchMedia === undefined) {
          delete (window as { matchMedia?: unknown }).matchMedia
        } else {
          Object.defineProperty(window, 'matchMedia', originalMatchMedia)
        }
      }
    } finally {
      if (original === undefined) {
        delete (Element.prototype as { scrollIntoView?: unknown }).scrollIntoView
      } else {
        Object.defineProperty(Element.prototype, 'scrollIntoView', original)
      }
    }
  })

  it('exports one file and all files, updating the cards and the toast', () => {
    const downloaded: DeliverableFileWire[] = []
    const onDownload = vi.fn((deliverable: DeliverableFileWire) => {
      downloaded.push(deliverable)
    })
    render(<DeliveryExportView {...props({ onDownload })} />)

    const files = screen.getByRole('region', { name: TEXT.apply.deliverables })
    const marked = files.querySelector('[data-deliverable-kind="marked"]') as HTMLElement
    fireEvent.click(
      within(marked).getByRole('button', {
        name: `${TEXT.apply.export}${TEXT.apply.kinds.marked.name}`,
      }),
    )
    expect(onDownload).toHaveBeenCalledTimes(1)
    expect(onDownload).toHaveBeenCalledWith(deliverables[0])
    expect(downloaded).toEqual([deliverables[0]])
    expect(within(marked).getByText(TEXT.apply.exported)).toBeInTheDocument()
    expect(
      within(marked).getByRole('button', {
        name: `${TEXT.apply.exportAgain}${TEXT.apply.kinds.marked.name}`,
      }),
    ).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent(
      TEXT.apply.exportedToast(TEXT.apply.kinds.marked.name),
    )
    fireEvent.click(screen.getByRole('button', { name: TEXT.apply.closeToast }))
    expect(screen.queryByRole('status')).toBeNull()

    onDownload.mockClear()
    downloaded.length = 0
    fireEvent.click(screen.getAllByRole('button', { name: TEXT.apply.exportAll })[0]!)
    expect(onDownload).toHaveBeenCalledTimes(4)
    expect(downloaded.map((file) => file.kind)).toEqual([
      'marked',
      'clean',
      'response_table',
      'quality_report',
    ])
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.apply.exportAllToast)
    for (const card of files.querySelectorAll('[data-deliverable-kind]')) {
      expect(within(card as HTMLElement).getByText(TEXT.apply.exported)).toBeInTheDocument()
    }
  })

  it('draws the post-apply read error with retry and confirms recovery', () => {
    const onRetryRead = vi.fn()
    const { rerender } = render(
      <DeliveryExportView {...props({ readError: 'service unavailable', onRetryRead })} />,
    )
    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent(TEXT.apply.exportReadFailedTitle)
    expect(alert).toHaveTextContent(TEXT.apply.exportReadFailedBody)
    expect(screen.queryByRole('region', { name: TEXT.apply.deliverables })).toBeNull()

    fireEvent.click(within(alert).getByRole('button', { name: TEXT.apply.retry }))
    expect(onRetryRead).toHaveBeenCalledTimes(1)

    rerender(<DeliveryExportView {...props({ readError: null, onRetryRead })} />)
    expect(screen.getByRole('region', { name: TEXT.apply.deliverables })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.apply.retryDone)
  })

  it('draws a decode failure, a failed quality read and unloaded cards honestly', () => {
    const { rerender } = render(
      <DeliveryExportView {...props({ downloadError: 'blob decode failed' })} />,
    )
    expect(screen.getByRole('alert')).toHaveTextContent(
      `${TEXT.apply.exportDecodeFailed}blob decode failed`,
    )

    rerender(
      <DeliveryExportView
        {...props({
          quality: { kind: 'failed', message: 'artifact_not_found — no artefact' },
        })}
      />,
    )
    const quality = screen.getByRole('region', { name: TEXT.apply.quality })
    expect(within(quality).getByRole('alert')).toHaveTextContent(
      `${TEXT.apply.qualityFailed}artifact_not_found — no artefact`,
    )
    expect(quality.querySelector('button')).toBeNull()

    rerender(<DeliveryExportView {...props({ deliverables: [], deliverablesLoaded: false })} />)
    const files = screen.getByRole('region', { name: TEXT.apply.deliverables })
    expect(within(files).getAllByText(TEXT.apply.toGenerate)).toHaveLength(4)
    for (const card of files.querySelectorAll('[data-deliverable-kind]')) {
      expect(within(card as HTMLElement).queryByRole('button')).toBeNull()
    }

    rerender(
      <DeliveryExportView
        {...props({ deliverables: deliverables.filter((file) => file.kind !== 'clean') })}
      />,
    )
    const missing = files.querySelector('[data-deliverable-kind="clean"]') as HTMLElement
    expect(missing).toHaveTextContent(TEXT.apply.missing(TEXT.apply.kinds.clean.name))
    expect(within(missing).queryByRole('button')).toBeNull()
  })
})

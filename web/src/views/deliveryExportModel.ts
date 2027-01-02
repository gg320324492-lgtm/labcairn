/**
 * The delivery export page's reading of one closed round.
 *
 * **The page draws the round the service closed, not a sample.** Every
 * label here is derived from the answer the apply and the reads carry:
 * counts, paragraph numbers, the files, the quality checks and the
 * handovers. The functions are pure so the words and the derived counts can
 * be exercised without rendering the screen.
 */

import type { DeliverableFileWire, ReviewHandover, RoundQualityReport } from '../api/generated'
import { TEXT } from '../app/strings'

/** The four file themes, keyed by the contract's kind. */
export type ExportArtKind = 'marked' | 'clean' | 'response' | 'report'

/** The short type label a card shows for one deliverable. */
export function exportFileFormat(kind: DeliverableFileWire['kind']): 'DOCX' | 'MD' {
  return kind === 'marked' || kind === 'clean' ? 'DOCX' : 'MD'
}

/** The illustration theme one deliverable kind draws with. */
export function exportArtKind(kind: DeliverableFileWire['kind']): ExportArtKind {
  switch (kind) {
    case 'marked':
      return 'marked'
    case 'clean':
      return 'clean'
    case 'response_table':
      return 'response'
    case 'quality_report':
      return 'report'
    default:
      return 'marked'
  }
}

/** The reader's words for one handover reason code. */
export function handoverReasonText(reason: string): string {
  const known = TEXT.apply.handoverReasons[reason as keyof typeof TEXT.apply.handoverReasons]
  return known ?? TEXT.apply.handoverReasonUnknown
}

/** The short reason a failed check names, when the failure is a handover. */
export function failureReasonText(reason: string): string {
  const known = TEXT.apply.failureReasons[reason as keyof typeof TEXT.apply.failureReasons]
  return known ?? handoverReasonText(reason)
}

/** The service's own detail and next step, as one paragraph. */
export function handoverDetailText(handover: ReviewHandover): string {
  const detail = handover.detail.trim()
  const next = handover.handover.trim()
  if (detail === '') return next
  if (next === '') return detail
  return `${detail} ${next}`
}

/** A rewritten paragraph split into its manuscript text and an appended remark. */
export interface EditTextParts {
  readonly body: string
  readonly remark: string
}

/**
 * Split a rewrite into the paragraph text and the remark a placeholder appends.
 *
 * The substitute model keeps the old paragraph and appends a parenthesised
 * remark; external models rewrite the paragraph itself. Only a suffix added
 * after the whole old paragraph counts as a remark, so a real rewrite stays
 * one body.
 */
export function editTextParts(edit: {
  readonly old_text: string
  readonly new_text: string
}): EditTextParts {
  if (edit.new_text.trim() === '') return { body: edit.old_text, remark: '' }
  if (edit.old_text !== '' && edit.new_text.startsWith(edit.old_text)) {
    const suffix = edit.new_text.slice(edit.old_text.length)
    if (suffix.startsWith('（') && suffix.endsWith('）')) {
      return { body: edit.old_text, remark: suffix }
    }
  }
  return { body: edit.new_text, remark: '' }
}

/**
 * The short excerpt a change shows before its full text is opened.
 *
 * **The tail is what changed.** A rewritten paragraph ends with the edited
 * sentence, so the excerpt keeps the last sentence and prefixes an ellipsis
 * when the paragraph is longer. A one-sentence paragraph is drawn whole.
 */
export function changeExcerpt(text: string): string {
  const trimmed = text.trim()
  if (trimmed === '') return ''
  const sentences = (trimmed.match(/[^。！？!?]+[。！？!?]?/g) ?? [trimmed])
    .map((sentence) => sentence.trim())
    .filter((sentence) => sentence !== '')
  if (sentences.length <= 1) return trimmed
  return `……${sentences[sentences.length - 1]}`
}

/** What the quality bar says, derived from the report's own checks. */
export interface QualitySummary {
  readonly passed: number
  readonly total: number
  readonly failed: number
  readonly failedChecks: RoundQualityReport['checks']
  readonly title: string
  readonly subtitle: string
  readonly chip: string
}

export function qualitySummary(report: RoundQualityReport, handoverCount: number): QualitySummary {
  const checks = report.checks
  const total = checks.length
  const failedChecks = checks.filter((check) => !check.passed)
  const passed = total - failedChecks.length
  const failed = failedChecks.length
  if (failed === 0) {
    return {
      passed,
      total,
      failed,
      failedChecks,
      title: TEXT.apply.qualityAllPassedTitle(total),
      subtitle: TEXT.apply.qualityPassedSub(total),
      chip: TEXT.apply.qualityPassedChip(passed, total),
    }
  }
  const labels = TEXT.apply.qualityChecks
  const names = failedChecks
    .map((check) => labels[check.check as keyof typeof labels] ?? check.check)
    .join('、')
  return {
    passed,
    total,
    failed,
    failedChecks,
    title: TEXT.apply.qualityFailedTitle(passed, total, failed),
    subtitle: TEXT.apply.qualityFailedSub(names, handoverCount),
    chip: TEXT.apply.qualityFailedChip(passed, total, failed),
  }
}

/** The files of one round, in the order the centre draws them. */
export const EXPORT_KINDS: readonly DeliverableFileWire['kind'][] = [
  'marked',
  'clean',
  'response_table',
  'quality_report',
]

/** The reader-facing use of one deliverable in the zero-edit state. */
export function deliverableUse(kind: DeliverableFileWire['kind'], written: boolean): string {
  const known = TEXT.apply.kinds[kind as keyof typeof TEXT.apply.kinds]
  if (known === undefined) return ''
  if (written) return known.use
  const zero = TEXT.apply.zeroUses[kind as keyof typeof TEXT.apply.zeroUses]
  return zero ?? known.use
}

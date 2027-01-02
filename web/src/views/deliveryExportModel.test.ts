import { describe, expect, it } from 'vitest'

import type { DeliverableFileWire, ReviewHandover, RoundQualityReport } from '../api/generated'
import { TEXT } from '../app/strings'
import {
  changeExcerpt,
  deliverableUse,
  editTextParts,
  EXPORT_KINDS,
  exportArtKind,
  exportFileFormat,
  failureReasonText,
  handoverDetailText,
  handoverReasonText,
  qualitySummary,
} from './deliveryExportModel'

const handover: ReviewHandover = {
  feedback_id: 'fb-1',
  reason: 'package_outside_support_matrix',
  detail: 'the package carries custom-xml',
  handover: 'hand the file to a person',
}

function report(checks: RoundQualityReport['checks']): RoundQualityReport {
  return {
    project_id: 'proj-1',
    input_version_id: 'ver-1',
    output_version_id: 'ver-2',
    dossier_artifact_id: 'dossier-1',
    checks,
  }
}

describe('deliveryExportModel', () => {
  it('splits the substitute remark from the paragraph it was appended to', () => {
    expect(
      editTextParts({
        old_text: '第一句。第二句。',
        new_text: '第一句。第二句。（依据审稿意见改写：请补充样本量。）',
      }),
    ).toEqual({
      body: '第一句。第二句。',
      remark: '（依据审稿意见改写：请补充样本量。）',
    })
  })

  it('keeps an external rewrite as one body and falls back when new_text is empty', () => {
    expect(editTextParts({ old_text: '旧句子。', new_text: '新句子。' })).toEqual({
      body: '新句子。',
      remark: '',
    })
    expect(editTextParts({ old_text: '原文。', new_text: '原文。补充说明' })).toEqual({
      body: '原文。补充说明',
      remark: '',
    })
    expect(editTextParts({ old_text: '原文。', new_text: '  ' })).toEqual({
      body: '原文。',
      remark: '',
    })
  })

  it('keeps the last sentence as the excerpt and prefixes an ellipsis only when longer', () => {
    expect(changeExcerpt('只有一句话。')).toBe('只有一句话。')
    expect(changeExcerpt('第一句。第二句。最后一句。')).toBe('……最后一句。')
    expect(changeExcerpt('  第一句。第二句！ ')).toBe('……第二句！')
    expect(changeExcerpt('   ')).toBe('')
  })

  it('summarises passed, failed and handover-backed checks', () => {
    const passed = report([
      { check: 'opinion_coverage', passed: true, facts: [] },
      { check: 'edit_delivery', passed: true, facts: [] },
    ])
    expect(qualitySummary(passed, 0)).toMatchObject({
      passed: 2,
      total: 2,
      failed: 0,
      title: TEXT.apply.qualityAllPassedTitle(2),
      subtitle: TEXT.apply.qualityPassedSub(2),
      chip: TEXT.apply.qualityPassedChip(2, 2),
    })

    const failed = report([
      { check: 'opinion_coverage', passed: true, facts: [] },
      { check: 'edit_delivery', passed: false, facts: [] },
    ])
    expect(qualitySummary(failed, 3)).toMatchObject({
      passed: 1,
      total: 2,
      failed: 1,
      title: TEXT.apply.qualityFailedTitle(1, 2, 1),
      subtitle: TEXT.apply.qualityFailedSub(TEXT.apply.qualityChecks.edit_delivery, 3),
      chip: TEXT.apply.qualityFailedChip(1, 2, 1),
    })
    expect(qualitySummary(failed, 0).subtitle).toBe(
      TEXT.apply.qualityFailedSub(TEXT.apply.qualityChecks.edit_delivery, 0),
    )
  })

  it('maps kinds to their format, art theme and zero-edit use', () => {
    const kinds: readonly DeliverableFileWire['kind'][] = [
      'marked',
      'clean',
      'response_table',
      'quality_report',
    ]
    expect(EXPORT_KINDS).toEqual(kinds)
    expect(kinds.map(exportFileFormat)).toEqual(['DOCX', 'DOCX', 'MD', 'MD'])
    expect(kinds.map(exportArtKind)).toEqual(['marked', 'clean', 'response', 'report'])
    expect(deliverableUse('marked', true)).toBe(TEXT.apply.kinds.marked.use)
    expect(deliverableUse('marked', false)).toBe(TEXT.apply.zeroUses.marked)
    expect(deliverableUse('clean', false)).toBe(TEXT.apply.zeroUses.clean)
    expect(deliverableUse('response_table', false)).toBe(TEXT.apply.kinds.response_table.use)
  })

  it('names handover reasons and joins the service detail with its next step', () => {
    expect(handoverReasonText('package_outside_support_matrix')).toBe(
      TEXT.apply.handoverReasons.package_outside_support_matrix,
    )
    expect(handoverReasonText('unknown_reason')).toBe(TEXT.apply.handoverReasonUnknown)
    expect(failureReasonText('package_outside_support_matrix')).toBe(
      TEXT.apply.failureReasons.package_outside_support_matrix,
    )
    expect(failureReasonText('unknown_reason')).toBe(TEXT.apply.handoverReasonUnknown)
    expect(handoverDetailText(handover)).toBe(
      'the package carries custom-xml hand the file to a person',
    )
    expect(handoverDetailText({ ...handover, handover: '  ' })).toBe(
      'the package carries custom-xml',
    )
    expect(handoverDetailText({ ...handover, detail: '' })).toBe('hand the file to a person')
  })
})

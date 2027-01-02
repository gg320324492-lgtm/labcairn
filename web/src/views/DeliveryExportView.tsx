/**
 * 导出交付物 — the export page a closed round lands on.
 *
 * **The one subject is the four deliverables and whether the round wrote
 * anything.** The result hero states the round's outcome in one sentence
 * and carries the export action; the quality bar stays one line until the
 * reader opens it; the four deliverables are the largest surface on the
 * page; handovers and the long service detail live behind folds. The page
 * is drawn only for an applied round — the apply preview keeps its own
 * screen until the round closes.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX, ReactNode } from 'react'

import type {
  DeliverableFileWire,
  PreviewEditSummary,
  ReviewHandover,
  RoundQualityReport,
} from '../api/generated'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'
import { useThemeState } from '../app/themeState'
import { deliverableFileName } from './deliveryCenterClient'
import { DeliveryExportArt, DeliveryExportIcon } from './DeliveryExportArt'
import type { DeliveryExportIconName } from './DeliveryExportArt'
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
import type { ReviewOpinion } from './reviewContract'
import { standingVerdict, suggestionSource } from './reviewDeskModel'
import type { DeskAction } from './reviewDeskModel'

/** What the quality read is doing, as the export page draws it. */
export type DeliveryExportQualityState =
  | { readonly kind: 'idle' }
  | { readonly kind: 'pending' }
  | { readonly kind: 'done'; readonly report: RoundQualityReport }
  | { readonly kind: 'failed'; readonly message: string }

/** The data-source note the page draws quietly at its foot. */
export interface DeliveryExportSourceNote {
  readonly tone: 'live' | 'sample' | 'refused'
  readonly text: string
}

export interface DeliveryExportViewProps {
  /** Whether the round wrote at least one edit. */
  readonly written: boolean
  /** The version the apply published. */
  readonly outputVersionId: string | null
  /** How many suggestions the apply wrote. */
  readonly appliedCount: number
  /** The paragraphs the written edits touched. */
  readonly paragraphs: readonly number[]
  /** The approved edits the seam handed to a person. */
  readonly handovers: readonly ReviewHandover[]
  /** The four files the closed binding produced. */
  readonly deliverables: readonly DeliverableFileWire[]
  /** Whether the deliverables read has answered. */
  readonly deliverablesLoaded: boolean
  /** The round's per-suggestion summaries, for the optional change panel. */
  readonly changes: readonly PreviewEditSummary[]
  /** The round's opinions, for the change panel's decision chips. */
  readonly opinions: readonly ReviewOpinion[]
  /** The page's own verdict record, for the change panel's decision chips. */
  readonly actions: readonly DeskAction[]
  /** The quality read's state. */
  readonly quality: DeliveryExportQualityState
  /** Whether the marked and clean drafts are byte-identical to the original. */
  readonly byteIdentical: boolean
  /** The marked draft's digest, for the byte-identical footnote. */
  readonly markedSha: string | null
  /** The clean draft's digest, for the byte-identical footnote. */
  readonly cleanSha: string | null
  /** Whether the numbers on the screen are the service's or a sample's. */
  readonly sourceNote: DeliveryExportSourceNote
  /** The deliverable whose bytes are being decoded, if any. */
  readonly downloadingKind: string | null
  /** A decode failure the browser reported, if any. */
  readonly downloadError: string | null
  /** Open the review desk, where the remaining opinions are handled. */
  readonly onOpenReview: () => void
  /** Decode one deliverable's bytes and hand them to the browser. */
  readonly onDownload: (deliverable: DeliverableFileWire) => void
  /** A post-apply read failure, drawn as the page's own error state. */
  readonly readError?: string | null
  /** Ask the delivery centre to read the closed round's data again. */
  readonly onRetryRead?: () => void
  /** Start the change panel open (the preview harness uses this). */
  readonly initialChangesOpen?: boolean | undefined
  /** Start the quality panel open or closed (the preview harness uses this). */
  readonly initialQualityOpen?: boolean | undefined
}

type ChipTone = 'green' | 'amber' | 'red'

function ExportChip({
  tone,
  icon,
  children,
}: {
  readonly tone?: ChipTone
  readonly icon?: DeliveryExportIconName
  readonly children: ReactNode
}): JSX.Element {
  return (
    <span className="delivery-export__chip" data-tone={tone}>
      {icon === undefined ? null : <DeliveryExportIcon name={icon} />}
      {children}
    </span>
  )
}

function deliverableName(kind: string): string {
  const known = TEXT.apply.kinds[kind as keyof typeof TEXT.apply.kinds]
  return known?.name ?? kind
}

function expectedActualText(
  expected: string | null | undefined,
  actual: string | null | undefined,
): string {
  const parts: string[] = []
  if (expected !== null && expected !== undefined && expected !== '') {
    parts.push(TEXT.apply.expected(expected))
  }
  if (actual !== null && actual !== undefined && actual !== '') {
    parts.push(TEXT.apply.actual(actual))
  }
  return parts.join(' · ')
}

/** One changed paragraph in the optional change panel. */
function ChangeItem({
  edit,
  opinion,
  actions,
}: {
  readonly edit: PreviewEditSummary
  readonly opinion: ReviewOpinion | undefined
  readonly actions: readonly DeskAction[]
}): JSX.Element {
  const verdict = opinion === undefined ? null : standingVerdict(opinion, actions)
  const whole = verdict?.verdict === 'accepted'
  const part = verdict?.verdict === 'partly_accepted'
  const source = suggestionSource(edit.author)
  const { body, remark } = editTextParts(edit)
  const excerpt = `${changeExcerpt(body)}${remark}`
  return (
    <article className="delivery-export__change-item" data-feedback-id={edit.feedback_id}>
      <div className="delivery-export__change-top">
        <strong>{TEXT.apply.paragraph(edit.paragraph)}</strong>
        {whole ? (
          <ExportChip tone="green" icon="check">
            {TEXT.apply.whole}
          </ExportChip>
        ) : null}
        {part ? <ExportChip tone="amber">{TEXT.apply.part}</ExportChip> : null}
        {source === 'external' ? <ExportChip>{TEXT.review.sourceExternal}</ExportChip> : null}
        {source === 'placeholder' ? <ExportChip>{TEXT.review.sourcePlaceholder}</ExportChip> : null}
      </div>
      <p className="delivery-export__change-excerpt">{excerpt}</p>
      <details className="delivery-export__technical">
        <summary>
          <DeliveryExportIcon name="chevron" />
          {TEXT.apply.expandFullChange}
        </summary>
        <p className="delivery-export__change-full">
          {body}
          {remark === '' ? null : <strong>{remark}</strong>}
        </p>
      </details>
    </article>
  )
}

/** The quality bar and its folded body. */
function QualitySection({
  quality,
  handovers,
  initialOpen,
  defaultOpen,
}: {
  readonly quality: DeliveryExportQualityState
  readonly handovers: readonly ReviewHandover[]
  readonly initialOpen?: boolean | undefined
  readonly defaultOpen: boolean
}): JSX.Element | null {
  const [opened, setOpened] = useState<boolean | null>(initialOpen ?? null)
  const report = quality.kind === 'done' ? quality.report : null
  const summary = useMemo(
    () => (report === null ? null : qualitySummary(report, handovers.length)),
    [handovers.length, report],
  )
  if (quality.kind === 'idle' || quality.kind === 'pending') return null
  if (quality.kind === 'failed') {
    return (
      <section
        className="delivery-export__quality"
        data-tone="red"
        role="region"
        aria-label={TEXT.apply.quality}
      >
        <div className="delivery-export__quality-toggle delivery-export__quality-toggle--static">
          <span className="delivery-export__quality-left">
            <DeliveryExportIcon name="shield" />
            <strong>{TEXT.apply.quality}</strong>
          </span>
        </div>
        <div className="delivery-export__quality-body">
          <p className="delivery-export__quality-alert" role="alert">
            {TEXT.apply.qualityFailed}
            {quality.message}
          </p>
        </div>
      </section>
    )
  }
  if (summary === null) return null
  const failed = summary.failed > 0
  const open = opened ?? (failed && defaultOpen)
  const labels = TEXT.apply.qualityChecks
  const failedChecks = summary.failedChecks
  return (
    <section
      className="delivery-export__quality"
      data-tone={failed ? 'red' : 'green'}
      role="region"
      aria-label={TEXT.apply.quality}
    >
      <button
        type="button"
        className="delivery-export__quality-toggle"
        aria-controls="delivery-export-quality-panel"
        aria-expanded={open}
        onClick={() => {
          setOpened(!open)
        }}
      >
        <span className="delivery-export__quality-left">
          <DeliveryExportIcon name="shield" />
          <strong>{summary.title}</strong>
          <span className="delivery-export__quality-description">{summary.subtitle}</span>
        </span>
        <span className="delivery-export__quality-right">
          <ExportChip tone={failed ? 'red' : 'green'} icon={failed ? 'warning' : 'check'}>
            {summary.chip}
          </ExportChip>
          <span className="delivery-export__caret">
            <DeliveryExportIcon name="chevron" />
          </span>
        </span>
      </button>
      {open ? (
        <div id="delivery-export-quality-panel" className="delivery-export__quality-body">
          {!failed ? (
            <ul className="delivery-export__quality-grid">
              {report?.checks.map((check) => (
                <li
                  className="delivery-export__quality-item"
                  key={check.check}
                  data-check={check.check}
                  data-passed={check.passed}
                >
                  <DeliveryExportIcon name="check" />
                  <span>{labels[check.check as keyof typeof labels] ?? check.check}</span>
                  <ExportChip tone="green">{TEXT.apply.checkPassed}</ExportChip>
                </li>
              ))}
            </ul>
          ) : (
            failedChecks.map((check) => {
              const label = labels[check.check as keyof typeof labels] ?? check.check
              const handoverFailure = check.check === 'edit_delivery' && handovers.length > 0
              if (handoverFailure) {
                return (
                  <article
                    className="delivery-export__failure"
                    key={check.check}
                    data-check={check.check}
                    data-passed={check.passed}
                  >
                    <div className="delivery-export__failure-top">
                      <h3>{label}</h3>
                      <ExportChip tone="red" icon="warning">
                        {TEXT.apply.checkFailed}
                      </ExportChip>
                    </div>
                    <p>
                      {TEXT.apply.failureSummary(
                        handovers.length,
                        failureReasonText(handovers[0]?.reason ?? ''),
                      )}
                    </p>
                    <div className="delivery-export__id-list">
                      {handovers.map((handover, index) => (
                        <code key={`${handover.feedback_id}-${index}`}>{handover.feedback_id}</code>
                      ))}
                    </div>
                    <details className="delivery-export__technical">
                      <summary>
                        <DeliveryExportIcon name="chevron" />
                        {TEXT.apply.qualityTechnical}
                      </summary>
                      <div className="delivery-export__tech-facts">
                        {handovers.map((handover, index) => {
                          const fact = (check.facts ?? []).find(
                            (candidate) => candidate.feedback_id === handover.feedback_id,
                          )
                          const mismatch = expectedActualText(fact?.expected, fact?.actual)
                          return (
                            <div
                              className="delivery-export__tech-row"
                              key={`${handover.feedback_id}-${index}`}
                            >
                              <strong>
                                <code>{handover.feedback_id}</code>
                              </strong>
                              {mismatch === '' ? null : <p>{mismatch}</p>}
                              <p className="delivery-export__service">
                                {handoverDetailText(handover)}
                              </p>
                            </div>
                          )
                        })}
                      </div>
                    </details>
                  </article>
                )
              }
              const facts = check.facts ?? []
              return (
                <article
                  className="delivery-export__failure"
                  key={check.check}
                  data-check={check.check}
                  data-passed={check.passed}
                >
                  <div className="delivery-export__failure-top">
                    <h3>{label}</h3>
                    <ExportChip tone="red" icon="warning">
                      {TEXT.apply.checkFailed}
                    </ExportChip>
                  </div>
                  {facts.map((fact, index) => {
                    const meta = [
                      fact.feedback_id === null || fact.feedback_id === undefined
                        ? null
                        : TEXT.apply.opinion(fact.feedback_id),
                      fact.paragraph === null || fact.paragraph === undefined
                        ? null
                        : TEXT.apply.paragraph(fact.paragraph),
                      expectedActualText(fact.expected, fact.actual),
                    ]
                      .filter((part): part is string => part !== null && part !== '')
                      .join(' · ')
                    return meta === '' ? null : (
                      <div className="delivery-export__fact" key={`${check.check}-${index}`}>
                        <p className="delivery-export__fact-meta">{meta}</p>
                      </div>
                    )
                  })}
                  {facts.length === 0 ? null : (
                    <details className="delivery-export__technical">
                      <summary>
                        <DeliveryExportIcon name="chevron" />
                        {TEXT.apply.qualityTechnical}
                      </summary>
                      <div className="delivery-export__tech-facts">
                        {facts.map((fact, index) => (
                          <div
                            className="delivery-export__tech-row"
                            key={`${check.check}-detail-${index}`}
                          >
                            <p className="delivery-export__service">{fact.detail}</p>
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </article>
              )
            })
          )}
        </div>
      ) : null}
    </section>
  )
}

/** One deliverable card: its cover, its metadata and its export action. */
function FileCard({
  kind,
  deliverable,
  loaded,
  written,
  exported,
  busy,
  theme,
  onExport,
}: {
  readonly kind: DeliverableFileWire['kind']
  readonly deliverable: DeliverableFileWire | undefined
  readonly loaded: boolean
  readonly written: boolean
  readonly exported: boolean
  readonly busy: boolean
  readonly theme: 'dark' | 'light'
  readonly onExport: (deliverable: DeliverableFileWire) => void
}): JSX.Element {
  const known = TEXT.apply.kinds[kind as keyof typeof TEXT.apply.kinds]
  const name = known?.name ?? kind
  const use = deliverableUse(kind, written)
  const format = exportFileFormat(kind)
  const artKind = exportArtKind(kind)
  const filename = deliverable === undefined ? name : deliverableFileName(deliverable)
  return (
    <article
      className="delivery-export__file-card"
      data-kind={artKind}
      data-deliverable-kind={kind}
      aria-label={name}
    >
      <div className="delivery-export__file-cover">
        <div className="delivery-export__file-label">
          <h3>{name}</h3>
          <span className="delivery-export__format" title={filename}>
            {format}
          </span>
        </div>
        <p>{use}</p>
        <div className="delivery-export__file-art">
          <DeliveryExportArt kind={artKind} theme={theme} id={artKind} />
        </div>
      </div>
      <div className="delivery-export__card-actions">
        <div className="delivery-export__file-meta">
          {deliverable === undefined ? (
            <span className="delivery-export__missing">
              {loaded ? TEXT.apply.missing(name) : TEXT.apply.toGenerate}
            </span>
          ) : (
            <>
              <code>{TEXT.apply.bytes(deliverable.size_bytes)}</code>
              {written ? null : (
                <ExportChip tone="amber" icon="lock">
                  {TEXT.apply.zeroChip}
                </ExportChip>
              )}
              <span className="delivery-export__file-status">
                {exported ? (
                  <ExportChip tone="green" icon="check">
                    {TEXT.apply.exported}
                  </ExportChip>
                ) : (
                  <ExportChip icon="clock">{TEXT.apply.toExport}</ExportChip>
                )}
              </span>
            </>
          )}
        </div>
        {deliverable === undefined ? null : (
          <button
            type="button"
            className="delivery-export__button delivery-export__file-download"
            disabled={busy}
            aria-label={`${exported ? TEXT.apply.exportAgain : TEXT.apply.export}${name}`}
            onClick={() => {
              onExport(deliverable)
            }}
          >
            <DeliveryExportIcon name={exported ? 'retry' : 'download'} />
            <span>{exported ? TEXT.apply.exportAgain : TEXT.apply.export}</span>
          </button>
        )}
      </div>
    </article>
  )
}

export function DeliveryExportView({
  written,
  outputVersionId,
  appliedCount,
  paragraphs,
  handovers,
  deliverables,
  deliverablesLoaded,
  changes,
  opinions,
  actions,
  quality,
  byteIdentical,
  markedSha,
  cleanSha,
  sourceNote,
  downloadingKind,
  downloadError,
  onOpenReview,
  onDownload,
  readError = null,
  onRetryRead,
  initialChangesOpen = false,
  initialQualityOpen,
}: DeliveryExportViewProps): JSX.Element {
  const { state: themeState } = useThemeState()
  const theme = themeState.theme
  const [changesOpen, setChangesOpen] = useState(initialChangesOpen)
  const [exported, setExported] = useState<ReadonlySet<string>>(() => new Set())
  const [toast, setToast] = useState<string | null>(null)
  const manualRef = useRef<HTMLElement | null>(null)
  const toastTimer = useRef<number | null>(null)
  const hadReadError = useRef<boolean>(readError !== null)
  const retryPending = useRef<boolean>(false)

  useEffect(() => {
    const hasError = readError !== null
    if (hasError) {
      retryPending.current = false
    } else if (hadReadError.current) {
      retryPending.current = true
    }
    if (retryPending.current && !hasError && quality.kind === 'done') {
      retryPending.current = false
      setToast(TEXT.apply.retryDone)
    }
    hadReadError.current = hasError
  }, [quality.kind, readError])

  useEffect(() => {
    if (toast === null) return undefined
    const timer = window.setTimeout(() => {
      setToast(null)
    }, 4200)
    toastTimer.current = timer
    return () => {
      window.clearTimeout(timer)
      toastTimer.current = null
    }
  }, [toast])

  const notify = useCallback((message: string): void => {
    setToast(message)
  }, [])

  const exportOne = useCallback(
    (deliverable: DeliverableFileWire): void => {
      onDownload(deliverable)
      setExported((held) => {
        const next = new Set(held)
        next.add(deliverable.kind)
        return next
      })
      notify(TEXT.apply.exportedToast(deliverableName(deliverable.kind)))
    },
    [notify, onDownload],
  )

  const exportAll = useCallback((): void => {
    if (deliverables.length === 0) return
    for (const deliverable of deliverables) {
      onDownload(deliverable)
    }
    setExported((held) => {
      const next = new Set(held)
      for (const deliverable of deliverables) {
        next.add(deliverable.kind)
      }
      return next
    })
    notify(TEXT.apply.exportAllToast)
  }, [deliverables, notify, onDownload])

  const showManual = useCallback((): void => {
    const target = manualRef.current
    if (target === null) return
    target.focus({ preventScroll: true })
    if (typeof target.scrollIntoView === 'function') {
      const reduced =
        typeof window.matchMedia === 'function' &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches
      target.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' })
    }
  }, [])

  const changeCount = changes.length
  const changeItems = changes.map((edit) => ({
    edit,
    opinion: opinions.find((candidate) => candidate.feedback_id === edit.feedback_id),
  }))
  const title = written ? TEXT.apply.heroAppliedTitle : TEXT.apply.heroZeroTitle
  const heroMeta = written ? (
    <>
      <span>{TEXT.apply.changedParagraphs(appliedCount, paragraphs)}</span>
      <span>·</span>
      <span>
        {TEXT.apply.outputLabel}{' '}
        <code data-output-version={outputVersionId ?? undefined}>{outputVersionId ?? ''}</code>
      </span>
      <span>·</span>
      <span>{TEXT.apply.writtenCount(appliedCount)}</span>
    </>
  ) : (
    <>
      <span>
        {TEXT.apply.outputLabel}{' '}
        <code data-output-version={outputVersionId ?? undefined}>{outputVersionId ?? ''}</code>
      </span>
      <span>·</span>
      <span>
        {TEXT.apply.manualCount(handovers.length)} · {TEXT.apply.originalKept}
      </span>
    </>
  )

  return (
    <section className="delivery-export" aria-labelledby="delivery-export-title">
      <header className="delivery-export__heading">
        <p className="delivery-export__eyebrow">{TEXT.apply.eyebrow}</p>
        <h1 className="delivery-export__title" id="delivery-export-title">
          {TEXT.apply.exportTitle}
        </h1>
        <p className="delivery-export__lead">
          {written ? TEXT.apply.exportLeadApplied : TEXT.apply.exportLeadOriginal}
        </p>
      </header>

      {readError !== null ? (
        <section className="delivery-export__error" role="alert">
          <DeliveryExportIcon name="warning" />
          <div>
            <h2>{TEXT.apply.exportReadFailedTitle}</h2>
            <p>{TEXT.apply.exportReadFailedBody}</p>
          </div>
          <button
            type="button"
            className="delivery-export__button delivery-export__button--primary"
            onClick={() => {
              onRetryRead?.()
            }}
          >
            <DeliveryExportIcon name="retry" />
            <span>{TEXT.apply.retry}</span>
          </button>
        </section>
      ) : (
        <>
          {downloadError === null ? null : (
            <p className="delivery-export__alert" role="alert">
              {TEXT.apply.exportDecodeFailed}
              {downloadError}
            </p>
          )}

          <section
            className={cx('delivery-export__hero', !written && 'delivery-export__hero--amber')}
            aria-labelledby="delivery-export-result-title"
          >
            <div className="delivery-export__hero-art">
              <DeliveryExportArt kind={written ? 'success' : 'preserved'} theme={theme} id="hero" />
            </div>
            <div className="delivery-export__hero-copy">
              <div className="delivery-export__hero-flags">
                <ExportChip tone={written ? 'green' : 'amber'} icon={written ? 'check' : 'lock'}>
                  {written ? TEXT.apply.applied : TEXT.apply.zeroChip}
                </ExportChip>
                <span>
                  {written
                    ? TEXT.apply.resultWrittenMeta
                    : TEXT.apply.resultZeroMeta(handovers.length)}
                </span>
              </div>
              <h2 id="delivery-export-result-title">{title}</h2>
              <p>
                {written ? TEXT.apply.heroAppliedBody : TEXT.apply.heroZeroBody(handovers.length)}
              </p>
              <div className="delivery-export__hero-meta">{heroMeta}</div>
            </div>
            <div className="delivery-export__hero-actions">
              {written ? (
                <>
                  <button
                    type="button"
                    className="delivery-export__button delivery-export__button--primary"
                    onClick={exportAll}
                  >
                    <DeliveryExportIcon name="download" />
                    <span>{TEXT.apply.exportAll}</span>
                  </button>
                  {changeCount > 0 ? (
                    <button
                      type="button"
                      className="delivery-export__button delivery-export__button--subtle"
                      aria-controls="delivery-export-changes"
                      aria-expanded={changesOpen}
                      onClick={() => {
                        setChangesOpen((open) => !open)
                      }}
                    >
                      <span
                        className={cx(
                          'delivery-export__caret',
                          changesOpen && 'delivery-export__caret--open',
                        )}
                      >
                        <DeliveryExportIcon name="chevron" />
                      </span>
                      <span>
                        {changesOpen ? TEXT.apply.hideChanges : TEXT.apply.viewChanges(changeCount)}
                      </span>
                    </button>
                  ) : null}
                </>
              ) : (
                <>
                  <button
                    type="button"
                    className="delivery-export__button delivery-export__button--primary"
                    onClick={onOpenReview}
                  >
                    <DeliveryExportIcon name="left" />
                    <span>{TEXT.apply.backToReview}</span>
                  </button>
                  {handovers.length > 0 ? (
                    <button
                      type="button"
                      className="delivery-export__button delivery-export__button--subtle"
                      onClick={showManual}
                    >
                      <DeliveryExportIcon name="arrow" />
                      <span>{TEXT.apply.viewManual(handovers.length)}</span>
                    </button>
                  ) : null}
                </>
              )}
            </div>
          </section>

          {written && changesOpen ? (
            <section
              className="delivery-export__changes"
              id="delivery-export-changes"
              aria-label={TEXT.apply.changesLabel}
            >
              {changeItems.map(({ edit, opinion }) => (
                <ChangeItem
                  key={edit.feedback_id}
                  edit={edit}
                  opinion={opinion}
                  actions={actions}
                />
              ))}
            </section>
          ) : null}

          <QualitySection
            quality={quality}
            handovers={handovers}
            initialOpen={initialQualityOpen}
            defaultOpen={written}
          />

          <section className="delivery-export__section" aria-label={TEXT.apply.deliverables}>
            <div className="delivery-export__section-head">
              <div className="delivery-export__section-title">
                <span className="delivery-export__section-icon">
                  <DeliveryExportIcon name="download" />
                </span>
                <div>
                  <h2>{TEXT.apply.deliverablesTitle}</h2>
                  <p>
                    {written
                      ? TEXT.apply.deliverablesSubApplied
                      : TEXT.apply.deliverablesSubOriginal}
                  </p>
                </div>
              </div>
              <div className="delivery-export__section-actions">
                {written ? (
                  <ExportChip icon="stack">{TEXT.apply.fileCountChip}</ExportChip>
                ) : (
                  <ExportChip tone="amber" icon="lock">
                    {TEXT.apply.zeroChip}
                  </ExportChip>
                )}
                <button
                  type="button"
                  className={cx(
                    'delivery-export__button',
                    written
                      ? 'delivery-export__button--subtle'
                      : 'delivery-export__button--primary',
                  )}
                  onClick={exportAll}
                >
                  <DeliveryExportIcon name="download" />
                  <span>{TEXT.apply.exportAll}</span>
                </button>
              </div>
            </div>
            <div className="delivery-export__file-grid">
              {EXPORT_KINDS.map((kind) => {
                const deliverable = deliverables.find((file) => file.kind === kind)
                return (
                  <FileCard
                    key={kind}
                    kind={kind}
                    deliverable={deliverable}
                    loaded={deliverablesLoaded}
                    written={written}
                    exported={exported.has(kind)}
                    busy={downloadingKind === kind}
                    theme={theme}
                    onExport={exportOne}
                  />
                )
              })}
            </div>
            {!written && byteIdentical ? (
              <p className="delivery-export__footnote">
                <span>{TEXT.apply.byteIdentical}</span>{' '}
                {markedSha === null ? null : <code>{markedSha.slice(0, 12)}</code>}
                {markedSha !== null && cleanSha !== null ? ' · ' : null}
                {cleanSha === null ? null : <code>{cleanSha.slice(0, 12)}</code>}
              </p>
            ) : null}
          </section>

          {!written && handovers.length > 0 ? (
            <section
              className="delivery-export__section"
              id="delivery-export-manual"
              ref={manualRef}
              tabIndex={-1}
              aria-label={TEXT.apply.manualTitle(handovers.length)}
            >
              <div className="delivery-export__section-head">
                <div className="delivery-export__section-title">
                  <span className="delivery-export__section-icon delivery-export__section-icon--amber">
                    <DeliveryExportIcon name="warning" />
                  </span>
                  <div>
                    <h2>{TEXT.apply.manualTitle(handovers.length)}</h2>
                    <p>{TEXT.apply.manualSub}</p>
                  </div>
                </div>
                <div className="delivery-export__section-actions">
                  <ExportChip tone="amber" icon="lock">
                    {TEXT.apply.zeroCountChip}
                  </ExportChip>
                </div>
              </div>
              <div className="delivery-export__manual-grid">
                {handovers.map((handover, index) => {
                  const qualityReport = quality.kind === 'done' ? quality.report : null
                  const deliveryCheck = qualityReport?.checks.find(
                    (check) => check.check === 'edit_delivery',
                  )
                  const fact = (deliveryCheck?.facts ?? []).find(
                    (candidate) => candidate.feedback_id === handover.feedback_id,
                  )
                  const mismatch = expectedActualText(fact?.expected, fact?.actual)
                  return (
                    <article
                      className="delivery-export__manual-card"
                      key={`${handover.feedback_id}-${index}`}
                    >
                      <header className="delivery-export__manual-header">
                        <span className="delivery-export__number">{index + 1}</span>
                        <h3>{TEXT.apply.opinion(handover.feedback_id)}</h3>
                        <ExportChip tone="amber" icon="warning">
                          {TEXT.apply.manualChip}
                        </ExportChip>
                      </header>
                      <p>{handoverReasonText(handover.reason)}</p>
                      <details className="delivery-export__technical">
                        <summary>
                          <DeliveryExportIcon name="chevron" />
                          {TEXT.apply.handoverTechnical}
                        </summary>
                        <div className="delivery-export__tech-facts">
                          <div className="delivery-export__tech-row">
                            <p>
                              {TEXT.apply.reasonCode}
                              <code>{handover.reason}</code>
                            </p>
                            {mismatch === '' ? null : <p>{mismatch}</p>}
                            <p className="delivery-export__service">
                              {handoverDetailText(handover)}
                            </p>
                          </div>
                        </div>
                      </details>
                    </article>
                  )
                })}
              </div>
            </section>
          ) : null}

          <p className="delivery-export__source" role="note" data-tone={sourceNote.tone}>
            {sourceNote.text}
          </p>
        </>
      )}

      {toast === null ? null : (
        <div className="delivery-export__toast" role="status" aria-live="polite">
          <DeliveryExportIcon name="check" />
          <span>{toast}</span>
          <button
            type="button"
            className="delivery-export__icon-button"
            aria-label={TEXT.apply.closeToast}
            onClick={() => {
              setToast(null)
            }}
          >
            <DeliveryExportIcon name="close" />
          </button>
        </div>
      )}
    </section>
  )
}

/**
 * 应用并导出 — the apply screen.
 *
 * **The one subject is what this round will produce, and what it produced.**
 * The heading carries one sentence about what applying would do, and the
 * one action; under it are the changes that would be written and the four
 * deliverables. The whole page fits the work area at the window's first
 * size, before the apply and after it.
 *
 * **The preview comes first, and the apply waits for it.** Before anything is
 * written, the screen measures the round — how many suggestions stand
 * approved, which paragraphs they touch, what each change says, and the
 * digests the committed apply will publish — and the apply button stands
 * down until that measure has landed. The order is the plan's own
 * (execution plan §3.2, read 2026-11-25: the preview must show the number
 * of changes, the paragraphs they affect and a summary of the output before
 * anything is modified), not a layout preference: a round committed before
 * its preview would be a round the operator never saw coming.
 *
 * **A refusal is drawn as a refusal, and a fixture is labelled.** The
 * preview has three honest outcomes — the service measured the round, the
 * service refused to measure it, or the service was not there at all — and
 * the third is the only one that leaves the sample fixture standing.
 *
 * **The round is the service's.** The addresses the apply needs are the
 * ones the frame read from `GET /review/rounds`, so the pilot paper's round
 * is the one this screen measures.
 */

import { useCallback, useEffect, useMemo, useState } from 'react'
import type { JSX } from 'react'

import type {
  DeliverableFileWire,
  DeliverablesExportWire,
  PreviewEditSummary,
  ReviewPreview,
  RoundQualityReport,
} from '../api/generated'
import { describeError } from '../api/client'
import type { ApiError } from '../api/client'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'
import type { ReviewRound } from '../app/useReviewRound'
import {
  applyReview,
  cancelApplyReview,
  DELIVERABLE_KINDS,
  downloadDeliverable,
  readDeliverables,
  readPreview,
  readQuality,
} from './deliveryCenterClient'
import type { ApplyRound } from './deliveryCenterClient'
import { fixturePreview } from './deliveryFixture'
import { FIXTURE_APPLY_ROUND } from './deliveryRound'
import type { ReviewOpinion } from './reviewContract'
import { rewriteDiff, standingVerdict, suggestionSource } from './reviewDeskModel'
import type { DeskAction } from './reviewDeskModel'

/** What one round's commit did, as the screen's own record of it. */
interface ApplyOutcome {
  /** The version the apply published. */
  readonly outputVersionId: string
  /** The dossier that binds the round's four deliverables. */
  readonly dossierArtifactId: string
  /** How many suggestions the apply carried. */
  readonly appliedCount: number
}

/**
 * What the preview read, as the screen draws it.
 *
 * **The refusal is a state of its own, not a missing answer.** The preview
 * has three honest outcomes — the service measured the round, the service
 * refused to measure it, or the service was not there at all — and the third
 * is the only one that leaves the sample fixture standing. Keeping them
 * apart here is what lets the refusal be drawn as a refusal, and the counts
 * be drawn only when the service really counted.
 */
type PreviewState =
  /** The service measured the round, or the sample stands in for it. */
  | {
      readonly kind: 'measured'
      readonly preview: ReviewPreview
      /** Whether the service measured it, rather than the sample standing in. */
      readonly fromService: boolean
    }
  /** The service refused to measure the round, and said why. */
  | { readonly kind: 'refused'; readonly refusal: ApiError }

/** What one check's verdict is, as the panel draws it. */
function QualityCheckRow({
  check,
}: {
  readonly check: RoundQualityReport['checks'][number]
}): JSX.Element {
  return (
    <li
      className={cx('delivery__quality-check', !check.passed && 'delivery__quality-check--failed')}
      data-check={check.check}
      data-passed={check.passed}
    >
      <span className="delivery__quality-check-name">{check.check}</span>
      <span className="delivery__quality-check-verdict">
        {check.passed ? TEXT.apply.checkPassed : TEXT.apply.checkFailed}
      </span>
      {(check.facts ?? []).length > 0 ? (
        <ul className="delivery__quality-facts">
          {(check.facts ?? []).map((fact, index) => (
            <li className="delivery__quality-fact" key={`${fact.check}-${index}`}>
              <span className="delivery__quality-fact-detail">{fact.detail}</span>
              <span className="delivery__quality-fact-meta">
                {fact.feedback_id !== null && fact.feedback_id !== undefined
                  ? TEXT.apply.opinion(fact.feedback_id)
                  : null}
                {fact.paragraph !== null && fact.paragraph !== undefined
                  ? ` · ${TEXT.apply.paragraph(fact.paragraph)}`
                  : null}
                {fact.expected !== null && fact.expected !== undefined
                  ? ` · ${TEXT.apply.expected(fact.expected)}`
                  : null}
                {fact.actual !== null && fact.actual !== undefined
                  ? ` · ${TEXT.apply.actual(fact.actual)}`
                  : null}
              </span>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  )
}

/**
 * The round's six quality checks, drawn as the manifest names them.
 *
 * **The report is the service's own measure, and it is not faked.** A
 * refusal or a failure is drawn as a failed read: the deliverables a binding
 * produced are one answer, and the checks' verdicts over the manifest that
 * binds them are another. A fallback here would draw six green checks the
 * service never ran, and a green report that nobody ran is a lie with a
 * signature.
 */
function QualityPanel({
  state,
}: {
  readonly state:
    | { readonly kind: 'pending' }
    | { readonly kind: 'done'; readonly report: RoundQualityReport }
    | { readonly kind: 'failed'; readonly message: string }
}): JSX.Element {
  return (
    <section className="apply-screen__card" role="region" aria-label={TEXT.apply.quality}>
      <header className="apply-screen__card-head">
        <h2 className="apply-screen__card-title">{TEXT.apply.quality}</h2>
      </header>
      {state.kind === 'pending' ? (
        <p className="apply-screen__status" role="status">
          {TEXT.apply.qualityPending}
        </p>
      ) : state.kind === 'failed' ? (
        <p className="apply-screen__refusal" role="alert">
          {TEXT.apply.qualityFailed}
          {state.message}
        </p>
      ) : (
        <>
          <p className="apply-screen__status">{TEXT.apply.qualityNote}</p>
          <ul className="delivery__quality-checks">
            {state.report.checks.map((check) => (
              <QualityCheckRow key={check.check} check={check} />
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

/**
 * What the screen says about the service's refusal.
 *
 * **The code is drawn beside the message, because the code is what a reader
 * branches on.** The service's refusal carries two fields — a
 * machine-readable reason and a message for a person — and the workbench
 * draws both everywhere else it draws a refusal. The apply banner was the
 * one place that kept only the message, so a reader who had to tell
 * "nothing stands for this round" from "the round was cancelled" could not
 * do it from the banner.
 *
 * **The shape is the tree's: `reason — message`.** Not a new vocabulary for
 * one surface, but the spelling the other refusals already use.
 */
function refusalText(refusal: ApiError): string {
  return refusal.reason === null ? refusal.message : `${refusal.reason} — ${refusal.message}`
}

/** What one deliverable is called, and what it is for. */
function deliverableKind(kind: string): { readonly name: string; readonly use: string } {
  const known = TEXT.apply.kinds[kind as keyof typeof TEXT.apply.kinds]
  return known ?? { name: kind, use: '' }
}

/** One deliverable's row: what it is, what it is for, its state and its export. */
function DeliverableRow({
  deliverable,
  outputVersionId,
  onDownload,
  busy,
}: {
  readonly deliverable: DeliverableFileWire
  readonly outputVersionId: string
  readonly onDownload: (deliverable: DeliverableFileWire) => void
  readonly busy: boolean
}): JSX.Element {
  const [saved, setSaved] = useState(false)
  const kind = deliverableKind(deliverable.kind)
  return (
    <li className="apply-screen__deliverable" data-deliverable-kind={deliverable.kind}>
      <span className="apply-screen__deliverable-name">{kind.name}</span>
      <span className="apply-screen__deliverable-use">{kind.use}</span>
      <span className="apply-screen__deliverable-meta">
        <code>{deliverable.relative_path}</code> · {TEXT.apply.bytes(deliverable.size_bytes)} ·
        sha256 {deliverable.sha256.slice(0, 12)}… · <code>{outputVersionId}</code>
      </span>
      {/* An export leaves a state, not a flash: the row keeps 已导出 and the
          button becomes 再次导出. */}
      <span
        className={cx(
          'apply-screen__deliverable-state',
          saved && 'apply-screen__deliverable-state--exported',
        )}
      >
        {saved ? TEXT.apply.exported : TEXT.apply.toExport}
      </span>
      <button
        type="button"
        className="button"
        disabled={busy}
        onClick={() => {
          onDownload(deliverable)
          setSaved(true)
        }}
      >
        {busy ? '…' : saved ? TEXT.apply.exportAgain : TEXT.apply.export}
      </button>
    </li>
  )
}

/**
 * The note that says whose answer the screen is drawing.
 *
 * **A refusal is its own case, not a fixture.** The note's job is to tell a
 * reader whether the numbers on the screen are the workspace's or the
 * sample's. When the service *refused*, the screen is drawing neither — it
 * is drawing the service's refusal — and saying "Fixture data" there would
 * be a note that answers a question nobody asked and hides the one that
 * was. So the refusal is named, and the sample is named only for the
 * panels the service has not answered.
 */
function DataSourceNote({
  previewFromService,
  deliverablesFromService,
  previewRefused,
  round,
  roundFromService,
}: {
  readonly previewFromService: boolean
  readonly deliverablesFromService: boolean
  readonly previewRefused: boolean
  readonly round: ApplyRound
  readonly roundFromService: boolean
}): JSX.Element {
  if (previewRefused) {
    return (
      <p className="panel__note delivery__fixture-note" role="note">
        The service refused the preview for the round{' '}
        <code>
          {round.projectId} / {round.inputVersionId}
        </code>
        , so this centre draws no measurement for it. The panels the service did not answer are
        drawn from the sample fixture (
        <code>
          {FIXTURE_APPLY_ROUND.projectId} / {FIXTURE_APPLY_ROUND.inputVersionId}
        </code>
        ), and exports clicked there save fixture bytes.
      </p>
    )
  }
  if (previewFromService && deliverablesFromService) {
    return (
      <p className="panel__note delivery__fixture-note" role="note">
        Live data — read from the service&rsquo;s <code>/review</code> routes for the round{' '}
        <code>
          {round.projectId} / {round.inputVersionId}
        </code>
        .
      </p>
    )
  }
  if (roundFromService) {
    return (
      <p className="panel__note delivery__fixture-note" role="note">
        Fixture data — the service named the round{' '}
        <code>
          {round.projectId} / {round.inputVersionId}
        </code>
        , and this centre draws the sample fixture (
        <code>
          {FIXTURE_APPLY_ROUND.projectId} / {FIXTURE_APPLY_ROUND.inputVersionId}
        </code>
        ) for the panels the service has not answered. Exports clicked here save fixture bytes.
      </p>
    )
  }
  return (
    <p className="panel__note delivery__fixture-note" role="note">
      Fixture data — the service&rsquo;s <code>/review</code> routes did not answer, so this centre
      is drawn from <code>src/views/deliveryFixture.ts</code> for the sample round{' '}
      <code>
        {round.projectId} / {round.inputVersionId}
      </code>
      . Exports clicked here save fixture bytes.
    </p>
  )
}

/** One change the apply would write, marked the way the review screen marks a rewrite. */
function ChangeRow({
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
  return (
    <li className="apply-screen__change" data-feedback-id={edit.feedback_id}>
      <span className="apply-screen__change-place">{TEXT.apply.paragraph(edit.paragraph)}</span>
      {whole || part ? (
        <span
          className={cx(
            'apply-screen__change-part',
            whole ? 'apply-screen__change-part--whole' : 'apply-screen__change-part--part',
          )}
        >
          {whole ? TEXT.apply.whole : TEXT.apply.part}
        </span>
      ) : null}
      {source !== 'unknown' ? (
        <span
          className={cx(
            'apply-screen__source',
            source === 'external'
              ? 'apply-screen__source--external'
              : 'apply-screen__source--placeholder',
          )}
        >
          {source === 'external' ? TEXT.review.sourceExternal : TEXT.review.sourcePlaceholder}
        </span>
      ) : null}
      {/* An addition has no old text and a deletion has no new text; both are
          read from the wire, so each is marked as what it is. */}
      <p className="apply-screen__change-text">
        {rewriteDiff(edit.old_text, edit.new_text).map((run, position) =>
          run.kind === 'removed' ? (
            <del key={position} className="apply-screen__removed">
              {run.text}
            </del>
          ) : run.kind === 'added' ? (
            <ins key={position} className="apply-screen__added">
              {run.text}
            </ins>
          ) : (
            <span key={position}>{run.text}</span>
          ),
        )}
      </p>
    </li>
  )
}

/** What the screen is showing, and what it can do. */
export interface DeliveryCenterViewProps {
  /** The round the frame read: its address, its opinions and this page's record of their verdicts. */
  readonly round: ReviewRound
  /** Open the review screen, where the rest of the opinions are handled. */
  readonly onOpenReview: () => void
}

export function DeliveryCenterView({
  round: reviewRound,
  onOpenReview,
}: DeliveryCenterViewProps): JSX.Element {
  const [preview, setPreview] = useState<PreviewState>({
    kind: 'measured',
    preview: fixturePreview,
    fromService: false,
  })
  const [export_, setExport] = useState<DeliverablesExportWire | null>(null)
  const [exportFromService, setExportFromService] = useState<boolean | null>(null)
  const [previewLoading, setPreviewLoading] = useState(true)
  const [applying, setApplying] = useState(false)
  const [cancelPending, setCancelPending] = useState(false)
  const [cancelAsked, setCancelAsked] = useState(false)
  const [cancelledRound, setCancelledRound] = useState(false)
  const [cancelNotice, setCancelNotice] = useState<string | null>(null)
  const [downloadingKind, setDownloadingKind] = useState<string | null>(null)
  const [refusal, setRefusal] = useState<ApiError | null>(null)
  const [outcome, setOutcome] = useState<ApplyOutcome | null>(null)
  const [quality, setQuality] = useState<
    | { readonly kind: 'idle' }
    | { readonly kind: 'pending' }
    | { readonly kind: 'done'; readonly report: RoundQualityReport }
    | { readonly kind: 'failed'; readonly message: string }
  >({ kind: 'idle' })
  const [changesOpen, setChangesOpen] = useState(false)

  // The addresses the apply needs are the round's own, and the sample
  // binding's remaining arguments travel with them: a round names which
  // paper and which revision of it, not what the output file shall be
  // called nor how long the consent window shall run.
  const projectId = reviewRound.round.projectId
  const inputVersionId = reviewRound.round.versionId
  const round = useMemo<ApplyRound>(
    () => ({ ...FIXTURE_APPLY_ROUND, projectId, inputVersionId }),
    [projectId, inputVersionId],
  )

  // The preview is read before anything can be committed: the apply button
  // stands down until this measure has landed. A committed round is re-read
  // through its own dossier, so the four files the screen draws next are the
  // four files that round bound — and the preview is asked again, the same
  // rule the desk's verdicts follow: the service's answer is the record.
  const readRound = useCallback(
    (dossierArtifactId: string | null): void => {
      setPreviewLoading(true)
      setRefusal(null)
      void readPreview(round)
        .then((read) => {
          setPreview({ kind: 'measured', preview: read.data, fromService: read.fromService })
        })
        .catch((error: unknown) => {
          // **The preview's refusal is the service's answer, and it is drawn
          // in the preview's own place rather than under the fixture.** The
          // preview used to fall back to the sample whatever the service
          // said, so the screen drew the sample's counts beside a note
          // saying the service had not answered — where the truth was that
          // the service answered and declined. The service's own preview
          // refuses a round nobody reviewed, so this is the answer it gives;
          // the reason code is drawn with the message, like every other
          // refusal the workbench draws.
          setPreview({ kind: 'refused', refusal: describeError(error) })
        })
        .finally(() => {
          setPreviewLoading(false)
        })
      if (dossierArtifactId !== null) {
        void readDeliverables(round.projectId, dossierArtifactId)
          .then((read) => {
            setExport(read.data)
            setExportFromService(read.fromService)
          })
          .catch((error: unknown) => {
            setRefusal(describeError(error))
          })
        // The round's manifest is the authority the six checks read. The
        // quality report is asked by the same dossier the deliverables are —
        // the apply's own answer names it — so the checks measure the round
        // that was committed, and not whichever dossier is latest. Its states
        // are its own: a report that fails to land does not unwrite the four
        // deliverables drawn beside it.
        setQuality({ kind: 'pending' })
        void readQuality(round.projectId, dossierArtifactId)
          .then((report) => {
            setQuality({ kind: 'done', report })
          })
          .catch((error: unknown) => {
            // The refusal's code is drawn beside its message: a panel that
            // said only "refused" would be saying less than the service said.
            const described = describeError(error)
            setQuality({
              kind: 'failed',
              message:
                described.reason === null
                  ? described.message
                  : `${described.reason} — ${described.message}`,
            })
          })
      }
    },
    [round],
  )

  useEffect(() => {
    // **Nothing is asked of the service before the round is known.** The
    // frame's round read has not landed on the first render, and the address
    // that stands in until it does is the sample's; a preview asked for
    // against the sample's address would be a request about a round this
    // workspace may not hold.
    if (!reviewRound.landed) {
      return
    }
    // The read itself is async: the states it sets land in the promise's
    // callbacks, not in the effect body, so the first render commits before
    // any state moves.
    void Promise.resolve().then(() => {
      readRound(null)
    })
  }, [readRound, reviewRound.landed])

  /** Commit the round, and take the service's binding back as the answer. */
  const onApply = useCallback((): void => {
    setApplying(true)
    setRefusal(null)
    setCancelledRound(false)
    setCancelAsked(false)
    setCancelNotice(null)
    void applyReview(round)
      .then((result) => {
        const next: ApplyOutcome = {
          outputVersionId: result.output_version_id,
          dossierArtifactId: result.dossier_artifact_id,
          appliedCount: result.applied.length,
        }
        setOutcome(next)
        setExportFromService(null)
        readRound(next.dossierArtifactId)
      })
      .catch((error: unknown) => {
        // **A cancelled round is a state, not a failure.** The service's
        // `apply_cancelled` refusal is the round stopping where the operator
        // asked it to — nothing further published, unspent approvals still
        // granted — so the screen says that in its own voice instead of
        // filing it under "the service refused that".
        const described = describeError(error)
        if (described.reason === 'apply_cancelled') {
          setCancelledRound(true)
          setRefusal(null)
        } else {
          // **The reason code is drawn with the message.** The service's
          // refusal carries two fields, and the banner used to keep only the
          // one a person reads — so a reader who had to tell "nothing stands
          // for this round" from any other refusal could not, from here.
          setRefusal(described)
        }
      })
      .finally(() => {
        setApplying(false)
        setCancelPending(false)
        // The round is over — applied, cancelled or refused — so the notice
        // about a stop that is on its way is stale, and the outcome the
        // round answered with is what the screen shows instead.
        setCancelNotice(null)
      })
  }, [readRound, round])

  /** Ask the running round to stop at its next publication checkpoint. */
  const onCancelApply = useCallback((): void => {
    setCancelPending(true)
    void cancelApplyReview(round.projectId, 'cancelled from the delivery centre')
      .then((answer) => {
        // The service has planted the flag where the round reads it; the
        // round stops at its next checkpoint, which the apply call's own
        // answer reports. Saying so is the difference between "the button
        // did nothing" and "the stop is on its way". The asked state stays:
        // one cancellation per round is what the operator means, and a
        // second press would be asking the same round twice.
        setCancelAsked(true)
        setCancelNotice(TEXT.apply.cancelAccepted(answer.accepted))
      })
      .catch((error: unknown) => {
        // The service refused the cancellation — no apply round is running,
        // or the project is not there. The refusal is the answer, and the
        // round's own state is unchanged; the operator may ask again.
        const described = describeError(error)
        setCancelNotice(null)
        setCancelAsked(false)
        setRefusal(described)
      })
      .finally(() => {
        setCancelPending(false)
      })
  }, [round])

  const onDownload = useCallback((deliverable: DeliverableFileWire): void => {
    setDownloadingKind(deliverable.kind)
    try {
      downloadDeliverable(deliverable)
    } catch (error: unknown) {
      // **A decode failure is the browser's, not the service's.** There is no
      // reason code to draw — the service answered with bytes and this side
      // could not read them — so the banner carries the message alone.
      setRefusal({
        reason: null,
        message: `无法解码 ${deliverable.relative_path}：${
          error instanceof Error ? error.message : String(error)
        }`,
      })
    } finally {
      setDownloadingKind(null)
    }
  }, [])

  const applied = outcome !== null
  const measured = preview.kind === 'measured' ? preview.preview : null
  const left = measured === null ? '' : TEXT.apply.left(measured.pending, measured.rejected)
  const sentence = applying
    ? TEXT.apply.applying
    : outcome !== null
      ? `已写入 ${outcome.appliedCount} 处修改，输出版本 ${outcome.outputVersionId}。${left}`
      : preview.kind === 'refused'
        ? `${TEXT.apply.previewRefused}${refusalText(preview.refusal)}`
        : previewLoading || measured === null
          ? TEXT.apply.measuring
          : `${TEXT.apply.willWrite(measured.applied, measured.affected_paragraphs.length)}${left}`

  return (
    <section className="apply-screen" aria-label={TEXT.apply.label}>
      <header className="apply-screen__head">
        <div className="apply-screen__heading">
          <h1 className="apply-screen__title">{TEXT.apply.label}</h1>
          <p className="apply-screen__sentence" role="status">
            {sentence}
          </p>
        </div>
        <div className="apply-screen__action">
          {applying ? (
            <>
              <span
                className="apply-screen__progress"
                role="progressbar"
                aria-label={TEXT.apply.applying}
              />
              <button
                type="button"
                className="button"
                disabled={cancelPending || cancelAsked}
                onClick={onCancelApply}
              >
                {TEXT.apply.cancel}
              </button>
            </>
          ) : applied ? (
            <>
              <button type="button" className="apply-screen__primary" disabled>
                {TEXT.apply.applied}
              </button>
              <code className="apply-screen__version" data-output-version={outcome.outputVersionId}>
                {outcome.outputVersionId}
              </code>
            </>
          ) : (
            <button
              type="button"
              className="apply-screen__primary"
              disabled={previewLoading || measured === null}
              onClick={onApply}
            >
              {TEXT.apply.apply}
            </button>
          )}
        </div>
      </header>

      {refusal !== null ? (
        <p className="apply-screen__refusal" role="alert">
          {TEXT.apply.refused}
          {refusalText(refusal)}
        </p>
      ) : null}
      {cancelledRound ? (
        <p className="apply-screen__cancelled" role="status" data-cancelled="true">
          {TEXT.apply.cancelled}
        </p>
      ) : null}
      {cancelNotice !== null ? (
        <p className="apply-screen__notice" role="status">
          {cancelNotice}
        </p>
      ) : null}

      {preview.kind === 'refused' ? (
        <section
          className="apply-screen__card apply-screen__card--refused"
          role="region"
          aria-label={TEXT.apply.preview}
          data-refused="true"
        >
          <p className="apply-screen__refusal" role="alert">
            {TEXT.apply.previewRefused}
            {refusalText(preview.refusal)}
          </p>
        </section>
      ) : (
        <section
          className="apply-screen__card"
          role="region"
          aria-label={applied ? TEXT.apply.written : TEXT.apply.preview}
          data-applied={preview.preview.applied}
          data-pending={preview.preview.pending}
          data-rejected={preview.preview.rejected}
        >
          <header className="apply-screen__card-head">
            <h2 className="apply-screen__card-title">
              {applied ? TEXT.apply.written : TEXT.apply.preview}
            </h2>
            {applied ? (
              <button
                type="button"
                className="apply-screen__link"
                aria-expanded={changesOpen}
                onClick={() => {
                  setChangesOpen((open) => !open)
                }}
              >
                {changesOpen ? TEXT.apply.hideChanges : TEXT.apply.showChanges}
              </button>
            ) : null}
          </header>
          {/* After the apply the reader's next act is exporting, so the list
              folds into its own head and stays one click away. */}
          {applied && !changesOpen ? null : preview.preview.edits.length === 0 ? (
            <p className="apply-screen__status">{TEXT.apply.noChanges}</p>
          ) : (
            <ul className="apply-screen__changes">
              {preview.preview.edits.map((edit) => (
                <ChangeRow
                  key={edit.feedback_id}
                  edit={edit}
                  opinion={reviewRound.opinions.opinions.find(
                    (opinion) => opinion.feedback_id === edit.feedback_id,
                  )}
                  actions={reviewRound.actions}
                />
              ))}
            </ul>
          )}
          {applied && !changesOpen ? null : (
            <>
              {!applied && (preview.preview.pending > 0 || preview.preview.rejected > 0) ? (
                <button type="button" className="apply-screen__link" onClick={onOpenReview}>
                  {TEXT.apply.backToReview}
                </button>
              ) : null}
              <p className="apply-screen__digests">
                <code>{preview.preview.marked_sha256.slice(0, 12)}…</code> ·{' '}
                <code>{preview.preview.clean_sha256.slice(0, 12)}…</code>
              </p>
            </>
          )}
        </section>
      )}

      <section className="apply-screen__card" role="region" aria-label={TEXT.apply.deliverables}>
        <header className="apply-screen__card-head">
          <h2 className="apply-screen__card-title">{TEXT.apply.deliverables}</h2>
        </header>
        {export_ === null ? (
          <>
            <p className="apply-screen__status">{TEXT.apply.willProduce}</p>
            <ul className="apply-screen__kinds">
              {DELIVERABLE_KINDS.map((kind) => (
                <li key={kind}>
                  <span className="apply-screen__deliverable-name">
                    {deliverableKind(kind).name}
                  </span>
                  <span className="apply-screen__deliverable-use">{deliverableKind(kind).use}</span>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <ul className="apply-screen__deliverables">
            {DELIVERABLE_KINDS.map((kind) => {
              const deliverable = export_.deliverables.find((file) => file.kind === kind)
              if (deliverable === undefined) {
                return (
                  <li
                    className="apply-screen__deliverable apply-screen__deliverable--missing"
                    data-deliverable-kind={kind}
                    key={kind}
                  >
                    {TEXT.apply.missing(deliverableKind(kind).name)}
                  </li>
                )
              }
              return (
                <DeliverableRow
                  key={kind}
                  deliverable={deliverable}
                  outputVersionId={export_.output_version_id}
                  onDownload={onDownload}
                  busy={downloadingKind === kind}
                />
              )
            })}
          </ul>
        )}
      </section>

      {quality.kind === 'idle' ? null : <QualityPanel state={quality} />}

      <DataSourceNote
        previewFromService={preview.kind === 'measured' && preview.fromService}
        deliverablesFromService={exportFromService === true}
        previewRefused={preview.kind === 'refused'}
        round={round}
        roundFromService={reviewRound.roundFromService === true}
      />
    </section>
  )
}

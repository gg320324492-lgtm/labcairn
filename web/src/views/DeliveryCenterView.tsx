/**
 * 应用并导出 — the apply screen.
 *
 * **The one subject is what this round will produce, and what it produced.**
 * The data-source strip says whose answer the page stands on before any
 * count is drawn; the heading carries the phase's eyebrow, one sentence
 * about what applying would do, and the one action. Under it are two
 * columns: the changes that would be written on the left, the four
 * deliverables and the quality checks on the right. The whole page fits the
 * work area at the window's first size, before the apply and after it.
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

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX } from 'react'

import type {
  DeliverableFileWire,
  DeliverablesExportWire,
  PreviewEditSummary,
  ReviewHandover,
  ReviewPreview,
  RoundQualityReport,
} from '../api/generated'
import { describeError } from '../api/client'
import type { ApiError } from '../api/client'
import { Icon } from '../accounts/Icons'
import type { IconName } from '../accounts/Icons'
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
import { DeliveryExportView } from './DeliveryExportView'
import type { DeliveryExportQualityState, DeliveryExportSourceNote } from './DeliveryExportView'
import { fixturePreview } from './deliveryFixture'
import { applyWindowEnd, FIXTURE_APPLY_ROUND } from './deliveryRound'
import { RoundReadEmpty, RoundReadFailure, RoundReadPending } from './RoundReadFailure'
import type { ReviewOpinion } from './reviewContract'
import { rewriteDiff, standingVerdict, suggestionSource } from './reviewDeskModel'
import type { DeskAction } from './reviewDeskModel'

/**
 * The length past which a change folds to eight lines.
 *
 * The design's own number (`docs/design/ui-spec-2026-12-05.md` §4.4): a
 * paragraph of more than 180 characters is longer than the eye can take in
 * beside the four deliverables, so its body folds and 展开整段 opens it.
 */
const FOLD_AFTER = 180

/** What one round's commit did, as the screen's own record of it. */
interface ApplyOutcome {
  /** The version the apply published. */
  readonly outputVersionId: string
  /** The dossier that binds the round's four deliverables. */
  readonly dossierArtifactId: string
  /** How many suggestions the apply carried. */
  readonly appliedCount: number
  /** The approved edits the seam refused and handed to a person. */
  readonly handovers: readonly ReviewHandover[]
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
  const labels: Readonly<Record<string, string>> = TEXT.apply.qualityChecks
  return (
    <li
      className={cx('delivery__quality-check', !check.passed && 'delivery__quality-check--failed')}
      data-check={check.check}
      data-passed={check.passed}
    >
      <span className="delivery__quality-check-name">{labels[check.check] ?? check.check}</span>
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
 * The round's quality checks, drawn as the manifest names them.
 *
 * **The report is the service's own measure, and it is not faked.** A
 * refusal or a failure is drawn as a failed read: the deliverables a binding
 * produced are one answer, and the checks' verdicts over the manifest that
 * binds them are another. A fallback here would draw six green checks the
 * service never ran, and a green report that nobody ran is a lie with a
 * signature.
 */
/** What one handover reason means in the reader's words. */
function handoverReasonText(reason: string): string {
  const known = TEXT.apply.handoverReasons[reason as keyof typeof TEXT.apply.handoverReasons]
  return known ?? TEXT.apply.handoverReasonUnknown
}

/**
 * The approved edits the seam refused, drawn with the refusal's reason.
 *
 * **A handover is a task for a person, not a success.** Each entry names the
 * opinion, keeps the seam's raw reason code for checking, says what the code
 * means in the interface's language, and folds the service's own detail and
 * next step behind 技术详情.
 */
function HandoverPanel({
  handovers,
  closed,
}: {
  readonly handovers: readonly ReviewHandover[]
  readonly closed: boolean
}): JSX.Element | null {
  if (handovers.length === 0) return null
  return (
    <section
      className="apply-screen__handovers"
      role="region"
      aria-label={TEXT.apply.handovers}
      data-handover-count={handovers.length}
    >
      <h3 className="apply-screen__handovers-title">
        {closed
          ? TEXT.apply.handoversClosed(handovers.length)
          : TEXT.apply.handoversPending(handovers.length)}
      </h3>
      <ul className="apply-screen__handover-list">
        {handovers.map((handover, index) => (
          <li
            className="apply-screen__handover"
            key={`${handover.feedback_id}-${index}`}
            data-reason={handover.reason}
          >
            <p className="apply-screen__handover-line">
              <span className="apply-screen__handover-opinion">
                {TEXT.apply.opinion(handover.feedback_id)}
              </span>
              <code className="apply-screen__handover-code">{handover.reason}</code>
            </p>
            <p className="apply-screen__handover-reason">{handoverReasonText(handover.reason)}</p>
            <details className="apply-screen__handover-detail">
              <summary>{TEXT.apply.handoverTechnical}</summary>
              <p>{handover.detail}</p>
              <p>{handover.handover}</p>
            </details>
          </li>
        ))}
      </ul>
    </section>
  )
}

function QualityPanel({
  state,
}: {
  readonly state:
    | { readonly kind: 'pending' }
    | { readonly kind: 'done'; readonly report: RoundQualityReport }
    | { readonly kind: 'failed'; readonly message: string }
}): JSX.Element {
  return (
    <section className="apply-screen__panel" role="region" aria-label={TEXT.apply.quality}>
      <header className="apply-screen__panel-head">
        <h2 className="apply-screen__panel-title">{TEXT.apply.quality}</h2>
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

/** The drawing each deliverable's card carries. */
const DELIVERABLE_ICONS: Readonly<Record<string, IconName>> = {
  marked: 'pen',
  clean: 'file',
  response_table: 'chat',
  quality_report: 'shield',
}

/**
 * One deliverable's card: its icon, name, purpose, state and export.
 *
 * **An export leaves a state, not a flash.** The card keeps 已导出 and its
 * button becomes 再次导出; before the round is applied the four cards say
 * 待生成 and carry no button, because there is nothing to export yet.
 */
function DeliverableRow({
  kind,
  deliverable,
  expected,
  outputVersionId,
  onDownload,
  busy,
}: {
  readonly kind: DeliverableFileWire['kind']
  readonly deliverable: DeliverableFileWire | undefined
  /** Whether the round is applied, so the four files are expected to exist. */
  readonly expected: boolean
  readonly outputVersionId: string | null
  readonly onDownload: (deliverable: DeliverableFileWire) => void
  readonly busy: boolean
}): JSX.Element {
  const [saved, setSaved] = useState(false)
  const label = deliverableKind(kind)
  const missing = expected && deliverable === undefined
  const state = missing
    ? 'missing'
    : saved
      ? 'exported'
      : deliverable === undefined
        ? 'pending'
        : 'ready'
  return (
    <li
      className={cx(
        'apply-screen__deliverable',
        deliverable === undefined && 'apply-screen__deliverable--pending',
        missing && 'apply-screen__deliverable--missing',
      )}
      data-deliverable-kind={kind}
      data-state={state}
    >
      <span className="apply-screen__deliverable-icon" aria-hidden="true">
        <Icon name={DELIVERABLE_ICONS[kind] ?? 'file'} />
      </span>
      <div className="apply-screen__deliverable-body">
        <div className="apply-screen__deliverable-line">
          <span className="apply-screen__deliverable-name">{label.name}</span>
          {missing ? null : (
            <span
              className={cx(
                'apply-screen__deliverable-state',
                saved && 'apply-screen__deliverable-state--exported',
              )}
            >
              {saved
                ? TEXT.apply.exported
                : deliverable === undefined
                  ? TEXT.apply.toGenerate
                  : TEXT.apply.toExport}
            </span>
          )}
        </div>
        <span className="apply-screen__deliverable-use">{label.use}</span>
        {missing ? (
          <span className="apply-screen__deliverable-missing-text">
            {TEXT.apply.missing(label.name)}
          </span>
        ) : null}
        {deliverable === undefined ? null : (
          <>
            <span className="apply-screen__deliverable-meta">
              <code>{deliverable.relative_path}</code>
              {` · ${TEXT.apply.bytes(deliverable.size_bytes)} · ` +
                `sha256 ${deliverable.sha256.slice(0, 12)}…`}
              {outputVersionId === null ? null : (
                <>
                  {' · '}
                  <code>{outputVersionId}</code>
                </>
              )}
            </span>
            <button
              type="button"
              className="button apply-screen__export"
              disabled={busy}
              onClick={() => {
                onDownload(deliverable)
                setSaved(true)
              }}
            >
              {busy ? '…' : saved ? TEXT.apply.exportAgain : TEXT.apply.export}
            </button>
          </>
        )}
      </div>
    </li>
  )
}

/**
 * The strip that says whose answer the screen is drawing.
 *
 * **A refusal is its own case, not a fixture.** The strip's job is to tell a
 * reader whether the numbers on the screen are the workspace's or the
 * sample's, before any count is read. When the service *refused*, the screen
 * is drawing neither — it is drawing the service's refusal — and saying
 * "sample data" there would be a note that answers a question nobody asked
 * and hides the one that was. The rule for which line stands is the client's
 * own, unchanged; the strip only draws it.
 */
function sourceNoteFor({
  previewFromService,
  deliverablesFromService,
  previewRefused,
  round,
  roundFromService,
}: {
  readonly previewFromService: boolean
  readonly deliverablesFromService: boolean | null
  readonly previewRefused: boolean
  readonly round: ApplyRound
  readonly roundFromService: boolean
}): DeliveryExportSourceNote {
  if (previewRefused) {
    return {
      tone: 'refused',
      text: TEXT.apply.dataSource.refused(
        round.projectId,
        round.inputVersionId,
        FIXTURE_APPLY_ROUND.projectId,
        FIXTURE_APPLY_ROUND.inputVersionId,
      ),
    }
  }
  if (previewFromService && deliverablesFromService !== false) {
    return {
      tone: 'live',
      text: TEXT.apply.dataSource.live(round.projectId, round.inputVersionId),
    }
  }
  if (roundFromService) {
    return {
      tone: 'sample',
      text: TEXT.apply.dataSource.namedButSample(
        round.projectId,
        round.inputVersionId,
        FIXTURE_APPLY_ROUND.projectId,
        FIXTURE_APPLY_ROUND.inputVersionId,
      ),
    }
  }
  return {
    tone: 'sample',
    text: TEXT.apply.dataSource.sample(round.projectId, round.inputVersionId),
  }
}

function SourceStrip({
  previewFromService,
  deliverablesFromService,
  previewRefused,
  round,
  roundFromService,
}: {
  readonly previewFromService: boolean
  readonly deliverablesFromService: boolean | null
  readonly previewRefused: boolean
  readonly round: ApplyRound
  readonly roundFromService: boolean
}): JSX.Element {
  const note = sourceNoteFor({
    previewFromService,
    deliverablesFromService,
    previewRefused,
    round,
    roundFromService,
  })
  // The design's lead is the word before the colon, set in the strong ink;
  // the sentence after it keeps the body ink. A refusal names itself in the
  // sentence, so it keeps one voice.
  const colon = note.text.indexOf('：')
  const lead = colon === -1 ? null : note.text.slice(0, colon)
  return (
    <section
      className="apply-screen__source"
      data-tone={note.tone}
      role="note"
      aria-label={TEXT.apply.label}
    >
      <Icon name="database" />
      <p className="apply-screen__source-text">
        {lead === null ? (
          note.text
        ) : (
          <>
            <strong className="apply-screen__source-lead">{lead}</strong>
            {note.text.slice(colon + 1)}
          </>
        )}
      </p>
    </section>
  )
}

/** One change the apply would write, marked the way the review screen marks a rewrite. */
function ChangeCard({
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
  const [open, setOpen] = useState(false)
  const foldable = Math.max(edit.old_text.length, edit.new_text.length) > FOLD_AFTER
  const folded = foldable && !open
  return (
    <li className="apply-screen__change" data-feedback-id={edit.feedback_id}>
      <header className="apply-screen__change-head">
        <span className="apply-screen__change-place">{TEXT.apply.paragraph(edit.paragraph)}</span>
        {whole || part ? (
          <span
            className={cx(
              'apply-screen__badge',
              whole ? 'apply-screen__badge--whole' : 'apply-screen__badge--part',
            )}
          >
            {whole ? TEXT.apply.whole : TEXT.apply.part}
          </span>
        ) : null}
        {source !== 'unknown' ? (
          <span className="apply-screen__badge apply-screen__badge--source">
            {source === 'external' ? TEXT.review.sourceExternal : TEXT.review.sourcePlaceholder}
          </span>
        ) : null}
      </header>
      {/* An addition has no old text and a deletion has no new text; both are
          read from the wire, so each is marked as what it is. */}
      <p
        className={cx('apply-screen__change-text', folded && 'apply-screen__change-text--folded')}
        data-folded={folded}
      >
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
      {foldable ? (
        <button
          type="button"
          className="apply-screen__link apply-screen__fold"
          aria-expanded={open}
          onClick={() => {
            setOpen((wasOpen) => !wasOpen)
          }}
        >
          {open ? TEXT.apply.collapse : TEXT.apply.expand}
        </button>
      ) : null}
    </li>
  )
}

/** What the screen is showing, and what it can do. */
export interface DeliveryCenterViewProps {
  /** The round the frame read: its address, its opinions and this page's record of their verdicts. */
  readonly round: ReviewRound
  /** Open the review screen, where the rest of the opinions are handled. */
  readonly onOpenReview: () => void
  /** Ask the workbench to read its own batch again after a write. */
  readonly onChanged?: () => void
}

export function DeliveryCenterView({
  round: reviewRound,
  onOpenReview,
  onChanged,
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
  /** Whether the current apply has settled, and which apply that is. */
  const applySettled = useRef(false)
  const applyAttempt = useRef(0)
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
  const current = reviewRound.current

  // **An applied round is the service's fact on a fresh mount too.** The
  // local outcome carries the apply's answer while this screen stays mounted;
  // after a reload or a screen change the same facts come from `/review/round`,
  // so the screen still draws the closed binding and never offers a second
  // apply.
  const persistedOutcome = useMemo<ApplyOutcome | null>(() => {
    const outputVersionId = current?.appliedOutputVersionId ?? null
    const dossierArtifactId = current?.appliedDossierArtifactId ?? null
    if (!current?.applied || outputVersionId === null || dossierArtifactId === null) {
      return null
    }
    return {
      outputVersionId,
      dossierArtifactId,
      appliedCount: current.appliedCount ?? 0,
      handovers: current.appliedHandovers ?? [],
    }
  }, [current])
  const shownOutcome = outcome ?? persistedOutcome
  const applied = shownOutcome !== null || current?.applied === true

  // **The material address is the round's own, to the byte.** The service
  // names it at `GET /review/round`; the output label stays the sample
  // binding's argument, while the consent window is computed from the clock
  // when the round is built so preview and apply share one future window.
  // A fixed sample window expired with the calendar and made every real
  // apply fail with `approval_refused`.
  //
  // When the service does not name the address, the sample binding's own
  // stands in and the note says so. A screen that carried the sample's
  // `sources` root under a real round was refused by a root the workspace
  // never bound (the G1-4 finding); the fallback is now labelled like every
  // other fixture.
  const namedRound = reviewRound.round
  const projectId = namedRound?.projectId ?? ''
  const inputVersionId = namedRound?.versionId ?? ''
  const round = useMemo<ApplyRound>(
    () => ({
      ...FIXTURE_APPLY_ROUND,
      projectId,
      inputVersionId,
      windowEnd: applyWindowEnd(),
      ...(current === null
        ? {}
        : { sourceRootId: current.sourceRootId, sourceKey: current.sourceKey }),
    }),
    [projectId, inputVersionId, current],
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
          // said, so the screen drew the sample's counts beside a note saying
          // the service had not answered — where the truth was that the
          // service answered and declined.
          setPreview({ kind: 'refused', refusal: describeError(error) })
        })
        .finally(() => {
          setPreviewLoading(false)
        })

      if (dossierArtifactId !== null) {
        // **The deliverables are the closed binding's, and the fallback is
        // labelled.** The fixture is what a service that is not there leaves
        // standing; the strip above says so. A refusal, by contrast, is not an
        // absence and travels as its own answer.
        void readDeliverables(round.projectId, dossierArtifactId)
          .then((read) => {
            setExport(read.data)
            setExportFromService(read.fromService)
          })
          .catch((error: unknown) => {
            setRefusal(describeError(error))
          })
        // The round's manifest is the authority the checks read. The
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
    if (!reviewRound.landed || reviewRound.failed) {
      return
    }
    // The read itself is async: the states it sets land in the promise's
    // callbacks, not in the effect body, so the first render commits before
    // any state moves. An already-applied round reads its own closed dossier
    // so the deliverables and checks are the ones the apply bound, not the
    // empty state a fresh round starts in.
    const dossierArtifactId = persistedOutcome?.dossierArtifactId ?? null
    void Promise.resolve().then(() => {
      readRound(dossierArtifactId)
    })
  }, [persistedOutcome, readRound, reviewRound.landed, reviewRound.failed])

  /** Commit the round, and take the service's binding back as the answer. */
  const onApply = useCallback((): void => {
    applyAttempt.current += 1
    applySettled.current = false
    setApplying(true)
    setRefusal(null)
    setCancelledRound(false)
    setCancelAsked(false)
    setCancelNotice(null)
    void applyReview(round)
      .then((result) => {
        applySettled.current = true
        const next: ApplyOutcome = {
          outputVersionId: result.output_version_id,
          dossierArtifactId: result.dossier_artifact_id,
          appliedCount: result.applied.length,
          handovers: result.handovers ?? [],
        }
        setOutcome(next)
        setExportFromService(null)
        readRound(next.dossierArtifactId)
        reviewRound.readAgain()
        onChanged?.()
      })
      .catch((error: unknown) => {
        applySettled.current = true
        // **A cancelled round is a state, not a failure.** The service's
        // `apply_cancelled` refusal is the round stopping where the operator
        // asked it to — nothing further was published — and drawing it in
        // the danger colour would call a deliberate stop an error. Its
        // sibling, a plain refusal, keeps the danger colour and the
        // `reason — message` shape: the refusal carries two fields, and a
        // reader has to tell "nothing stands for this round" from any other
        // refusal.
        const described = describeError(error)
        if (described.reason === 'apply_cancelled') {
          setCancelledRound(true)
          setRefusal(null)
        } else {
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
  }, [onChanged, readRound, reviewRound, round])

  /** Ask the running round to stop at its next publication checkpoint. */
  const onCancelApply = useCallback((): void => {
    const attempt = applyAttempt.current
    setCancelPending(true)
    void cancelApplyReview(round.projectId, 'cancelled from the delivery centre')
      .then((answer) => {
        // **A late cancellation answer is not an event about a finished
        // round.** The apply's own answer has already settled the outcome
        // and cleared the notice; writing "accepted" afterwards would leave
        // "cancelled" beside "applied". The response belongs to the attempt
        // that asked for it, and only an in-flight attempt shows it.
        if (applySettled.current || attempt !== applyAttempt.current) return
        // The service has planted the flag where the round reads it; the
        // round stops at its next checkpoint, which the apply call's own
        // answer reports. Saying so is the difference between "the button
        // did nothing" and "the stop is on its way". The asked state stays:
        // one cancellation per round is what the operator means, and a
        // second press would be asking the same round twice.
        setCancelAsked(true)
        setCancelNotice(TEXT.apply.cancelAccepted(answer.accepted))
        onChanged?.()
      })
      .catch((error: unknown) => {
        if (applySettled.current || attempt !== applyAttempt.current) return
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
  }, [onChanged, round])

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

  /** Read the closed round's post-apply data again after a failed read. */
  const retryPostApplyRead = useCallback((): void => {
    const dossierArtifactId =
      shownOutcome?.dossierArtifactId ?? current?.appliedDossierArtifactId ?? null
    if (dossierArtifactId === null) return
    setExport(null)
    setExportFromService(null)
    setQuality({ kind: 'pending' })
    readRound(dossierArtifactId)
  }, [current?.appliedDossierArtifactId, readRound, shownOutcome])

  const measured = preview.kind === 'measured' ? preview.preview : null
  const needsEvidence = measured?.needs_evidence ?? 0
  const previewHandovers = measured?.handovers ?? []
  const handovers = shownOutcome !== null ? shownOutcome.handovers : previewHandovers
  const handoverCount = handovers.length
  const left =
    measured === null
      ? handoverCount > 0
        ? TEXT.apply.left(0, 0, 0, handoverCount, applied)
        : ''
      : TEXT.apply.left(measured.pending, measured.rejected, needsEvidence, handoverCount, applied)
  // **A zero-edit round is stated as a zero-edit round.** The drafts are the
  // original bytes when the seam wrote nothing, and saying so is the truthful
  // counterpart to the neutral state above.
  const byteIdentical =
    measured !== null &&
    measured.marked_sha256 === measured.original_sha256 &&
    measured.clean_sha256 === measured.original_sha256 &&
    measured.marked_size_bytes === measured.original_size_bytes &&
    measured.clean_size_bytes === measured.original_size_bytes
  const sentence = applying
    ? TEXT.apply.applying
    : shownOutcome !== null
      ? shownOutcome.appliedCount === 0
        ? `${TEXT.apply.noWrites}${left}`
        : `${TEXT.apply.wrote(shownOutcome.appliedCount, shownOutcome.outputVersionId)}${left}`
      : applied
        ? TEXT.apply.applied
        : preview.kind === 'refused'
          ? TEXT.apply.previewRefusedHead
          : previewLoading || measured === null
            ? TEXT.apply.measuring
            : measured.applied === 0
              ? `${TEXT.apply.noWrites}${left}`
              : `${TEXT.apply.willWrite(measured.applied, measured.affected_paragraphs.length)}${left}`

  if (reviewRound.failed) {
    return (
      <RoundReadFailure
        label={TEXT.apply.label}
        message={reviewRound.error}
        onRetry={reviewRound.readAgain}
      />
    )
  }
  if (!reviewRound.landed) {
    return <RoundReadPending label={TEXT.apply.label} />
  }
  if (reviewRound.round === null) {
    return <RoundReadEmpty label={TEXT.apply.label} />
  }

  if (applied) {
    const appliedCount = shownOutcome?.appliedCount ?? current?.appliedCount ?? 0
    const written = appliedCount > 0
    const handoversForExport = shownOutcome?.handovers ?? current?.appliedHandovers ?? []
    const outputVersionId = shownOutcome?.outputVersionId ?? current?.appliedOutputVersionId ?? null
    const exportQuality: DeliveryExportQualityState = quality
    const sourceNote = sourceNoteFor({
      previewFromService: preview.kind === 'measured' && preview.fromService,
      deliverablesFromService: exportFromService,
      previewRefused: preview.kind === 'refused',
      round,
      roundFromService: reviewRound.roundFromService === true,
    })
    return (
      <DeliveryExportView
        key={outputVersionId ?? 'delivery-export'}
        written={written}
        outputVersionId={outputVersionId}
        appliedCount={appliedCount}
        paragraphs={measured?.affected_paragraphs ?? []}
        handovers={handoversForExport}
        deliverables={export_?.deliverables ?? []}
        deliverablesLoaded={export_ !== null}
        changes={measured?.edits ?? []}
        opinions={reviewRound.opinions.opinions}
        actions={reviewRound.actions}
        quality={exportQuality}
        byteIdentical={byteIdentical}
        markedSha={measured?.marked_sha256 ?? null}
        cleanSha={measured?.clean_sha256 ?? null}
        sourceNote={sourceNote}
        downloadingKind={downloadingKind}
        downloadError={refusal === null ? null : refusalText(refusal)}
        onOpenReview={onOpenReview}
        onDownload={onDownload}
        readError={
          exportFromService === false && quality.kind === 'failed' ? quality.message : null
        }
        onRetryRead={retryPostApplyRead}
      />
    )
  }

  return (
    <section className="apply-screen" aria-label={TEXT.apply.label}>
      <SourceStrip
        previewFromService={preview.kind === 'measured' && preview.fromService}
        deliverablesFromService={exportFromService}
        previewRefused={preview.kind === 'refused'}
        round={round}
        roundFromService={reviewRound.roundFromService === true}
      />

      <header className="apply-screen__head">
        <div className="apply-screen__heading">
          <p className="apply-screen__eyebrow">{TEXT.apply.eyebrow}</p>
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
          ) : (
            <button
              type="button"
              className="apply-screen__primary"
              disabled={previewLoading || measured === null}
              onClick={onApply}
            >
              {TEXT.apply.apply}
              <Icon name="send" />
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

      <div className="apply-screen__columns">
        {preview.kind === 'refused' ? (
          <section
            className="apply-screen__panel apply-screen__panel--refused"
            role="region"
            aria-label={TEXT.apply.preview}
            data-refused="true"
          >
            <header className="apply-screen__panel-head">
              <h2 className="apply-screen__panel-title">{TEXT.apply.preview}</h2>
            </header>
            <p className="apply-screen__refusal" role="alert">
              {TEXT.apply.previewRefused}
              {refusalText(preview.refusal)}
            </p>
            <button type="button" className="apply-screen__link" onClick={onOpenReview}>
              {TEXT.apply.backToReview}
            </button>
          </section>
        ) : (
          <section
            className="apply-screen__panel"
            role="region"
            aria-label={TEXT.apply.preview}
            data-applied={preview.preview.applied}
            data-pending={preview.preview.pending}
            data-needs-evidence={preview.preview.needs_evidence ?? 0}
            data-rejected={preview.preview.rejected}
          >
            <header className="apply-screen__panel-head">
              <h2 className="apply-screen__panel-title">{TEXT.apply.preview}</h2>
            </header>
            {preview.preview.edits.length === 0 ? (
              <div
                className="apply-screen__empty"
                data-empty="true"
                data-tone={handoverCount > 0 ? 'handover' : 'neutral'}
              >
                <span className="apply-screen__empty-mark" aria-hidden="true">
                  <Icon name={handoverCount > 0 ? 'clock' : 'ring'} />
                </span>
                <p className="apply-screen__empty-text">{TEXT.apply.noChanges}</p>
              </div>
            ) : (
              <ul className="apply-screen__changes">
                {preview.preview.edits.map((edit) => (
                  <ChangeCard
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
            <HandoverPanel handovers={handovers} closed={false} />
            {byteIdentical ? (
              <p className="apply-screen__identical" data-identical="true">
                {TEXT.apply.byteIdentical}
              </p>
            ) : null}
            {preview.preview.pending > 0 ||
            (preview.preview.needs_evidence ?? 0) > 0 ||
            preview.preview.rejected > 0 ||
            handoverCount > 0 ? (
              <button type="button" className="apply-screen__link" onClick={onOpenReview}>
                {TEXT.apply.backToReview}
              </button>
            ) : null}
            <p className="apply-screen__digests">
              <code>{preview.preview.marked_sha256.slice(0, 12)}…</code> ·{' '}
              <code>{preview.preview.clean_sha256.slice(0, 12)}…</code>
            </p>
          </section>
        )}

        <div className="apply-screen__side">
          <section
            className="apply-screen__panel apply-screen__panel--deliverables"
            role="region"
            aria-label={TEXT.apply.deliverables}
          >
            <header className="apply-screen__panel-head">
              <h2 className="apply-screen__panel-title">{TEXT.apply.deliverables}</h2>
            </header>
            <p className="apply-screen__panel-lead">{TEXT.apply.willProduce}</p>
            <ul className="apply-screen__deliverables">
              {DELIVERABLE_KINDS.map((kind) => (
                <DeliverableRow
                  key={kind}
                  kind={kind}
                  deliverable={export_?.deliverables.find((file) => file.kind === kind)}
                  expected={export_ !== null}
                  outputVersionId={export_?.output_version_id ?? null}
                  onDownload={onDownload}
                  busy={downloadingKind === kind}
                />
              ))}
            </ul>
          </section>

          {quality.kind === 'idle' ? null : <QualityPanel state={quality} />}
        </div>
      </div>
    </section>
  )
}

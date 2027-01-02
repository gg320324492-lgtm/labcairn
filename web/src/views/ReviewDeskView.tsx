/**
 * The review desk: the three-column screen where a person answers the
 * advisor's opinions against the manuscript.
 *
 * **The three columns are one job, seen from three sides.** The left column
 * is the opinions' navigation, under the manuscript's outline when the
 * manuscript has headings and alone when it has none (see `OutlineBlock`);
 * the middle is the manuscript as paragraphs; the right is the opinion on
 * the desk, its suggested rewrite, its ground, and the four verdicts a
 * person may record. What the desk holds is where the reader is — which
 * opinion is up, which filter the list shows, what can be taken back — and
 * not the material itself: the material is the round's answer, and the round
 * is read by the frame and handed in.
 *
 * **The two columns meet at the paragraph.** The contract promises that an
 * opinion's `anchor_paragraph` and a manuscript paragraph's `index` are the
 * same 1-based count over the same document order, so the desk joins them by
 * equality and by nothing else. Scrolling the manuscript moves the eye, and
 * the eye's paragraph names the opinion the left column holds; clicking an
 * opinion puts its paragraph at the top of the pane, so the two stay in step
 * from either side.
 *
 * **The verdict is the person's, and the service holds it.** A click posts
 * `POST /review/decision` and the round is read again, so the desk's next
 * draw is the service's state rather than a merge of it. Where the service
 * holds no row for the opinion, the desk's own record is what the screen
 * shows, and the screen says that this is so. A verdict the service refused
 * is withdrawn from that record, because the opinion's stored verdict stands.
 *
 * **A decision can be taken back.** The service lets a later verdict
 * overwrite the standing one, so the desk offers 撤销 for a few seconds and
 * on the U key: the previous verdict is written again, or — where there was
 * none — the opinion goes back to waiting.
 *
 * **The list can record a verdict too, quietly.** Each row carries one small
 * trigger that opens the four verdicts for that row, so a person need not
 * leave the list to answer an opinion. It is the right column's `decide`
 * reached from the list: the two places are one path, and the list's control
 * is one trigger per row rather than a second set of four buttons.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX, KeyboardEvent, RefObject } from 'react'

import { api, ApiRefusal } from '../api/client'
import {
  APPROVAL_REQUEST_PATH,
  approvalGrantPath,
  REVIEW_SUGGESTION_WINDOW_MINUTES,
  SUGGESTION_PURPOSE,
  suggestionApprovalBody,
} from '../api/paths'
import type { ApprovalGranted, ApprovalRequested, ReviewSuggestRun } from '../api/generated'
import { Icon } from '../accounts/Icons'
import type { IconName } from '../accounts/Icons'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'
import { runnableSuggestionSource, useSuggestionSource } from '../app/suggestionSource'
import { useModels } from '../models/ModelsContext'
import type { ReviewRound } from '../app/useReviewRound'
import { REVIEW_OPERATOR, recordDecision, runSuggestionLoop } from './reviewClient'
import { suggestionExcerpt } from './suggestionExcerpt'
import type {
  OutlineEntry,
  ReviewOpinion,
  ReviewTable,
  ReviewVerdict,
  ScientificAssertionReport,
  ScientificFinding,
  ScientificVerdict,
} from './reviewContract'
import {
  REVIEW_VERDICTS,
  blockForAnchor,
  blockKey,
  opinionParagraphInView,
  opinionSummary,
  outlineEntries,
  visibleNumberForAnchor,
} from './reviewContract'
import {
  anchorRange,
  nextOpenOpinion,
  rewriteDiff,
  standingVerdict,
  suggestionSource,
  visibleOpinions,
} from './reviewDeskModel'
import type { DeskAction, OpinionFilter, StandingVerdict } from './reviewDeskModel'
import { RoundReadEmpty, RoundReadFailure, RoundReadPending } from './RoundReadFailure'
import type { WorkbenchRound } from './rounds'

/** The labels the four verdicts carry on their buttons. */
const VERDICT_LABELS: Readonly<Record<ReviewVerdict, string>> = {
  accepted: TEXT.review.accept,
  partly_accepted: TEXT.review.partly,
  rejected: TEXT.review.reject,
  pending: TEXT.review.needsEvidence,
}

/** The two answerers the suggestion loop may ask, in the mode's own words. */
type SuggestMode = 'real' | 'substitute'

/**
 * What a real suggestion run is authorised to send, as the workspace's own
 * authorisation record names it.
 *
 * **The ask needs these and the desk cannot derive them.** The approval's
 * digest covers the provider, the model, the material's key and the excerpt
 * (`src/labcairn/application/model_suggestions.py:837`), and the provider and
 * the model live in the workspace's `providers.json` — which the service now
 * serves through `GET /review/authorisation`. So the workbench hands them in
 * rather than guessing them:
 * a consent asked about a provider nobody named would be a question about
 * nothing, and a guessed provider would be minted consent for a request the
 * record does not authorise. When this is `null` the desk says the real mode
 * cannot be asked for, rather than sending an ask that names nothing.
 */
interface SuggestionAuthorisation {
  /** The provider the workspace's record authorises. */
  readonly provider: string
  /** The model the record authorises under that provider. */
  readonly model: string
  /** The root the version's material sits in. */
  readonly rootId: string
  /** The material's key inside that root. */
  readonly resourceKey: string
}

/** When the question this desk asks stops being answerable. */
function suggestionExpiry(): string {
  return new Date(Date.now() + REVIEW_SUGGESTION_WINDOW_MINUTES * 60_000).toISOString()
}

/**
 * Whether an opinion can be asked for a suggestion at all.
 *
 * **The same filter the loop applies.** A comment with no text, or one whose
 * anchor covers no passage, has nothing for a model to rewrite — asking would
 * be a request about nothing, and an approval about nothing is consent spent
 * for nothing (`src/labcairn/application/model_suggestions.py:1359`).
 */
function locatable(opinion: ReviewOpinion): boolean {
  return opinion.comment_text.trim() !== '' && opinion.anchor_text !== null
}

/**
 * The stop conditions the service names, in the words a reader acts on.
 *
 * **A run that stopped early is not a failure.** The loop stops when its
 * own ceiling fires — requests, tokens, or one opinion failing too many
 * times in a row — and the account says which; the opinions past the stop
 * are `skipped`, not lost, and the desk says so in words.
 */
const STOP_LABELS: Readonly<Record<string, string>> = {
  request_budget: TEXT.review.loopStopRequestBudget,
  token_budget: TEXT.review.loopStopTokenBudget,
  consecutive_failures: TEXT.review.loopStopFailures,
}

/**
 * What one request entry's outcome was called, in the words a reader acts
 * on.
 *
 * **The outcome is the service's own vocabulary, and the words are ours.**
 * The wire carries `answered`, `empty`, `failed`, `exhausted`, `refused`,
 * `budget_stop` and `unauthorised`; a reader needs to know which opinion a
 * request was, whether that failure could be retried, and how long it took —
 * not which internal name the route used.
 */
const REQUEST_OUTCOMES: Readonly<Record<string, (attempts: number, elapsed_s: number) => string>> =
  {
    answered: TEXT.review.loopRequestOk,
    empty: TEXT.review.loopRequestOk,
    failed: TEXT.review.loopRequestRetryable,
    exhausted: TEXT.review.loopRequestNotRetryable,
    refused: TEXT.review.loopRequestNotRetryable,
    budget_stop: TEXT.review.loopRequestNotRetryable,
    unauthorised: TEXT.review.loopRequestNotRetryable,
  }

/**
 * The remedy the service's classification names, in a reader's words.
 *
 * The wire carries the provider layer's `UserAction` class names — `retry`,
 * `settings`, `none` — and a reader picks what to do from the sentence, not
 * from the enum. A value this table does not know is drawn as it arrived
 * rather than hidden, the same way an unknown outcome is.
 */
const REQUEST_ACTIONS: Readonly<Record<string, string>> = {
  retry: TEXT.review.loopRequestActionRetry,
  settings: TEXT.review.loopRequestActionSettings,
  none: TEXT.review.loopRequestActionNone,
}

/** A run's own account, drawn as counts and reasons — never request text. */
function RunRecord({ run }: { readonly run: ReviewSuggestRun }): JSX.Element {
  const entries = run.requests ?? []
  return (
    <dl className="review-desk__run" aria-label={TEXT.review.loopRecord}>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopMode}</dt>
        <dd>{run.mode}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopModel}</dt>
        <dd>{run.model_id}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopRequests}</dt>
        <dd>{run.requests_made}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopTokens}</dt>
        <dd>{run.tokens_estimated}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopRecorded}</dt>
        <dd>{run.suggestions_recorded}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopSkipped}</dt>
        <dd>{run.opinions_skipped}</dd>
      </div>
      <div className="review-desk__run-item">
        <dt>{TEXT.review.loopStoppedBy}</dt>
        <dd>
          {run.stopped_reason === null
            ? run.opinions_skipped > 0
              ? TEXT.review.loopStoppedNoneWithSkipped(run.opinions_skipped)
              : TEXT.review.loopStoppedNone
            : (STOP_LABELS[run.stopped_reason] ?? run.stopped_reason)}
        </dd>
      </div>
      {entries.length === 0 ? (
        <div className="review-desk__run-item">
          <dt>{TEXT.review.loopRequestsDetail}</dt>
          <dd>{TEXT.review.loopRequestNotRecorded}</dd>
        </div>
      ) : null}
      {entries.length > 0 ? (
        <>
          <div className="review-desk__run-requests">
            <dt>{TEXT.review.loopRequestsDetail}</dt>
          </div>
          {entries.map((entry) => {
            const label = REQUEST_OUTCOMES[entry.outcome]
            const outcome =
              label !== undefined
                ? label(entry.attempts, entry.elapsed_s)
                : entry.retryable === null
                  ? TEXT.review.loopRequestRetryableUnknown
                  : entry.retryable
                    ? TEXT.review.loopRequestRetryable(entry.attempts, entry.elapsed_s)
                    : TEXT.review.loopRequestNotRetryable(entry.attempts, entry.elapsed_s)
            return (
              <div
                key={entry.feedback_id}
                className="review-desk__run-request"
                aria-label={`${TEXT.review.loopRequestsDetail}：${entry.feedback_id}`}
              >
                <span className="review-desk__run-request-opinion">
                  {TEXT.review.opinion(entry.feedback_id)}
                </span>
                <span className="review-desk__run-request-source">
                  {entry.source}
                  {entry.approval_spent
                    ? ` · ${TEXT.review.loopRequestApprovalSpent}`
                    : ` · ${TEXT.review.loopRequestApprovalKept}`}
                </span>
                <span
                  className={cx(
                    'review-desk__run-request-outcome',
                    entry.retryable === true && 'review-desk__run-request-outcome--retryable',
                    entry.retryable === false && 'review-desk__run-request-outcome--not-retryable',
                    entry.retryable === null && 'review-desk__run-request-outcome--unknown',
                  )}
                >
                  {outcome}
                </span>
                {entry.user_action !== null && entry.user_action !== undefined ? (
                  <span className="review-desk__run-request-action">
                    {TEXT.review.loopRequestAction}：
                    {REQUEST_ACTIONS[entry.user_action] ?? entry.user_action}
                  </span>
                ) : null}
              </div>
            )
          })}
        </>
      ) : null}
    </dl>
  )
}

/**
 * The suggestion loop's panel: the desk's door to the two sources.
 *
 * **The placeholder is the default, because it costs nothing.** A substitute
 * run sends nothing out of the machine and spends nothing, so the desk starts
 * there; the real model is one switch away and the workspace's authorisation
 * record decides whether the switch may be thrown.
 *
 * **The real mode asks before it runs.** Selecting it and pressing the run
 * button asks one consent question per locatable opinion first — the page
 * never mints a consent of its own, and never presents an id it was not
 * given.
 */
/**
 * Exported for the desk's own test file, which drives it through these
 * props rather than through the loop: a run whose per-request account
 * holds a retryable and a non-retryable failure is built there, because
 * the fake serves runs the loop itself would make.
 */
export function SuggestionLoopPanel({
  run,
  failure,
  refusedReason,
  busy,
  mode,
  realAsked,
  onModeChange,
  onRun,
  onRetry,
  onSwitchToSubstitute,
}: {
  readonly run: ReviewSuggestRun | null
  readonly failure: string | null
  readonly refusedReason: string | null
  readonly busy: boolean
  readonly mode: SuggestMode
  /** Whether the workspace's authorisation record reaches this desk. */
  readonly realAsked: boolean
  readonly onModeChange: (mode: SuggestMode) => void
  readonly onRun: () => void
  readonly onRetry: () => void
  readonly onSwitchToSubstitute: () => void
}): JSX.Element {
  const noProvider = refusedReason === 'model_suggestion_no_provider'
  return (
    <section className="review-desk__loop" aria-label={TEXT.review.loop}>
      <h3 className="review-desk__block-title">{TEXT.review.loop}</h3>
      <p className="review-desk__note">{TEXT.review.loopNote}</p>
      {!realAsked ? (
        <p className="review-desk__note" role="note">
          {TEXT.review.loopNoProvider}
        </p>
      ) : null}
      <div className="review-desk__loop-controls">
        <label className="review-desk__loop-mode">
          <input
            type="radio"
            name="suggestion-mode"
            value="substitute"
            checked={mode === 'substitute'}
            disabled={busy}
            onChange={() => {
              onModeChange('substitute')
            }}
          />
          {TEXT.review.loopModePlaceholder}
        </label>
        <label className="review-desk__loop-mode">
          <input
            type="radio"
            name="suggestion-mode"
            value="real"
            checked={mode === 'real'}
            disabled={busy || !realAsked}
            onChange={() => {
              onModeChange('real')
            }}
          />
          {TEXT.review.loopModeExternal}
        </label>
        <button type="button" className="button" disabled={busy} onClick={onRun}>
          {busy ? TEXT.review.loopRunning : TEXT.review.loopRun}
        </button>
      </div>
      {run !== null ? <RunRecord run={run} /> : null}
      {failure !== null ? (
        <div className="review-desk__loop-failure" role="alert">
          <p className="review-desk__refusal">
            {noProvider ? TEXT.review.loopRefused : TEXT.review.loopFailed}
            {refusedReason !== null ? ` (${refusedReason})` : ''}: {failure}
          </p>
          <div className="review-desk__loop-actions">
            {!noProvider ? (
              <button type="button" className="button" disabled={busy} onClick={onRetry}>
                {TEXT.review.loopRetry}
              </button>
            ) : null}
            <button type="button" className="button" disabled={busy} onClick={onSwitchToSubstitute}>
              {TEXT.review.loopUsePlaceholder}
            </button>
          </div>
        </div>
      ) : null}
    </section>
  )
}

/** The status vocabulary shared by the timeline, the card and the tray. */
type VerdictKey = 'open' | 'accepted' | 'partly_accepted' | 'rejected' | 'needs_evidence'

function verdictKey(standing: StandingVerdict | null): VerdictKey {
  if (standing === null) return 'open'
  if (standing.verdict === 'pending') return standing.needsEvidence ? 'needs_evidence' : 'open'
  return standing.verdict
}

function verdictLabel(key: VerdictKey): string {
  return key === 'open' ? TEXT.review.chips.open : TEXT.review.chips[key]
}

/** The drawing beside each verdict's word. */
const VERDICT_ICONS = {
  open: 'clock',
  accepted: 'check',
  rejected: 'x',
  partly_accepted: 'half',
  pending: 'clock',
  needs_evidence: 'alert',
} as const

/** The chip that says which verdict stands for an opinion, or that none does. */
function VerdictChip({
  standing,
  large = false,
}: {
  readonly standing: StandingVerdict | null
  readonly large?: boolean
}): JSX.Element {
  const key = verdictKey(standing)
  const label = verdictLabel(key)
  return (
    <span
      className={cx(
        'review-desk__chip',
        key === 'open' && 'review-desk__chip--open',
        key === 'accepted' && 'review-desk__chip--accepted',
        key === 'partly_accepted' && 'review-desk__chip--partly_accepted',
        key === 'rejected' && 'review-desk__chip--rejected',
        key === 'needs_evidence' && 'review-desk__chip--needs_evidence',
        large && 'review-desk__chip--large',
      )}
    >
      <Icon name={VERDICT_ICONS[key]} />
      {label}
    </span>
  )
}

/** The two verdicts that accept a rewrite, and so need one to exist. */
const ACCEPTING_VERDICTS: ReadonlySet<ReviewVerdict> = new Set(['accepted', 'partly_accepted'])

/**
 * The quiet inline control on an opinion row: one small trigger, and the
 * four verdicts only while that row's menu is open.
 *
 * **Why this is quiet.** At rest the row carries one small text trigger in
 * the list's quietest ink; the four verdicts exist only while the menu is
 * open, and the desk opens one row's menu at a time. A second row of four
 * always-visible buttons on every opinion was the review's second finding
 * against the first prototype, and this is not that.
 *
 * **Why it is still reachable by keyboard.** The trigger is a native button
 * in the tab order at rest — it is drawn quietly, never hidden and never
 * taken out of the tab order — and the menu answers the keys a menu
 * answers: Arrow Down and Arrow Up open it and walk its items, Home and End
 * go to the ends, Escape closes it and gives focus back to the trigger, and
 * Tab leaves it. Focus opens on the verdict that already stands, so changing
 * a verdict is one arrow press away. While the menu is open the keyboard is
 * the menu's: the desk's single-letter shortcuts (J and K walk the rows, U
 * takes a decision back) do not fire from inside it.
 *
 * **It is a sibling of the row's button, not a child.** A button may not
 * contain another button, and the row's own selection button keeps its click
 * and its `aria-current` untouched: this control never takes the row's
 * focus or its place in the accessibility tree.
 *
 * **One code path.** A verdict chosen here is handed to the desk's `decide`
 * like any other, so the service write, the undo stack, the refusal handling
 * and the move to the next open opinion are the right column's. The two
 * verdicts that accept a rewrite stand down for an opinion that has none,
 * as they do in the right column.
 */
function InlineVerdict({
  opinion,
  ordinal,
  standing,
  open,
  posting,
  rowRef,
  onOpenChange,
  onDecide,
}: {
  readonly opinion: ReviewOpinion
  readonly ordinal: number
  readonly standing: StandingVerdict | null
  readonly open: boolean
  readonly posting: boolean
  /** The row's list item, which the trigger and the menu both live inside. */
  readonly rowRef: RefObject<HTMLLIElement | null>
  readonly onOpenChange: (open: boolean) => void
  readonly onDecide: (made: StandingVerdict) => void
}): JSX.Element {
  const triggerRef = useRef<HTMLButtonElement | null>(null)
  const menuRef = useRef<HTMLDivElement | null>(null)
  // Where focus opens: the standing verdict, or the last item for Arrow Up.
  const openAt = useRef<'standing' | 'last'>('standing')
  const opened = useRef(false)

  /** The menu's items that can be pressed, in order. */
  const enabledItems = useCallback((): HTMLButtonElement[] => {
    const menu = menuRef.current
    if (menu === null) {
      return []
    }
    return [...menu.querySelectorAll<HTMLButtonElement>('[role="menuitemradio"]:not(:disabled)')]
  }, [])

  /** Close the menu, and give focus back to the trigger where that is asked for. */
  const close = useCallback(
    (refocus: boolean): void => {
      onOpenChange(false)
      if (refocus) {
        triggerRef.current?.focus()
      }
    },
    [onOpenChange],
  )

  // Opening puts focus in the menu: on the verdict that already stands, so
  // changing it is one arrow press away, or on the last item for Arrow Up.
  useEffect(() => {
    if (!open) {
      opened.current = false
      return
    }
    if (opened.current) {
      return
    }
    opened.current = true
    const items = enabledItems()
    const standingAt = standing === null ? -1 : REVIEW_VERDICTS.indexOf(standing.verdict)
    const index = openAt.current === 'last' ? items.length - 1 : Math.max(standingAt, 0)
    openAt.current = 'standing'
    items[index]?.focus()
  }, [open, standing, enabledItems])

  // A press anywhere outside the row closes the menu, as a menu closes.
  useEffect(() => {
    if (!open) {
      return
    }
    const onPress = (event: MouseEvent): void => {
      const row = rowRef.current
      if (row !== null && event.target instanceof Node && !row.contains(event.target)) {
        onOpenChange(false)
      }
    }
    document.addEventListener('mousedown', onPress)
    return () => {
      document.removeEventListener('mousedown', onPress)
    }
  }, [open, rowRef, onOpenChange])

  const onTriggerKeyDown = (event: KeyboardEvent<HTMLButtonElement>): void => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      openAt.current = event.key === 'ArrowUp' ? 'last' : 'standing'
      onOpenChange(true)
    } else if (event.key === 'Escape' && open) {
      event.preventDefault()
      close(true)
    }
  }

  const onMenuKeyDown = (event: KeyboardEvent<HTMLDivElement>): void => {
    // While the menu is open the keyboard is the menu's: the desk's J, K and
    // U do not fire from inside it.
    event.stopPropagation()
    const items = enabledItems()
    const at = items.indexOf(document.activeElement as HTMLButtonElement)
    const focusAt = (index: number): void => {
      items[(index + items.length) % items.length]?.focus()
    }
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault()
        focusAt(at + 1)
        break
      case 'ArrowUp':
        event.preventDefault()
        focusAt(at - 1)
        break
      case 'Home':
        event.preventDefault()
        focusAt(0)
        break
      case 'End':
        event.preventDefault()
        focusAt(items.length - 1)
        break
      case 'Escape':
        event.preventDefault()
        close(true)
        break
      case 'Tab':
        close(false)
        break
      default:
        break
    }
  }

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className="review-desk__inline-trigger"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={TEXT.review.inlineFor(ordinal)}
        disabled={posting}
        onClick={() => {
          onOpenChange(!open)
        }}
        onKeyDown={onTriggerKeyDown}
      >
        {TEXT.review.decision}
      </button>
      {open ? (
        <div
          ref={menuRef}
          className="review-desk__inline-menu"
          role="menu"
          aria-label={TEXT.review.inlineMenu(ordinal)}
          onKeyDown={onMenuKeyDown}
        >
          {REVIEW_VERDICTS.map((verdict) => (
            <button
              key={verdict}
              type="button"
              role="menuitemradio"
              aria-checked={standing !== null && standing.verdict === verdict}
              aria-label={TEXT.review.inlineVerdict(ordinal, VERDICT_LABELS[verdict])}
              className="review-desk__inline-verdict"
              tabIndex={-1}
              disabled={posting || (ACCEPTING_VERDICTS.has(verdict) && opinion.suggestion === null)}
              onClick={() => {
                onDecide({ verdict, needsEvidence: verdict === 'pending' })
              }}
            >
              {VERDICT_LABELS[verdict]}
            </button>
          ))}
        </div>
      ) : null}
    </>
  )
}

/** One row of the opinion list. */
function OpinionRow({
  opinion,
  ordinal,
  place,
  active,
  standing,
  open,
  posting,
  onSelect,
  onOpenChange,
  onDecide,
}: {
  readonly opinion: ReviewOpinion
  readonly ordinal: number
  /** The visible place the opinion is drawn at, or the unplaced label. */
  readonly place: string
  readonly active: boolean
  readonly standing: StandingVerdict | null
  /** Whether this row's inline menu is the open one. */
  readonly open: boolean
  readonly posting: boolean
  readonly onSelect: () => void
  readonly onOpenChange: (open: boolean) => void
  readonly onDecide: (made: StandingVerdict) => void
}): JSX.Element {
  const rowRef = useRef<HTMLLIElement | null>(null)
  const status = verdictKey(standing)
  return (
    <li className="review-desk__opinion" ref={rowRef}>
      <div className="review-desk__opinion-row">
        <button
          type="button"
          className={cx(
            'review-desk__opinion-button',
            active && 'review-desk__opinion-button--active',
            standing !== null && 'review-desk__opinion-button--decided',
          )}
          aria-current={active ? 'true' : undefined}
          title={`${String(ordinal)}. ${opinionSummary(opinion)}（${verdictLabel(status)}）`}
          onClick={onSelect}
        >
          <span className="review-desk__opinion-node">
            {ordinal}
            <span
              className={cx(
                'review-desk__opinion-badge',
                status === 'open' && 'review-desk__opinion-badge--open',
                status === 'accepted' && 'review-desk__opinion-badge--accepted',
                status === 'partly_accepted' && 'review-desk__opinion-badge--partly_accepted',
                status === 'rejected' && 'review-desk__opinion-badge--rejected',
                status === 'needs_evidence' && 'review-desk__opinion-badge--needs_evidence',
              )}
              aria-hidden="true"
            >
              <Icon name={VERDICT_ICONS[status]} />
            </span>
          </span>
          <span
            className={cx(
              'review-desk__opinion-status',
              status === 'open' && 'review-desk__opinion-status--open',
              status === 'accepted' && 'review-desk__opinion-status--accepted',
              status === 'partly_accepted' && 'review-desk__opinion-status--partly_accepted',
              status === 'rejected' && 'review-desk__opinion-status--rejected',
              status === 'needs_evidence' && 'review-desk__opinion-status--needs_evidence',
            )}
          >
            {verdictLabel(status)}
          </span>
          <span className="review-desk__sr-only review-desk__opinion-summary">
            {opinionSummary(opinion)}
          </span>
          <span className="review-desk__sr-only review-desk__opinion-place">{place}</span>
        </button>
        <InlineVerdict
          opinion={opinion}
          ordinal={ordinal}
          standing={standing}
          open={open}
          posting={posting}
          rowRef={rowRef}
          onOpenChange={onOpenChange}
          onDecide={onDecide}
        />
      </div>
    </li>
  )
}

/**
 * The manuscript's outline: its headings, in document order, at their levels.
 *
 * **A manuscript with no headings gets no outline, and nothing saying so.**
 * An outline of nothing would be a column of numbers (ui-spec §7.1), so the
 * block is not drawn at all and the left column is the opinion list alone —
 * what it was before the wire carried a level. A manuscript with headings
 * gets the outline above the opinion list, and the opinion list under it.
 *
 * **A click is a move and not a verdict.** Choosing an entry puts its
 * paragraph at the top of the pane and marks both the entry and the
 * paragraph it named; the opinion on the desk does not change, because a
 * heading is not an opinion.
 */
function OutlineBlock({
  entries,
  current,
  onGo,
}: {
  readonly entries: readonly OutlineEntry[]
  readonly current: number | null
  readonly onGo: (entry: OutlineEntry) => void
}): JSX.Element {
  // The design draws the outline folded: the heading is the control, and
  // the entries are under it.
  const [open, setOpen] = useState(false)
  return (
    <nav className="review-desk__outline" aria-label={TEXT.review.outline}>
      <header className="review-desk__outline-head">
        <button
          type="button"
          className="review-desk__outline-toggle"
          aria-expanded={open}
          onClick={() => {
            setOpen(!open)
          }}
        >
          <span className="review-desk__title">{TEXT.review.outline}</span>
          <Icon name="chevron" />
        </button>
      </header>
      {open ? (
        <ol className="review-desk__outline-list">
          {entries.map((entry) => (
            <li
              key={entry.index}
              className={cx(
                'review-desk__outline-item',
                `review-desk__outline-item--level-${entry.level}`,
              )}
            >
              <button
                type="button"
                className={cx(
                  'review-desk__outline-button',
                  entry.index === current && 'review-desk__outline-button--current',
                )}
                aria-current={entry.index === current ? 'true' : undefined}
                onClick={() => {
                  onGo(entry)
                }}
              >
                {entry.text}
              </button>
            </li>
          ))}
        </ol>
      ) : null}
    </nav>
  )
}

/**
 * One manuscript paragraph, marked when it is the one on the desk.
 *
 * **The mark belongs to the current opinion and to no other.** Only the
 * paragraph the current opinion is anchored to carries a number and only its
 * anchored text is marked, so a mark on every opinion is not a thing that can
 * happen by accident. The outline's own mark is a different one and says
 * nothing about the opinion: the paragraph an outline entry was last
 * chosen for carries its number, so a reader sees where the outline went.
 */
function ParagraphRow({
  index,
  number,
  text,
  caption,
  active,
  located,
  range,
  badge,
  measured,
}: {
  readonly index: number
  readonly number: number
  readonly text: string
  readonly caption: boolean
  readonly active: boolean
  readonly located: boolean
  readonly range: { readonly start: number; readonly end: number } | null
  readonly badge: string | null
  readonly measured: (element: HTMLParagraphElement | null) => void
}): JSX.Element {
  return (
    <p
      ref={measured}
      data-paragraph-index={index}
      data-paragraph-number={number}
      className={cx(
        'review-desk__paragraph',
        active && 'review-desk__paragraph--active',
        located && 'review-desk__paragraph--located',
        caption && 'review-desk__paragraph--caption',
      )}
    >
      <span className="review-desk__paragraph-number">{number}</span>
      {active && range !== null ? (
        <>
          {text.slice(0, range.start)}
          <mark className="review-desk__anchor">{text.slice(range.start, range.end)}</mark>
          {text.slice(range.end)}
        </>
      ) : (
        text
      )}
      {active && badge !== null ? (
        <span className="review-desk__paragraph-badge">{badge}</span>
      ) : null}
    </p>
  )
}

/**
 * One manuscript table, drawn as a table rather than one numbered line per
 * cell.
 *
 * **The block carries one visible number.** Its cells are not paragraphs
 * the desk numbers; an opinion anchored inside a cell marks that cell's
 * anchored text and the table block as active, so the join stays with the
 * canonical paragraph index the anchor names.
 */
function TableBlock({
  table,
  active,
  located,
  opinion,
  measured,
}: {
  readonly table: ReviewTable
  readonly active: boolean
  readonly located: boolean
  readonly opinion: ReviewOpinion | null
  readonly measured: (element: HTMLDivElement | null) => void
}): JSX.Element {
  const anchor = opinion?.anchor_paragraph ?? null
  return (
    <div
      ref={measured}
      data-paragraph-index={table.index}
      data-paragraph-number={table.number}
      className={cx(
        'review-desk__table-block',
        active && 'review-desk__table-block--active',
        located && 'review-desk__table-block--located',
      )}
    >
      <span className="review-desk__paragraph-number">{table.number}</span>
      <table className="review-desk__table">
        <tbody>
          {table.rows.map((row, rowAt) => (
            <tr key={rowAt}>
              {row.cells.map((cell, cellAt) => {
                const range =
                  opinion !== null && anchor !== null && cell.paragraphs.includes(anchor)
                    ? anchorRange(opinion, cell.text)
                    : null
                return (
                  <td key={cellAt}>
                    {range !== null ? (
                      <>
                        {cell.text.slice(0, range.start)}
                        <mark className="review-desk__anchor">
                          {cell.text.slice(range.start, range.end)}
                        </mark>
                        {cell.text.slice(range.end)}
                      </>
                    ) : (
                      cell.text
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/**
 * The suggested rewrite, marked the way a word processor marks a tracked
 * change.
 *
 * **The two texts are never blended.** What the rewrite removes is struck
 * through and what it adds is underlined, so the difference between them is
 * carried by the mark's shape; the legend says what the two marks mean.
 */
function RewriteBlock({ opinion }: { readonly opinion: ReviewOpinion }): JSX.Element {
  const suggestion = opinion.suggestion
  if (suggestion === null) {
    return (
      <section className="review-desk__block">
        <h3 className="review-desk__block-title">{TEXT.review.rewrite}</h3>
        <p className="review-desk__rewrite review-desk__rewrite--empty">
          {opinion.anchor_paragraph === null
            ? TEXT.review.rewriteUnplaced
            : TEXT.review.rewriteNone}
        </p>
      </section>
    )
  }
  const source = suggestionSource(suggestion.author)
  const runs = rewriteDiff(suggestion.old_text, suggestion.new_text)
  const hasRemoved = runs.some((run) => run.kind === 'removed')
  const hasAdded = runs.some((run) => run.kind === 'added')
  return (
    <section className="review-desk__block">
      <h3 className="review-desk__block-title">
        {TEXT.review.rewrite}
        {source === 'unknown' ? (
          <code className="review-desk__source">{suggestion.author}</code>
        ) : (
          <span
            className={cx(
              'review-desk__source',
              source === 'external'
                ? 'review-desk__source--external'
                : 'review-desk__source--placeholder',
            )}
          >
            {source === 'external' ? TEXT.review.sourceExternal : TEXT.review.sourcePlaceholder}
          </span>
        )}
      </h3>
      <p className="review-desk__rewrite">
        {runs.map((run, position) =>
          run.kind === 'removed' ? (
            <del key={position} className="review-desk__removed">
              {run.text}
            </del>
          ) : run.kind === 'added' ? (
            <ins key={position} className="review-desk__added">
              {run.text}
            </ins>
          ) : (
            <span key={position}>{run.text}</span>
          ),
        )}
      </p>
      {hasRemoved || hasAdded ? (
        <p className="review-desk__legend">
          {hasRemoved ? (
            <span className="review-desk__legend-removed">{TEXT.review.legendRemoved}</span>
          ) : null}
          {hasAdded ? (
            <span className="review-desk__legend-added">{TEXT.review.legendAdded}</span>
          ) : null}
        </p>
      ) : null}
      {suggestion.grounds !== null &&
      suggestion.grounds !== undefined &&
      suggestion.grounds.trim() !== '' ? (
        <p className="review-desk__suggestion-grounds">
          <span className="review-desk__suggestion-grounds-label">
            {TEXT.review.suggestionGrounds}
          </span>
          {suggestion.grounds}
        </p>
      ) : null}
    </section>
  )
}

/**
 * What the suggestion rests on: where the opinion is anchored, and the
 * material the suggestion cites.
 *
 * **The wire carries no reason a suggestion holds**, so the block shows what
 * the wire does carry — the identifiers the suggestion cites and the anchor's
 * state — and says so when a model's suggestion cites nothing. The row about
 * citations is drawn only where a model wrote a suggestion: before a run
 * there is nothing to cite, and a stand-in's placeholder cites nothing
 * (ui-spec §7.8).
 */
function GroundsBlock({
  opinion,
  anchorNumber,
}: {
  readonly opinion: ReviewOpinion
  readonly anchorNumber: number | null
}): JSX.Element {
  const suggestion = opinion.suggestion
  const source = suggestion === null ? null : suggestionSource(suggestion.author)
  const anchor =
    opinion.anchor_paragraph === null
      ? TEXT.review.anchorUnplaced
      : opinion.location_state === 'uncertain_location'
        ? TEXT.review.anchorUncertain
        : TEXT.review.anchorLocated(anchorNumber ?? opinion.anchor_paragraph)
  return (
    <section className="review-desk__block">
      <h3 className="review-desk__block-title">{TEXT.review.grounds}</h3>
      <p className="review-desk__grounds">{anchor}</p>
      {opinion.anchor_reason !== null ? (
        <p className="review-desk__grounds">{opinion.anchor_reason}</p>
      ) : null}
      {suggestion !== null && source === 'external' ? (
        suggestion.evidence_refs.length === 0 ? (
          <p className="review-desk__grounds">{TEXT.review.citesNone}</p>
        ) : (
          <>
            <p className="review-desk__grounds">
              {TEXT.review.cites(suggestion.evidence_refs.length)}
            </p>
            <ul className="review-desk__citations">
              {suggestion.evidence_refs.map((reference) => (
                <li key={reference}>
                  <code>{reference}</code>
                </li>
              ))}
            </ul>
          </>
        )
      ) : suggestion !== null && source === 'placeholder' ? (
        <p className="review-desk__grounds">{TEXT.review.citesPlaceholder}</p>
      ) : null}
    </section>
  )
}

/** The desk's note about where the data it draws came from. */
function DataSourceNote({ round }: { readonly round: WorkbenchRound }): JSX.Element {
  // **Only the live sentence remains.** The sample round is never drawn, so
  // the note names the service's round and the route it was read from.
  const sentence = TEXT.review.dataSource.live(round.projectId, round.versionId)
  return (
    <p className="review-desk__data-source" role="note">
      <Icon name="database" />
      {sentence}
    </p>
  )
}

/** What the desk is showing, and what it can do. */
export interface ReviewDeskViewProps {
  /**
   * The round, as the frame read it: its address, its opinions, its
   * manuscript, this page's record of the verdicts the service does not
   * hold, and the way to ask for the round again.
   */
  readonly round: ReviewRound
  /**
   * What the workspace's authorisation record authorises a real suggestion run
   * to send — the provider, the model, and the material's address.
   *
   * **Optional, and the desk says so when it is absent.** The record lives in
   * the workspace's `providers.json`; the service serves it through
   * `GET /review/authorisation`, and the workbench passes that answer here.
   * When it is `null` the desk draws the real mode as unaskable rather than
   * sending an ask that names no provider — an approval about a request
   * nobody authorised is a question about nothing.
   */
  readonly authorisation?: SuggestionAuthorisation | null
  /** Open the apply screen, where what applying would do is measured. */
  readonly onOpenApply?: () => void
  /** Ask the workbench to read its own batch again after a write. */
  readonly onChanged?: () => void
}

/** One decision that can still be taken back. */
interface UndoEntry {
  /** The opinion the decision was on. */
  readonly feedbackId: string
  /** The opinion's number in the round's order. */
  readonly ordinal: number
  /** The verdict that stood before the decision, or none. */
  readonly previous: StandingVerdict | null
  /** The verdict the decision wrote. */
  readonly made: StandingVerdict
}

/** How long a decision stays on offer to be taken back. */
const UNDO_SECONDS = 6

/**
 * The reasons a refusal is about the verdict itself.
 *
 * A refusal that names one of these means the service declined this verdict
 * and the opinion's stored verdict stands, so the page's own record of the
 * click is withdrawn. Any other failure — the service was not there, or has
 * no route for the write on this machine — is not a refusal of the verdict,
 * and the page's record is kept with a note saying where it lives.
 */
const VERDICT_REFUSALS: ReadonlySet<string> = new Set(['arguments_invalid', 'feedback_not_found'])

/** This page's record with one opinion's verdict put back as it stood. */
function withRestored(
  held: readonly DeskAction[],
  feedbackId: string,
  previous: StandingVerdict | null,
): readonly DeskAction[] {
  const rest = held.filter((entry) => entry.feedbackId !== feedbackId)
  return previous === null
    ? rest
    : [...rest, { feedbackId, verdict: previous.verdict, needsEvidence: previous.needsEvidence }]
}

/** What the sentence under the buttons says about the current opinion. */
function traySentence(
  standing: StandingVerdict | null,
  canAccept: boolean,
): { readonly text: string; readonly warn: boolean } {
  if (standing === null) {
    return canAccept
      ? { text: TEXT.review.meanOpen, warn: false }
      : { text: TEXT.review.meanNoSuggestion, warn: true }
  }
  switch (standing.verdict) {
    case 'accepted':
      return { text: TEXT.review.meanAccepted, warn: false }
    case 'partly_accepted':
      return { text: TEXT.review.meanPartly, warn: false }
    case 'rejected':
      return { text: TEXT.review.meanRejected, warn: false }
    case 'pending':
      return standing.needsEvidence
        ? { text: TEXT.review.meanNeedsEvidence, warn: false }
        : { text: TEXT.review.meanOpen, warn: false }
  }
}

type AssertionFilter = 'all' | 'nonpass' | 'flagged' | 'unknown' | 'clear'

const ASSERTION_FILTERS: readonly AssertionFilter[] = [
  'nonpass',
  'flagged',
  'unknown',
  'clear',
  'all',
]

const ASSERTION_ICONS: Readonly<Record<ScientificVerdict, 'info' | 'alert' | 'check'>> = {
  flagged: 'info',
  unknown: 'alert',
  clear: 'check',
}

function AssertionStatusChip({ verdict }: { readonly verdict: ScientificVerdict }): JSX.Element {
  return (
    <span
      className={cx(
        'review-desk__chip',
        verdict === 'flagged' && 'review-desk__chip--flagged',
        verdict === 'unknown' && 'review-desk__chip--unknown',
        verdict === 'clear' && 'review-desk__chip--clear',
      )}
    >
      <Icon name={ASSERTION_ICONS[verdict]} />
      {TEXT.review.assertions.verdicts[verdict]}
    </span>
  )
}

function AssertionRow({
  finding,
  expanded,
  onToggle,
  onGo,
}: {
  readonly finding: ScientificFinding
  readonly expanded: boolean
  readonly onToggle: () => void
  readonly onGo: (index: number) => void
}): JSX.Element {
  const ruleLabel =
    TEXT.review.assertions.rules[finding.rule_id as keyof typeof TEXT.review.assertions.rules] ??
    finding.rule_id
  const paragraph =
    finding.paragraph_number === null
      ? TEXT.review.unplaced
      : TEXT.review.assertions.paragraph(finding.paragraph_number)
  const detailId = `review-desk-assertion-${finding.finding_id}`
  return (
    <li
      className={cx(
        'review-desk__assertion',
        finding.verdict === 'flagged' && 'review-desk__assertion--flagged',
        finding.verdict === 'unknown' && 'review-desk__assertion--unknown',
        finding.verdict === 'clear' && 'review-desk__assertion--clear',
      )}
    >
      <button
        type="button"
        className="review-desk__assertion-link"
        aria-expanded={expanded}
        aria-controls={detailId}
        onClick={onToggle}
      >
        <span className="review-desk__assertion-bar" aria-hidden="true" />
        <span className="review-desk__assertion-rule">{ruleLabel}</span>
        <AssertionStatusChip verdict={finding.verdict} />
        <span className="review-desk__assertion-paragraph">{paragraph}</span>
        <span className="review-desk__assertion-claim">{finding.detail}</span>
        <Icon name="chevron" />
      </button>
      {expanded ? (
        <div className="review-desk__assertion-detail" id={detailId}>
          <p className="review-desk__assertion-detail-text">{finding.detail}</p>
          {finding.anchor_excerpt === '' ? null : (
            <p className="review-desk__assertion-excerpt">{finding.anchor_excerpt}</p>
          )}
          <div className="review-desk__assertion-foot">
            {finding.paragraph_index === null ? (
              <span className="review-desk__assertion-meta">
                {TEXT.review.assertions.unplacedNote}
              </span>
            ) : (
              <>
                <button
                  type="button"
                  className="review-desk__assertion-locate"
                  onClick={() => {
                    if (finding.paragraph_index !== null) {
                      onGo(finding.paragraph_index)
                    }
                  }}
                >
                  <Icon name="eye" />
                  {TEXT.review.assertions.locate(paragraph)}
                </button>
                <span className="review-desk__assertion-meta">
                  {TEXT.review.assertions.confidence(finding.extraction_confidence)}
                </span>
              </>
            )}
          </div>
        </div>
      ) : null}
    </li>
  )
}

function AssertionsPanel({
  report,
  available,
  onGo,
}: {
  readonly report: ScientificAssertionReport
  readonly available: boolean
  readonly onGo: (index: number) => void
}): JSX.Element {
  const [open, setOpen] = useState(false)
  const [filter, setFilter] = useState<AssertionFilter>('nonpass')
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(new Set())
  const [closedGroups, setClosedGroups] = useState<ReadonlySet<ScientificVerdict>>(new Set())
  const bodyId = 'review-desk-assertions-body'
  const flagged = report.flagged_count
  const unknown = report.unknown_count
  const clear = report.clear_count
  const total = flagged + unknown + clear
  const countFor = (name: AssertionFilter): number => {
    switch (name) {
      case 'all':
        return total
      case 'nonpass':
        return flagged + unknown
      case 'flagged':
        return flagged
      case 'unknown':
        return unknown
      case 'clear':
        return clear
    }
  }
  const filterLabel = (name: AssertionFilter): string => {
    switch (name) {
      case 'all':
        return TEXT.review.assertions.filterAll(countFor(name))
      case 'nonpass':
        return TEXT.review.assertions.filterNonpass(countFor(name))
      case 'flagged':
        return TEXT.review.assertions.filterFlagged(countFor(name))
      case 'unknown':
        return TEXT.review.assertions.filterUnknown(countFor(name))
      case 'clear':
        return TEXT.review.assertions.filterClear(countFor(name))
    }
  }
  const shown = report.findings.filter((finding) => {
    switch (filter) {
      case 'all':
        return true
      case 'nonpass':
        return finding.verdict !== 'clear'
      case 'flagged':
        return finding.verdict === 'flagged'
      case 'unknown':
        return finding.verdict === 'unknown'
      case 'clear':
        return finding.verdict === 'clear'
    }
  })
  const groups: Array<{
    readonly key: ScientificVerdict
    readonly items: readonly ScientificFinding[]
  }> = (['flagged', 'unknown', 'clear'] as const)
    .map((key) => ({
      key,
      items: shown.filter((finding) => finding.verdict === key),
    }))
    .filter((group) => group.items.length > 0)
  const toggleExpanded = (id: string): void => {
    setExpanded((held) => {
      const next = new Set(held)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }
  return (
    <section className="review-desk__assertions" aria-label={TEXT.review.assertions.title}>
      <div className="review-desk__assertions-bar">
        <button
          type="button"
          className="review-desk__assertions-toggle"
          aria-expanded={open}
          aria-controls={bodyId}
          aria-label={open ? TEXT.review.assertions.hide : TEXT.review.assertions.show}
          onClick={() => {
            setOpen(!open)
          }}
        >
          <Icon name="shield" />
          <span className="review-desk__assertions-title">{TEXT.review.assertions.title}</span>
          <span className="review-desk__assertions-summary">
            {TEXT.review.assertions.summary(flagged, unknown, clear)}
          </span>
          <span className="review-desk__assertions-count">{filterLabel(filter)}</span>
          <Icon name="chevron" />
        </button>
        <span className="review-desk__assertions-hint">
          {open ? TEXT.review.assertions.expandedHint : TEXT.review.assertions.collapsedHint}
        </span>
      </div>
      {!available ? (
        <p className="review-desk__assertions-empty" role="note">
          {TEXT.review.assertions.unavailable}
        </p>
      ) : null}
      {open && available ? (
        <div className="review-desk__assertions-body" id={bodyId}>
          <div
            className="review-desk__assertions-filters"
            role="group"
            aria-label={TEXT.review.assertions.filterLabel}
          >
            {ASSERTION_FILTERS.map((name) => (
              <button
                key={name}
                type="button"
                className={cx(
                  'review-desk__assertions-filter',
                  filter === name && 'review-desk__assertions-filter--on',
                )}
                aria-pressed={filter === name}
                onClick={() => {
                  setFilter(name)
                }}
              >
                {filterLabel(name)}
              </button>
            ))}
          </div>
          {groups.length === 0 ? (
            <p className="review-desk__assertions-empty">
              {report.findings.length === 0
                ? TEXT.review.assertions.empty
                : TEXT.review.assertions.emptyFilter}
            </p>
          ) : (
            groups.map((group) => (
              <details
                key={group.key}
                className="review-desk__assertion-group"
                open={!closedGroups.has(group.key)}
                onToggle={(event) => {
                  const isOpen = event.currentTarget.open
                  setClosedGroups((held) => {
                    const next = new Set(held)
                    if (isOpen) {
                      next.delete(group.key)
                    } else {
                      next.add(group.key)
                    }
                    return next
                  })
                }}
              >
                <summary className="review-desk__assertion-group-head">
                  <span className="review-desk__assertion-group-title">
                    <AssertionStatusChip verdict={group.key} />
                    <span className="review-desk__assertion-group-count">
                      {TEXT.review.assertions.groupCount(group.items.length)}
                    </span>
                  </span>
                  <Icon name="chevron" />
                </summary>
                <div className="review-desk__assertion-group-body">
                  <ul
                    className="review-desk__assertions-list"
                    aria-label={TEXT.review.assertions.listLabel}
                  >
                    {group.items.map((finding) => (
                      <AssertionRow
                        key={finding.finding_id}
                        finding={finding}
                        expanded={expanded.has(finding.finding_id)}
                        onToggle={() => {
                          toggleExpanded(finding.finding_id)
                        }}
                        onGo={onGo}
                      />
                    ))}
                  </ul>
                </div>
              </details>
            ))
          )}
        </div>
      ) : null}
    </section>
  )
}

/** The breakpoint where the decision card folds into a right-hand drawer. */
const NARROW_DESK_QUERY = '(max-width: 73.75rem)'

/** Whether the window is narrow enough for the drawer layout. */
function narrowDesk(): boolean {
  if (typeof window === 'undefined') return false
  if (typeof window.matchMedia === 'function') {
    try {
      return window.matchMedia(NARROW_DESK_QUERY).matches
    } catch {
      // A browser that refuses the query stays on the split layout.
    }
  }
  return false
}

export function ReviewDeskView({
  round,
  authorisation = null,
  onOpenApply,
  onChanged,
}: ReviewDeskViewProps): JSX.Element {
  const { opinions, manuscript, assertions, assertionsFromService, actions, setActions } = round
  const [activeId, setActiveId] = useState<string | null>(null)
  // The manuscript whose reading position carries no opinion at all. The
  // desk then shows no opinion rather than leaving the previous one selected
  // above the fold; a different manuscript has not been scrolled yet, so the
  // flag stops applying without a reset effect.
  const [clearedFor, setClearedFor] = useState<string | null>(null)
  const noOpinionHere = clearedFor === manuscript.sha256
  // Where the outline last went, and the manuscript it went into: null when
  // the reader has not used it, or chose an opinion since. An index names a
  // different paragraph in another manuscript, so a jump into a manuscript
  // that is no longer on the desk marks nothing.
  const [jump, setJump] = useState<{
    readonly sha256: string
    readonly index: number
  } | null>(null)
  const located = jump !== null && jump.sha256 === manuscript.sha256 ? jump.index : null
  const [filter, setFilter] = useState<OpinionFilter>('all')
  const [narrow, setNarrow] = useState(() => narrowDesk())
  const [focusMode, setFocusMode] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [posting, setPosting] = useState(false)
  const [rejection, setRejection] = useState<{
    readonly reason: string
    readonly message: string
    readonly opinion: ReviewOpinion
    readonly made: StandingVerdict
  } | null>(null)
  const [undoStack, setUndoStack] = useState<readonly UndoEntry[]>([])
  const undoRef = useRef<readonly UndoEntry[]>([])
  // The row whose inline menu is open: one at a time, and none at rest.
  const [inlineId, setInlineId] = useState<string | null>(null)
  const focusCurrentRow = useRef(false)
  const focusToggleRef = useRef<HTMLButtonElement | null>(null)
  const readingExpandRef = useRef<HTMLButtonElement | null>(null)
  const drawerTriggerRef = useRef<HTMLButtonElement | null>(null)
  const drawerCloseRef = useRef<HTMLButtonElement | null>(null)
  const drawerPanelRef = useRef<HTMLDivElement | null>(null)
  const refocusToggle = useRef(false)
  const refocusDrawerTrigger = useRef(false)
  // The source is the frame's, so the settings popover and the two buttons below are one choice.
  const [suggestSource, setSuggestSource] = useSuggestionSource()
  // The model the reader chose in the picker; the run names it, and the
  // service ignores the name until the backend card makes it honour it.
  const { selected: chosenModel } = useModels()
  const chosenModelId = chosenModel?.id ?? null
  const suggestMode = runnableSuggestionSource(suggestSource, authorisation !== null)
  const [suggestRun, setSuggestRun] = useState<ReviewSuggestRun | null>(null)
  const [suggestFailure, setSuggestFailure] = useState<string | null>(null)
  const [suggestRefusal, setSuggestRefusal] = useState<string | null>(null)
  const [suggesting, setSuggesting] = useState(false)
  const paneRef = useRef<HTMLDivElement | null>(null)
  const bodyRef = useRef<HTMLDivElement | null>(null)
  const listRef = useRef<HTMLOListElement | null>(null)
  const rowsRef = useRef<Map<number, HTMLElement>>(new Map())
  // The scrollTop a desk-driven scroll is heading for, or null when the
  // reader's own scroll is the one being read. A scroll event that lands on
  // the target is the desk's own move and must not re-derive the active
  // opinion; a scroll that moves away from it is the reader's.
  const programmaticScroll = useRef<number | null>(null)
  const initialScrollFor = useRef<string | null>(null)
  const undoTimer = useRef<number | null>(null)
  const roundIdentity =
    round.round === null ? null : `${round.round.projectId}/${round.round.versionId}`
  const lastRoundIdentity = useRef<string | null>(roundIdentity)

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return
    const query = window.matchMedia(NARROW_DESK_QUERY)
    const sync = (): void => {
      setNarrow(query.matches)
      if (query.matches) {
        setFocusMode(false)
      } else {
        setDrawerOpen(false)
      }
    }
    if (typeof query.addEventListener === 'function') {
      query.addEventListener('change', sync)
      return () => {
        query.removeEventListener('change', sync)
      }
    }
    query.addListener(sync)
    return () => {
      query.removeListener(sync)
    }
  }, [])

  useEffect(() => {
    if (drawerOpen) {
      drawerCloseRef.current?.focus()
    }
  }, [drawerOpen])

  useEffect(() => {
    if (refocusToggle.current) {
      refocusToggle.current = false
      focusToggleRef.current?.focus()
    }
  }, [focusMode])

  useEffect(() => {
    if (!drawerOpen && refocusDrawerTrigger.current) {
      refocusDrawerTrigger.current = false
      drawerTriggerRef.current?.focus()
    }
  }, [drawerOpen])

  const visible = useMemo(
    () => visibleOpinions(opinions.opinions, actions, filter),
    [opinions, actions, filter],
  )
  const active = noOpinionHere
    ? null
    : (visible.find((opinion) => opinion.feedback_id === activeId) ?? visible[0] ?? null)
  const activeStanding = active === null ? null : standingVerdict(active, actions)
  const openCount = useMemo(
    () => visibleOpinions(opinions.opinions, actions, 'open').length,
    [opinions, actions],
  )
  const allDecided = opinions.opinions.length > 0 && openCount === 0
  const hasOpinions = opinions.opinions.length > 0
  const counts = useMemo(() => {
    let accepted = 0
    let partly = 0
    let rejected = 0
    let needsEvidence = 0
    for (const opinion of opinions.opinions) {
      const key = verdictKey(standingVerdict(opinion, actions))
      if (key === 'accepted') accepted += 1
      else if (key === 'partly_accepted') partly += 1
      else if (key === 'rejected') rejected += 1
      else if (key === 'needs_evidence') needsEvidence += 1
    }
    return { accepted, partly, rejected, needsEvidence }
  }, [opinions, actions])
  const appliedZero =
    round.current?.applied === true &&
    round.current.appliedCount !== null &&
    round.current.appliedCount !== undefined &&
    round.current.appliedCount === 0
  const outline = useMemo(() => outlineEntries(manuscript.blocks), [manuscript.blocks])
  // The opinion each visible block carries, keyed by the block's canonical
  // key. A table block is keyed once even when several of its cell
  // paragraphs carry opinions; the first opinion in the round's order wins,
  // as the paragraph equality did before.
  const anchoredByBlock = useMemo(() => {
    const map = new Map<number, ReviewOpinion>()
    for (const opinion of opinions.opinions) {
      const block = blockForAnchor(manuscript.blocks, opinion.anchor_paragraph)
      if (block !== null) {
        const key = blockKey(block)
        if (!map.has(key)) {
          map.set(key, opinion)
        }
      }
    }
    return map
  }, [manuscript.blocks, opinions.opinions])

  /** Put the block in the middle of the pane, with context above and below. */
  const scrollToParagraph = useCallback((index: number): void => {
    const pane = paneRef.current
    const row = rowsRef.current.get(index)
    if (pane === null || row === undefined) {
      return
    }
    const paneRect = pane.getBoundingClientRect()
    const rowRect = row.getBoundingClientRect()
    const paneHeight = pane.clientHeight > 0 ? pane.clientHeight : paneRect.height
    const rowTop = rowRect.top - paneRect.top - pane.clientTop + pane.scrollTop
    const target = paneHeight > 0 ? rowTop - (paneHeight - rowRect.height) / 2 : rowTop
    const max = Math.max(0, pane.scrollHeight - paneHeight)
    const next = Math.min(Math.max(0, target), max)
    if (next === pane.scrollTop) {
      return
    }
    // This scroll is the desk's own move, not the reader's eye; the scroll
    // handler lets it pass without re-deriving the active opinion from it.
    programmaticScroll.current = next
    pane.scrollTop = next
  }, [])

  /** Mark a paragraph from an assertion finding and bring it into view. */
  const goToParagraph = useCallback(
    (index: number): void => {
      setJump({ sha256: manuscript.sha256, index })
      scrollToParagraph(index)
    },
    [manuscript.sha256, scrollToParagraph],
  )

  /** Put the opinion's block in the middle of the pane. */
  const scrollToOpinion = useCallback(
    (opinion: ReviewOpinion): void => {
      const block = blockForAnchor(manuscript.blocks, opinion.anchor_paragraph)
      if (block === null) {
        return
      }
      scrollToParagraph(blockKey(block))
    },
    [manuscript.blocks, scrollToParagraph],
  )

  /** Make an opinion the current one, and bring its block into view. */
  const select = useCallback(
    (opinion: ReviewOpinion): void => {
      setClearedFor(null)
      setActiveId(opinion.feedback_id)
      setJump(null)
      scrollToOpinion(opinion)
    },
    [scrollToOpinion],
  )

  /** Bring a heading's paragraph into view, and mark where the outline went. */
  const goTo = useCallback(
    (entry: OutlineEntry): void => {
      setJump({ sha256: manuscript.sha256, index: entry.index })
      scrollToParagraph(entry.index)
    },
    [manuscript.sha256, scrollToParagraph],
  )

  // The default selection is brought into view once per manuscript, so the
  // first opinion on the desk is the one the pane is showing rather than one
  // above the fold. A filter change keeps the current item and does not
  // scroll the manuscript back to the top.
  useEffect(() => {
    if (active === null) return
    if (initialScrollFor.current === manuscript.sha256) return
    initialScrollFor.current = manuscript.sha256
    scrollToOpinion(active)
  }, [active, manuscript.sha256, scrollToOpinion])

  // The decision column starts at its top when the opinion on the desk
  // changes, so a reader meets the comment before the buttons.
  useEffect(() => {
    const body = bodyRef.current
    if (body !== null) {
      body.scrollTop = 0
    }
  }, [active?.feedback_id])

  /**
   * The eye's opinion: the nearest visible block to the pane's centre that
   * carries one.
   *
   * **The centre, not the top edge.** A paragraph that only peeks over the
   * top edge is not what the reader is looking at; the block at the middle
   * of the pane is. The walk stays inside the visible pane, so an opinion
   * below the fold is not selected merely because it is next in document
   * order. When no visible block carries an opinion, the desk clears the
   * current one rather than leaving the previous opinion selected above the
   * fold; an opinion the filter hides still stops the walk and leaves the
   * current one alone, as before.
   */
  const onScroll = useCallback((): void => {
    const pane = paneRef.current
    if (pane === null) {
      return
    }
    const target = programmaticScroll.current
    if (target !== null) {
      if (Math.abs(pane.scrollTop - target) <= 1) {
        return
      }
      programmaticScroll.current = null
    }
    const paneRect = pane.getBoundingClientRect()
    const paneHeight = pane.clientHeight > 0 ? pane.clientHeight : paneRect.height
    const boxes: Array<{ index: number; top: number; bottom: number }> = []
    for (const row of rowsRef.current.values()) {
      const index = Number(row.dataset.paragraphIndex)
      const box = row.getBoundingClientRect()
      boxes.push({ index, top: box.top - paneRect.top, bottom: box.bottom - paneRect.top })
    }
    boxes.sort((left, right) => left.top - right.top)
    const seen = opinionParagraphInView(boxes, anchoredByBlock, paneHeight / 2, paneHeight)
    if (seen === null) {
      setClearedFor(manuscript.sha256)
      return
    }
    const anchored = anchoredByBlock.get(seen) ?? null
    if (anchored === null) {
      return
    }
    // An opinion the filtered list does not show leaves the current one
    // alone, as a manuscript that carries no opinion from the eye to its
    // end already does.
    if (!visible.some((opinion) => opinion.feedback_id === anchored.feedback_id)) {
      return
    }
    setClearedFor(null)
    if (anchored.feedback_id !== active?.feedback_id) {
      setActiveId(anchored.feedback_id)
    }
  }, [anchoredByBlock, active?.feedback_id, manuscript.sha256, visible])

  const measure = useCallback((index: number, element: HTMLElement | null): void => {
    if (element === null) {
      rowsRef.current.delete(index)
    } else {
      rowsRef.current.set(index, element)
    }
  }, [])

  /**
   * Replace the stack of decisions that can be taken back.
   *
   * **The ref is what a handler reads.** A reader may press a verdict and
   * the U key faster than React re-renders; a handler that read the state
   * from the render it was drawn in would find the stack it had before the
   * press, and the decision would not be taken back.
   */
  const setUndo = useCallback((next: readonly UndoEntry[]): void => {
    undoRef.current = next
    setUndoStack(next)
  }, [])

  /** Keep the offer to take a decision back for a few seconds. */
  const armUndo = useCallback((): void => {
    if (undoTimer.current !== null) {
      window.clearTimeout(undoTimer.current)
    }
    undoTimer.current = window.setTimeout(() => {
      setUndo([])
      undoTimer.current = null
    }, UNDO_SECONDS * 1000)
  }, [setUndo])

  useEffect(
    () => () => {
      if (undoTimer.current !== null) {
        window.clearTimeout(undoTimer.current)
      }
    },
    [],
  )

  useEffect(() => {
    if (lastRoundIdentity.current === roundIdentity) {
      return
    }
    lastRoundIdentity.current = roundIdentity
    setActiveId(null)
    setClearedFor(null)
    setJump(null)
    setFilter('all')
    setFocusMode(false)
    setDrawerOpen(false)
    setRejection(null)
    setInlineId(null)
    setSuggestRun(null)
    setSuggestFailure(null)
    setSuggestRefusal(null)
    setSuggesting(false)
    setUndo([])
    if (undoTimer.current !== null) {
      window.clearTimeout(undoTimer.current)
      undoTimer.current = null
    }
    programmaticScroll.current = null
    initialScrollFor.current = null
  }, [roundIdentity, setUndo])

  /** Record one verdict, and hand the position to the next opinion waiting. */
  const decide = useCallback(
    (opinion: ReviewOpinion, made: StandingVerdict): void => {
      const previous = standingVerdict(opinion, actions)
      const ordinal = opinions.opinions.indexOf(opinion) + 1
      const entry: DeskAction = {
        feedbackId: opinion.feedback_id,
        verdict: made.verdict,
        needsEvidence: made.needsEvidence,
      }
      const nextActions = [...actions.filter((held) => held.feedbackId !== entry.feedbackId), entry]
      // The record is written from the record itself, so a second decision
      // pressed before the first one has been drawn does not replace it.
      setActions((held) => [
        ...held.filter((other) => other.feedbackId !== entry.feedbackId),
        entry,
      ])
      setUndo([...undoRef.current, { feedbackId: entry.feedbackId, ordinal, previous, made }])
      armUndo()
      setPosting(true)
      setRejection(null)
      const following = nextOpenOpinion(opinions.opinions, nextActions, entry.feedbackId)
      if (following !== null) {
        select(following)
      }
      void recordDecision(round.round?.projectId ?? '', {
        feedback_id: entry.feedbackId,
        verdict: entry.verdict,
        operator: REVIEW_OPERATOR,
        needs_evidence: entry.needsEvidence,
      })
        .then(() => {
          round.readAgain()
          onChanged?.()
        })
        .catch((error: unknown) => {
          if (error instanceof ApiRefusal && VERDICT_REFUSALS.has(error.reason)) {
            // The service declined this verdict: the opinion's stored verdict
            // stands, so this page's record of the click is withdrawn and the
            // decision is no longer on offer to be taken back.
            setActions((held) => withRestored(held, entry.feedbackId, previous))
            setUndo(
              undoRef.current.filter(
                (undo) => undo.feedbackId !== entry.feedbackId || undo.made !== made,
              ),
            )
            setRejection({ reason: error.reason, message: error.message, opinion, made })
          }
        })
        .finally(() => {
          setPosting(false)
        })
    },
    [actions, armUndo, onChanged, opinions, round, select, setActions, setUndo],
  )

  /**
   * Record a verdict chosen from a row's inline control.
   *
   * **The same `decide`, and nothing else.** The service write, the undo
   * stack, the refusal handling and the move to the next open opinion are
   * one code path; what this adds is the list's own concern — the menu
   * closes, and focus goes to the row the desk has moved to.
   */
  const decideInline = useCallback(
    (opinion: ReviewOpinion, made: StandingVerdict): void => {
      setInlineId(null)
      focusCurrentRow.current = true
      decide(opinion, made)
    },
    [decide],
  )

  // A verdict chosen from a row's inline menu closes the menu, and the row
  // may have left the list — the open filter drops a decided row — so focus
  // would fall to the document. It goes to the row that is now current, the
  // next opinion waiting, and a keyboard reader keeps their place in the
  // list. Where the list has no row left, there is nothing to hold focus.
  useEffect(() => {
    if (!focusCurrentRow.current) {
      return
    }
    focusCurrentRow.current = false
    listRef.current
      ?.querySelector<HTMLButtonElement>('.review-desk__opinion-button[aria-current="true"]')
      ?.focus()
  })

  /** Take the last decision back. */
  const undo = useCallback((): void => {
    const stack = undoRef.current
    const entry = stack[stack.length - 1]
    if (entry === undefined || posting) {
      return
    }
    setUndo(stack.slice(0, -1))
    armUndo()
    setActions((held) => withRestored(held, entry.feedbackId, entry.previous))
    setRejection(null)
    const opinion = opinions.opinions.find((held) => held.feedback_id === entry.feedbackId)
    if (opinion !== undefined) {
      select(opinion)
    }
    // The service lets a later verdict overwrite the standing one, so the
    // previous verdict is written again; where there was none, the opinion
    // goes back to waiting.
    const restored = entry.previous ?? { verdict: 'pending' as const, needsEvidence: false }
    setPosting(true)
    void recordDecision(round.round?.projectId ?? '', {
      feedback_id: entry.feedbackId,
      verdict: restored.verdict,
      operator: REVIEW_OPERATOR,
      needs_evidence: restored.needsEvidence,
    })
      .then(() => {
        round.readAgain()
        onChanged?.()
      })
      .catch(() => {
        // Nothing to show here: the page's own record already says what
        // stands, and the opinion's row says whether the service holds it.
      })
      .finally(() => {
        setPosting(false)
      })
  }, [armUndo, onChanged, opinions, posting, round, select, setActions, setUndo])

  /**
   * Ask for one approval per locatable opinion, and return the ids the service
   * minted, keyed by the opinion's `feedback_id`.
   *
   * **The ask comes first, and it is one request per opinion.** ADR-0006's
   * consent is per request, so a batch of opinions is a batch of questions;
   * the loop spends each approval against the opinion it was asked for. The
   * ids are presented to `POST /review/suggest` rather than kept here — the
   * desk holds where the reader is, not consents.
   *
   * **No approval is minted here.** Each ask is the service's own
   * `POST /approvals`, with the body the approval's digest is computed over;
   * a failure at any point stops the walk, so no opinion is asked twice and
   * none is left holding an id nobody granted.
   */
  const askApprovals = useCallback(async (): Promise<Record<string, string>> => {
    const asked: Record<string, string> = {}
    for (const opinion of opinions.opinions.filter(locatable)) {
      const requested = await api.post<ApprovalRequested>(
        APPROVAL_REQUEST_PATH,
        suggestionApprovalBody({
          rootId: authorisation?.rootId ?? '',
          resourceKey: authorisation?.resourceKey ?? '',
          expiresAt: suggestionExpiry(),
          provider: authorisation?.provider ?? '',
          model: authorisation?.model ?? '',
          excerpts: [suggestionExcerpt(opinion)],
          purpose: SUGGESTION_PURPOSE,
        }),
      )
      const approvalId = requested.approval.approval_id ?? ''
      // **The grant comes between the ask and the run.** A run may spend only
      // an approval that is granted (`src/labcairn/runtime/operation.py`), so
      // an id handed straight to `POST /review/suggest` is refused for every
      // opinion and records nothing. A refusal here stops the walk the same
      // way a refused ask does — no opinion runs on a consent nobody gave.
      await api.post<ApprovalGranted>(approvalGrantPath(approvalId))
      asked[opinion.feedback_id] = approvalId
    }
    return asked
  }, [opinions, authorisation])

  const onRunSuggestions = useCallback(
    (mode: SuggestMode): void => {
      setSuggesting(true)
      setSuggestFailure(null)
      setSuggestRefusal(null)
      const run =
        mode === 'real'
          ? askApprovals().then((approvalIds) =>
              runSuggestionLoop({
                project_id: round.round?.projectId ?? '',
                version_id: round.round?.versionId ?? '',
                mode,
                approval_ids: approvalIds,
                model_id: chosenModelId,
              }),
            )
          : runSuggestionLoop({
              project_id: round.round?.projectId ?? '',
              version_id: round.round?.versionId ?? '',
              mode,
              model_id: chosenModelId,
            })
      void run
        .then((result: ReviewSuggestRun) => {
          setSuggestRun(result)
          // The run's answer is one opinion's record; the list the desk draws
          // is the round read again, by the frame.
          round.readAgain()
          onChanged?.()
        })
        .catch((error: unknown) => {
          setSuggestRun(null)
          if (error instanceof ApiRefusal) {
            setSuggestRefusal(error.reason)
            setSuggestFailure(error.message)
          } else {
            setSuggestRefusal(null)
            setSuggestFailure(error instanceof Error ? error.message : String(error))
          }
        })
        .finally(() => {
          setSuggesting(false)
        })
    },
    [round, askApprovals, chosenModelId, onChanged],
  )

  const focusManuscript = (): void => {
    refocusToggle.current = true
    setFocusMode(true)
  }

  const expandDecision = (): void => {
    refocusToggle.current = true
    setFocusMode(false)
  }

  const closeDrawer = useCallback((): void => {
    refocusDrawerTrigger.current = true
    setDrawerOpen(false)
  }, [])

  const onDrawerKeyDown = (event: KeyboardEvent<HTMLDivElement>): void => {
    if (event.key === 'Escape') {
      event.preventDefault()
      event.stopPropagation()
      closeDrawer()
      return
    }
    if (event.key !== 'Tab') {
      return
    }
    const panel = drawerPanelRef.current
    if (panel === null) {
      return
    }
    const focusable = [
      ...panel.querySelectorAll<HTMLElement>(
        'button:not(:disabled), [href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
      ),
    ]
    if (focusable.length === 0) {
      return
    }
    const first = focusable[0]
    const last = focusable[focusable.length - 1]
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault()
      last?.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first?.focus()
    }
  }

  /** J and K walk the rows the timeline shows, and only those. */
  const onDeskKeyDown = (event: KeyboardEvent<HTMLElement>): void => {
    if (event.ctrlKey || event.metaKey || event.altKey) {
      return
    }
    const target = event.target
    if (
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement
    ) {
      return
    }
    if (event.key === 'u' || event.key === 'U') {
      event.preventDefault()
      undo()
      return
    }
    if (event.key !== 'j' && event.key !== 'k' && event.key !== 'J' && event.key !== 'K') {
      return
    }
    if (visible.length === 0) {
      return
    }
    const key = event.key.toLowerCase()
    const index = visible.findIndex((opinion) => opinion.feedback_id === active?.feedback_id)
    const next =
      key === 'j' ? Math.min(index + 1, visible.length - 1) : Math.max(index < 0 ? 0 : index - 1, 0)
    const opinion = visible[next]
    if (opinion === undefined) {
      return
    }
    event.preventDefault()
    select(opinion)
    if (target instanceof Element && listRef.current?.contains(target) === true) {
      listRef.current
        ?.querySelectorAll<HTMLButtonElement>('.review-desk__opinion-button')
        [next]?.focus()
    }
  }

  /** Show the rows a filter names, keeping the current item when it remains. */
  const showFilter = (next: OpinionFilter): void => {
    setFilter(next)
    setInlineId(null)
    const nextVisible = visibleOpinions(opinions.opinions, actions, next)
    if (nextVisible.some((opinion) => opinion.feedback_id === active?.feedback_id)) {
      return
    }
    const first = nextVisible[0]
    if (first !== undefined) {
      select(first)
    }
  }

  const latestUndo = undoStack[undoStack.length - 1]
  const canAccept = active !== null && active.suggestion !== null
  const sentence =
    active === null
      ? { text: TEXT.review.meanPickOpinion, warn: false }
      : traySentence(activeStanding, canAccept)
  const heldHere = active !== null && activeStanding !== null && active.decision === null
  const activeOrdinal = active === null ? 0 : opinions.opinions.indexOf(active) + 1
  const activeBlock =
    active === null ? null : blockForAnchor(manuscript.blocks, active.anchor_paragraph)
  const activeBlockKey = activeBlock === null ? null : blockKey(activeBlock)
  const activeParagraphNumber =
    active === null || active.anchor_paragraph === null
      ? null
      : (visibleNumberForAnchor(manuscript.blocks, active.anchor_paragraph) ??
        active.anchor_paragraph)
  const activePlace =
    activeParagraphNumber === null
      ? TEXT.review.unplaced
      : TEXT.review.paragraph(activeParagraphNumber)
  const activeStatus = verdictKey(activeStanding)
  const activeStatusLabel = verdictLabel(activeStatus)
  const decidedCount = opinions.opinions.length - openCount
  const assertionsSummary = TEXT.review.assertions.summary(
    assertions.flagged_count,
    assertions.unknown_count,
    assertions.clear_count,
  )
  const toplineSummary = hasOpinions
    ? TEXT.review.topline.summary(opinions.opinions.length, decidedCount, assertionsSummary)
    : TEXT.review.topline.summaryNoOpinions(assertionsSummary)
  const isPdf = manuscript.source_kind === 'pdf'
  const acceptedLike = counts.accepted + counts.partly
  const stateChip: {
    readonly tone: 'ok' | 'warn' | 'info' | 'neutral'
    readonly icon: IconName
    readonly label: string
  } = !hasOpinions
    ? {
        tone: 'neutral',
        icon: isPdf ? 'file' : 'book',
        label: isPdf ? TEXT.review.topline.pdfEmpty : TEXT.review.topline.noOpinions,
      }
    : appliedZero && allDecided
      ? {
          tone: 'warn',
          icon: 'alert',
          label:
            counts.needsEvidence > 0
              ? TEXT.review.topline.zeroWriteMixed
              : TEXT.review.topline.appliedZero,
        }
      : allDecided
        ? counts.needsEvidence > 0
          ? { tone: 'warn', icon: 'clock', label: TEXT.review.topline.mixed }
          : { tone: 'ok', icon: 'check', label: TEXT.review.topline.done }
        : { tone: 'info', icon: 'clock', label: TEXT.review.topline.inProgress }
  const doneDetail =
    counts.needsEvidence > 0
      ? TEXT.review.doneDetailMixed(acceptedLike, counts.rejected, counts.needsEvidence)
      : TEXT.review.doneDetail
  const reasonId = `review-desk-reason-${active?.feedback_id ?? 'none'}`

  if (round.failed) {
    return (
      <RoundReadFailure label={TEXT.review.label} message={round.error} onRetry={round.readAgain} />
    )
  }
  // **No sample round is drawn while reading, or when there is none.** The
  // screen used to start on the fixture's round and swap to the reader's own
  // when the read landed, so content the reader was looking at disappeared
  // back into sample data. A pending read and an empty workspace each get
  // their own state.
  if (!round.landed) {
    return <RoundReadPending label={TEXT.review.label} />
  }
  if (round.round === null) {
    return <RoundReadEmpty label={TEXT.review.label} />
  }

  const stepOpinion = (delta: number): void => {
    if (opinions.opinions.length === 0) {
      return
    }
    const index =
      active === null
        ? 0
        : opinions.opinions.findIndex((opinion) => opinion.feedback_id === active.feedback_id)
    const next =
      opinions.opinions[(index + delta + opinions.opinions.length) % opinions.opinions.length]
    if (next !== undefined) {
      select(next)
    }
  }

  const retryRejection = (): void => {
    if (rejection === null) {
      return
    }
    const retried = rejection
    setRejection(null)
    decide(retried.opinion, retried.made)
  }

  const readingBar =
    focusMode && hasOpinions ? (
      <div className="review-desk__reading-bar">
        <div className="review-desk__reading-bar-main">
          {active === null ? null : <VerdictChip standing={activeStanding} large />}
          <span className="review-desk__reading-bar-text">
            {active === null
              ? TEXT.review.opinionDetailEmpty
              : TEXT.review.readingBar(activeOrdinal, opinionSummary(active))}
          </span>
        </div>
        <button
          ref={readingExpandRef}
          type="button"
          className="review-desk__ghost-button review-desk__ghost-button--small"
          onClick={expandDecision}
        >
          <Icon name="eye" />
          {TEXT.review.expandDecision}
        </button>
      </div>
    ) : null

  const decisionCard = (variant: 'inline' | 'drawer'): JSX.Element => {
    const isDrawer = variant === 'drawer'
    return (
      <aside
        className={cx('review-desk__decision', isDrawer && 'review-desk__decision--drawer')}
        aria-label={TEXT.review.decision}
      >
        <header className="review-desk__decision-head">
          <h2 className="review-desk__title">
            {active === null
              ? TEXT.review.opinionDetailEmpty
              : TEXT.review.decisionTitle(activeOrdinal, opinions.opinions.length)}
          </h2>
          <div className="review-desk__decision-actions">
            {isDrawer ? (
              <button
                ref={drawerCloseRef}
                type="button"
                className="review-desk__icon-button"
                aria-label={TEXT.review.closeDrawer}
                title={TEXT.review.closeDrawer}
                onClick={closeDrawer}
              >
                <Icon name="x" />
              </button>
            ) : (
              <>
                <button
                  type="button"
                  className="review-desk__icon-button"
                  aria-label={TEXT.review.previousOpinion}
                  title={TEXT.review.previousOpinion}
                  disabled={opinions.opinions.length < 2}
                  onClick={() => {
                    stepOpinion(-1)
                  }}
                >
                  <Icon name="back" />
                </button>
                <button
                  type="button"
                  className="review-desk__icon-button"
                  aria-label={TEXT.review.nextOpinion}
                  title={TEXT.review.nextOpinion}
                  disabled={opinions.opinions.length < 2}
                  onClick={() => {
                    stepOpinion(1)
                  }}
                >
                  <Icon name="send" />
                </button>
                <button
                  type="button"
                  className="review-desk__icon-button"
                  aria-label={TEXT.review.collapseDecision}
                  title={TEXT.review.focusManuscript}
                  onClick={focusManuscript}
                >
                  <Icon name="book" />
                </button>
              </>
            )}
          </div>
        </header>

        <div className="review-desk__decision-body" ref={isDrawer ? undefined : bodyRef}>
          <div className="review-desk__status-line">
            <VerdictChip standing={activeStanding} large />
            {active === null ? null : (
              <span className="review-desk__status-meta">
                {TEXT.review.statusMeta(activeOrdinal, activePlace)}
              </span>
            )}
          </div>

          {allDecided ? (
            <div className="review-desk__done">
              <div className="review-desk__done-text">
                <strong>{TEXT.review.allDecided(opinions.opinions.length)}</strong>
                <p>{doneDetail}</p>
              </div>
              <button
                type="button"
                className="review-desk__primary-button review-desk__primary-button--small"
                onClick={onOpenApply}
              >
                <Icon name="send" />
                {TEXT.review.applyAndExport}
              </button>
            </div>
          ) : (
            <p className="review-desk__inline-notice review-desk__inline-notice--warn">
              <Icon name="clock" />
              <span>
                {TEXT.review.pendingNotice(openCount, decidedCount, opinions.opinions.length)}
              </span>
            </p>
          )}

          {appliedZero ? (
            <div
              className="review-desk__inline-notice review-desk__inline-notice--warn"
              role="note"
            >
              <Icon name="alert" />
              <div>
                <strong>{TEXT.review.appliedZero.title}</strong>
                <p>
                  {TEXT.review.appliedZero.body(
                    acceptedLike,
                    counts.rejected,
                    counts.needsEvidence,
                  )}
                </p>
              </div>
            </div>
          ) : null}

          {openCount > 0 ? (
            <SuggestionLoopPanel
              run={suggestRun}
              failure={suggestFailure}
              refusedReason={suggestRefusal}
              busy={suggesting}
              mode={suggestMode}
              realAsked={authorisation !== null}
              onModeChange={setSuggestSource}
              onRun={() => {
                onRunSuggestions(suggestMode)
              }}
              onRetry={() => {
                onRunSuggestions(suggestMode)
              }}
              onSwitchToSubstitute={() => {
                setSuggestSource('substitute')
                onRunSuggestions('substitute')
              }}
            />
          ) : null}

          {rejection !== null ? (
            <div className="review-desk__refusal-banner" role="alert">
              <Icon name="alert" />
              <div className="review-desk__refusal-content">
                <strong>{TEXT.review.refusedTitle}</strong>
                <p>
                  {TEXT.review.refused}
                  {rejection.reason}: {rejection.message}
                </p>
                <div className="review-desk__refusal-actions">
                  <button
                    type="button"
                    className="review-desk__ghost-button review-desk__ghost-button--small"
                    onClick={retryRejection}
                  >
                    {TEXT.review.retry}
                  </button>
                  <button
                    type="button"
                    className="review-desk__ghost-button review-desk__ghost-button--small"
                    onClick={() => {
                      setRejection(null)
                    }}
                  >
                    {TEXT.review.dismiss}
                  </button>
                </div>
              </div>
            </div>
          ) : null}

          {active === null ? (
            !allDecided ? (
              <div className="review-desk__decision-empty review-desk__decision-empty--quiet">
                <p className="review-desk__decision-empty-title">{TEXT.review.pickOpinion.title}</p>
                <p className="review-desk__decision-empty-body">{TEXT.review.pickOpinion.body}</p>
              </div>
            ) : null
          ) : (
            <>
              <section className="review-desk__block">
                <h3 className="review-desk__block-title">{TEXT.review.comment}</h3>
                <blockquote className="review-desk__comment">{active.comment_text}</blockquote>
              </section>
              <RewriteBlock opinion={active} />
              <GroundsBlock
                opinion={active}
                anchorNumber={visibleNumberForAnchor(manuscript.blocks, active.anchor_paragraph)}
              />
            </>
          )}
        </div>

        <footer className="review-desk__tray">
          <div className="review-desk__status-meaning">
            {active === null ? null : <VerdictChip standing={activeStanding} />}
            <p
              id={reasonId}
              className={cx(
                'review-desk__tray-note',
                sentence.warn && 'review-desk__tray-note--warn',
              )}
            >
              {sentence.text}
            </p>
          </div>
          {heldHere ? <p className="review-desk__held">{TEXT.review.heldHere}</p> : null}
          <div className="review-desk__verdict-grid">
            <div className="review-desk__verdicts">
              <button
                type="button"
                className="review-desk__verdict review-desk__verdict--accepted"
                disabled={active === null || posting || !canAccept}
                aria-pressed={activeStanding?.verdict === 'accepted'}
                aria-describedby={!canAccept ? reasonId : undefined}
                onClick={() => {
                  if (active !== null) {
                    decide(active, { verdict: 'accepted', needsEvidence: false })
                  }
                }}
              >
                <Icon name={VERDICT_ICONS.accepted} />
                {TEXT.review.accept}
              </button>
              <button
                type="button"
                className="review-desk__verdict review-desk__verdict--rejected"
                disabled={active === null || posting}
                aria-pressed={activeStanding?.verdict === 'rejected'}
                onClick={() => {
                  if (active !== null) {
                    decide(active, { verdict: 'rejected', needsEvidence: false })
                  }
                }}
              >
                <Icon name={VERDICT_ICONS.rejected} />
                {TEXT.review.reject}
              </button>
            </div>
            <div className="review-desk__verdict-links">
              <button
                type="button"
                className="review-desk__verdict-link review-desk__verdict-link--partly_accepted"
                disabled={active === null || posting || !canAccept}
                aria-pressed={activeStanding?.verdict === 'partly_accepted'}
                aria-describedby={!canAccept ? reasonId : undefined}
                onClick={() => {
                  if (active !== null) {
                    decide(active, { verdict: 'partly_accepted', needsEvidence: false })
                  }
                }}
              >
                <Icon name={VERDICT_ICONS.partly_accepted} />
                {TEXT.review.partly}
              </button>
              <button
                type="button"
                className="review-desk__verdict-link review-desk__verdict-link--pending"
                disabled={active === null || posting}
                aria-pressed={activeStanding?.verdict === 'pending' && activeStanding.needsEvidence}
                onClick={() => {
                  if (active !== null) {
                    decide(active, { verdict: 'pending', needsEvidence: true })
                  }
                }}
              >
                <Icon name={VERDICT_ICONS.pending} />
                {TEXT.review.needsEvidence}
              </button>
            </div>
          </div>
          <p className="review-desk__undo" role="status">
            {latestUndo === undefined ? null : (
              <>
                {TEXT.review.undoStrip(
                  latestUndo.made.verdict === 'pending'
                    ? TEXT.review.chips.needs_evidence
                    : TEXT.review.chips[latestUndo.made.verdict],
                  latestUndo.ordinal,
                )}
                <button
                  type="button"
                  className="review-desk__undo-button"
                  disabled={posting}
                  onClick={undo}
                >
                  {TEXT.review.undo}
                </button>
              </>
            )}
          </p>
          <p className="review-desk__kbd-hint" aria-hidden="true">
            <kbd className="review-desk__kbd">J</kbd>
            <kbd className="review-desk__kbd">K</kbd>
            <span>{TEXT.review.kbd.switchOpinion}</span>
            <kbd className="review-desk__kbd">U</kbd>
            <span>{TEXT.review.kbd.undo}</span>
            <kbd className="review-desk__kbd">Esc</kbd>
            <span>{TEXT.review.kbd.closeDrawer}</span>
          </p>
        </footer>
      </aside>
    )
  }

  return (
    <section
      className={cx(
        'review-desk',
        focusMode && 'review-desk--right-hidden',
        narrow && 'review-desk--narrow',
        !hasOpinions && 'review-desk--empty',
      )}
      aria-label={TEXT.review.label}
      onKeyDown={onDeskKeyDown}
    >
      <header className="review-desk__topline">
        <div className="review-desk__topline-main">
          <h1 className="review-desk__screen-title">{TEXT.review.label}</h1>
          <span
            className={cx(
              'review-desk__state-chip',
              stateChip.tone === 'ok' && 'review-desk__state-chip--ok',
              stateChip.tone === 'warn' && 'review-desk__state-chip--warn',
              stateChip.tone === 'info' && 'review-desk__state-chip--info',
              stateChip.tone === 'neutral' && 'review-desk__state-chip--neutral',
            )}
          >
            <Icon name={stateChip.icon} />
            {stateChip.label}
          </span>
          <span className="review-desk__topline-summary">{toplineSummary}</span>
        </div>
        <div className="review-desk__topline-actions">
          {hasOpinions && !narrow ? (
            <button
              ref={focusToggleRef}
              type="button"
              className="review-desk__ghost-button review-desk__focus-toggle"
              aria-pressed={focusMode}
              onClick={focusMode ? expandDecision : focusManuscript}
            >
              <Icon name="book" />
              {focusMode ? TEXT.review.expandDecision : TEXT.review.focusManuscript}
            </button>
          ) : null}
          {hasOpinions && narrow ? (
            <button
              ref={drawerTriggerRef}
              type="button"
              className="review-desk__primary-button review-desk__drawer-trigger"
              onClick={() => {
                setDrawerOpen(true)
              }}
            >
              <Icon name="eye" />
              {active === null
                ? TEXT.review.openDecision
                : TEXT.review.processOpinion(activeOrdinal, opinions.opinions.length)}
            </button>
          ) : null}
          <button
            type="button"
            className="review-desk__primary-button review-desk__primary-button--small"
            onClick={onOpenApply}
          >
            <Icon name="send" />
            {hasOpinions ? TEXT.review.applyAndExport : TEXT.review.viewApplyResult}
          </button>
        </div>
      </header>

      {hasOpinions ? (
        <nav className="review-desk__list" aria-label={TEXT.review.opinionList}>
          <header className="review-desk__list-head">
            <h2 className="review-desk__title review-desk__sr-only">
              {TEXT.review.opinionList}
              <span className="review-desk__count">
                {TEXT.review.count(opinions.opinions.length)}
              </span>
            </h2>
            <div className="review-desk__filters" role="group" aria-label={TEXT.review.filter}>
              <button
                type="button"
                className={cx('review-desk__filter', filter === 'all' && 'review-desk__filter--on')}
                aria-pressed={filter === 'all'}
                onClick={() => {
                  showFilter('all')
                }}
              >
                {TEXT.review.all}
              </button>
              <button
                type="button"
                className={cx(
                  'review-desk__filter',
                  filter === 'open' && 'review-desk__filter--on',
                )}
                aria-pressed={filter === 'open'}
                onClick={() => {
                  showFilter('open')
                }}
              >
                {TEXT.review.openCount(openCount)}
              </button>
            </div>
          </header>
          {visible.length === 0 ? (
            <div className="review-desk__none">
              <p className="review-desk__none-title">
                {opinions.opinions.length === 0 ? TEXT.review.noOpinions : TEXT.review.noneOpen}
              </p>
              {allDecided ? (
                <p className="review-desk__none-why">
                  {TEXT.review.noneOpenWhy(opinions.opinions.length)}
                </p>
              ) : null}
              <div className="review-desk__none-actions">
                {allDecided ? (
                  <button
                    type="button"
                    className="review-desk__ghost-button review-desk__ghost-button--small"
                    onClick={onOpenApply}
                  >
                    {TEXT.review.applyAndExport}
                  </button>
                ) : null}
                {filter === 'open' ? (
                  <button
                    type="button"
                    className="review-desk__ghost-button review-desk__ghost-button--small"
                    onClick={() => {
                      showFilter('all')
                    }}
                  >
                    {TEXT.review.showAll}
                  </button>
                ) : null}
              </div>
            </div>
          ) : (
            <ol className="review-desk__opinions" ref={listRef}>
              {visible.map((opinion) => (
                <OpinionRow
                  key={opinion.feedback_id}
                  opinion={opinion}
                  ordinal={opinions.opinions.indexOf(opinion) + 1}
                  place={
                    opinion.anchor_paragraph === null
                      ? TEXT.review.unplaced
                      : `¶${
                          visibleNumberForAnchor(manuscript.blocks, opinion.anchor_paragraph) ??
                          opinion.anchor_paragraph
                        }`
                  }
                  active={opinion.feedback_id === active?.feedback_id}
                  standing={standingVerdict(opinion, actions)}
                  open={opinion.feedback_id === inlineId}
                  posting={posting}
                  onSelect={() => {
                    select(opinion)
                  }}
                  onOpenChange={(next) => {
                    setInlineId(next ? opinion.feedback_id : null)
                  }}
                  onDecide={(made) => {
                    decideInline(opinion, made)
                  }}
                />
              ))}
            </ol>
          )}
        </nav>
      ) : null}

      <div className="review-desk__split">
        <article className="review-desk__manuscript" aria-label={TEXT.review.manuscript}>
          <header className="review-desk__manuscript-head">
            <div className="review-desk__doc-head">
              <h2 className="review-desk__title review-desk__doc-title">
                {TEXT.review.manuscript}
              </h2>
              <span className="review-desk__readonly">{TEXT.review.readOnly}</span>
              {outline.length > 0 ? (
                <OutlineBlock entries={outline} current={located} onGo={goTo} />
              ) : null}
              <code className="review-desk__version">{round.round?.versionId ?? ''}</code>
            </div>
            <p className="review-desk__doc-meta">
              {manuscript.source_kind === undefined || manuscript.source_kind === null ? null : (
                <span>
                  {TEXT.review.sourceKind(
                    TEXT.review.sourceKinds[
                      manuscript.source_kind as keyof typeof TEXT.review.sourceKinds
                    ] ?? manuscript.source_kind,
                  )}
                </span>
              )}
              <span>{TEXT.review.projectMeta(round.round.projectId)}</span>
              {hasOpinions && active !== null ? (
                <>
                  <span>{TEXT.review.currentOpinion(activeOrdinal, opinions.opinions.length)}</span>
                  <span>{activePlace}</span>
                </>
              ) : null}
              {!hasOpinions ? <span>{TEXT.review.noOpinions}</span> : null}
            </p>
            {manuscript.notice === undefined || manuscript.notice === null ? null : (
              <p className="review-desk__notice" role="note">
                {TEXT.import.notices[manuscript.notice as keyof typeof TEXT.import.notices] ??
                  TEXT.review.noticeUnknown}
              </p>
            )}
            <DataSourceNote round={round.round} />
          </header>
          {readingBar}
          <div className="review-desk__pane" ref={paneRef} onScroll={onScroll}>
            {!hasOpinions ? (
              <div className="review-desk__empty">
                <span className="review-desk__empty-icon" aria-hidden="true">
                  <Icon name="chat" />
                </span>
                <div className="review-desk__empty-text">
                  <h3 className="review-desk__empty-title">{TEXT.review.noOpinionsDetail.title}</h3>
                  <p className="review-desk__empty-body">{TEXT.review.noOpinionsDetail.body}</p>
                  <button
                    type="button"
                    className="review-desk__ghost-button review-desk__ghost-button--small"
                    onClick={onOpenApply}
                  >
                    <Icon name="send" />
                    {TEXT.review.viewApplyResult}
                  </button>
                </div>
              </div>
            ) : null}
            {manuscript.blocks.map((block) => {
              if (block.block_kind === 'table') {
                const isActive = activeBlockKey === block.table.index
                return (
                  <TableBlock
                    key={`table-${block.table.index}`}
                    table={block.table}
                    active={isActive}
                    located={located === block.table.index}
                    opinion={isActive ? active : null}
                    measured={(element) => {
                      measure(block.table.index, element)
                    }}
                  />
                )
              }
              const paragraph = block.paragraph
              const isActive = activeBlockKey === paragraph.index
              return (
                <ParagraphRow
                  key={`paragraph-${paragraph.index}`}
                  index={paragraph.index}
                  number={paragraph.number}
                  text={paragraph.text}
                  caption={paragraph.caption}
                  active={isActive}
                  located={located === paragraph.index}
                  range={isActive && active !== null ? anchorRange(active, paragraph.text) : null}
                  badge={
                    isActive && active !== null
                      ? TEXT.review.paragraphBadge(activeOrdinal, activeStatusLabel)
                      : null
                  }
                  measured={(element) => {
                    measure(paragraph.index, element)
                  }}
                />
              )
            })}
          </div>
        </article>

        {hasOpinions && !narrow && !focusMode ? decisionCard('inline') : null}
      </div>

      <AssertionsPanel
        key={roundIdentity ?? 'assertions'}
        report={assertions}
        available={assertionsFromService === true}
        onGo={goToParagraph}
      />

      {hasOpinions && narrow && drawerOpen ? (
        <div
          className="review-desk__drawer-layer"
          role="dialog"
          aria-modal="true"
          aria-label={TEXT.review.decisionTitle(activeOrdinal || 1, opinions.opinions.length)}
          onKeyDown={onDrawerKeyDown}
        >
          <div className="review-desk__drawer-backdrop" aria-hidden="true" onClick={closeDrawer} />
          <div className="review-desk__drawer-panel" ref={drawerPanelRef}>
            {decisionCard('drawer')}
          </div>
        </div>
      ) : null}
    </section>
  )
}

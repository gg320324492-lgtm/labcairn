/**
 * The Skill detail sheet: one style as a page of counts.
 *
 * **Every label is drawn, zeros included.** The service sends each closed
 * vocabulary in full; this sheet draws whatever it was sent, so a marker who
 * never reordered a paragraph reads `reorder 0`. Hiding a zero would leave a
 * reader unable to tell a label that was not counted from a label that does
 * not exist.
 *
 * **The bars' lengths are one family's largest count.** A family whose
 * largest count is zero draws six empty tracks, which is the truth about a
 * style named for a marker whose hand produced no move of that kind.
 *
 * **The prompt lines are shown verbatim.** They are what the model receives,
 * so they are drawn in the service's own English and are not translated. An
 * archived skill keeps the prompt heading and replaces the lines with the
 * sentence that says the agent no longer reads them, because the design's
 * "no prompt lines" is a fact about the agent, not a reason to hide the
 * section.
 *
 * **An archived skill has a banner, no footer actions, and no way to be
 * selected.** The banner says why, the record stays on screen, and focus
 * moves to the close button when the sheet opens and returns to the opener
 * when it closes — by the button or by Escape.
 */

import { useEffect, useRef } from 'react'
import type { JSX, KeyboardEvent } from 'react'

import { Icon } from '../accounts/Icons'
import type { SkillCount, SkillDetail, SkillProvenance } from '../api/generated'
import {
  SKILL_DECISION_PATTERN_LABELS,
  SKILL_EDIT_KIND_LABELS,
  SKILL_PHRASING_MOVE_LABELS,
  SKILL_PROVENANCE_LABELS,
  SKILL_TEXT,
  skillLabel,
} from './copy'

/** The three states the sheet can be in. */
export type SkillDetailState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string; readonly notFound: boolean }
  | { readonly kind: 'ready'; readonly detail: SkillDetail }

interface SkillSheetProps {
  readonly state: SkillDetailState
  readonly onClose: () => void
  /** Archive the open skill. When absent the control is drawn disabled. */
  readonly onArchive?: ((skillId: string) => void) | undefined
  /** Select the open skill for the round. When absent the control is drawn disabled. */
  readonly onUse?: ((skillId: string) => void) | undefined
}

/** One bar: a label, a track whose fill is the count over the family's max, the count. */
function CountBar({
  label,
  count,
  max,
}: {
  readonly label: string
  readonly count: number
  readonly max: number
}): JSX.Element {
  const width = max > 0 ? Math.max(0, Math.min(100, (count / max) * 100)) : 0
  return (
    <div className="skill-bar">
      <span className="skill-bar__label">{label}</span>
      <span className="skill-bar__track">
        <svg
          className="skill-bar__svg"
          viewBox="0 0 100 8"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <rect className="skill-bar__fill" x="0" y="0" width={width} height="8" />
        </svg>
      </span>
      <span className="skill-bar__count">{count}</span>
    </div>
  )
}

/** One family: its heading, its unit, and every label. */
function CountFamily({
  title,
  unit,
  hint,
  counts,
  table,
}: {
  readonly title: string
  readonly unit: string
  readonly hint?: string
  readonly counts: readonly SkillCount[]
  readonly table: Readonly<Record<string, string>>
}): JSX.Element {
  const max = counts.reduce((largest, item) => Math.max(largest, item.count), 0)
  return (
    <section className="skill-family">
      <h3 className="skill-family__title">
        {title}
        <small className="skill-family__unit">{unit}</small>
      </h3>
      {hint === undefined ? null : <p className="skill-family__hint">{hint}</p>}
      <div className="skill-bars">
        {counts.map((item) => (
          <CountBar
            key={item.label}
            label={skillLabel(table, item.label)}
            count={item.count}
            max={max}
          />
        ))}
      </div>
    </section>
  )
}

/** One stat: a number over its label. */
function Stat({ value, label }: { readonly value: number; readonly label: string }): JSX.Element {
  return (
    <div className="skill-stat">
      <b className="skill-stat__value">{value}</b>
      <span className="skill-stat__label">{label}</span>
    </div>
  )
}

/** The provenance line: the four counts by kind of chain row. */
function Provenance({ rows }: { readonly rows: readonly SkillProvenance[] }): JSX.Element {
  return (
    <div className="skill-prov">
      <span className="skill-prov__label">{SKILL_TEXT['detail.provenance.label']}</span>
      {rows.map((row) => {
        const label = SKILL_PROVENANCE_LABELS[row.source_kind]
        return (
          <span className="skill-prov__chip" key={row.source_kind}>
            {label === undefined
              ? `${row.source_kind} ${row.source_count}`
              : label(row.source_count)}
          </span>
        )
      })}
      <span className="skill-prov__note">{SKILL_TEXT['detail.provenance.note']}</span>
    </div>
  )
}

/** The header: the name, its three chips, and the close control. */
function Header({
  detail,
  onClose,
}: {
  readonly detail: SkillDetail
  readonly onClose: () => void
}): JSX.Element {
  const archived = detail.status === 'archived'
  return (
    <header className="skill-sheet__header">
      <div className="skill-sheet__ident">
        <b className="skill-sheet__name" id="skill-sheet-name">
          {detail.display_name}
        </b>
        <span className="skill-chip skill-chip--version">v{detail.version}</span>
        <span
          className={
            archived
              ? 'skill-chip skill-chip--status skill-chip--archived'
              : 'skill-chip skill-chip--status'
          }
        >
          {archived ? SKILL_TEXT['detail.status.archived'] : SKILL_TEXT['detail.status.active']}
        </span>
        <span className="skill-chip skill-chip--rounds">
          {SKILL_TEXT['detail.rounds'](detail.selected_round_count)}
        </span>
      </div>
      <button
        type="button"
        className="button skill-sheet__close"
        onClick={onClose}
        data-skill-sheet-close=""
      >
        <Icon name="x" />
        {SKILL_TEXT['detail.close']}
      </button>
    </header>
  )
}

/** The detail sheet. */
export function SkillSheet({ state, onClose, onArchive, onUse }: SkillSheetProps): JSX.Element {
  const sheet = useRef<HTMLElement | null>(null)

  // Focus enters the sheet when it opens and when its body settles: the
  // close button on a settled sheet, the sheet itself while it is loading.
  // Escape closes it; the library puts focus back on the opener.
  useEffect(() => {
    const node = sheet.current
    if (node === null) return
    const close = node.querySelector<HTMLElement>('[data-skill-sheet-close]')
    ;(close ?? node).focus()
  }, [state.kind])

  function onKeyDown(event: KeyboardEvent<HTMLElement>): void {
    if (event.key !== 'Escape') return
    event.stopPropagation()
    onClose()
  }

  if (state.kind === 'loading') {
    return (
      <aside
        className="skill-sheet"
        role="dialog"
        aria-label={SKILL_TEXT['sidebar.title']}
        tabIndex={-1}
        ref={sheet}
        onKeyDown={onKeyDown}
      >
        <p className="skill-sheet__notice">{SKILL_TEXT['detail.loading']}</p>
      </aside>
    )
  }
  if (state.kind === 'failed') {
    return (
      <aside
        className="skill-sheet"
        role="dialog"
        aria-label={SKILL_TEXT['sidebar.title']}
        tabIndex={-1}
        ref={sheet}
        onKeyDown={onKeyDown}
      >
        <p className="skill-sheet__notice" role="alert">
          {state.notFound ? SKILL_TEXT['detail.notFound'] : state.message}
        </p>
        <button
          type="button"
          className="button skill-sheet__close"
          onClick={onClose}
          data-skill-sheet-close=""
        >
          <Icon name="x" />
          {SKILL_TEXT['detail.close']}
        </button>
      </aside>
    )
  }

  const detail = state.detail
  const archived = detail.status === 'archived'
  return (
    <aside
      className="skill-sheet"
      role="dialog"
      aria-labelledby="skill-sheet-name"
      tabIndex={-1}
      ref={sheet}
      onKeyDown={onKeyDown}
    >
      <Header detail={detail} onClose={onClose} />
      <div className="skill-sheet__body">
        {archived ? <p className="skill-banner">{SKILL_TEXT['detail.banner.archived']}</p> : null}
        <div className="skill-sheet__stats">
          <Stat value={detail.source_project_count} label={SKILL_TEXT['detail.stat.papers']} />
          <Stat value={detail.source_version_count} label={SKILL_TEXT['detail.stat.versions']} />
          <Stat value={detail.feedback_event_count} label={SKILL_TEXT['detail.stat.comments']} />
          <Stat value={detail.revision_event_count} label={SKILL_TEXT['detail.stat.changes']} />
          <Stat value={detail.decision_count} label={SKILL_TEXT['detail.stat.decisions']} />
          <Stat value={detail.edit_action_count} label={SKILL_TEXT['detail.stat.edits']} />
        </div>
        <div className="skill-sheet__columns">
          <div className="skill-sheet__col">
            <CountFamily
              title={SKILL_TEXT['detail.family.editKinds']}
              unit={SKILL_TEXT['detail.family.editKindsUnit']}
              counts={detail.edit_kinds}
              table={SKILL_EDIT_KIND_LABELS}
            />
            <CountFamily
              title={SKILL_TEXT['detail.family.phrasingMoves']}
              unit={SKILL_TEXT['detail.family.phrasingMovesUnit']}
              hint={SKILL_TEXT['detail.hint.phrasingMoves']}
              counts={detail.phrasing_moves}
              table={SKILL_PHRASING_MOVE_LABELS}
            />
          </div>
          <div className="skill-sheet__col">
            <CountFamily
              title={SKILL_TEXT['detail.family.decisionPatterns']}
              unit={SKILL_TEXT['detail.family.decisionPatternsUnit']}
              counts={detail.decision_patterns}
              table={SKILL_DECISION_PATTERN_LABELS}
            />
          </div>
        </div>
        <Provenance rows={detail.provenance} />
        <section className="skill-sheet__prompt">
          <h3 className="skill-sheet__prompt-title">{SKILL_TEXT['detail.prompt.title']}</h3>
          <pre className="skill-prompt">
            {archived ? SKILL_TEXT['detail.prompt.archived'] : detail.prompt_summary.join('\n')}
          </pre>
        </section>
        <p className="skill-guard">{SKILL_TEXT['detail.guard']}</p>
      </div>
      {archived ? (
        <footer className="skill-sheet__footer">
          <span className="skill-sheet__footer-note">
            {SKILL_TEXT['detail.footer.archivedNote']}
          </span>
        </footer>
      ) : (
        <footer className="skill-sheet__footer">
          <button
            type="button"
            className="button"
            onClick={() => onArchive?.(detail.skill_id)}
            disabled={onArchive === undefined}
          >
            <Icon name="archive" />
            {SKILL_TEXT['detail.action.archive']}
          </button>
          <span className="skill-sheet__footer-note">
            {SKILL_TEXT['detail.action.archiveNote']}
          </span>
          <span className="skill-sheet__spacer" />
          <button
            type="button"
            className="button button--primary"
            onClick={() => onUse?.(detail.skill_id)}
            disabled={onUse === undefined}
            title={onUse === undefined ? SKILL_TEXT['detail.action.useUnavailable'] : undefined}
          >
            <Icon name="pen" />
            {SKILL_TEXT['detail.action.use']}
          </button>
        </footer>
      )}
    </aside>
  )
}

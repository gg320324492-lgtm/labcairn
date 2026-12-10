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
 * archived skill shows no prompt, because it is not consulted.
 *
 * **An archived skill has no footer actions.** It cannot be selected and it
 * has already been archived; the sheet says it is read-only and keeps the
 * record on screen.
 */

import type { JSX } from 'react'

import type { SkillCount, SkillDetail, SkillProvenance } from '../api/generated'
import {
  SKILL_DECISION_PATTERN_LABELS,
  SKILL_EDIT_KIND_LABELS,
  SKILL_FAMILY_TITLES,
  SKILL_PHRASING_MOVE_LABELS,
  SKILL_SOURCE_KIND_LABELS,
  SKILL_STAT_LABELS,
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

/** One family: its heading, an optional hint, and every label. */
function CountFamily({
  title,
  hint,
  counts,
  table,
}: {
  readonly title: string
  readonly hint?: string
  readonly counts: readonly SkillCount[]
  readonly table: Readonly<Record<string, string>>
}): JSX.Element {
  const max = counts.reduce((largest, item) => Math.max(largest, item.count), 0)
  return (
    <section className="skill-family">
      <h3 className="skill-family__title">{title}</h3>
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
      <span className="skill-prov__label">{SKILL_TEXT.detail.provenanceLabel}</span>
      {rows.map((row) => (
        <span className="skill-prov__chip" key={row.source_kind}>
          {skillLabel(SKILL_SOURCE_KIND_LABELS, row.source_kind)} {row.source_count}
        </span>
      ))}
      <span className="skill-prov__note">{SKILL_TEXT.detail.provenanceNote}</span>
    </div>
  )
}

/** The header: the name, its three chips, and the close control. */
function Header({ detail, onClose }: { readonly detail: SkillDetail; readonly onClose: () => void }): JSX.Element {
  const archived = detail.status === 'archived'
  return (
    <header className="skill-sheet__header">
      <div className="skill-sheet__ident">
        <b className="skill-sheet__name" id="skill-sheet-name">
          {detail.display_name}
        </b>
        <span className="skill-chip skill-chip--version">v{detail.version}</span>
        <span className={archived ? 'skill-chip skill-chip--status skill-chip--archived' : 'skill-chip skill-chip--status'}>
          {archived ? SKILL_TEXT.detail.archived : SKILL_TEXT.detail.active}
        </span>
        <span className="skill-chip skill-chip--rounds">
          {SKILL_TEXT.detail.rounds(detail.selected_round_count)}
        </span>
      </div>
      <button type="button" className="button button--quiet skill-sheet__close" onClick={onClose}>
        {SKILL_TEXT.detail.close}
      </button>
    </header>
  )
}

/** The detail sheet. */
export function SkillSheet({ state, onClose, onArchive, onUse }: SkillSheetProps): JSX.Element {
  if (state.kind === 'loading') {
    return (
      <aside className="skill-sheet" role="dialog" aria-label={SKILL_TEXT.sidebar.title}>
        <p className="skill-sheet__notice">{SKILL_TEXT.detail.loading}</p>
      </aside>
    )
  }
  if (state.kind === 'failed') {
    return (
      <aside className="skill-sheet" role="dialog" aria-label={SKILL_TEXT.sidebar.title}>
        <p className="skill-sheet__notice" role="alert">
          {state.notFound ? SKILL_TEXT.detail.notFound : state.message}
        </p>
        <button type="button" className="button button--quiet skill-sheet__close" onClick={onClose}>
          {SKILL_TEXT.detail.close}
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
      aria-modal="false"
    >
      <Header detail={detail} onClose={onClose} />
      <div className="skill-sheet__body">
        <div className="skill-sheet__stats">
          <Stat value={detail.source_project_count} label={SKILL_STAT_LABELS.papers} />
          <Stat value={detail.source_version_count} label={SKILL_STAT_LABELS.versions} />
          <Stat value={detail.feedback_event_count} label={SKILL_STAT_LABELS.comments} />
          <Stat value={detail.revision_event_count} label={SKILL_STAT_LABELS.changes} />
          <Stat value={detail.decision_count} label={SKILL_STAT_LABELS.decisions} />
          <Stat value={detail.edit_action_count} label={SKILL_STAT_LABELS.edits} />
        </div>
        <div className="skill-sheet__columns">
          <div className="skill-sheet__col">
            <CountFamily
              title={SKILL_FAMILY_TITLES.editKinds}
              counts={detail.edit_kinds}
              table={SKILL_EDIT_KIND_LABELS}
            />
            <CountFamily
              title={SKILL_FAMILY_TITLES.phrasingMoves}
              hint={SKILL_TEXT.detail.phrasingHint}
              counts={detail.phrasing_moves}
              table={SKILL_PHRASING_MOVE_LABELS}
            />
          </div>
          <div className="skill-sheet__col">
            <CountFamily
              title={SKILL_FAMILY_TITLES.decisionPatterns}
              counts={detail.decision_patterns}
              table={SKILL_DECISION_PATTERN_LABELS}
            />
          </div>
        </div>
        <Provenance rows={detail.provenance} />
        {archived ? null : (
          <section className="skill-sheet__prompt">
            <h3 className="skill-sheet__prompt-title">{SKILL_TEXT.detail.promptTitle}</h3>
            <pre className="skill-prompt">{detail.prompt_summary.join('\n')}</pre>
          </section>
        )}
        <p className="skill-guard">{SKILL_TEXT.detail.guard}</p>
      </div>
      {archived ? (
        <footer className="skill-sheet__footer">
          <span className="skill-sheet__footer-note">{SKILL_TEXT.detail.archivedNote}</span>
        </footer>
      ) : (
        <footer className="skill-sheet__footer">
          <button
            type="button"
            className="button button--quiet"
            onClick={() => onArchive?.(detail.skill_id)}
            disabled={onArchive === undefined}
          >
            {SKILL_TEXT.detail.archive}
          </button>
          <span className="skill-sheet__footer-note">{SKILL_TEXT.detail.archiveNote}</span>
          <span className="skill-sheet__spacer" />
          <button
            type="button"
            className="button button--primary"
            onClick={() => onUse?.(detail.skill_id)}
            disabled={onUse === undefined}
          >
            {SKILL_TEXT.detail.use}
          </button>
        </footer>
      )}
    </aside>
  )
}

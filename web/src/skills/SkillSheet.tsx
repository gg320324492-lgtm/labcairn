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
 * largest count is zero draws empty tracks, which is the truth about a style
 * named for a marker whose hand produced no move of that kind.
 *
 * **The phrasing moves are drawn largest first; every other family keeps the
 * order the service sent.** The service sends each family in its vocabulary's
 * own order, and the edit kinds and the decision patterns are read as a
 * fixed list. The moves are what a reader compares between two styles, so
 * they are drawn the way the approved prototype draws them: the marker's
 * most frequent move at the top. Counts that are equal keep the order they
 * came in, and the provenance line is drawn in its own fixed order rather
 * than the alphabetical one the rows are stored in.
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
 *
 * **An active skill can be downloaded.** The owner decided on 2026-12-13
 * that a member may take a server-provided style away as a file; the button
 * hands the service's own bytes to the browser under the service's own name
 * (`api/paths.ts` carries the route, `download.ts` the file's name). A refusal
 * is quoted in the same line as the other writes', and the creation of a
 * style is not offered anywhere in the sheet — the library is fed by the
 * operator.
 */

import { useEffect, useId, useRef, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import { describeError } from '../api/client'
import type { SkillCount, SkillDetail, SkillProvenance } from '../api/generated'
import type { SkillVersionListed } from './api'
import {
  SKILL_DECISION_PATTERN_LABELS,
  SKILL_EDIT_KIND_LABELS,
  SKILL_PHRASING_MOVE_LABELS,
  SKILL_PROVENANCE_LABELS,
  SKILL_TEXT,
  skillLabel,
} from './copy'
import { carriesAuthor } from './scope'
import { useSkills } from './SkillsContext'
import type { SkillVersionsState } from './SkillsContext'

/**
 * The bar track's width in the sheet's own geometry, in pixels.
 *
 * **Why the drawing is in pixels.** The tree's guard keeps every visual
 * decision in the stylesheet, so a bar's length cannot be an inline style.
 * The sheet is 720px wide and its two columns are equal, which makes the
 * track 216px at every viewport that shows the sheet whole; the bar is drawn
 * in that space, so its rounded ends are true half-circles rather than the
 * stretched ones a percentage drawing would give. A narrower window scales
 * the drawing with the track.
 */
const TRACK_WIDTH = 216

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
  const width = max > 0 ? Math.max(0, Math.min(TRACK_WIDTH, (count / max) * TRACK_WIDTH)) : 0
  return (
    <div className="skills-bars">
      <span>{label}</span>
      <span className="skills-bars__track">
        <svg
          className="skills-bars__svg"
          viewBox={`0 0 ${TRACK_WIDTH} 8`}
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <rect className="skills-bars__fill" x="0" y="0" width={width} height="8" rx="4" ry="4" />
        </svg>
      </span>
      <span className="skills-bars__count">{count}</span>
    </div>
  )
}

/** The counts largest first; equal counts keep the order they came in. */
function byCount(counts: readonly SkillCount[]): readonly SkillCount[] {
  return [...counts].sort((left, right) => right.count - left.count)
}

/** One family: its heading, its unit, and every label. */
function CountFamily({
  title,
  unit,
  counts,
  table,
}: {
  readonly title: string
  readonly unit: string
  readonly counts: readonly SkillCount[]
  readonly table: Readonly<Record<string, string>>
}): JSX.Element {
  const max = counts.reduce((largest, item) => Math.max(largest, item.count), 0)
  return (
    <section className="skills-family">
      <h3 className="skills-family__title">
        {title}
        <small className="skills-family__unit">{unit}</small>
      </h3>
      {counts.map((item) => (
        <CountBar
          key={item.label}
          label={skillLabel(table, item.label)}
          count={item.count}
          max={max}
        />
      ))}
    </section>
  )
}

/** One stat: a number over its label. */
function Stat({ value, label }: { readonly value: number; readonly label: string }): JSX.Element {
  return (
    <div className="skills-stat">
      <b className="skills-stat__value">{value}</b>
      <span className="skills-stat__label">{label}</span>
    </div>
  )
}

/**
 * The order the provenance line draws the kinds of chain row in. A kind this
 * list does not name is drawn after the four, in the order the service sent.
 */
const PROVENANCE_ORDER = ['revision_event', 'feedback_event', 'decision', 'edit_action']

/** Where a kind of chain row is drawn; the four are first, the rest after. */
function provenanceRank(kind: string): number {
  const index = PROVENANCE_ORDER.indexOf(kind)
  return index === -1 ? PROVENANCE_ORDER.length : index
}

/** The provenance line: the four counts by kind of chain row. */
function Provenance({ rows }: { readonly rows: readonly SkillProvenance[] }): JSX.Element {
  const ordered = [...rows].sort(
    (left, right) => provenanceRank(left.source_kind) - provenanceRank(right.source_kind),
  )
  return (
    <div className="skills-prov">
      <span className="skills-prov__label">{SKILL_TEXT['detail.provenance.label']}</span>
      {ordered.map((row) => {
        const label = SKILL_PROVENANCE_LABELS[row.source_kind]
        return (
          <span className="skills-chip" key={row.source_kind}>
            {label === undefined
              ? `${row.source_kind} ${row.source_count}`
              : label(row.source_count)}
          </span>
        )
      })}
      <span className="skills-prov__note">{SKILL_TEXT['detail.provenance.note']}</span>
    </div>
  )
}

/**
 * The header: the name, its chips, and the close control.
 *
 * **A teammate's style names its author.** The owner decided on 2026-12-13
 * that a Skill is shared within its organization, so the sheet a member
 * opens may be a style a teammate distilled. When the author fields
 * (`scope.ts`) say it is somebody else's, the header carries that member's
 * display name beside the version; the sheet's body says in one line that
 * the style may be used for the round, because the footer's button is the
 * same button for every style.
 */
function Header({
  detail,
  sharedAuthor,
  nameId,
  closeButton,
  onClose,
}: {
  readonly detail: SkillDetail
  readonly sharedAuthor: string | null
  readonly nameId: string
  readonly closeButton: React.RefObject<HTMLButtonElement | null>
  readonly onClose: () => void
}): JSX.Element {
  const archived = detail.status === 'archived'
  return (
    <header className="skills-sheet__header">
      <div className="skills-sheet__head">
        <b className="skills-sheet__name" id={nameId}>
          {detail.display_name}
        </b>
        <span className="skills-chip skills-chip--accent">v{detail.version}</span>
        <span
          className={archived ? 'skills-chip skills-chip--warn' : 'skills-chip skills-chip--ok'}
        >
          {archived ? SKILL_TEXT['detail.status.archived'] : SKILL_TEXT['detail.status.active']}
        </span>
        <span className="skills-chip">
          {SKILL_TEXT['detail.rounds'](detail.selected_round_count)}
        </span>
        {sharedAuthor === null ? null : (
          <span className="skills-chip skills-chip--shared">
            {SKILL_TEXT['scope.organization'](sharedAuthor)}
          </span>
        )}
      </div>
      <button type="button" className="skills-btn" ref={closeButton} onClick={onClose}>
        <Icon name="x" />
        {SKILL_TEXT['detail.close']}
      </button>
    </header>
  )
}

/** The status word of one version, in the interface's own vocabulary. */
const VERSION_STATUS_LABELS: Readonly<Record<string, string>> = {
  draft: SKILL_TEXT['detail.status.draft'],
  active: SKILL_TEXT['detail.status.active'],
  archived: SKILL_TEXT['detail.status.archived'],
}

/** The role words a version's actor may carry; a role the map lacks is drawn as sent. */
const VERSION_ROLE_LABELS: Readonly<Record<string, string>> = {
  owner: SKILL_TEXT['detail.history.role.owner'],
  member: SKILL_TEXT['detail.history.role.member'],
}

/** One history entry, as the sheet draws it. */
function VersionEntry({ entry }: { readonly entry: SkillVersionListed }): JSX.Element {
  const statusClass =
    entry.status === 'active'
      ? 'skills-chip skills-chip--ok'
      : entry.status === 'archived'
        ? 'skills-chip skills-chip--warn'
        : 'skills-chip'
  const role = entry.distilled_by_role
  return (
    <li className="skills-history__entry">
      <div className="skills-history__head">
        <span className="skills-chip skills-chip--accent">v{entry.version}</span>
        <span className={statusClass}>{VERSION_STATUS_LABELS[entry.status] ?? entry.status}</span>
        <time className="skills-history__date" dateTime={entry.created_at}>
          {entry.created_at.slice(0, 10)}
        </time>
        {role === null ? null : (
          <span className="skills-chip skills-history__actor">
            {SKILL_TEXT['detail.history.actor'](VERSION_ROLE_LABELS[role] ?? role)}
          </span>
        )}
      </div>
      {entry.summary === null ? null : <p className="skills-history__summary">{entry.summary}</p>}
    </li>
  )
}

/**
 * The version history: every version of this style's name, newest first.
 *
 * **The service may not serve the route yet.** `GET /skills/{id}/versions`
 * is this card's declared contract (`api.ts` names its fields); until the
 * backend card serves it, the read answers `idle` and the section draws the
 * current version from the detail the sheet already holds, with one line
 * saying that is all it has. A one-entry list drawn as though it were the
 * whole chain would be a history that lies about its completeness.
 *
 * **No person's name is drawn.** An entry may carry the actor's role label
 * (`owner`/`member`); the service's person display names are not read here,
 * because a history is about which version, not who typed it.
 */
function VersionHistory({
  detail,
  versions,
}: {
  readonly detail: SkillDetail
  readonly versions: SkillVersionsState
}): JSX.Element {
  const idle = versions.kind !== 'ready'
  const entries: readonly SkillVersionListed[] =
    versions.kind === 'ready'
      ? versions.versions
      : [
          {
            skill_id: detail.skill_id,
            version: detail.version,
            status: detail.status,
            summary: null,
            distilled_by_role: null,
            created_at: detail.created_at,
            archived_at: detail.archived_at,
          },
        ]
  return (
    <section className="skills-history" aria-label={SKILL_TEXT['detail.history.title']}>
      <h3 className="skills-history__title">{SKILL_TEXT['detail.history.title']}</h3>
      <ol className="skills-history__list">
        {entries.map((entry) => (
          <VersionEntry key={entry.skill_id} entry={entry} />
        ))}
      </ol>
      {idle ? (
        <p className="skills-history__note">{SKILL_TEXT['detail.history.currentOnly']}</p>
      ) : null}
    </section>
  )
}

/** The sheet's body: the counts, the provenance, the history, the prompt and the guard. */
function Body({
  detail,
  versions,
}: {
  readonly detail: SkillDetail
  readonly versions: SkillVersionsState
}): JSX.Element {
  const archived = detail.status === 'archived'
  return (
    <div className="skills-sheet__body">
      {archived ? (
        <p className="skills-sheet__banner">{SKILL_TEXT['detail.banner.archived']}</p>
      ) : null}
      <div className="skills-stats">
        <Stat value={detail.source_project_count} label={SKILL_TEXT['detail.stat.papers']} />
        <Stat value={detail.source_version_count} label={SKILL_TEXT['detail.stat.versions']} />
        <Stat value={detail.feedback_event_count} label={SKILL_TEXT['detail.stat.comments']} />
        <Stat value={detail.revision_event_count} label={SKILL_TEXT['detail.stat.changes']} />
        <Stat value={detail.decision_count} label={SKILL_TEXT['detail.stat.decisions']} />
        <Stat value={detail.edit_action_count} label={SKILL_TEXT['detail.stat.edits']} />
      </div>
      <div className="skills-cols">
        <div>
          <CountFamily
            title={SKILL_TEXT['detail.family.editKinds']}
            unit={SKILL_TEXT['detail.family.editKindsUnit']}
            counts={detail.edit_kinds}
            table={SKILL_EDIT_KIND_LABELS}
          />
          <CountFamily
            title={SKILL_TEXT['detail.family.phrasingMoves']}
            unit={SKILL_TEXT['detail.family.phrasingMovesUnit']}
            counts={byCount(detail.phrasing_moves)}
            table={SKILL_PHRASING_MOVE_LABELS}
          />
        </div>
        <div>
          <CountFamily
            title={SKILL_TEXT['detail.family.decisionPatterns']}
            unit={SKILL_TEXT['detail.family.decisionPatternsUnit']}
            counts={detail.decision_patterns}
            table={SKILL_DECISION_PATTERN_LABELS}
          />
        </div>
      </div>
      <Provenance rows={detail.provenance} />
      <VersionHistory detail={detail} versions={versions} />
      <h3 className="skills-prompt__title">{SKILL_TEXT['detail.prompt.title']}</h3>
      <div className="skills-prompt__box">
        {archived ? SKILL_TEXT['detail.prompt.archived'] : detail.prompt_summary.join('\n')}
      </div>
      <p className="skills-guard">
        <Icon name="shield" />
        <span>{SKILL_TEXT['detail.guard']}</span>
      </p>
    </div>
  )
}

/** The detail sheet, drawn over the frame's work area. */
export function SkillSheet(): JSX.Element | null {
  const {
    detail,
    versions,
    closeSkill,
    archive,
    selectRoundSkill,
    round,
    writing,
    me,
    downloading,
    download,
  } = useSkills()
  const closeButton = useRef<HTMLButtonElement | null>(null)
  const nameId = useId()
  /** The last write's refusal, and the skill it was about. */
  const [refusal, setRefusal] = useState<{ skillId: string; message: string } | null>(null)
  const open = detail !== null
  /** Whether the focus has entered the sheet since it opened. */
  const entered = useRef(false)

  // Escape puts the sheet away. The sheet is not modal, so the screen under
  // it stays usable.
  useEffect(() => {
    if (!open) {
      entered.current = false
      return undefined
    }
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') closeSkill()
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
    }
  }, [open, closeSkill])

  // The focus enters the sheet once its body has settled, and not again when
  // a write answers: a button the reader pressed keeps the focus.
  useEffect(() => {
    if (detail !== null && detail.kind !== 'loading' && !entered.current) {
      entered.current = true
      closeButton.current?.focus()
    }
  }, [detail])

  if (detail === null) return null

  if (detail.kind === 'loading') {
    return (
      <aside className="skills-sheet" role="dialog" aria-label={SKILL_TEXT['detail.loading']}>
        <p className="skills-sheet__status">{SKILL_TEXT['detail.loading']}</p>
      </aside>
    )
  }

  if (detail.kind === 'failed') {
    return (
      <aside
        className="skills-sheet"
        role="dialog"
        aria-label={detail.notFound ? SKILL_TEXT['detail.notFound'] : detail.message}
      >
        <p className="skills-sheet__status">
          {detail.notFound ? SKILL_TEXT['detail.notFound'] : detail.message}
        </p>
        <button type="button" className="skills-btn" ref={closeButton} onClick={closeSkill}>
          <Icon name="x" />
          {SKILL_TEXT['detail.close']}
        </button>
      </aside>
    )
  }

  const skill = detail.detail
  const archived = skill.status === 'archived'
  // A refusal belongs to the skill it was about, so the sheet that opens
  // next does not inherit it.
  const refusalMessage =
    refusal !== null && refusal.skillId === skill.skill_id ? refusal.message : null
  const onArchive = (): void => {
    setRefusal(null)
    archive(skill.skill_id).catch((error: unknown) => {
      setRefusal({ skillId: skill.skill_id, message: describeError(error).message })
    })
  }
  const onUse = (): void => {
    setRefusal(null)
    selectRoundSkill(skill.skill_id).catch((error: unknown) => {
      setRefusal({ skillId: skill.skill_id, message: describeError(error).message })
    })
  }
  const onDownload = (): void => {
    setRefusal(null)
    download(skill).catch((error: unknown) => {
      setRefusal({ skillId: skill.skill_id, message: describeError(error).message })
    })
  }

  const sharedAuthor =
    carriesAuthor(skill) && skill.distilled_by !== me ? skill.distilled_by_display_name : null

  return (
    <aside className="skills-sheet" role="dialog" aria-labelledby={nameId}>
      <Header
        detail={skill}
        sharedAuthor={sharedAuthor}
        nameId={nameId}
        closeButton={closeButton}
        onClose={closeSkill}
      />
      <Body detail={skill} versions={versions} />
      {sharedAuthor === null ? null : (
        <p className="skills-sheet__scope">{SKILL_TEXT['scope.sheet']}</p>
      )}
      {refusalMessage === null ? null : (
        <p className="skills-sheet__refusal" role="alert">
          {refusalMessage}
        </p>
      )}
      <div className="skills-sheet__footer">
        {archived ? (
          <span className="skills-sheet__note">{SKILL_TEXT['detail.footer.archivedNote']}</span>
        ) : (
          <>
            <button type="button" className="skills-btn" disabled={writing} onClick={onArchive}>
              <Icon name="archive" />
              {writing
                ? SKILL_TEXT['detail.action.archiving']
                : SKILL_TEXT['detail.action.archive']}
            </button>
            <span className="skills-sheet__note">{SKILL_TEXT['detail.action.archiveNote']}</span>
            <button
              type="button"
              className="skills-btn"
              disabled={downloading}
              onClick={onDownload}
            >
              <Icon name="download" />
              {downloading
                ? SKILL_TEXT['detail.action.downloading']
                : SKILL_TEXT['detail.action.download']}
            </button>
            <span className="skills-sheet__spacer" />
            <button
              type="button"
              className="skills-btn skills-btn--primary"
              disabled={writing || round === null}
              title={round === null ? SKILL_TEXT['detail.action.useUnavailable'] : undefined}
              onClick={onUse}
            >
              <Icon name="pen" />
              {writing ? SKILL_TEXT['detail.action.using'] : SKILL_TEXT['detail.action.use']}
            </button>
          </>
        )}
      </div>
    </aside>
  )
}

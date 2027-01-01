/**
 * The revision frame's global sidebar and its breadcrumb.
 *
 * **The sidebar answers where the reader is.** Every screen under the revision
 * frame keeps the same rail at its left, the current screen marked with
 * `aria-current="page"`, so the workbench reads as one application rather than
 * four pages that each invent their own chrome. On narrow windows the rail
 * folds to its icons; the active row keeps its highlight, and each row keeps
 * its name through `aria-label`, `title` and the hover/focus tooltip.
 *
 * **The breadcrumb names the workspace and the current screen, and on the
 * import screen the stage inside it.** The workspace title is the service's
 * answer when the list names it and the address's id otherwise; the stage is
 * the import view's own report, not a guess from the URL.
 */

import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import type { IconName } from '../accounts/Icons'
import { resolveWorkspaceId } from '../skills/api'
import { useSkills } from '../skills/SkillsContext'
import type { WorkspaceListed } from '../skills/api'
import { cx } from './classNames'
import { screenHash } from './router'
import type { Screen } from './router'
import { TEXT } from './strings'

/** The title the open workspace is drawn with. */
function workspaceTitle(
  workspaces: readonly WorkspaceListed[],
  workspaceId: string | null,
): string {
  const resolved = resolveWorkspaceId(workspaces, workspaceId)
  const named = workspaceId ?? resolved
  const row = workspaces.find((workspace) => workspace.workspace_id === named)
  return row?.title ?? named ?? TEXT.workbenchRail.defaultWorkspace
}

/** The word the sidebar and breadcrumb use for one revision screen. */
function screenWord(screen: Screen): string {
  switch (screen) {
    case 'manuscripts':
      return TEXT.workbenchRail.screens.manuscripts
    case 'import':
      return TEXT.workbenchRail.screens.import
    case 'review':
      return TEXT.workbenchRail.screens.review
    case 'apply':
      return TEXT.workbenchRail.screens.apply
    case 'home':
      return TEXT.workbenchRail.screens.manuscripts
  }
}

interface RailLink {
  readonly screen: Exclude<Screen, 'home'>
  readonly label: string
  readonly icon: IconName
}

const LINKS: readonly RailLink[] = [
  { screen: 'manuscripts', label: TEXT.workbenchRail.projects, icon: 'folder' },
  { screen: 'import', label: TEXT.workbenchRail.import, icon: 'file' },
  { screen: 'review', label: TEXT.workbenchRail.review, icon: 'eye' },
  { screen: 'apply', label: TEXT.workbenchRail.apply, icon: 'archive' },
]

export interface WorkbenchRailProps {
  readonly screen: Screen
  readonly workspaceId: string | null
  readonly sheetOpen: boolean
  readonly onToggleSheet: () => void
  readonly onOpenSettings: () => void
}

/** The sidebar the revision frame draws beside every screen. */
export function WorkbenchRail({
  screen,
  workspaceId,
  sheetOpen,
  onToggleSheet,
  onOpenSettings,
}: WorkbenchRailProps): JSX.Element {
  const { workspaces } = useSkills()
  const list = workspaces.kind === 'ready' ? workspaces.workspaces : []
  const title = workspaceTitle(list, workspaceId)
  const homeHref = screenHash('home', workspaceId)

  return (
    <aside className="workbench-rail">
      <div className="workbench-rail__brand">
        <span className="workbench-rail__mark" aria-hidden="true" />
        <span className="workbench-rail__brand-text">
          <strong>LabCairn</strong>
          <span>{TEXT.workbenchRail.brandSub}</span>
        </span>
      </div>

      <a
        className="workbench-rail__workspace"
        href={homeHref}
        aria-label={TEXT.workbenchRail.workspaceLink(title)}
        title={title}
        data-tip={title}
      >
        <span className="workbench-rail__workspace-icon" aria-hidden="true">
          <Icon name="folder" />
        </span>
        <span className="workbench-rail__workspace-text">
          <strong>{title}</strong>
          <span>{TEXT.workbenchRail.workspaceSub}</span>
        </span>
        <Icon name="chevron" />
      </a>

      <nav className="workbench-rail__nav" aria-label={TEXT.workbenchRail.navLabel}>
        <span className="workbench-rail__label">{TEXT.workbenchRail.sectionWorkspace}</span>
        <a
          className={cx(
            'workbench-rail__item',
            screen === 'home' && 'workbench-rail__item--active',
          )}
          href={homeHref}
          aria-label={TEXT.workbenchRail.brandSub}
          title={TEXT.workbenchRail.brandSub}
          data-tip={TEXT.workbenchRail.brandSub}
        >
          <Icon name="book" />
          <span className="workbench-rail__item-label">{TEXT.workbenchRail.brandSub}</span>
        </a>
        {LINKS.map((link) => {
          const active = screen === link.screen
          return (
            <a
              key={link.screen}
              className={cx('workbench-rail__item', active && 'workbench-rail__item--active')}
              href={screenHash(link.screen, workspaceId)}
              aria-current={active ? 'page' : undefined}
              aria-label={link.label}
              title={link.label}
              data-tip={link.label}
            >
              <Icon name={link.icon} />
              <span className="workbench-rail__item-label">{link.label}</span>
            </a>
          )
        })}

        <span className="workbench-rail__label">{TEXT.workbenchRail.sectionSystem}</span>
        <button
          type="button"
          className="workbench-rail__item"
          aria-label={TEXT.workbenchRail.openSettings}
          title={TEXT.workbenchRail.settings}
          data-tip={TEXT.workbenchRail.settings}
          onClick={onOpenSettings}
        >
          <Icon name="cog" />
          <span className="workbench-rail__item-label">{TEXT.workbenchRail.settings}</span>
        </button>
        <button
          type="button"
          className="workbench-rail__item"
          aria-label={TEXT.workbenchRail.openRecord}
          aria-expanded={sheetOpen}
          title={TEXT.workbenchRail.record}
          data-tip={TEXT.workbenchRail.record}
          onClick={onToggleSheet}
        >
          <Icon name="clock" />
          <span className="workbench-rail__item-label">{TEXT.workbenchRail.record}</span>
        </button>
      </nav>

      <div className="workbench-rail__foot">
        <div className="workbench-rail__context">
          <span className="workbench-rail__context-title">
            <Icon name="shield" />
            {TEXT.workbenchRail.contextTitle}
          </span>
          <strong>{TEXT.workbenchRail.contextPolicy}</strong>
          <span>{TEXT.workbenchRail.contextSub}</span>
        </div>
        <div className="workbench-rail__status">
          <span className="workbench-rail__dot" aria-hidden="true" />
          {TEXT.workbenchRail.status}
        </div>
      </div>
    </aside>
  )
}

export interface WorkbenchCrumbsProps {
  readonly screen: Screen
  readonly workspaceId: string | null
  readonly importStage: string | null
}

/** The location line the revision frame draws above the screen. */
export function WorkbenchCrumbs({
  screen,
  workspaceId,
  importStage,
}: WorkbenchCrumbsProps): JSX.Element {
  const { workspaces } = useSkills()
  const list = workspaces.kind === 'ready' ? workspaces.workspaces : []
  const title = workspaceTitle(list, workspaceId)

  return (
    <nav className="workbench-crumbs" aria-label={TEXT.workbenchRail.crumbsLabel}>
      <span className="workbench-crumbs__item">{TEXT.workbenchRail.workspaceCrumb}</span>
      <Icon name="chevron" />
      <span className="workbench-crumbs__item workbench-crumbs__workspace">{title}</span>
      <Icon name="chevron" />
      <span className="workbench-crumbs__current" aria-current="page">
        {screenWord(screen)}
      </span>
      {screen === 'import' && importStage !== null ? (
        <>
          <Icon name="chevron" />
          <span className="workbench-crumbs__stage">{importStage}</span>
        </>
      ) : null}
    </nav>
  )
}

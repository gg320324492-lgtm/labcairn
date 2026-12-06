/**
 * The multi-source workspace: its own frame, and its five views.
 *
 * **Why this is a workspace and not a group in the revision frame.** The
 * five views belong to the multi-source learning line (plan §8), not to the
 * revision desk, and the owner decided on 2026-12-06 that the line is a
 * workspace of its own, entered from the first screen (ui-spec §7.6). So
 * this component draws its own bar and its own way between the views, and
 * the revision frame's top bar, phase rail and overlays are not drawn while
 * it is open — the six phases are the revision round's, and a reader in this
 * workspace is not in one.
 *
 * **What it holds.** Nothing. The view on screen is the one the page's hash
 * names (`useLearningView`), so a reload, a bookmark and the back button
 * land on the view the reader was on; the panels below read the service for
 * themselves and are given the workbench's **cycle**, so a record written
 * elsewhere is on screen when the page reads again.
 *
 * **And it is the same design language, not a second one.** The frame's
 * classes live in `styles/views/learning.css` and take their values from
 * the same tokens the revision frame's take; the views are the ones that
 * were already in the tree, drawn by the same `Panel` they always were. A
 * view that needed the revision frame around it would be a view to make
 * frame-agnostic; none of the five did.
 */

import type { JSX } from 'react'

import { usePanelWords } from './englishState'
import { LEARNING_VIEWS, navigateLearning, useLearningView } from './router'
import { GuidanceView } from '../views/GuidanceView'
import { IssuesView } from '../views/IssuesView'
import { MultiSourceSearchView } from '../views/MultiSourceSearchView'
import { ProposalsView } from '../views/ProposalsView'
import { TrajectoryView } from '../views/TrajectoryView'

/** What the workspace is given by the page that draws it. */
export interface MultiSourceWorkspaceProps {
  /**
   * The workbench's cycle.
   *
   * **The views read again when the workbench reads again**, so a record
   * written elsewhere is on screen when the page refreshes rather than only
   * after a reload.
   */
  readonly cycle: number
  /** Ask the workbench to read again, for a view whose own write changed what it shows. */
  readonly onChanged: () => void
  /** Go back to the revision workspace. */
  readonly onOpenRevision: () => void
}

/** The multi-source workspace, drawn. */
export function MultiSourceWorkspace({
  cycle,
  onChanged,
  onOpenRevision,
}: MultiSourceWorkspaceProps): JSX.Element {
  const view = useLearningView()
  const words = usePanelWords().workspace

  return (
    <div className="learning">
      <header className="learning__bar">
        <div className="learning__identity">
          <span className="learning__mark" aria-hidden="true" />
          <h1 className="learning__title">{words.title}</h1>
        </div>
        <button type="button" className="learning__leave" onClick={onOpenRevision}>
          {words.leave}
        </button>
      </header>

      <p className="learning__note">{words.note}</p>

      <nav className="learning__views" aria-label={words.viewsLabel}>
        {LEARNING_VIEWS.map((name) => (
          <button
            key={name}
            type="button"
            className="learning__view"
            // The view on screen is the one the address names; saying so
            // here is what tells a reader — and a screen reader — which of
            // the five is drawn, without the address having to be read.
            aria-current={name === view ? 'page' : undefined}
            onClick={() => {
              navigateLearning(name)
            }}
          >
            {words.views[name]}
          </button>
        ))}
      </nav>

      <div className="learning__area">
        {view === 'trajectory' ? <TrajectoryView cycle={cycle} /> : null}
        {view === 'search' ? <MultiSourceSearchView cycle={cycle} onChanged={onChanged} /> : null}
        {view === 'guidance' ? <GuidanceView cycle={cycle} onChanged={onChanged} /> : null}
        {view === 'issues' ? <IssuesView cycle={cycle} onChanged={onChanged} /> : null}
        {view === 'proposals' ? <ProposalsView cycle={cycle} onChanged={onChanged} /> : null}
      </div>
    </div>
  )
}

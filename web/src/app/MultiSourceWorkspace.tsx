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
 * **The workspace looks like one.** The bar carries the same way-home
 * control the revision frame's bar carries — the house icon and its label on
 * the left, not a lone "leave" on the right. Below the bar, the five views
 * are introduced as an overview, a tab strip says which one is drawn, and
 * the current view opens with its own name and one-line purpose before the
 * panel. The column fills the window on a wide screen instead of sitting in
 * a narrow strip with empty margins.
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

import { cx } from './classNames'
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
  /** Go back to the home workbench. */
  readonly onOpenHome: () => void
}

/** The house: the way back to the home workbench, as the revision bar draws it. */
function HomeIcon(): JSX.Element {
  return (
    <svg
      className="icon"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M3.2 9.2 10 3.6l6.8 5.6" />
      <path d="M5 8.4v7.4h10V8.4" />
      <path d="M8.4 15.8v-4.2h3.2v4.2" />
    </svg>
  )
}

/** The two-digit position a view holds in the five. */
function stepNumber(index: number): string {
  return String(index + 1).padStart(2, '0')
}

/** The multi-source workspace, drawn. */
export function MultiSourceWorkspace({
  cycle,
  onChanged,
  onOpenHome,
}: MultiSourceWorkspaceProps): JSX.Element {
  const view = useLearningView()
  const words = usePanelWords().workspace
  const viewIndex = LEARNING_VIEWS.indexOf(view)

  return (
    <div className="learning">
      <header className="learning__bar">
        <div className="learning__identity">
          <span className="learning__mark" aria-hidden="true" />
          <button type="button" className="top-bar__button top-bar__home" onClick={onOpenHome}>
            <HomeIcon />
            {words.leave}
          </button>
          <h1 className="learning__title">{words.title}</h1>
        </div>
      </header>

      <div className="learning__scroll">
        <div className="learning__column">
          <section className="learning__hero" aria-labelledby="learning-note-heading">
            <p className="learning__eyebrow" id="learning-note-heading">
              {words.overviewLabel}
            </p>
            <p className="learning__note">{words.note}</p>
            <ul className="learning__overview" aria-label={words.overviewLabel}>
              {LEARNING_VIEWS.map((name, index) => (
                <li
                  key={name}
                  className={cx(
                    'learning__overview-item',
                    name === view && 'learning__overview-item--active',
                  )}
                >
                  <span className="learning__overview-index" aria-hidden="true">
                    {stepNumber(index)}
                  </span>
                  <span className="learning__overview-name">{words.views[name]}</span>
                  <span className="learning__overview-body">{words.describe[name]}</span>
                </li>
              ))}
            </ul>
          </section>

          <nav className="learning__views" aria-label={words.viewsLabel}>
            {LEARNING_VIEWS.map((name, index) => (
              <button
                key={name}
                type="button"
                className="learning__view"
                aria-label={words.views[name]}
                // The view on screen is the one the address names; saying so
                // here is what tells a reader — and a screen reader — which of
                // the five is drawn, without the address having to be read.
                aria-current={name === view ? 'page' : undefined}
                onClick={() => {
                  navigateLearning(name)
                }}
              >
                <span className="learning__view-index" aria-hidden="true">
                  {stepNumber(index)}
                </span>
                {words.views[name]}
              </button>
            ))}
          </nav>

          <div className="learning__area">
            <header className="learning__stage-head">
              <p className="learning__stage-step">
                {words.step(viewIndex + 1, LEARNING_VIEWS.length)}
              </p>
              <p className="learning__stage-title">{words.views[view]}</p>
              <p className="learning__stage-lead">{words.describe[view]}</p>
            </header>
            {view === 'trajectory' ? <TrajectoryView cycle={cycle} /> : null}
            {view === 'search' ? (
              <MultiSourceSearchView cycle={cycle} onChanged={onChanged} />
            ) : null}
            {view === 'guidance' ? <GuidanceView cycle={cycle} onChanged={onChanged} /> : null}
            {view === 'issues' ? <IssuesView cycle={cycle} onChanged={onChanged} /> : null}
            {view === 'proposals' ? <ProposalsView cycle={cycle} onChanged={onChanged} /> : null}
          </div>
        </div>
      </div>
    </div>
  )
}

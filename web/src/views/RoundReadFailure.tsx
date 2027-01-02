/**
 * The review round that could not be read.
 *
 * **A failure is drawn as a failure, not as the sample.** A refresh that
 * hit a transient failure used to swap the workspace's project for the
 * fixture, and a reader had no way to tell the desk was not their round.
 * So a failed read draws this panel instead: what happened, the service's
 * own message when it gave one, and the retry that reads the round again.
 */

import type { JSX } from 'react'

import { TEXT } from '../app/strings'

/** What the panel is drawn for: a review screen or the delivery centre. */
export interface RoundReadFailureProps {
  /** The screen's accessible name. */
  readonly label: string
  /** The service's own message when it gave one. */
  readonly message: string | null
  /** Read the round again. */
  readonly onRetry: () => void
}

export function RoundReadFailure({ label, message, onRetry }: RoundReadFailureProps): JSX.Element {
  return (
    <section className="round-failure" aria-label={label}>
      <h2 className="round-failure__title">{TEXT.review.readFailed.title}</h2>
      <p className="round-failure__body" role="status">
        {TEXT.review.readFailed.body}
      </p>
      {message !== null ? <p className="round-failure__detail">{message}</p> : null}
      <button type="button" className="button round-failure__retry" onClick={onRetry}>
        {TEXT.review.readFailed.retry}
      </button>
    </section>
  )
}

/** The round is being read: no sample content is drawn while waiting. */
export function RoundReadPending({ label }: { readonly label: string }): JSX.Element {
  return (
    <section className="round-failure round-failure--pending" aria-label={label} aria-busy="true">
      <p className="round-failure__body" role="status">
        {TEXT.review.readPending.body}
      </p>
      <div className="round-failure__skeleton" aria-hidden="true">
        <span className="round-failure__skeleton-bar round-failure__skeleton-bar--wide" />
        <span className="round-failure__skeleton-bar" />
        <span className="round-failure__skeleton-bar round-failure__skeleton-bar--short" />
      </div>
    </section>
  )
}

/** The workspace holds no round: an honest empty state, never a sample. */
export function RoundReadEmpty({ label }: { readonly label: string }): JSX.Element {
  return (
    <section className="round-failure round-failure--empty" aria-label={label}>
      <h2 className="round-failure__title">{TEXT.review.readEmpty.title}</h2>
      <p className="round-failure__body" role="status">
        {TEXT.review.readEmpty.body}
      </p>
    </section>
  )
}

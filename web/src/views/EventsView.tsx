/**
 * The task's events, as the service reports them.
 *
 * **Why this panel exists.** The work order's carried limitation says *the
 * event stream is not consumed by the UI*. The stream is the service's
 * account of what happened, and until this panel the workbench drew only the
 * task as it stands — so a change that altered the event log alone was
 * invisible here.
 *
 * **What it draws, and what it refuses to draw.** Each row is one event the
 * service sent: its `seq`, its `type`, and the transition when it has one.
 * The panel does not interpret the payload and does not derive a story from
 * the sequence; the service's events are facts about what happened, and a
 * second telling of them here would be a second source of truth.
 *
 * **A disconnect is shown, not swallowed.** The line above the list says
 * whether the reader is connected, reconnecting, or has given up, and in the
 * last case it offers the way back. A panel that kept drawing its last page
 * while the stream was dead would be a stopped clock with a working face.
 *
 * **The cursor is visible.** The status line names the last event read, which
 * is the number the reader resumes from; a reader who wants to know whether
 * an event is missing can see where the panel has got to.
 *
 * **The words are the layer's, and the stream's error is the service's.**
 * Every sentence here comes from the panels' table and follows 英文对照; the
 * error a failed connection carries is the service's own message and is
 * drawn as it arrived.
 *
 * **A new event asks the workbench to read again.** The stream is the
 * service's account of what happened; when the newest `seq` grows, the
 * workbench's held answer is stale, so the panel turns its cycle through
 * `onReadAgain`. A reconnect that re-delivers events already seen does not
 * turn it again.
 */

import { useEffect, useId, useRef } from 'react'
import type { JSX } from 'react'

import type { EventStreamState } from '../api/events'
import type { Event } from '../api/generated'
import { usePanelWords } from '../app/englishState'
import type { PanelWords } from '../app/strings'
import { useEventStream } from '../app/useEventStream'
import { RecordList } from './Panel'

interface EventsViewProps {
  /** How long a reconnect waits; zero in tests so nothing depends on a clock. */
  readonly retryMs?: number
  /** Consecutive failures before the panel says it is disconnected. */
  readonly maxAttempts?: number
  /** Ask the workbench to read again when the newest event is new. */
  readonly onReadAgain?: () => void
}

/** The whole event, as the service sent it, for the raw-record details. */
function rawRecord(event: Event): string {
  try {
    return JSON.stringify(event, null, 2) ?? ''
  } catch {
    return ''
  }
}

/** What the connection line says, in the panel's words. */
function statusLine(
  state: EventStreamState,
  events: readonly Event[],
  words: PanelWords['events'],
): string {
  const last = events.length === 0 ? null : (events[events.length - 1]?.seq ?? null)
  const first = events.length === 0 ? null : (events[0]?.seq ?? null)
  switch (state.kind) {
    case 'connecting':
      return words.connecting
    case 'live':
      return last === null || first === null
        ? words.liveNone
        : words.live(first, last, events.length)
    case 'reconnecting':
      return (
        words.interrupted(state.attempt, state.error.message) +
        (last === null ? words.resumingFromStart : words.resumingAfter(last))
      )
    case 'disconnected':
      return (
        words.disconnected(state.attempt, state.error.message) +
        (last === null ? words.noneBeforeLost : words.stillShown(events.length, last))
      )
  }
}

export function EventsView({ retryMs, maxAttempts, onReadAgain }: EventsViewProps): JSX.Element {
  const headingId = useId()
  const words = usePanelWords().events
  const { events, state, retry } = useEventStream({
    ...(retryMs === undefined ? {} : { retryMs }),
    ...(maxAttempts === undefined ? {} : { maxAttempts }),
  })
  const lastSeq = useRef(0)
  useEffect(() => {
    const newest = events.length === 0 ? 0 : (events[events.length - 1]?.seq ?? 0)
    if (newest > lastSeq.current) {
      lastSeq.current = newest
      onReadAgain?.()
    }
  }, [events, onReadAgain])
  const disconnected = state.kind === 'disconnected'
  return (
    <section className="panel" aria-labelledby={headingId}>
      <h2 className="panel__title" id={headingId}>
        {words.title}
      </h2>
      <p className="panel__note">{words.note}</p>
      <p className={disconnected ? 'panel__error' : 'panel__status'} role="status">
        {statusLine(state, events, words)}
      </p>
      {disconnected ? (
        <p className="workbench__actions">
          <button className="button" type="button" onClick={retry}>
            {words.reconnect}
          </button>
        </p>
      ) : null}
      {events.length === 0 ? (
        <p className="panel__status">{words.noEvent}</p>
      ) : (
        <RecordList>
          {events.map((event) => (
            <li className="record" key={event.seq}>
              <span className="record__key">#{event.seq}</span>
              <span className="record__name">{words.describe(event.type)}</span>
              {event.occurred_at !== undefined ? (
                <span className="record__detail">{words.when(event.occurred_at)}</span>
              ) : null}
              <details className="record__more">
                <summary>{words.details}</summary>
                <span className="record__detail">{event.type}</span>
                {event.transition !== undefined && event.transition !== null ? (
                  <span className="record__detail">
                    {words.transition(event.transition.from_state, event.transition.to_state)}
                  </span>
                ) : null}
                <pre className="record__json">{rawRecord(event)}</pre>
              </details>
            </li>
          ))}
        </RecordList>
      )}
    </section>
  )
}

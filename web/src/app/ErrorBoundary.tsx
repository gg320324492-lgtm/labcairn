/**
 * The frame's render boundary.
 *
 * **A render error is drawn as a screen, not a blank page.** React unmounts
 * the whole tree when a component throws during render; without a boundary
 * the reader sees nothing and cannot tell a failed screen from an empty one.
 * The fallback names what happened and offers a retry and a way home.
 */

import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'

import { TEXT } from './strings'

interface ErrorBoundaryProps {
  readonly children: ReactNode
}

interface ErrorBoundaryState {
  readonly failed: boolean
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  override state: ErrorBoundaryState = { failed: false }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { failed: true }
  }

  override componentDidCatch(_error: Error, _info: ErrorInfo): void {
    // The fallback is the reader's answer; the console already carries the
    // component stack React reports for the throw.
  }

  override render(): ReactNode {
    if (!this.state.failed) return this.props.children
    return (
      <main className="frame-error" role="alert">
        <h1 className="frame-error__title">{TEXT.frame.renderErrorTitle}</h1>
        <p className="frame-error__body">{TEXT.frame.renderErrorBody}</p>
        <div className="frame-error__actions">
          <button
            type="button"
            className="button"
            onClick={() => {
              this.setState({ failed: false })
            }}
          >
            {TEXT.frame.renderErrorRetry}
          </button>
          <a className="frame-error__link" href="#/manuscripts">
            {TEXT.frame.renderErrorHome}
          </a>
        </div>
      </main>
    )
  }
}

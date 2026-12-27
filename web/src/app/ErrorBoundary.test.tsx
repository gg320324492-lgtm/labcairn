import { fireEvent, render, screen } from '@testing-library/react'
import type { JSX } from 'react'
import { describe, expect, it } from 'vitest'

import { ErrorBoundary } from './ErrorBoundary'
import { TEXT } from './strings'

function Boom(): JSX.Element {
  throw new Error('the screen could not render')
}

describe('the render boundary', () => {
  it('draws the fallback when a screen throws during render', () => {
    const quiet = console.error
    console.error = () => {}
    try {
      render(
        <ErrorBoundary>
          <Boom />
        </ErrorBoundary>,
      )
    } finally {
      console.error = quiet
    }

    expect(screen.getByRole('alert')).toHaveTextContent(TEXT.frame.renderErrorTitle)
    expect(screen.getByText(TEXT.frame.renderErrorBody)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.frame.renderErrorRetry })).toBeEnabled()
    expect(screen.getByRole('link', { name: TEXT.frame.renderErrorHome })).toHaveAttribute(
      'href',
      '#/manuscripts',
    )
  })

  it('retries the render when the reader asks', () => {
    const quiet = console.error
    console.error = () => {}
    try {
      render(
        <ErrorBoundary>
          <Boom />
        </ErrorBoundary>,
      )
      fireEvent.click(screen.getByRole('button', { name: TEXT.frame.renderErrorRetry }))
    } finally {
      console.error = quiet
    }
    expect(screen.getByRole('alert')).toHaveTextContent(TEXT.frame.renderErrorTitle)
  })
})

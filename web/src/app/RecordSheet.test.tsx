import { useEffect, useState } from 'react'
import type { JSX, ReactNode } from 'react'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'
import { RecordSheet } from './RecordSheet'
import { TEXT } from './strings'

/**
 * The record sheet's four tabs, tested on the sheet alone.
 *
 * **What is checked is the tab pattern, not the panels.** The panels the
 * sheet mounts are the reused ones, and they keep their own tests; what is
 * new here is the strip that chooses between them — so the sheet is drawn
 * with a marked child in each tab, and the assertions are about which of
 * them is showing, which of them has the focus, and what the browser's tab
 * order is made of.
 *
 * **How "Tab moves into the panel" is checked.** jsdom does not move the
 * focus when a key is pressed, so the property is checked the way the
 * browser decides it: the tab order is the document order of the elements
 * that take a tab stop, and the panel must be the stop that follows the
 * selected tab. A real key press was checked in a browser at 1200 × 800
 * (the report says what was measured).
 */

const { events, plan, artefacts, approvals } = TEXT.sheet.tabs

/**
 * The two readers the sheet mounts itself are the reused panels too, and
 * they read `/records` when the sheet opens. The fake is installed so the
 * sheet's test keeps its own panels answering rather than reaching the
 * network.
 */
let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** A child that says which tab it was mounted in. */
function Marked({ tab }: { readonly tab: string }): JSX.Element {
  return <p>{`the ${tab} tab's panel`}</p>
}

/** The sheet, with one marked child per tab. */
function renderSheet(onClose: () => void = vi.fn(), children?: ReactNode) {
  return render(
    <RecordSheet
      onClose={onClose}
      events={<Marked tab="events" />}
      plan={<Marked tab="plan" />}
      artefacts={<Marked tab="artefacts" />}
      approvals={<Marked tab="approvals" />}
    >
      {children}
    </RecordSheet>,
  )
}

/** The tab with this name. */
function tab(name: string): HTMLElement {
  return screen.getByRole('tab', { name })
}

/** The panel this tab controls, whether or not it is showing. */
function panelOf(name: string): HTMLElement {
  const id = tab(name).getAttribute('aria-controls')
  expect(id).not.toBeNull()
  const panel = document.getElementById(id ?? '')
  expect(panel).not.toBeNull()
  return panel as HTMLElement
}

/**
 * The elements that take a tab stop, in the order the browser visits them.
 *
 * This is the browser's own rule written down: an element that is hidden
 * takes no stop, an element with a negative `tabindex` takes none either,
 * and what is left is visited in document order.
 */
function tabStops(): HTMLElement[] {
  return Array.from(
    document.querySelectorAll<HTMLElement>('a[href], button, input, select, textarea, [tabindex]'),
  ).filter((element) => element.tabIndex >= 0 && element.closest('[hidden]') === null)
}

describe('the record sheet', () => {
  it('draws the four tabs the design names, in its order', () => {
    renderSheet()

    const tabs = within(screen.getByRole('tablist', { name: TEXT.sheet.tabsLabel })).getAllByRole(
      'tab',
    )
    expect(tabs.map((one) => one.textContent)).toEqual([events, plan, artefacts, approvals])
  })

  it('wires every tab to the panel it controls, and the panel back to its tab', () => {
    renderSheet()

    for (const key of ['events', 'plan', 'artefacts', 'approvals'] as const) {
      const name = TEXT.sheet.tabs[key]
      const panel = panelOf(name)
      expect(panel).toHaveAttribute('role', 'tabpanel')
      expect(panel).toHaveAttribute('aria-labelledby', tab(name).id)
      expect(within(panel).getByText(`the ${key} tab's panel`)).toBeInTheDocument()

      // The panel's accessible name is its tab's name, and there is one
      // panel by that name — asked of the one that is showing.
      fireEvent.click(tab(name))
      expect(screen.getByRole('tabpanel', { name })).toBe(panel)
    }
  })

  it('shows the first tab, and swaps the panel when another tab is clicked', () => {
    renderSheet()

    expect(panelOf(events)).toBeVisible()
    expect(screen.queryByRole('tabpanel', { name: plan })).toBeNull()
    expect(tab(events)).toHaveAttribute('aria-selected', 'true')
    expect(tab(plan)).toHaveAttribute('aria-selected', 'false')

    fireEvent.click(tab(plan))

    expect(panelOf(plan)).toBeVisible()
    expect(within(panelOf(plan)).getByText("the plan tab's panel")).toBeInTheDocument()
    // The tab that is no longer showing is out of the accessibility tree,
    // and what it holds is in the page but not drawn.
    expect(screen.queryByRole('tabpanel', { name: events })).toBeNull()
    expect(screen.getByText("the events tab's panel")).not.toBeVisible()
    expect(tab(plan)).toHaveAttribute('aria-selected', 'true')
    expect(tab(events)).toHaveAttribute('aria-selected', 'false')
  })

  it('moves between tabs with the arrow keys, and wraps at the ends', () => {
    renderSheet()

    tab(events).focus()
    fireEvent.keyDown(tab(events), { key: 'ArrowRight' })
    expect(tab(plan)).toHaveFocus()
    expect(tab(plan)).toHaveAttribute('aria-selected', 'true')
    expect(panelOf(plan)).toBeVisible()

    fireEvent.keyDown(tab(plan), { key: 'ArrowRight' })
    fireEvent.keyDown(tab(artefacts), { key: 'ArrowRight' })
    expect(tab(approvals)).toHaveFocus()
    expect(tab(approvals)).toHaveAttribute('aria-selected', 'true')

    // Past the last tab is the first one, and before the first is the last.
    fireEvent.keyDown(tab(approvals), { key: 'ArrowRight' })
    expect(tab(events)).toHaveFocus()
    expect(tab(events)).toHaveAttribute('aria-selected', 'true')
    fireEvent.keyDown(tab(events), { key: 'ArrowLeft' })
    expect(tab(approvals)).toHaveFocus()
    expect(tab(approvals)).toHaveAttribute('aria-selected', 'true')

    // Home and End are the ends, and the keys the pattern does not use are
    // left to the browser: nothing is selected, and nothing is prevented.
    fireEvent.keyDown(tab(approvals), { key: 'Home' })
    expect(tab(events)).toHaveFocus()
    fireEvent.keyDown(tab(events), { key: 'End' })
    expect(tab(approvals)).toHaveFocus()
    expect(fireEvent.keyDown(tab(approvals), { key: 'ArrowDown' })).toBe(true)
    expect(tab(approvals)).toHaveAttribute('aria-selected', 'true')
  })

  it('moves between tabs whichever tab has the focus', () => {
    renderSheet()

    // The selection is on the first tab and the focus is on the third: the
    // arrow moves from where the reader is, not from where the selection is.
    fireEvent.click(tab(artefacts))
    tab(artefacts).focus()
    fireEvent.keyDown(tab(artefacts), { key: 'ArrowLeft' })
    expect(tab(plan)).toHaveFocus()
    expect(tab(plan)).toHaveAttribute('aria-selected', 'true')
    expect(panelOf(plan)).toBeVisible()
  })

  it('leaves the tabs for the panel on Tab', () => {
    renderSheet()

    // The tablist is one tab stop: the selected tab.
    expect(tabStops().filter((stop) => stop.getAttribute('role') === 'tab')).toEqual([tab(events)])
    expect(tab(events)).toHaveAttribute('tabindex', '0')
    expect(tab(plan)).toHaveAttribute('tabindex', '-1')
    expect(tab(artefacts)).toHaveAttribute('tabindex', '-1')
    expect(tab(approvals)).toHaveAttribute('tabindex', '-1')

    // And the stop after it is the panel it controls.
    const stops = tabStops()
    expect(stops[stops.indexOf(tab(events)) + 1]).toBe(panelOf(events))
    expect(panelOf(events)).toHaveAttribute('tabindex', '0')

    // Which holds for whichever tab is open, and for a panel that has a
    // control of its own inside it.
    fireEvent.click(tab(approvals))
    const approvalsStops = tabStops()
    expect(approvalsStops.indexOf(panelOf(approvals))).toBe(
      approvalsStops.indexOf(tab(approvals)) + 1,
    )
  })

  it('keeps a tab that is not showing mounted, with what it holds', () => {
    let mounts = 0
    function Note(): JSX.Element {
      const [text, setText] = useState('')
      useEffect(() => {
        mounts += 1
      }, [])
      return (
        <input
          aria-label="a note"
          value={text}
          onChange={(event) => {
            setText(event.target.value)
          }}
        />
      )
    }
    render(
      <RecordSheet
        onClose={vi.fn()}
        events={<Note />}
        plan={<Marked tab="plan" />}
        artefacts={<Marked tab="artefacts" />}
        approvals={<Marked tab="approvals" />}
      />,
    )

    const note = screen.getByRole('textbox', { name: 'a note' })
    fireEvent.change(note, { target: { value: 'kept' } })
    fireEvent.click(tab(artefacts))
    fireEvent.click(tab(approvals))
    fireEvent.click(tab(events))

    expect(mounts).toBe(1)
    expect(screen.getByRole('textbox', { name: 'a note' })).toHaveValue('kept')
  })

  it('draws what it is given under the tabs, whichever one is open', () => {
    renderSheet(vi.fn(), <p>the page&rsquo;s own notice</p>)

    for (const name of [events, plan, artefacts, approvals]) {
      fireEvent.click(tab(name))
      expect(screen.getByText('the page’s own notice')).toBeVisible()
    }
  })

  it('closes on Escape, and on its own close button', () => {
    const onClose = vi.fn()
    renderSheet(onClose)

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(onClose).toHaveBeenCalledTimes(1)

    fireEvent.click(screen.getByRole('button', { name: TEXT.sheet.close }))
    expect(onClose).toHaveBeenCalledTimes(2)
  })

  it('is a dialog that is not modal: what is behind it is still reached', () => {
    const pressed = vi.fn()
    render(
      <>
        <button type="button" onClick={pressed}>
          the screen underneath
        </button>
        <RecordSheet
          onClose={vi.fn()}
          events={<Marked tab="events" />}
          plan={<Marked tab="plan" />}
          artefacts={<Marked tab="artefacts" />}
          approvals={<Marked tab="approvals" />}
        />
      </>,
    )

    expect(screen.getByRole('dialog', { name: TEXT.sheet.title })).not.toHaveAttribute('aria-modal')
    const behind = screen.getByRole('button', { name: 'the screen underneath' })
    expect(tabStops()).toContain(behind)
    fireEvent.click(behind)
    expect(pressed).toHaveBeenCalledTimes(1)
    // The sheet is still there, and still shows what it showed.
    expect(panelOf(events)).toBeVisible()
  })
})

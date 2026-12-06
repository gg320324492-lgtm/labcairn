import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { forgetSessionToken } from '../api/session'
import { revisionInterruptedPath } from '../api/paths'
import { PANELS_EN } from '../app/strings'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi, INTERRUPTED_RECEIPT_ID } from '../test/fakeApi'
import { InterruptedView, RecordsView } from './RecordsView'

/**
 * The two readers, tested against a fake of the local API at the network
 * boundary.
 *
 * **The fake answers `fetch`, so the client, the paths and the panel are the
 * real thing.** What is checked is the property each reader exists for: the
 * ledger's entries are drawn from `/records`, and an interrupted publication
 * is drawn from `/revision/interrupted` for the receipt the reader names —
 * and each test fails when its panel stops making that read.
 */

let fake: FakeApi

englishLayerOn()

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the evidence ledger reader', () => {
  it('draws the ledger’s entries, each with whose words it is', async () => {
    render(<RecordsView />)

    // Every record the ledger holds, by the id the service gave it. The
    // ledger is read from `/records`; a panel that stopped reading would
    // draw none of these.
    expect(await screen.findByText(PANELS_EN.records.record('rec-rule'))).toBeDefined()
    expect(screen.getByText(PANELS_EN.records.record('rec-person'))).toBeDefined()
    expect(screen.getByText(PANELS_EN.records.record('rec-model'))).toBeDefined()

    // The fields the ledger's contract carries: whose words, standing, kind.
    expect(screen.getByText(PANELS_EN.records.status('verified_by_rule'))).toBeDefined()
    expect(screen.getByText(PANELS_EN.records.kind('result'))).toBeDefined()
    expect(screen.getByText(PANELS_EN.records.writtenBy('alice'))).toBeDefined()

    expect(fake.requestsTo('/records')).toHaveLength(1)
  })

  it('says the ledger holds no records when it is empty', async () => {
    fake.state.records = []
    render(<RecordsView />)

    // An empty ledger is said in words, not left blank.
    expect(await screen.findByText(PANELS_EN.records.nothing)).toBeDefined()
  })
})

describe('the interrupted-publication reader', () => {
  it('says no receipt is named until one is', async () => {
    render(<InterruptedView />)

    // The panel's own idle state: it has no question to ask yet, and it says
    // so rather than drawing a blank.
    expect(await screen.findByText(PANELS_EN.interrupted.notAsked)).toBeDefined()
    // Nothing was asked of the service.
    expect(fake.requestsTo(revisionInterruptedPath(INTERRUPTED_RECEIPT_ID))).toHaveLength(0)
  })

  it('draws the publication for the receipt the reader names', async () => {
    render(<InterruptedView />)

    fireEvent.change(screen.getByLabelText(PANELS_EN.interrupted.receiptLabel), {
      target: { value: INTERRUPTED_RECEIPT_ID },
    })
    fireEvent.click(screen.getByRole('button', { name: PANELS_EN.interrupted.ask }))

    // The service's answer, drawn by the fields the contract carries. A
    // panel that stopped asking `/revision/interrupted` would never draw it.
    expect(
      await screen.findByText(
        PANELS_EN.interrupted.operation('0193f0a1-0000-7000-8000-0000000000e2'),
      ),
    ).toBeDefined()
    expect(screen.getByText(PANELS_EN.interrupted.copyKey('staging/winter.md'))).toBeDefined()
    expect(screen.getByText(PANELS_EN.interrupted.status)).toBeDefined()

    expect(fake.requestsTo(revisionInterruptedPath(INTERRUPTED_RECEIPT_ID))).toHaveLength(1)
  })

  it('says there is no interrupted publication for a receipt the record does not hold', async () => {
    render(<InterruptedView />)

    fireEvent.change(screen.getByLabelText(PANELS_EN.interrupted.receiptLabel), {
      target: { value: 'a-loop-the-record-does-not-hold' },
    })
    fireEvent.click(screen.getByRole('button', { name: PANELS_EN.interrupted.ask }))

    // The service's refusal is drawn as "no interrupted publication here",
    // in the panel's own words, with the service's sentence beneath it —
    // explicit, not blank.
    expect(
      await screen.findByText(
        PANELS_EN.interrupted.noInterruption('a-loop-the-record-does-not-hold'),
      ),
    ).toBeDefined()
    expect(screen.getByText(/the record holds no interrupted publication/)).toBeDefined()
  })
})

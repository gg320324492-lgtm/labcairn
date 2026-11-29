/**
 * What the workbench does with the evidence gate's verdict.
 *
 * **The question.** The gate judges a *set* of records and says so: it
 * passes or it does not, and it names the records it judged and the records
 * it did not. The command line draws that statement and the API returns it.
 * This file asks the third surface the same question — *what does the web
 * workbench do with it?* — and it asks it by driving the workbench, not by
 * reading it.
 *
 * **Three answers, and they are not the same.**
 *
 * * The **ledger's** view of one record reaches the screen: the record's
 *   status (`verified_by_rule`) and the verification entries its own log
 *   holds (`c2`, `pass`). The Proposals panel draws both.
 * * The **gate's** view of a set of records reaches no screen. The one
 *   response that carries it — the body of the report render — reaches the
 *   client and is bound by nobody, so the verdict never becomes state and no
 *   component can draw it. **The workbench is a task view**: it draws the
 *   task, its plan, its stages, its sources and its artefacts, and the report
 *   it shows is the artefact and the artefact's own bytes.
 * * A report the gate **refused** does reach the screen, as the service's own
 *   sentence: the refusal banner carries the gate's message, which names
 *   every objection and the record each one is about.
 *
 * **The second answer is a design, and it is watched as one.** The witness
 * that says the verdict is not on the screen fails if the workbench ever
 * begins to draw it — which is the tree's way of saying that the design
 * moved, and that this file's record must move with it.
 *
 * **And the double has to be able to lie.** The witness that says a verdict
 * is absent is worth nothing if the service never sent one, so the fake
 * answers a report render with a gate's verdict over records whose ids say
 * what they are, and the witness says that the answer carried one before it
 * says that the screen shows none of it.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'

/** The ids the fake's gate judges, and the ids it does not. */
const JUDGED_ID = 'rec-judged-by-the-gate'
const UNJUDGED_ID = 'rec-unjudged-by-the-gate'

/**
 * The gate's refusal, in the shape the service sends every refusal in.
 *
 * **The message is the layer's own sentence**, and the layer's sentence names
 * every objection it raised and the record each one is about — so a witness
 * that looks for the objection's record is looking for the gate's own words
 * and not for a paraphrase of them.
 */
const GATE_REFUSAL = {
  reason: 'report_evidence_refused',
  message:
    'application refused (report_evidence_refused): the evidence gate refused the report ' +
    'before anything was written: 1 objection(s) over the 2 record(s) the report states as ' +
    'established. rec-drifted (drift): the re-run disagreed with the logged verdict. ' +
    'Nothing was written.',
}

/** The checked-in TypeScript contract, which the tree holds against the API's own. */
const contractPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'api', 'generated.ts')

/**
 * The fields the checked-in contract names for a type.
 *
 * **The contract is read out of the file, and not from a list written beside
 * it.** A list of the fields would be a second spelling of the contract, and
 * it would go quiet when the contract moved — which is the one thing the
 * check exists to catch. So the names come from the checked-in TypeScript,
 * which `tests/test_api.py` holds against the service's OpenAPI document.
 *
 * The scan is written to fail loudly: a type the file does not have raises,
 * rather than yielding an empty list that every comparison would pass.
 */
function contractFields(typeName: string): {
  readonly required: string[]
  readonly optional: string[]
} {
  const source = readFileSync(contractPath, 'utf-8')
  const block = new RegExp(`export type ${typeName} = \\{([^}]*)\\}`).exec(source)
  const body = block === null ? undefined : block[1]
  if (body === undefined) {
    throw new Error(`the checked-in contract has no type named ${typeName}`)
  }
  const required: string[] = []
  const optional: string[] = []
  for (const line of body.split('\n')) {
    const field = /^\s{2}(\w+)(\?)?:/.exec(line)
    const name = field === null ? undefined : field[1]
    if (name !== undefined) {
      if (field !== null && field[2] === undefined) {
        required.push(name)
      } else {
        optional.push(name)
      }
    }
  }
  return { required, optional }
}

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** Render the workbench and wait for the button that asks for a report. */
async function renderTheWorkbench(): Promise<void> {
  render(<App />)
  await screen.findByRole('button', { name: 'Render the report' })
}

/** Ask for a report and wait for the workbench to settle afterwards. */
async function askForTheReport(): Promise<void> {
  const button = await screen.findByRole('button', { name: 'Render the report' })
  const artefactsBefore = fake.requestsTo('/artifacts').length
  fireEvent.click(button)
  await waitFor(() => expect(fake.reportRenders).toBe(1))
  await waitFor(() => {
    expect(fake.requestsTo('/artifacts').length).toBeGreaterThan(artefactsBefore)
    expect(screen.getByRole('button', { name: 'Render the report' })).toBeEnabled()
  })
}

describe("the ledger's view of one record", () => {
  it('puts a rule-verified record on the screen with its status and its logged verdict', async () => {
    await renderTheWorkbench()

    const record = (await screen.findByText('record rec-rule')).closest('li')
    expect(record).not.toBeNull()
    const body = within(record as HTMLElement)
    expect(body.getByText('status verified_by_rule')).toBeInTheDocument()
    expect(body.getByText('c2')).toBeInTheDocument()
    expect(body.getByText('pass')).toBeInTheDocument()
  })
})

describe("the gate's view of a set of records", () => {
  it('puts none of the verdict on the screen, though the service answered with one', async () => {
    await renderTheWorkbench()

    await askForTheReport()

    // The service really answered with a verdict, over records whose ids say
    // what they are. A witness that says "it is not on the screen" is worth
    // nothing if the answer never carried one.
    expect(fake.lastReportRendered?.evidence_gate.passed).toBe(true)
    expect(fake.lastReportRendered?.evidence_gate.considered).toEqual([JUDGED_ID])
    expect(fake.lastReportRendered?.unjudged_records).toEqual([UNJUDGED_ID])

    // And the screen shows none of it: the workbench is a task view, and the
    // report it draws is the artefact and the artefact's own bytes.
    expect(screen.queryByText(new RegExp(JUDGED_ID))).toBeNull()
    expect(screen.queryByText(new RegExp(UNJUDGED_ID))).toBeNull()
  })
})

describe('a report the gate refused', () => {
  it("puts the gate's own sentence on the screen, and claims no report", async () => {
    fake.refuseReport = true
    fake.reportRefusal = GATE_REFUSAL
    await renderTheWorkbench()

    const button = await screen.findByRole('button', { name: 'Render the report' })
    fireEvent.click(button)

    expect(await screen.findByText(/the evidence gate refused the report/)).toBeInTheDocument()
    expect(screen.getByText(/rec-drifted \(drift\)/)).toBeInTheDocument()
    expect(fake.reportRenders).toBe(1)
    // A refused report writes nothing, so the service answered with a refusal
    // and not with a report — and the workbench shows the refusal rather than
    // a report it does not have.
    expect(fake.lastReportRendered).toBeNull()
    expect(fake.lastReportRefusal?.reason).toBe('report_evidence_refused')
  })
})

describe('the shape the double answers in', () => {
  it('answers a report render with every field the checked-in contract names', async () => {
    await renderTheWorkbench()

    await askForTheReport()

    const served = fake.lastReportRendered
    if (served === null) {
      throw new Error('the service answered no report')
    }
    const contract = contractFields('ReportRendered')
    const keys = Object.keys(served)
    for (const field of contract.required) {
      expect(keys).toContain(field)
    }
    // And it carries nothing the contract does not name. The double used to
    // answer with a top-level `schema_version` that `ReportRendered` does not
    // have, and a field the contract does not describe is a shape no reader
    // of the contract was told about.
    for (const key of keys) {
      expect([...contract.required, ...contract.optional]).toContain(key)
    }
  })
})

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
 * * The **gate's** view of a set of records reaches the screen as well. The
 *   one response that carries it — the body of the report render — is held by
 *   the page that asked, and the Evidence panel draws it: the verdict, the
 *   records the gate judged, and the records it did not.
 * * A report the gate **refused** does reach the screen, as the service's own
 *   sentence: the refusal banner carries the gate's message, which names
 *   every objection and the record each one is about.
 *
 * **The second answer was a design, and the design moved.** This file first
 * measured that the workbench **dropped** the verdict — the body reached the
 * client and was bound by nobody, so the verdict never became state and no
 * component could draw it. The screen also claimed, in as many words, that
 * the service exposed no evidence records, which was false: `GET /records`
 * serves them and the Proposals panel draws them. **A screen that says
 * something false is the defect**, so the panel now draws the verdict and no
 * longer claims what is not true.
 *
 * **And the double has to be able to lie.** A witness that says a verdict is
 * on the screen is worth nothing if the service never sent one, so the fake
 * answers a report render with a gate's verdict over records whose ids say
 * what they are, and the witness says that the answer carried one before it
 * says that the screen shows it.
 *
 * **What the verdict is, and where it comes from.** The gate's verdict is in
 * the body of the report render and **nowhere else** — no row holds it, no
 * event carries it, and the report's own bytes do not print it. So no read can
 * recover it, and the page that asked is the only place it can be shown. The
 * witnesses below say so by watching three things: the verdict is on the
 * screen after a render; it is gone when another task is selected; and a
 * refused render shows the service's sentence and no verdict.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import type { Task } from '../api/generated'
import { forgetSessionToken } from '../api/session'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi } from '../test/fakeApi'
import { ProposalsView } from '../views/ProposalsView'
import { TEXT } from './strings'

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

englishLayerOn()

beforeEach(() => {
  // The page opens on the home workbench; this file is about the revision
  // frame's record sheet, so its tests start on a revision screen.
  window.history.replaceState(null, '', '#/manuscripts')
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
  // The panels the verdict is drawn in are the record's, and the action
  // that asks for a report is beside them — under 产物.
  fireEvent.click(await screen.findByRole('button', { name: TEXT.topBar.record }))
  fireEvent.click(screen.getByRole('tab', { name: TEXT.sheet.tabs.artefacts }))
  await screen.findByRole('button', { name: TEXT.frame.renderReport })
}

/** Ask for a report and wait for the workbench to settle afterwards. */
async function askForTheReport(): Promise<void> {
  const button = await screen.findByRole('button', { name: TEXT.frame.renderReport })
  const artefactsBefore = fake.requestsTo('/artifacts').length
  fireEvent.click(button)
  await waitFor(() => expect(fake.reportRenders).toBe(1))
  await waitFor(() => {
    expect(fake.requestsTo('/artifacts').length).toBeGreaterThan(artefactsBefore)
    expect(screen.getByRole('button', { name: TEXT.frame.renderReport })).toBeEnabled()
  })
}

describe("the ledger's view of one record", () => {
  it('puts a rule-verified record on the screen with its status and its logged verdict', async () => {
    // The ledger's panel is not part of this release's navigation, so the
    // frame does not mount it; the property is the panel's own, and it is
    // checked through the same network boundary.
    render(
      <ProposalsView
        cycle={0}
        onChanged={() => {
          /* nothing else reads for itself in this test */
        }}
      />,
    )

    const record = (await screen.findByText('record rec-rule')).closest('li')
    expect(record).not.toBeNull()
    const body = within(record as HTMLElement)
    expect(body.getByText('status verified_by_rule')).toBeInTheDocument()
    expect(body.getByText('c2')).toBeInTheDocument()
    expect(body.getByText('pass')).toBeInTheDocument()
  })
})

describe("the gate's view of a set of records", () => {
  it("puts the gate's verdict on the screen, over the records it judged and the ones it did not", async () => {
    await renderTheWorkbench()

    await askForTheReport()

    // The service really answered with a verdict, over records whose ids say
    // what they are. A witness that says "it is on the screen" is worth
    // nothing if the answer never carried one.
    expect(fake.lastReportRendered?.evidence_gate.passed).toBe(true)
    expect(fake.lastReportRendered?.evidence_gate.considered).toEqual([JUDGED_ID])
    expect(fake.lastReportRendered?.unjudged_records).toEqual([UNJUDGED_ID])

    // And the screen shows all of it: the verdict itself, and **both** of
    // the gate's lists. The two lists are one statement — the records the
    // gate judged, and the records the report named and the gate did not —
    // and a reader who saw only one of them could not tell what the other
    // held.
    const evidence = (await screen.findByRole('heading', { name: 'Evidence' })).closest('section')
    expect(evidence).not.toBeNull()
    const body = within(evidence as HTMLElement)
    expect(body.getByText('passed')).toBeInTheDocument()
    expect(body.getByText(JUDGED_ID)).toBeInTheDocument()
    expect(body.getByText(UNJUDGED_ID)).toBeInTheDocument()
  })

  it('draws a verdict the service did not pass, with the objections it raised', async () => {
    // The gate's other answer. A gate that refused the set refuses the report,
    // so a verdict that did not pass is one the service sent anyway — and the
    // screen must show it as it came, objections included.
    fake.reportGate = {
      passed: false,
      findings: [
        {
          evidence_id: JUDGED_ID,
          kind: 'drift',
          reason: 'the re-run disagreed with the logged verdict.',
        },
      ],
      considered: [JUDGED_ID],
    }
    await renderTheWorkbench()

    await askForTheReport()

    const evidence = (await screen.findByRole('heading', { name: 'Evidence' })).closest('section')
    expect(evidence).not.toBeNull()
    const body = within(evidence as HTMLElement)
    expect(body.getByText('did not pass')).toBeInTheDocument()
    expect(body.getByText('the re-run disagreed with the logged verdict.')).toBeInTheDocument()
  })

  it('shows no verdict before a report has been rendered', async () => {
    await renderTheWorkbench()

    // The page has not asked the service anything, so it has no verdict to
    // show — and a panel that drew one would be drawing a verdict of its own.
    const evidence = (await screen.findByRole('heading', { name: 'Evidence' })).closest('section')
    expect(evidence).not.toBeNull()
    const body = within(evidence as HTMLElement)
    expect(body.getByText(/No report has been rendered from this page yet/)).toBeInTheDocument()
    expect(body.queryByText(JUDGED_ID)).toBeNull()
  })
})

describe('the verdict of a task that is not the one on the screen', () => {
  /** The id of a second task in the store. */
  const OTHER_TASK_ID = '0193f0a1-0000-7000-8000-000000000002'

  it('forgets the verdict when another task is selected', async () => {
    // The double holds a second task, so the page has somewhere else to go.
    const other: Task = {
      ...fake.state.task.task,
      task_id: OTHER_TASK_ID,
      title: 'The second task',
      goal: {
        objective: 'Check the second observation.',
        success_criterion: 'An answer that names its records.',
      },
    }
    fake.state.tasks = [...fake.state.tasks, other]
    fake.taskStates.set(OTHER_TASK_ID, { ...fake.state.task, task: other })

    await renderTheWorkbench()
    await askForTheReport()

    expect(await screen.findByText(JUDGED_ID)).toBeInTheDocument()

    // Another task's gate is a different gate. A verdict left on the screen
    // beside a task it did not judge is a false screen, and the page's own
    // rule about showing the database rather than a memory of it forbids it.
    // The top bar's switcher is the page's way between manuscripts.
    fireEvent.click(await screen.findByRole('button', { name: fake.state.task.task.title }))
    fireEvent.click(screen.getByRole('button', { name: 'The second task' }))

    await waitFor(() => {
      expect(screen.queryByText(JUDGED_ID)).toBeNull()
    })
  })
})

describe('a report the gate refused', () => {
  it("puts the gate's own sentence on the screen, and claims no report", async () => {
    fake.refuseReport = true
    fake.reportRefusal = GATE_REFUSAL
    await renderTheWorkbench()

    const button = await screen.findByRole('button', { name: TEXT.frame.renderReport })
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

  it('shows no verdict beside the refusal, because a refused report judged nothing', async () => {
    fake.refuseReport = true
    fake.reportRefusal = GATE_REFUSAL
    await renderTheWorkbench()

    const button = await screen.findByRole('button', { name: TEXT.frame.renderReport })
    fireEvent.click(button)

    // The service sent a refusal and no body, so the page has no verdict to
    // draw. A panel that drew one would be drawing a gate's verdict that no
    // gate gave.
    const evidence = (await screen.findByRole('heading', { name: 'Evidence' })).closest('section')
    expect(evidence).not.toBeNull()
    const body = within(evidence as HTMLElement)
    await waitFor(() => {
      expect(body.getByText(/The last report render was refused/)).toBeInTheDocument()
    })
    expect(body.queryByText(JUDGED_ID)).toBeNull()
    expect(body.queryByText(UNJUDGED_ID)).toBeNull()
  })
})

describe("the panel's own sentence", () => {
  it('says nothing the tree has measured to be false', async () => {
    await renderTheWorkbench()

    // The sentence the panel used to carry — *"The service exposes no
    // evidence records"* — was false, and it was false in the way that
    // matters: `GET /records` serves them, and the Proposals panel draws
    // them on this same screen. A screen that says something false is the
    // defect, so the sentence is watched rather than trusted.
    expect(screen.queryByText(/The service exposes no evidence records/)).toBeNull()
    expect(document.body.textContent).not.toContain('exposes no evidence records')

    // And the records really are on the screen, so the claim would have been
    // false rather than merely stale. The ledger's panel is not part of this
    // release's navigation; it is drawn here beside the page, so that the
    // claim the sentence makes — that the records are on this screen — is
    // still the thing that is checked.
    render(
      <ProposalsView
        cycle={0}
        onChanged={() => {
          /* nothing else reads for itself in this test */
        }}
      />,
    )
    expect(await screen.findByText('record rec-rule')).toBeInTheDocument()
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

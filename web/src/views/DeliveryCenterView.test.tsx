import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { TEXT } from '../app/strings'
import { useReviewRound } from '../app/useReviewRound'
import { QUALITY_REPORT_FIXTURE } from '../test/fakeApi'
import { DeliveryCenterView } from './DeliveryCenterView'
import { fixtureDeliverablesExport, fixturePreview } from './deliveryFixture'
import { FIXTURE_APPLY_ROUND } from './deliveryRound'
import { fixtureManuscript, fixtureOpinions } from './reviewFixture'

/**
 * The delivery centre, driven through the network boundary.
 *
 * **What is checked here is the centre's own behaviour, and each property is
 * checked by exercising it**: the preview renders its counts and changes
 * before anything can be applied; the apply button stands down until the
 * preview has landed; a commit re-reads the round and names the binding; the
 * four deliverables draw with their digests, and an export click decodes the
 * wire's bytes and hands them to the browser. The fixture note is part of the
 * surface: a reader must be able to tell the centre's data from the
 * service's answer.
 */

let previewAnswer: unknown = fixturePreview
let opinionsAnswer: unknown = null
let deliverablesAnswer: unknown = fixtureDeliverablesExport
let qualityAnswer: unknown = QUALITY_REPORT_FIXTURE
let previewStatus = 200
/** The workbench round list; null keeps the frame on the sample round. */
let roundsAnswer: unknown = null
/** Whether the round list read fails outright (503). */
let roundsFail = false
let applyStatus = 200
let deliverablesStatus = 200
let qualityStatus = 200
let cancelStatus = 200
let cancelAnswer: unknown = {
  project_id: 'proj-lc-p4-cap',
  reason: 'cancelled from the delivery centre',
  accepted: true,
}
/**
 * Hold the apply answer until the test releases it.
 *
 * **The cancel window is the point.** The Cancel button exists only while
 * the apply is running, and a fetch that resolves in a microtask closes
 * that window before the test can look at it. Holding the apply open is how
 * the test stands inside the window — the state the button is for — instead
 * of beside it.
 */
let holdApply = false
let releaseApply: (() => void) | null = null
/** Hold the cancel answer so a late answer can arrive after the apply settles. */
let holdCancel = false
let releaseCancel: (() => void) | null = null
/**
 * The material address the frame is told for the round it drew.
 *
 * **Deliberately not the sample binding's.** `sources` /
 * `binding-sample.docx` is what the fixture carries; this answer names a
 * different root and key, so a witness can tell which one an apply body
 * carried. The ids match the fixture round, because the frame drew the
 * sample round (the fake does not answer `/review/rounds` here) and the
 * read only accepts an answer for the round it asked about.
 */
let currentAnswer: unknown = {
  project_id: 'proj-lc-p4-cap',
  version_id: 'ver-baseline-04',
  source_root_id: 'source:0',
  source_key: 'round-material.docx',
  applied: false,
}
/** The bodies the centre posted to the preview and apply routes. */
let postedBodies: Array<Record<string, unknown>> = []
/** The paths the screen asked for, in order. */
let asked: string[] = []
/** What the screen says when a cancellation has been accepted. */
const CANCEL_ACCEPTED = new RegExp(TEXT.apply.cancelAccepted(true))
/** One customXml handover, as the service reports it. */
const ZERO_EDIT_HANDOVER = {
  feedback_id: 'fb-custom-xml',
  reason: 'package_outside_support_matrix',
  detail:
    'the package carries custom-xml in customXml/item1.xml: carried through the substitute rewrite, never opened by it',
  handover:
    'hand the file to a person and record the change as a remark, so a macro or a bound part is not silently rewritten',
}
/** A preview of the customXml round: nothing to write, one handover, identical drafts. */
const ZERO_EDIT_PREVIEW = {
  ...fixturePreview,
  applied: 0,
  pending: 1,
  needs_evidence: 0,
  rejected: 0,
  affected_paragraphs: [],
  edits: [],
  handovers: [ZERO_EDIT_HANDOVER],
  marked_sha256: 'c'.repeat(64),
  marked_size_bytes: 39232,
  clean_sha256: 'c'.repeat(64),
  clean_size_bytes: 39232,
  original_sha256: 'c'.repeat(64),
  original_size_bytes: 39232,
}
/** The quality report of that round: six checks hold, edit_delivery fails. */
const ZERO_EDIT_QUALITY = {
  project_id: 'proj-lc-p4-cap',
  input_version_id: 'ver-baseline-04',
  output_version_id: 'ver-applied-05',
  dossier_artifact_id: 'dossier-1',
  checks: [
    { check: 'opinion_coverage', passed: true, facts: [] },
    { check: 'suggestion_correspondence', passed: true, facts: [] },
    { check: 'edit_scope', passed: true, facts: [] },
    { check: 'evidence_complete', passed: true, facts: [] },
    { check: 'response_table_consistency', passed: true, facts: [] },
    { check: 'report_binding', passed: true, facts: [] },
    {
      check: 'edit_delivery',
      passed: false,
      facts: [
        {
          check: 'edit_delivery',
          detail:
            'the seam refused the approved edit as package_outside_support_matrix: ' +
            'the package carries custom-xml in customXml/item1.xml',
          feedback_id: 'fb-custom-xml',
          expected: 'an applied edit',
          actual: 'package_outside_support_matrix',
        },
      ],
    },
  ],
}
/** The refusal body a non-200 apply answers with; unset means the plain one. */
let applyRefusalBody: { reason: string; message: string } | null = null
/** The applied ids the apply answer carries. */
let applyAppliedIds: string[] = ['fb-1']
/** The handovers the apply answer carries. */
let applyHandovers: Array<Record<string, string>> = []

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function applyResultBody(): unknown {
  // **A refused apply answers in the refusal's own shape.** The service's
  // 403 carries the two fields every refusal carries; the cancellation test
  // names the `apply_cancelled` reason the centre branches on, and the plain
  // refusal test keeps the no-decisions refusal the round really answers
  // with when nothing was reviewed.
  if (applyStatus !== 200) {
    return (
      applyRefusalBody ?? {
        reason: 'arguments_invalid',
        message: 'no review decision stands for this round.',
      }
    )
  }
  return {
    project_id: 'proj-lc-p4-cap',
    input_version_id: 'ver-baseline-04',
    output_version_id: 'ver-applied-05',
    edge_id: 'edge-1',
    marked_receipt_id: 'receipt-marked',
    marked_sha256: 'a'.repeat(64),
    clean_receipt_id: 'receipt-clean',
    clean_sha256: 'b'.repeat(64),
    dossier_artifact_id: 'dossier-1',
    applied: applyAppliedIds,
    handovers: applyHandovers,
    unresolved: [],
  }
}

/** The request body as text, or an empty object when the init carried none. */
function bodyText(body: BodyInit | null | undefined): string {
  return typeof body === 'string' ? body : '{}'
}

beforeEach(() => {
  previewAnswer = fixturePreview
  opinionsAnswer = null
  deliverablesAnswer = fixtureDeliverablesExport
  qualityAnswer = QUALITY_REPORT_FIXTURE
  previewStatus = 200
  roundsAnswer = [
    {
      project_id: 'proj-lc-p4-cap',
      version_id: 'ver-baseline-04',
      created_at: '',
      skill_id: null,
    },
  ]
  roundsFail = false
  applyStatus = 200
  deliverablesStatus = 200
  qualityStatus = 200
  cancelStatus = 200
  cancelAnswer = {
    project_id: 'proj-lc-p4-cap',
    reason: 'cancelled from the delivery centre',
    accepted: true,
  }
  holdApply = false
  releaseApply = null
  holdCancel = false
  releaseCancel = null
  asked = []
  postedBodies = []
  currentAnswer = {
    project_id: 'proj-lc-p4-cap',
    version_id: 'ver-baseline-04',
    source_root_id: 'source:0',
    source_key: 'round-material.docx',
    applied: false,
  }
  applyRefusalBody = null
  applyAppliedIds = ['fb-1']
  applyHandovers = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      await Promise.resolve()
      const url = (
        typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
      ).replace(/^\/api/, '')
      asked.push(url)
      if (url === '/review/round' || url.startsWith('/review/round?')) {
        return jsonResponse(200, currentAnswer)
      }
      if (url === '/review/rounds') {
        if (roundsFail) {
          return jsonResponse(503, {
            reason: 'service_unavailable',
            message: 'the round list did not answer',
          })
        }
        // A null answer is the empty round list: the labelled sample stands.
        return jsonResponse(200, roundsAnswer ?? [])
      }
      if (url.startsWith('/review/opinions')) {
        return jsonResponse(200, opinionsAnswer ?? fixtureOpinions)
      }
      if (url.startsWith('/review/manuscript')) {
        return jsonResponse(200, fixtureManuscript)
      }
      if (url.startsWith('/review/preview')) {
        postedBodies.push(JSON.parse(bodyText(init?.body)) as Record<string, unknown>)
        return jsonResponse(previewStatus, previewAnswer)
      }
      if (url.startsWith('/review/deliverables')) {
        return jsonResponse(
          deliverablesStatus,
          deliverablesStatus === 200
            ? deliverablesAnswer
            : { reason: 'service_unavailable', message: 'the deliverables route did not answer' },
        )
      }
      if (url.startsWith('/review/quality')) {
        return jsonResponse(qualityStatus, qualityAnswer)
      }
      if (url === '/review/apply/cancel') {
        if (holdCancel) {
          return new Promise<Response>((resolve) => {
            releaseCancel = () => resolve(jsonResponse(cancelStatus, cancelAnswer))
          })
        }
        return jsonResponse(cancelStatus, cancelAnswer)
      }
      if (url.startsWith('/review/apply')) {
        postedBodies.push(JSON.parse(bodyText(init?.body)) as Record<string, unknown>)
        if (holdApply) {
          return new Promise<Response>((resolve) => {
            releaseApply = () => resolve(jsonResponse(applyStatus, applyResultBody()))
          })
        }
        return jsonResponse(applyStatus, applyResultBody())
      }
      // The session read the POST boundary asks for before a change.
      if (url === '/session') {
        return jsonResponse(200, { token: 'test-token', path: '/tmp/token' })
      }
      throw new Error(`unexpected request: ${String(init?.method ?? 'GET')} ${url}`)
    }),
  )
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/** The screen under the frame: the frame reads the round, and hands it in. */
function Centre({ onOpenReview = () => {} }: { readonly onOpenReview?: () => void }): JSX.Element {
  return <DeliveryCenterView round={useReviewRound()} onOpenReview={onOpenReview} />
}

/** The apply button. */
function applyButton(): HTMLElement {
  return screen.getByRole('button', { name: TEXT.apply.apply })
}

/**
 * Wait for the round to be known and the preview to have been measured.
 *
 * The screen asks the service for nothing until the frame's round read has
 * landed, so the preview's own read comes after it; the apply button
 * standing up is the measure that both have happened.
 */
async function measured(): Promise<void> {
  await waitFor(() => {
    expect(applyButton()).toBeEnabled()
  })
}

/** Commit the round, the way the desk's operator does. */
async function applyTheRound(): Promise<void> {
  await measured()
  fireEvent.click(applyButton())
  // The apply's answer names the version it published, and that version is
  // drawn beside the button it has disabled.
  await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })
}

describe('the delivery centre', () => {
  it('draws the preview first: counts, affected paragraphs, edits and digests', async () => {
    render(<Centre />)

    const preview = await screen.findByRole('region', { name: TEXT.apply.preview })
    await measured()
    expect(preview.getAttribute('data-applied')).toBe('3')
    expect(preview.getAttribute('data-pending')).toBe('1')
    expect(preview.getAttribute('data-rejected')).toBe('1')
    expect(screen.getByText(new RegExp(TEXT.apply.willWrite(3, 3)))).toBeInTheDocument()
    // The change is marked as what it removes and what it adds; the two
    // texts are never merged into one unmarked sentence. Reading the marks
    // back gives the old text, and reading the additions gives the new one.
    const second = preview.querySelectorAll('.apply-screen__change-text')[1]
    const marked = (selector: string): string =>
      [...(second?.querySelectorAll(selector) ?? [])].map((element) => element.textContent).join('')
    expect(marked('span, del')).toBe(fixturePreview.edits[1]?.old_text)
    expect(marked('span, ins')).toBe(fixturePreview.edits[1]?.new_text)
    // The digests the committed apply will publish are named up front.
    expect(screen.getByText(`${fixturePreview.marked_sha256.slice(0, 12)}…`)).toBeInTheDocument()
  })

  it('draws each change’s paragraph, decision and source in its header', async () => {
    const decisions = ['accepted', 'partly_accepted', null] as const
    opinionsAnswer = {
      project_id: 'proj-lc-p4-cap',
      version_id: 'ver-baseline-04',
      opinions: fixtureOpinions.opinions.map((opinion, index) => ({
        ...opinion,
        decision:
          decisions[index] === null
            ? null
            : {
                verdict: decisions[index],
                operator: 'owner',
                decided_at: '2026-12-12T00:00:00Z',
                needs_evidence: false,
              },
      })),
    }
    render(<Centre />)
    await measured()

    // The header is the card's own record of the change: which paragraph,
    // whether it stands accepted whole or in part, and where the sentence
    // came from. The fixture suggestions are the model's, so the source
    // badge says so; the decision badge is the service's row, drawn as it
    // stands.
    const cards = document.querySelectorAll('.apply-screen__change')
    expect(cards[0]).toHaveTextContent(TEXT.apply.paragraph(2))
    expect(cards[0]).toHaveTextContent(TEXT.apply.whole)
    expect(cards[0]).toHaveTextContent(TEXT.review.sourceExternal)
    expect(cards[1]).toHaveTextContent(TEXT.apply.part)
    expect(cards[2]).not.toHaveTextContent(TEXT.apply.whole)
  })

  it('stands the apply button down until the preview has landed', async () => {
    render(<Centre />)

    // Before the round and its preview have landed, there is no enabled
    // apply button — a round is never committed before its preview.
    expect(screen.queryByRole('button', { name: TEXT.apply.apply })).toBeNull()
    await measured()
    expect(applyButton()).toBeEnabled()
  })

  it('commits the round with the service and names the binding it got back', async () => {
    render(<Centre />)

    await applyTheRound()

    expect(
      screen.getByText('ver-applied-05', { selector: '[data-output-version]' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: TEXT.apply.heroAppliedTitle })).toBeInTheDocument()

    // The four deliverables appear once the round is bound, addressed by the
    // dossier the apply named.
    const exportPanel = screen.getByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(exportPanel.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
    expect(within(exportPanel).getByText(TEXT.apply.bytes(47))).toBeInTheDocument()
    expect(
      asked.some((url) => url.startsWith('/review/deliverables') && url.includes('dossier-1')),
    ).toBe(true)
  })

  it('restores an applied round after a reload without offering a second apply', async () => {
    currentAnswer = {
      project_id: 'proj-lc-p4-cap',
      version_id: 'ver-baseline-04',
      source_root_id: 'source:0',
      source_key: 'round-material.docx',
      applied: true,
      applied_output_version_id: 'ver-applied-05',
      applied_dossier_artifact_id: 'dossier-1',
      applied_count: 1,
      skill_id: null,
    }
    render(<Centre />)

    // The round's own read names the closed binding, so a fresh mount draws
    // the applied screen instead of the apply button again.
    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })
    expect(screen.queryByRole('button', { name: TEXT.apply.apply })).toBeNull()
    expect(screen.queryByRole('button', { name: TEXT.apply.applied })).toBeNull()
    expect(screen.getByRole('heading', { name: TEXT.apply.heroAppliedTitle })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: TEXT.apply.exportTitle })).toHaveTextContent(
      'ver-applied-05',
    )
    expect(asked.some((url) => url.startsWith('/review/apply'))).toBe(false)

    // The deliverables and checks are read from the dossier the round read
    // named, so the applied screen shows the files that round bound.
    const deliverables = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(deliverables.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
    expect(
      asked.some((url) => url.startsWith('/review/deliverables') && url.includes('dossier-1')),
    ).toBe(true)
    expect(await screen.findByRole('region', { name: TEXT.apply.quality })).toBeInTheDocument()
    expect(
      asked.some((url) => url.startsWith('/review/quality') && url.includes('dossier-1')),
    ).toBe(true)
  })

  it('shows a zero-edit handover round as not written and names the reason', async () => {
    previewAnswer = ZERO_EDIT_PREVIEW
    applyAppliedIds = []
    applyHandovers = [ZERO_EDIT_HANDOVER]
    qualityAnswer = ZERO_EDIT_QUALITY
    render(<Centre />)
    await measured()

    // **The preview already tells the truth**: nothing will be written, the
    // handover is named with its raw reason and the interface's explanation,
    // and the drafts are stated to be byte-identical to the original.
    const previewPanel = screen.getByRole('region', { name: TEXT.apply.preview })
    expect(document.querySelector('.apply-screen__sentence')).toHaveTextContent(TEXT.apply.noWrites)
    expect(within(previewPanel).getByText(TEXT.apply.byteIdentical)).toBeInTheDocument()
    const pendingHandovers = within(previewPanel).getByRole('region', {
      name: TEXT.apply.handovers,
    })
    expect(pendingHandovers).toHaveTextContent(TEXT.apply.handoversPending(1))
    expect(pendingHandovers).toHaveTextContent('package_outside_support_matrix')
    expect(pendingHandovers).toHaveTextContent(
      TEXT.apply.handoverReasons.package_outside_support_matrix,
    )
    expect(previewPanel.querySelector('.apply-screen__empty')).toHaveAttribute(
      'data-tone',
      'handover',
    )

    fireEvent.click(applyButton())
    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })

    // **The closed round is not called applied.** Its result names the
    // handover, keeps the original draft, and offers the way back to review.
    expect(screen.queryByRole('button', { name: TEXT.apply.applied })).toBeNull()
    expect(screen.queryByRole('button', { name: TEXT.apply.notWritten })).toBeNull()
    const page = screen.getByRole('region', { name: TEXT.apply.exportTitle })
    expect(screen.getByRole('heading', { name: TEXT.apply.heroZeroTitle })).toBeInTheDocument()
    expect(page).toHaveTextContent(TEXT.apply.heroZeroBody(1))
    expect(page).toHaveTextContent(TEXT.apply.resultZeroMeta(1))
    expect(page).toHaveTextContent(TEXT.apply.exportLeadOriginal)
    expect(page).toHaveTextContent(TEXT.apply.zeroChip)
    expect(screen.getByRole('button', { name: TEXT.apply.backToReview })).toBeInTheDocument()
    expect(screen.getByText(TEXT.apply.byteIdentical)).toBeInTheDocument()

    const deliverables = screen.getByRole('region', { name: TEXT.apply.deliverables })
    expect(deliverables).toHaveTextContent(TEXT.apply.deliverablesSubOriginal)
    expect(deliverables).toHaveTextContent(TEXT.apply.zeroUses.marked)
    expect(deliverables).toHaveTextContent(TEXT.apply.zeroUses.clean)
    expect(deliverables.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    for (const card of deliverables.querySelectorAll('[data-deliverable-kind]')) {
      expect(within(card as HTMLElement).getByText(TEXT.apply.zeroChip)).toBeInTheDocument()
    }

    // The handover keeps its reason in plain words; the service's raw code
    // and sentence wait behind the folded technical detail.
    const manual = screen.getByRole('region', { name: TEXT.apply.manualTitle(1) })
    expect(within(manual).getByText(TEXT.apply.opinion('fb-custom-xml'))).toBeInTheDocument()
    expect(manual).toHaveTextContent(TEXT.apply.manualChip)
    expect(manual).toHaveTextContent(TEXT.apply.handoverReasons.package_outside_support_matrix)
    const manualDetails = manual.querySelector('details')
    expect(manualDetails).not.toHaveAttribute('open')
    expect(manualDetails).toHaveTextContent('package_outside_support_matrix')
    expect(manualDetails).toHaveTextContent(ZERO_EDIT_HANDOVER.handover)

    // **The quality bar is not all green**: edit_delivery fails, and its
    // folded card names the seam's own reason for the handed-over edit.
    const quality = await screen.findByRole('region', { name: TEXT.apply.quality })
    await waitFor(() => {
      expect(quality).toHaveTextContent(TEXT.apply.qualityFailedTitle(6, 7, 1))
    })
    expect(quality).toHaveTextContent(TEXT.apply.qualityFailedChip(6, 7, 1))
    const toggle = quality.querySelector('.delivery-export__quality-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(toggle as Element)
    const deliveryCheck = quality.querySelector('[data-check="edit_delivery"]')
    expect(deliveryCheck).not.toBeNull()
    expect(deliveryCheck).toHaveAttribute('data-passed', 'false')
    expect(deliveryCheck).toHaveTextContent(TEXT.apply.qualityChecks.edit_delivery)
    expect(deliveryCheck).toHaveTextContent(TEXT.apply.checkFailed)
    expect(deliveryCheck).toHaveTextContent('fb-custom-xml')
    expect(deliveryCheck).toHaveTextContent(
      TEXT.apply.failureSummary(1, TEXT.apply.failureReasons.package_outside_support_matrix),
    )
    const qualityDetails = deliveryCheck?.querySelector('details')
    expect(qualityDetails).not.toHaveAttribute('open')
    expect(qualityDetails).toHaveTextContent(ZERO_EDIT_HANDOVER.detail)
    expect(qualityDetails).toHaveTextContent(ZERO_EDIT_HANDOVER.handover)
  })

  it('restores a zero-edit handover round after a reload without claiming it was applied', async () => {
    currentAnswer = {
      project_id: 'proj-lc-p4-cap',
      version_id: 'ver-baseline-04',
      source_root_id: 'source:0',
      source_key: 'round-material.docx',
      applied: true,
      applied_output_version_id: 'ver-applied-05',
      applied_dossier_artifact_id: 'dossier-1',
      applied_count: 0,
      applied_handovers: [ZERO_EDIT_HANDOVER],
      skill_id: null,
    }
    previewAnswer = ZERO_EDIT_PREVIEW
    qualityAnswer = ZERO_EDIT_QUALITY
    render(<Centre />)

    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })
    await screen.findByText(TEXT.apply.byteIdentical)
    expect(screen.queryByRole('button', { name: TEXT.apply.applied })).toBeNull()
    expect(screen.queryByRole('button', { name: TEXT.apply.notWritten })).toBeNull()
    const page = screen.getByRole('region', { name: TEXT.apply.exportTitle })
    expect(screen.getByRole('heading', { name: TEXT.apply.heroZeroTitle })).toBeInTheDocument()
    expect(page).toHaveTextContent(TEXT.apply.resultZeroMeta(1))
    expect(page).toHaveTextContent(TEXT.apply.heroZeroBody(1))
    expect(asked.some((url) => url.startsWith('/review/apply'))).toBe(false)

    const manual = screen.getByRole('region', { name: TEXT.apply.manualTitle(1) })
    expect(manual).toHaveTextContent('package_outside_support_matrix')
    expect(manual).toHaveTextContent(TEXT.apply.handoverReasons.package_outside_support_matrix)
    const deliverables = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(deliverables.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
  })

  it('shows the service refusal when the apply is declined', async () => {
    applyStatus = 403
    render(<Centre />)

    await measured()
    fireEvent.click(applyButton())

    expect(await screen.findByRole('alert')).toHaveTextContent(new RegExp(TEXT.apply.refused))
    // The service's own sentence, not the centre's summary of it: that no
    // review decision stands is the fact a reader acts on.
    expect(screen.getByRole('alert')).toHaveTextContent(
      /no review decision stands for this round\./,
    )
    expect(screen.queryByText('ver-applied-05', { selector: '[data-output-version]' })).toBeNull()
  })

  it('draws the apply refusal’s reason code beside its message', async () => {
    applyStatus = 403
    applyRefusalBody = {
      reason: 'arguments_invalid',
      message: 'no review decision stands for this round.',
    }
    render(<Centre />)

    await measured()
    fireEvent.click(applyButton())

    // **The code is drawn, because the code is what a reader branches on.**
    // The service's refusal carries two fields — a machine-readable reason
    // and a message for a person — and the banner used to keep only the
    // second, so a reader who had to tell "nothing stands for this round"
    // from any other refusal could not do it from here. The workbench draws
    // both fields everywhere else it draws a refusal, and this is the shape:
    // `reason — message`.
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(/arguments_invalid/)
    expect(alert).toHaveTextContent(
      /arguments_invalid — no review decision stands for this round\./,
    )
  })

  it('draws the refusal’s reason code when the cancel is refused', async () => {
    cancelStatus = 403
    cancelAnswer = {
      reason: 'arguments_invalid',
      message: 'no apply round for this project is running, so there is nothing to cancel.',
    }
    holdApply = true
    render(<Centre />)

    await measured()
    fireEvent.click(applyButton())
    const cancel = await screen.findByRole('button', { name: TEXT.apply.cancel })
    fireEvent.click(cancel)

    // The same rule as the apply's own refusal: the code is drawn beside the
    // message, so a reader can tell this refusal from another one.
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(/arguments_invalid/)
    expect(alert).toHaveTextContent(/no apply round for this project is running/)
    releaseApply?.()
  })

  it('draws the service’s refusal when the preview is refused', async () => {
    previewStatus = 403
    previewAnswer = {
      reason: 'arguments_invalid',
      message: 'no review decision stands for this round.',
    }
    render(<Centre />)

    // **The refusal reaches the screen.** The preview used to fall back to
    // the sample whatever the service said, so the centre drew the sample's
    // counts beside a note saying the service had not answered — where the
    // truth was that the service answered and declined. The service's own
    // preview refuses a round nobody reviewed, so this is a real answer it
    // gives.
    const preview = await screen.findByRole('region', { name: TEXT.apply.preview })
    await waitFor(() => {
      expect(preview).toHaveAttribute('data-refused', 'true')
    })
    expect(screen.getByRole('note')).toHaveAttribute('data-tone', 'refused')
    expect(preview).toHaveTextContent(new RegExp(TEXT.apply.previewRefused))
    expect(preview).toHaveTextContent(/no review decision stands for this round\./)
    // The reason code is drawn with the message, the way the workbench draws
    // a refusal everywhere else: a reader who has to tell this refusal from
    // another one needs the code, not only the sentence.
    expect(preview).toHaveTextContent(/arguments_invalid/)
    // The refusal is drawn once, in the preview panel; the header sentence
    // says only that the measure did not finish.
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.apply.previewRefusedHead)
    expect(screen.getByRole('status')).not.toHaveTextContent(/arguments_invalid/)
  })

  it('offers a way back to the review desk from a refused preview', async () => {
    previewStatus = 403
    previewAnswer = {
      reason: 'arguments_invalid',
      message: 'no review decision stands for this round.',
    }
    let back = 0
    render(
      <Centre
        onOpenReview={() => {
          back += 1
        }}
      />,
    )

    const preview = await screen.findByRole('region', { name: TEXT.apply.preview })
    await waitFor(() => {
      expect(preview).toHaveAttribute('data-refused', 'true')
    })
    fireEvent.click(within(preview).getByRole('button', { name: TEXT.apply.backToReview }))
    expect(back).toBe(1)
  })

  it('draws no measurement beside a refused preview', async () => {
    previewStatus = 403
    previewAnswer = {
      reason: 'arguments_invalid',
      message: 'no review decision stands for this round.',
    }
    render(<Centre />)

    const preview = await screen.findByRole('region', { name: TEXT.apply.preview })
    await waitFor(() => {
      expect(preview).toHaveAttribute('data-refused', 'true')
    })
    // **A refused preview draws the refusal and no counts.** The sample's
    // counts are a measurement the service never made about a round it never
    // cleared — and the service says so itself: a preview that answered
    // "nothing will change, you are clear to apply" about a round the apply
    // would refuse would be a preview that lied by omission.
    expect(screen.queryByText(new RegExp(TEXT.apply.willWrite(3, 3)))).toBeNull()
    expect(preview.getAttribute('data-applied')).toBeNull()
    // The note does not claim the fixture either: the service refused, so the
    // centre is drawing neither live data nor a sample measurement.
    expect(screen.queryByText(/实时数据/)).toBeNull()
    expect(screen.queryByText(/^样例数据：/)).toBeNull()
    expect(screen.getByText(/服务拒绝了本轮/)).toBeInTheDocument()
  })

  it('puts the data-source strip before any count, and names the sample when the preview is not the service’s', async () => {
    previewStatus = 500
    previewAnswer = { detail: 'the service is not answering on this port.' }
    render(<Centre />)
    await measured()

    // **The strip stands at the very top, before the heading's count.** The
    // design puts the data's provenance first; a reader sees whose answer
    // the page is drawing before reading a number from it.
    const page = screen.getByRole('region', { name: TEXT.apply.label })
    expect(page.firstElementChild).toHaveClass('apply-screen__source')
    const strip = screen.getByRole('note')
    expect(strip).toHaveAttribute('data-tone', 'sample')
    expect(strip).toHaveTextContent(/样例数据/)
    expect(strip).toHaveTextContent(/导出按本轮的页面地址请求/)
  })

  it('draws the live data line before the apply when the preview is the service’s', async () => {
    render(<Centre />)
    await measured()

    // **The preview is live before the deliverables exist.** The strip must
    // not call the page sample data merely because the post-apply export has
    // not been read yet; only a failed export read falls back to the sample.
    const strip = screen.getByRole('note')
    expect(strip).toHaveAttribute('data-tone', 'live')
    expect(strip).toHaveTextContent(/实时数据/)
    expect(strip).not.toHaveTextContent(/样例数据/)
  })

  it('draws the service’s own line once the preview and the deliverables are live', async () => {
    render(<Centre />)
    await applyTheRound()

    // The preview re-read after the apply answered, and so did the
    // deliverables read, so the sample stands nowhere on the page.
    await waitFor(() => {
      expect(screen.getByRole('note')).toHaveAttribute('data-tone', 'live')
    })
    expect(screen.getByRole('note')).toHaveTextContent(/实时数据/)
    expect(screen.getByRole('note')).not.toHaveTextContent(/样例数据/)
  })

  it('draws four deliverables waiting for the apply, with no export to make', async () => {
    render(<Centre />)
    await measured()

    const panel = screen.getByRole('region', { name: TEXT.apply.deliverables })
    expect(within(panel).getByText(TEXT.apply.willProduce)).toBeInTheDocument()
    expect(within(panel).getAllByText(TEXT.apply.toGenerate)).toHaveLength(4)
    expect(within(panel).queryByRole('button', { name: TEXT.apply.export })).toBeNull()
  })

  it('draws needs-evidence decisions separately and keeps the way back to review', async () => {
    previewAnswer = {
      project_id: 'proj-lc-p4-cap',
      input_version_id: 'ver-baseline-04',
      applied: 0,
      pending: 0,
      needs_evidence: 1,
      rejected: 1,
      affected_paragraphs: [],
      edits: [],
      marked_sha256: 'a'.repeat(64),
      marked_size_bytes: 1,
      clean_sha256: 'b'.repeat(64),
      clean_size_bytes: 1,
      original_sha256: 'c'.repeat(64),
      original_size_bytes: 1,
    }
    render(<Centre />)
    await measured()

    const preview = screen.getByRole('region', { name: TEXT.apply.preview })
    expect(preview).toHaveAttribute('data-pending', '0')
    expect(preview).toHaveAttribute('data-needs-evidence', '1')
    expect(preview).toHaveAttribute('data-rejected', '1')
    expect(screen.getByText(new RegExp(TEXT.apply.left(0, 1, 1)))).toBeInTheDocument()
    expect(
      within(preview).getByRole('button', { name: TEXT.apply.backToReview }),
    ).toBeInTheDocument()
  })

  it('says the four deliverables were produced after the apply', async () => {
    render(<Centre />)
    await applyTheRound()

    const panel = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(panel.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
    expect(panel).toHaveTextContent(TEXT.apply.deliverablesSubApplied)
    expect(panel).not.toHaveTextContent(TEXT.apply.toGenerate)
    expect(panel).not.toHaveTextContent(TEXT.apply.willProduce)
    for (const kind of ['marked', 'clean', 'response_table', 'quality_report'] as const) {
      const name = TEXT.apply.kinds[kind].name
      expect(
        within(panel).getByRole('button', { name: `${TEXT.apply.export}${name}` }),
      ).toBeInTheDocument()
    }
  })

  it('draws no count of zero and empties the change column instead', async () => {
    previewAnswer = {
      project_id: 'proj-lc-p4-cap',
      input_version_id: 'ver-baseline-04',
      applied: 0,
      pending: 0,
      rejected: 2,
      affected_paragraphs: [],
      edits: [],
      marked_sha256: 'a'.repeat(64),
      marked_size_bytes: 1,
      clean_sha256: 'b'.repeat(64),
      clean_size_bytes: 1,
      original_sha256: 'c'.repeat(64),
      original_size_bytes: 1,
    }
    render(<Centre />)
    await measured()

    // **A count of zero is not drawn** (`docs/design/ui-spec-2026-12-05.md`
    // §4.4). The sentence names the opinions that remain, and the column
    // shows the empty treatment rather than a card that says the same.
    expect(screen.queryByText(/将写入 0 处/)).toBeNull()
    expect(screen.getByText(new RegExp(TEXT.apply.left(0, 2)))).toBeInTheDocument()
    const preview = screen.getByRole('region', { name: TEXT.apply.preview })
    expect(within(preview).getByText(TEXT.apply.noChanges)).toBeInTheDocument()
    expect(preview.querySelector('.apply-screen__empty')).not.toBeNull()
  })

  it('folds a paragraph over 180 characters to eight lines and opens it', async () => {
    const long = 'A'.repeat(240)
    previewAnswer = {
      project_id: 'proj-lc-p4-cap',
      input_version_id: 'ver-baseline-04',
      applied: 1,
      pending: 0,
      rejected: 0,
      affected_paragraphs: [1],
      edits: [
        {
          feedback_id: 'fb-long',
          part: 'word/document.xml',
          paragraph: 1,
          old_text: '',
          new_text: long,
          author: 'model:labcairn-suggest-01',
        },
      ],
      marked_sha256: 'a'.repeat(64),
      marked_size_bytes: 1,
      clean_sha256: 'b'.repeat(64),
      clean_size_bytes: 1,
      original_sha256: 'c'.repeat(64),
      original_size_bytes: 1,
    }
    render(<Centre />)
    await measured()

    const text = screen.getByText(long).closest('.apply-screen__change-text')
    expect(text).toHaveAttribute('data-folded', 'true')
    const open = screen.getByRole('button', { name: TEXT.apply.expand })
    fireEvent.click(open)
    expect(text).toHaveAttribute('data-folded', 'false')
    expect(screen.getByRole('button', { name: TEXT.apply.collapse })).toBeInTheDocument()
  })

  it('still falls back to the sample when the service does not answer at all', async () => {
    // **A failure is an absence, and only an absence leaves the fixture
    // standing.** The service that is not there is not the service that
    // declined: one has nothing to say and the other has said no, and the
    // centre's note tells them apart.
    previewStatus = 500
    previewAnswer = { detail: 'the service is not answering on this port.' }
    render(<Centre />)

    // The failure is not a refusal, so it carries no reason code — and the
    // sample's counts stand in for the measurement nobody could make.
    const preview = await screen.findByRole('region', { name: TEXT.apply.preview })
    await measured()
    expect(screen.getByText(new RegExp(TEXT.apply.willWrite(3, 3)))).toBeInTheDocument()
    expect(preview.getAttribute('data-applied')).toBe('3')
    expect(screen.getByText(/样例数据/)).toBeInTheDocument()
  })

  it('does not claim the sample’s bytes when the round is the service’s', async () => {
    // **The note names which panels are the sample’s, not what the export
    // writes.** The round route answered, so the apply body carries the
    // round's own address (the G1-4 fix); a note that still said the
    // exported files were the sample's bytes would be false about the
    // request that is actually made.
    roundsAnswer = [{ project_id: 'proj-lc-p4-cap', version_id: 'ver-baseline-04', created_at: '' }]
    previewStatus = 500
    previewAnswer = { detail: 'the service is not answering on this port.' }
    render(<Centre />)
    await measured()

    await waitFor(() => {
      expect(screen.getByRole('note')).toHaveTextContent(/导出按本轮的页面地址请求/)
    })
    expect(screen.getByRole('note')).not.toHaveTextContent(/样例的字节/)
  })

  it('sends the round’s own material address, not the sample binding’s', async () => {
    // **The G1-4 witness.** The apply screen used to send `sources` /
    // `binding-sample.docx` — the sample binding's address — under a real
    // round, and the service refused by a root the workspace never bound.
    // The frame reads the address at `GET /review/round`; this test tells it
    // one that is deliberately not the sample's and checks both request
    // bodies carry it.
    render(<Centre />)
    await measured()

    const previewBodies = postedBodies.filter((body) => 'source_root_id' in body)
    expect(previewBodies.length).toBeGreaterThan(0)
    for (const body of previewBodies) {
      expect(body['source_root_id']).toBe('source:0')
      expect(body['source_key']).toBe('round-material.docx')
    }

    fireEvent.click(applyButton())
    await waitFor(() => {
      expect(asked).toContain('/review/apply')
    })

    // No body the screen sent names the sample binding's material: a
    // regression to the fixture address would carry both of these.
    for (const body of postedBodies) {
      expect(body['source_root_id']).not.toBe('sources')
      expect(body['source_key']).not.toBe('binding-sample.docx')
    }
  })

  it('computes the fixture window from the clock, never a fixed date', () => {
    const frozen = Date.parse('2027-01-05T12:00:00Z')
    const clock = vi.spyOn(Date, 'now').mockReturnValue(frozen)
    try {
      expect(Date.parse(FIXTURE_APPLY_ROUND.windowEnd)).toBeGreaterThan(frozen)
    } finally {
      clock.mockRestore()
    }
  })

  it('keeps preview and apply on one future window after the 2026-12-31 expiry', async () => {
    let now = Date.parse('2027-01-01T00:00:05Z')
    const clock = vi.spyOn(Date, 'now').mockImplementation(() => now)
    try {
      render(<Centre />)
      await measured()
      const previewBody = postedBodies.find((body) => 'window_end' in body)
      expect(previewBody).toBeDefined()
      const windowEnd = previewBody?.['window_end']
      expect(typeof windowEnd).toBe('string')
      if (typeof windowEnd !== 'string') throw new Error('the preview carried no window end')
      expect(Date.parse(windowEnd)).toBeGreaterThan(now)

      // The clock moves past the old fixed expiry between preview and apply;
      // the round's one window is still in the future and both bodies carry
      // the same value.
      now = Date.parse('2027-01-01T00:01:05Z')
      const beforeApply = postedBodies.length
      fireEvent.click(applyButton())
      await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })
      expect(asked).toContain('/review/apply')
      const applyBodies = postedBodies.slice(beforeApply).filter((body) => 'window_end' in body)
      expect(applyBodies.length).toBeGreaterThan(0)
      for (const body of applyBodies) {
        expect(body['window_end']).toBe(windowEnd)
        expect(Date.parse(String(body['window_end']))).toBeGreaterThan(now)
      }
    } finally {
      clock.mockRestore()
    }
  })

  it('shows the cancel button only while the apply is running, and it asks the route', async () => {
    holdApply = true
    render(<Centre />)

    // Before the round runs, there is nothing to cancel: the button is not
    // on the page at all, and its absence is the honest answer.
    await measured()
    expect(screen.queryByRole('button', { name: TEXT.apply.cancel })).toBeNull()

    // While the apply runs, the operator can ask it to stop — the click is
    // the cancellation request, and it names the apply's own route.
    const apply = applyButton()
    fireEvent.click(apply)
    const cancel = await screen.findByRole('button', { name: TEXT.apply.cancel })
    expect(cancel).toBeEnabled()
    fireEvent.click(cancel)

    // The answer is about the request: the stop takes effect at the round's
    // next checkpoint, and the centre says so rather than staying quiet.
    expect(await screen.findByText(CANCEL_ACCEPTED)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.apply.cancel })).toBeDisabled()

    // The round's own answer still lands, and the window closes with it.
    releaseApply?.()
    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })
    expect(screen.queryByRole('button', { name: TEXT.apply.cancel })).toBeNull()
    expect(screen.queryByText(CANCEL_ACCEPTED)).toBeNull()
  })

  it('ignores a cancel answer that arrives after the apply has finished', async () => {
    holdApply = true
    holdCancel = true
    render(<Centre />)
    await measured()

    fireEvent.click(applyButton())
    const cancel = await screen.findByRole('button', { name: TEXT.apply.cancel })
    fireEvent.click(cancel)
    await waitFor(() => {
      expect(releaseCancel).not.toBeNull()
    })

    // The apply answers first and closes the round.
    releaseApply?.()
    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })

    // The late cancellation success must not write "accepted" over the
    // finished round: the notice was cleared by the apply's own finally.
    releaseCancel?.()
    await Promise.resolve()
    await Promise.resolve()
    expect(screen.queryByText(CANCEL_ACCEPTED)).toBeNull()
    expect(screen.getByRole('heading', { name: TEXT.apply.heroAppliedTitle })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.apply.cancel })).toBeNull()
  })

  it('shows a cancelled round as cancelled, not failed', async () => {
    // The service's own answer: the round stopped at its checkpoint, with
    // the operator's reason carried in the refusal's message.
    applyStatus = 403
    applyRefusalBody = {
      reason: 'apply_cancelled',
      message:
        "the apply round was cancelled at 'before_marked_publication': " +
        'cancelled from the delivery centre. Nothing further was published; ' +
        'the round may be applied again from the start, and the approvals it ' +
        'had not spent remain granted.',
    }
    holdApply = true
    render(<Centre />)

    await measured()
    fireEvent.click(applyButton())

    // The cancellation rides along with the apply's own refusal — a page
    // asks for the stop while the round is out, and the round answers that
    // it stopped, in the service's own `apply_cancelled`.
    const cancel = await screen.findByRole('button', { name: TEXT.apply.cancel })
    fireEvent.click(cancel)
    await screen.findByText(CANCEL_ACCEPTED)
    releaseApply?.()
    await screen.findByText(new RegExp(TEXT.apply.cancelled))

    // The apply's answer lands as the cancellation state — its own voice,
    // not the "the service refused that" failure line.
    expect(screen.getByText(new RegExp('在发布检查点停止'))).toBeInTheDocument()
    expect(screen.getByText(new RegExp('尚未使用的批准仍然有效'))).toBeInTheDocument()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByText('ver-applied-05', { selector: '[data-output-version]' })).toBeNull()
  })

  it('shows the service refusal of a cancel with nothing to cancel', async () => {
    cancelStatus = 403
    cancelAnswer = {
      reason: 'arguments_invalid',
      message:
        'no apply round for this project is running, so there is nothing to ' +
        'cancel. A cancellation is a request about a round in flight, not a ' +
        'standing order for the next one.',
    }
    holdApply = true
    render(<Centre />)

    await measured()
    fireEvent.click(applyButton())
    const cancel = await screen.findByRole('button', { name: TEXT.apply.cancel })
    fireEvent.click(cancel)

    // The refusal is the answer, and the round's own state is unchanged.
    expect(await screen.findByRole('alert')).toHaveTextContent(/no apply round/)
    expect(screen.queryByText(CANCEL_ACCEPTED)).toBeNull()
    releaseApply?.()
  })

  it('says when the data is a fixture, and says what that costs', async () => {
    // The round is the service's, but the preview did not answer, so the
    // fixture's numbers stand beside the real round — and are labelled.
    previewStatus = 503
    previewAnswer = { reason: 'service_unavailable', message: 'the preview did not answer' }
    render(<Centre />)

    expect(await screen.findByText(/取自样例轮次/)).toBeInTheDocument()
  })
})

describe('the four deliverables', () => {
  it('draw all four kinds with their names, sizes and filenames', async () => {
    render(<Centre />)

    await applyTheRound()
    const exportPanel = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(exportPanel.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })

    const expected = [
      { kind: 'marked', size: 47, format: 'DOCX', file: 'marked-ver-applied-05.docx' },
      { kind: 'clean', size: 46, format: 'DOCX', file: 'clean-ver-applied-05.docx' },
      {
        kind: 'response_table',
        size: 67,
        format: 'MD',
        file: 'response_table-ver-applied-05.md',
      },
      {
        kind: 'quality_report',
        size: 71,
        format: 'MD',
        file: 'quality_report-ver-applied-05.md',
      },
    ] as const
    for (const item of expected) {
      const card = exportPanel.querySelector<HTMLElement>(`[data-deliverable-kind="${item.kind}"]`)
      expect(card).not.toBeNull()
      if (card === null) throw new Error(`missing ${item.kind} card`)
      const name = TEXT.apply.kinds[item.kind].name
      expect(card).toHaveAccessibleName(name)
      expect(card).toHaveTextContent(name)
      expect(card).toHaveTextContent(TEXT.apply.bytes(item.size))
      expect(within(card).getByText(item.format)).toHaveAttribute('title', item.file)
      expect(
        within(card).getByRole('button', { name: `${TEXT.apply.export}${name}` }),
      ).toBeInTheDocument()
    }
  })

  it('export by decoding the wire bytes and handing them to the browser', async () => {
    render(<Centre />)

    await applyTheRound()
    const exportPanel = await screen.findByRole('region', { name: TEXT.apply.deliverables })

    const anchors: { download: string; href: string }[] = []
    const revoked: string[] = []
    const realAppend = document.body.appendChild.bind(document.body)
    const realRemove = document.body.removeChild.bind(document.body)

    URL.createObjectURL = (blob: Blob): string => {
      // The blob is the wire's base64, decoded: the marked draft's 47 bytes,
      // typed as the DOCX package the service names.
      expect(blob.size).toBe(47)
      expect(blob.type).toBe(
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      )
      return 'blob:fixture'
    }
    URL.revokeObjectURL = (url: string): void => {
      revoked.push(url)
    }
    document.body.appendChild = <T extends Node>(node: T): T => {
      const anchor = node as unknown as HTMLAnchorElement
      if (anchor.tagName === 'A') {
        anchors.push({ download: anchor.download, href: anchor.href })
      }
      return realAppend(node)
    }
    document.body.removeChild = <T extends Node>(node: T): T => realRemove(node)

    try {
      const marked = exportPanel.querySelector('[data-deliverable-kind="marked"]') as HTMLElement
      fireEvent.click(
        within(marked).getByRole('button', {
          name: `${TEXT.apply.export}${TEXT.apply.kinds.marked.name}`,
        }),
      )

      // The download is the wire's base64, decoded, named by the service's
      // own filename with the round's output version and the DOCX extension.
      expect(anchors).toHaveLength(1)
      expect(anchors[0]?.download).toBe('marked-ver-applied-05.docx')
      expect(anchors[0]?.href).toContain('blob:fixture')
      expect(revoked).toEqual(['blob:fixture'])
      expect(
        within(marked).getByRole('button', {
          name: `${TEXT.apply.exportAgain}${TEXT.apply.kinds.marked.name}`,
        }),
      ).toBeInTheDocument()
      expect(within(marked).getByText(TEXT.apply.exported)).toBeInTheDocument()
      expect(screen.getByRole('status')).toHaveTextContent(
        TEXT.apply.exportedToast(TEXT.apply.kinds.marked.name),
      )
    } finally {
      URL.createObjectURL = (blob: Blob): string => URL.createObjectURL(blob)
      URL.revokeObjectURL = (url: string): void => URL.revokeObjectURL(url)
      document.body.appendChild = realAppend
      document.body.removeChild = realRemove
    }
  })
})

/**
 * The quality report, asked for by the dossier the apply named.
 *
 * **The report is a second read, not a decoration.** It is asked after the
 * apply closes the round, by the same dossier the deliverables are asked
 * by, and its six verdicts are drawn as the service sent them: a passing
 * check says it passed, a failing check is highlighted and names its
 * facts. A panel that invented a green report would be grading its own
 * homework, so what is checked here is that the panel draws the service's
 * measure — including the measure that says the round failed a check.
 */
describe('the quality report', () => {
  it('draws nothing measured before a round is applied', async () => {
    render(<Centre />)

    await screen.findByRole('region', { name: TEXT.apply.preview })

    // Nothing has been committed, so there is no manifest to measure — and
    // the screen draws no quality panel rather than one whose only content
    // is that nothing was measured.
    expect(screen.queryByRole('region', { name: TEXT.apply.quality })).toBeNull()
  })

  it('asks the checks by the dossier the apply named and draws each verdict', async () => {
    render(<Centre />)

    await applyTheRound()

    const panel = await screen.findByRole('region', { name: TEXT.apply.quality })
    await waitFor(() => {
      expect(panel).toHaveTextContent(TEXT.apply.qualityFailedTitle(6, 7, 1))
    })
    expect(panel).toHaveTextContent(TEXT.apply.qualityFailedChip(6, 7, 1))
    // The failed round opens its failure card by default, while the service's
    // long technical wording stays folded.
    const toggle = panel.querySelector('.delivery-export__quality-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(
      asked.some((url) => url.startsWith('/review/quality') && url.includes('dossier-1')),
    ).toBe(true)
    // Only the failed check is drawn as a failure card; the passing checks
    // are counted in the bar, not listed one by one.
    expect(panel.querySelectorAll('[data-check]')).toHaveLength(1)
    const failingRow = panel.querySelector('[data-check="edit_scope"]')
    expect(failingRow).not.toBeNull()
    expect(failingRow).toHaveAttribute('data-passed', 'false')
    expect(failingRow).toHaveTextContent(TEXT.apply.qualityChecks.edit_scope)
    expect(failingRow).toHaveTextContent(TEXT.apply.checkFailed)
    // The failing check names its facts — the opinion, the paragraph, and
    // the two sides of the mismatch — so the operator can act on it.
    expect(failingRow).toHaveTextContent(/An edit landed outside the paragraphs/)
    expect(failingRow).toHaveTextContent(TEXT.apply.opinion('fb-method'))
    expect(failingRow).toHaveTextContent(TEXT.apply.paragraph(9))
    expect(failingRow).toHaveTextContent(TEXT.apply.expected('4'))
    expect(failingRow).toHaveTextContent(TEXT.apply.actual('9'))
    const failingDetails = failingRow?.querySelector('details')
    expect(failingDetails).not.toHaveAttribute('open')
    expect(failingDetails).toHaveTextContent(
      'An edit landed outside the paragraphs the round anchored: the anchor names ¶4, the edit sits at ¶9.',
    )
  })

  it('draws the read failure when both post-apply reads fail, and retries', async () => {
    deliverablesStatus = 503
    qualityStatus = 503
    qualityAnswer = {
      reason: 'service_unavailable',
      message: 'the quality route did not answer',
    }
    render(<Centre />)
    await measured()
    fireEvent.click(applyButton())

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(TEXT.apply.exportReadFailedTitle)
    expect(alert).toHaveTextContent(TEXT.apply.exportReadFailedBody)
    expect(screen.queryByRole('region', { name: TEXT.apply.deliverables })).toBeNull()

    deliverablesStatus = 200
    qualityStatus = 200
    qualityAnswer = QUALITY_REPORT_FIXTURE
    fireEvent.click(within(alert).getByRole('button', { name: TEXT.apply.retry }))

    const deliverables = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(deliverables.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
    expect(screen.queryByRole('alert')).toBeNull()
    expect(await screen.findByRole('status')).toHaveTextContent(TEXT.apply.retryDone)
    expect(screen.getByRole('note')).toHaveAttribute('data-tone', 'live')
    expect(asked.filter((url) => url.startsWith('/review/quality')).length).toBeGreaterThanOrEqual(
      2,
    )
    expect(
      asked.filter((url) => url.startsWith('/review/deliverables')).length,
    ).toBeGreaterThanOrEqual(2)
  })

  it('keeps the labelled sample deliverables when only the deliverables read fails', async () => {
    deliverablesStatus = 503
    render(<Centre />)
    await measured()
    fireEvent.click(applyButton())
    await screen.findByText('ver-applied-05', { selector: '[data-output-version]' })

    const deliverables = await screen.findByRole('region', { name: TEXT.apply.deliverables })
    await waitFor(() => {
      expect(deliverables.querySelectorAll('[data-deliverable-kind]')).toHaveLength(4)
    })
    expect(screen.queryByText(TEXT.apply.exportReadFailedTitle)).toBeNull()
    expect(screen.getByRole('note')).toHaveAttribute('data-tone', 'sample')
    expect(screen.getByRole('note')).toHaveTextContent(/样例数据/)
  })

  it('shows the service refusal when the report does not land', async () => {
    qualityStatus = 403
    qualityAnswer = {
      reason: 'chain_project_not_found',
      message: 'the store holds no paper project with the id "proj-lc-p4-cap".',
    }
    render(<Centre />)

    await applyTheRound()

    const panel = await screen.findByRole('region', { name: TEXT.apply.quality })
    expect(within(panel).getByRole('alert')).toHaveTextContent(new RegExp(TEXT.apply.qualityFailed))
    expect(within(panel).getByRole('alert')).toHaveTextContent(/chain_project_not_found/)
    // A refused report draws no verdicts: six green checks nobody ran
    // would be a lie with a signature.
    expect(
      within(panel)
        .queryAllByRole('listitem')
        .filter((row) => row.getAttribute('data-check') !== null),
    ).toHaveLength(0)
  })

  it('does not let a refused report unwrite the deliverables drawn beside it', async () => {
    qualityStatus = 403
    qualityAnswer = {
      reason: 'artifact_not_found',
      message: 'no artefact carries the id "dossier-1".',
    }
    render(<Centre />)

    await applyTheRound()

    // The deliverables stand; the report's failure is its own.
    expect(screen.getByRole('region', { name: TEXT.apply.deliverables })).toBeInTheDocument()
    const panel = await screen.findByRole('region', { name: TEXT.apply.quality })
    expect(within(panel).getByRole('alert')).toHaveTextContent(/artifact_not_found/)
  })
})

describe('a round whose read failed', () => {
  it('draws the failure with a retry and never the sample', async () => {
    // Red when a failed round read is drawn as the sample round at the
    // delivery centre: the reader would see sample counts under a real
    // workspace and have no retry.
    roundsFail = true
    render(<Centre />)

    expect(
      await screen.findByRole('heading', { name: TEXT.review.readFailed.title }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.review.readFailed.retry })).toBeInTheDocument()
    expect(screen.queryByText(/^样例数据：/)).toBeNull()
  })
})

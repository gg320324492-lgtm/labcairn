/**
 * The delivery centre's reads and writes, against the service's `/review`
 * routes.
 *
 * **One seam, named for the centre.** The centre previews what the apply
 * round would do (`POST /review/preview`, a dry run that writes nothing),
 * commits the round (`POST /review/apply`), and reads the four deliverables
 * of the round the apply closed (`GET /review/deliverables`). The paths live
 * in `../api/paths` so the drift check can compare them with the service's
 * own route table, and the request shape is the service's
 * (`ApplyReviewBody`, from the generated types) rather than re-spelled here.
 *
 * **The fixture stays, and it is a fallback.** When the service does not
 * answer, the centre draws the fixtures and says so; the caller decides
 * that, because a fallback that hid itself would be a fixture that lied
 * about being the service. **A refusal is not an absence:** the service
 * answered and declined, and that answer travels back to the caller
 * rather than under the fixture.
 */

import { ApiRefusal, api } from '../api/client'
import { API_PATHS, reviewApplyBody, reviewDeliverablesPath, reviewQualityPath } from '../api/paths'
import type {
  ApplyReviewBody,
  DeliverablesExportWire,
  DeliverableFileWire,
  ReviewApplyCancelled,
  ReviewApplyResult,
  ReviewPreview,
  RoundQualityReport,
} from '../api/generated'
import type { ReviewData } from './reviewClient'
import {
  fixtureDeliverablesExport,
  fixturePreview,
  FIXTURE_DOSSIER_ARTIFACT_ID,
} from './deliveryFixture'

/** The workbench operator whose handle travels with every decision. */
export { REVIEW_OPERATOR } from './reviewClient'

/** The parameters of one round's apply, as the desk's own reads name them. */
export interface ApplyRound {
  /** The project the round belongs to. */
  readonly projectId: string
  /** The version the round works from. */
  readonly inputVersionId: string
  /** The source root the round's material stands in. */
  readonly sourceRootId: string
  /** The material's key inside its root. */
  readonly sourceKey: string
  /** The name the published output carries. */
  readonly outputLabel: string
  /** The consent window's end, as the service requires it. */
  readonly windowEnd: string
}

function applyBody(round: ApplyRound): ApplyReviewBody {
  return reviewApplyBody(round.projectId, round.inputVersionId, {
    sourceRootId: round.sourceRootId,
    sourceKey: round.sourceKey,
    outputLabel: round.outputLabel,
    windowEnd: round.windowEnd,
  })
}

/**
 * Measure what the apply round would do, falling back to the fixture.
 *
 * The preview is a dry run: the service's answer carries the counts, the
 * affected paragraphs, the per-suggestion summaries and the digests the
 * committed apply will publish — and writes nothing. A failure leaves the
 * fixture standing, and the caller says which it drew.
 *
 * **And a refusal travels back as the refusal it is.** The service's own
 * refusal — no review decision stands for this round — is an answer about
 * the round, and a fallback that swallowed it would answer a different
 * question: the centre would draw the sample's counts and the note would
 * say the service did not answer, where the truth is that the service
 * answered and declined. So the refusal is re-thrown, carrying the service's
 * reason and message, and only a failure that is *not* a refusal leaves the
 * fixture standing.
 */
export async function readPreview(round: ApplyRound): Promise<ReviewData<ReviewPreview>> {
  try {
    const data = await api.post<ReviewPreview>(API_PATHS.reviewPreview, applyBody(round))
    return { data, fromService: true }
  } catch (error: unknown) {
    // **A refusal is the service's answer; a failure is the service's
    // absence.** Only the second one leaves the fixture standing.
    if (error instanceof ApiRefusal) {
      throw error
    }
    return { data: fixturePreview, fromService: false }
  }
}

/**
 * Run the stored, approved set through the binding, and close the round.
 *
 * **The decisions come from the store.** The body carries only the round's
 * addresses — the binding reads what the reviewer wrote, which is what makes
 * the applied set auditable after the fact.
 */
export function applyReview(round: ApplyRound): Promise<ReviewApplyResult> {
  return api.post<ReviewApplyResult>(API_PATHS.reviewApply, applyBody(round))
}

/**
 * Ask the running apply round for this project to stop.
 *
 * **The answer is about the request, not the round's end.** The service
 * plants a flag the running round reads at its next publication checkpoint;
 * the round's own outcome is what `applyReview` returns, as an
 * `apply_cancelled` refusal when the flag was honoured. A refusal here —
 * including "no apply round is running" — is the service's own refusal, and
 * the caller renders it.
 */
export function cancelApplyReview(
  projectId: string,
  reason: string,
): Promise<ReviewApplyCancelled> {
  return api.post<ReviewApplyCancelled>(API_PATHS.reviewApplyCancel, {
    project_id: projectId,
    reason,
  })
}

/**
 * Read one closed binding's four deliverables, falling back to the fixture.
 *
 * The round is named by its dossier — the apply's own answer carries the id —
 * so the four files the centre draws are the four files *that round* bound.
 * A service that is not there leaves the fixture.
 */
export async function readDeliverables(
  projectId: string,
  dossierArtifactId: string,
): Promise<ReviewData<DeliverablesExportWire>> {
  try {
    const data = await api.get<DeliverablesExportWire>(
      reviewDeliverablesPath(projectId, dossierArtifactId),
    )
    return { data, fromService: true }
  } catch {
    return { data: fixtureDeliverablesExport, fromService: false }
  }
}

/**
 * Run the quality checks over one closed round's manifest.
 *
 * **The report is the service's own measure, and it is not faked.** A
 * refusal — a project nobody holds, an artefact that is not a manifest —
 * or a failure travels back as the error it is, and the panel draws it as
 * a failed read: the deliverables a binding produced are one answer, and
 * the checks' verdicts over the manifest that binds them are another. A
 * fallback here would draw six green checks the service never ran, and a
 * green report that nobody ran is a lie with a signature.
 */
export function readQuality(
  projectId: string,
  dossierArtifactId: string,
): Promise<RoundQualityReport> {
  return api.get<RoundQualityReport>(reviewQualityPath(projectId, dossierArtifactId))
}

/** The four kinds the contract binds, in the order the centre shows them. */
export const DELIVERABLE_KINDS: readonly DeliverableFileWire['kind'][] = [
  'marked',
  'clean',
  'response_table',
  'quality_report',
]

/** What one deliverable is called on the desk. */
export const DELIVERABLE_LABELS: Readonly<Record<string, string>> = {
  marked: 'Marked draft',
  clean: 'Clean draft',
  response_table: 'Response table',
  quality_report: 'Quality report',
}

/**
 * The extension and media type each deliverable kind lands on with.
 *
 * The drafts are DOCX packages even when their receipt paths end
 * ``published.bin``; the rendered response table and quality report are
 * Markdown. The fallbacks keep the download usable if an older service
 * answers without the filename and content type fields.
 */
const DELIVERABLE_EXTENSIONS: Readonly<Record<string, string>> = {
  marked: '.docx',
  clean: '.docx',
  response_table: '.md',
  quality_report: '.md',
}

const DELIVERABLE_CONTENT_TYPES: Readonly<Record<string, string>> = {
  marked: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  clean: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  response_table: 'text/markdown; charset=utf-8',
  quality_report: 'text/markdown; charset=utf-8',
}

/**
 * The name one deliverable lands on with when the browser saves it, and the
 * bytes it lands on with.
 *
 * **The download is the wire's base64, decoded.** A decode failure is the
 * caller's to show, because a saved file whose bytes are not the binding's
 * bytes is a lie with a filename on it.
 *
 * **The service names the file and the type.** The wire's `filename` carries
 * the kind, the correct extension and the round's output version, so the
 * four deliverables are distinct and two rounds do not collide; its
 * `content_type` is the bytes' media type. The fallbacks derive the same
 * extension from the kind when an older answer omits the fields, rather than
 * trusting a receipt tail such as `published.bin`.
 */
export function deliverableFileName(deliverable: DeliverableFileWire): string {
  const named = deliverable.filename?.trim()
  if (named !== undefined && named !== '') return named
  const extension = DELIVERABLE_EXTENSIONS[deliverable.kind] ?? ''
  return `${deliverable.kind}${extension}`
}

export function deliverableContentType(deliverable: DeliverableFileWire): string {
  const typed = deliverable.content_type?.trim()
  if (typed !== undefined && typed !== '') return typed
  return DELIVERABLE_CONTENT_TYPES[deliverable.kind] ?? 'application/octet-stream'
}

export function deliverableBlob(deliverable: DeliverableFileWire): Blob {
  const binary = atob(deliverable.content_base64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i)
  }
  return new Blob([bytes], { type: deliverableContentType(deliverable) })
}

export function downloadDeliverable(deliverable: DeliverableFileWire): void {
  const url = URL.createObjectURL(deliverableBlob(deliverable))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = deliverableFileName(deliverable)
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}

/** The dossier the fixture's export is bound to, for the fixture note. */
export { FIXTURE_DOSSIER_ARTIFACT_ID }

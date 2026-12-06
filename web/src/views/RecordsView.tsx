/**
 * The evidence ledger, and the publication a crash left undone.
 *
 * **Two reads, each its own question.** `GET /records` is the ledger the
 * evidence panels rest on: every record the task holds, and whose words each
 * one is. `GET /revision/interrupted` is what a crash left undone in one
 * revision loop's publication; it is read **by the loop's receipt**, and the
 * service refuses a read that names none.
 *
 * **Neither panel is a copy of another.** `ProposalsView` reads `/records`
 * too, but it reads it as the model's proposals and the person's verdict on
 * them. This panel reads it as the ledger: a record's id, the creator whose
 * words it carries, its standing and its kind — the answer a reader asks
 * when they want to know what the task rests on.
 *
 * **The ledger is asked once, when the sheet opens.** These panels are
 * mounted by the record sheet rather than composed by the workbench, so
 * there is no workbench cycle for them to join. The sheet mounts when it
 * opens and unmounts when it closes, so the mount is the read, and every
 * opening asks the service again.
 *
 * **The interrupted publication is asked on demand.** No route the page
 * reads hands out a revision loop's import receipt: the receipt is opened
 * by the apply, and the page never sees it. So the panel cannot look one up
 * for the reader — it asks for the receipt first, and only then asks the
 * service about that one loop. **A receipt the service does not hold is a
 * refusal**, and the panel draws it as "no interrupted publication here"
 * rather than leaving a blank: a blank would be a different claim.
 */

import { useId, useState } from 'react'
import type { JSX } from 'react'

import type { ApiRead } from '../app/useWorkbench'
import type { EvidenceRecord, InterruptedPublication } from '../api/generated'
import { API_PATHS, revisionInterruptedPath } from '../api/paths'
import { usePanelWords } from '../app/englishState'
import { Panel, RecordList } from './Panel'
import { asApiRead, usePanelRead } from './usePanelRead'

/**
 * The cycle these panels ask in.
 *
 * The sheet mounts them and unmounts them with itself, so the mount is the
 * read: a panel opened again is a panel that asks again. They carry no
 * workbench cycle because the sheet is given none.
 */
const MOUNT_CYCLE = 0

/** One record, drawn by the fields the ledger's contract carries for it. */
function RecordRow({ record }: { readonly record: EvidenceRecord }): JSX.Element {
  const words = usePanelWords().records
  return (
    <li className="record record--artefact">
      <span className="record__name">{words.record(record.evidence_id)}</span>
      <span className="record__flag">{record.created_by}</span>
      <span className="record__detail">{words.writtenBy(record.created_by_id)}</span>
      <span className="record__detail">{words.status(record.status)}</span>
      <span className="record__detail">{words.kind(record.kind)}</span>
      {record.text !== null ? (
        <span className="record__detail">{words.text(record.text)}</span>
      ) : null}
    </li>
  )
}

/**
 * The evidence ledger's entries.
 *
 * The panel draws every record the ledger holds, and it draws an empty
 * ledger as an empty ledger: a task with no records yet says so, rather
 * than leaving the panel blank.
 */
export function RecordsView(): JSX.Element {
  const words = usePanelWords().records
  const records = usePanelRead<EvidenceRecord[]>(API_PATHS.records, MOUNT_CYCLE)
  const panel: ApiRead<EvidenceRecord[]> = asApiRead(records)
  return (
    <Panel title={words.title} read={panel}>
      {(data) => (
        <>
          <p className="panel__note">{words.note}</p>
          {data.length === 0 ? (
            <p className="panel__status">{words.nothing}</p>
          ) : (
            <RecordList>
              {data.map((record) => (
                <RecordRow key={record.evidence_id} record={record} />
              ))}
            </RecordList>
          )}
        </>
      )}
    </Panel>
  )
}

/** What the interrupted reader draws, once it has a question to ask. */
type InterruptedAnswer =
  /** No receipt is named yet: the panel's own state, said in its own words. */
  | { readonly kind: 'idle'; readonly why: string }
  /** The service answered: this is the publication the crash left undone. */
  | { readonly kind: 'answered'; readonly publication: InterruptedPublication }
  /** The service refused because the loop is quiet, or the receipt is unknown. */
  | { readonly kind: 'none'; readonly word: string; readonly serviceSays: string }

/** The fields one interrupted publication carries, as the contract names them. */
function InterruptedBody({
  publication,
}: {
  readonly publication: InterruptedPublication
}): JSX.Element {
  const words = usePanelWords().interrupted
  return (
    <RecordList>
      <li className="record record--artefact">
        <span className="record__name">{words.status}</span>
        <span className="record__detail">{words.operation(publication.operation_id)}</span>
        <span className="record__detail">
          {words.importReceipt(publication.import_receipt.receipt_id)}
        </span>
        <span className="record__detail">{words.copyKey(publication.copy_key)}</span>
        <span className="record__detail">{words.publicationKey(publication.publication_key)}</span>
        <span className="record__detail">{words.manifestKey(publication.manifest_key)}</span>
        <span className="record__detail">
          {words.publicationArtifact(publication.publication_artifact_id)}
        </span>
        <span className="record__detail">
          {words.importArtifact(publication.import_artifact_id)}
        </span>
        <span className="record__detail">{words.edited(publication.edited_sha256)}</span>
      </li>
    </RecordList>
  )
}

/**
 * One revision loop's interrupted publication, read by the loop's receipt.
 *
 * **The receipt is asked for, because nothing the page reads carries it.**
 * The route requires one, and the loop's receipt lives only in the apply's
 * own answer — so the panel takes the receipt from the reader and asks the
 * service about that loop. Until one is named the panel says so in its own
 * words; when the service refuses, the panel draws the refusal as "this
 * receipt holds no interrupted publication", not as a blank.
 */
export function InterruptedView(): JSX.Element {
  const words = usePanelWords().interrupted
  const receiptInput = useId()
  const [receipt, setReceipt] = useState('')
  const [asked, setAsked] = useState<string | null>(null)
  const read = usePanelRead<InterruptedPublication>(
    asked === null ? null : revisionInterruptedPath(asked),
    MOUNT_CYCLE,
  )

  // The service's own two shapes and the panel's own idle, in one answer the
  // frame can draw. A refusal that names `identifier_not_found` is the
  // service saying there is no interrupted publication for this receipt; it
  // is drawn in the panel's own words, with the service's message beneath.
  const answer: InterruptedAnswer | null =
    read.kind === 'idle'
      ? { kind: 'idle', why: words.notAsked }
      : read.kind === 'answered'
        ? { kind: 'answered', publication: read.data }
        : read.kind === 'failed' && read.error.reason === 'identifier_not_found'
          ? {
              kind: 'none',
              word: words.noInterruption(asked ?? ''),
              serviceSays: read.error.message,
            }
          : null
  const panel: ApiRead<InterruptedAnswer> =
    read.kind === 'failed' && read.error.reason !== 'identifier_not_found'
      ? { data: null, error: read.error }
      : { data: answer, error: null }

  const ask = (): void => {
    const named = receipt.trim()
    if (named !== '') {
      setAsked(named)
    }
  }

  return (
    <Panel title={words.title} read={panel}>
      {(data) => (
        <>
          <p className="panel__note">{words.note}</p>
          <div className="figure-form">
            <label htmlFor={receiptInput}>{words.receiptLabel}</label>
            <input
              id={receiptInput}
              onChange={(event) => setReceipt(event.target.value)}
              value={receipt}
            />
          </div>
          <p className="panel__actions">
            <button
              type="button"
              disabled={receipt.trim() === '' || read.kind === 'pending'}
              onClick={ask}
            >
              {words.ask}
            </button>
          </p>
          {data.kind === 'idle' ? (
            <p className="panel__status">{data.why}</p>
          ) : data.kind === 'none' ? (
            <>
              <p className="panel__status">{data.word}</p>
              <p className="record__detail">
                {words.serviceSays}
                {data.serviceSays}
              </p>
            </>
          ) : (
            <InterruptedBody publication={data.publication} />
          )}
        </>
      )}
    </Panel>
  )
}

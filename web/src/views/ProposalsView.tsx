/**
 * The proposals: the model's answer, and the person's verdict on it.
 *
 * **Whose words each thing is, is the whole point of this panel.** The
 * ledger's records say who wrote them — `created_by` says whether a person,
 * a rule or a model wrote it, and `created_by_id` says which — so the panel
 * draws a model's proposal beside the person's own record and keeps the two
 * apart. **A merged view that blurred them would be the second spelling this
 * work order exists to avoid**, and a reader would believe it.
 *
 * **Which one a report may cite.** A model's proposal is never promoted to
 * a person's word: the service keeps the proposal as the record of what was
 * claimed, and the person's own record stands beside it. So the panel says
 * which of the two a report may cite, and it says it because the record
 * says whose words it is.
 *
 * **How the two are found.** The proposal names the record that replaced it
 * in `superseded_by`, and that is the only link the contract carries — so
 * the panel follows it and does not pair them by their text, their anchor
 * or their order. A record the panel has already drawn beside its proposal
 * is not drawn a second time under its own heading.
 *
 * **What the panel does not draw.** The record carries no score, no weight
 * and no report's own verdict, so the panel draws none; and a record the
 * ledger holds that is neither a proposal nor a person's word beside one is
 * drawn as a record of its own, under its own heading, rather than folded
 * into a pair it does not belong to.
 *
 * **The panel settles a proposal through the service's own route.** The two
 * buttons post to `POST /records/{evidence_id}/accept`, which calls the
 * layer's `confirm_proposal` unchanged — the operation the CLI also uses, so
 * the two surfaces cannot drift. **The screen does not decide the outcome**:
 * the service's answer is the record, and the panel re-reads `/records` after
 * the write rather than marking the proposal settled here. A refused
 * settlement is drawn with the service's reason, because a page that said
 * "settled" over a proposal the service refused would be showing its own
 * opinion.
 *
 * **Acceptance is as-is.** The person's record carries the proposal's words
 * unchanged, and the service refuses a confirmation that carries a note; a
 * correction is a dispute (with the disagreement's content) or a new record.
 * The name field is a **self-reported string** — the product keeps no
 * accounts and checks none — and the panel says so beside it.
 */

import { useId, useState } from 'react'
import type { JSX } from 'react'

import type { ApiRead } from '../app/useWorkbench'
import { api, describeError } from '../api/client'
import type { EvidenceRecord, ProposalSettled, VerificationRecord } from '../api/generated'
import { API_PATHS, proposalAcceptPath } from '../api/paths'
import { usePanelWords } from '../app/englishState'
import type { PanelWords } from '../app/strings'
import { Panel, RecordList } from './Panel'
import { asApiRead, usePanelRead } from './usePanelRead'

/** What a record is called, by whose words it is. */
function whoseWords(record: EvidenceRecord, words: PanelWords['proposals']): string {
  if (record.created_by === 'model_proposal') {
    return words.theModel
  }
  if (record.created_by === 'user') {
    return words.thePerson
  }
  return words.theRule
}

/**
 * What a report may do with a record, in the service's own rule.
 *
 * **The rule is about whose words the record carries.** A model's proposal
 * is never promoted to a person's word, so a report may cite the person's
 * record and not the model's proposal. The panel says this only where the
 * record's own creator settles it, and says nothing where it does not.
 */
function citability(record: EvidenceRecord, words: PanelWords['proposals']): JSX.Element | null {
  if (record.created_by === 'user') {
    return <span className="record__detail">{words.citable}</span>
  }
  if (record.created_by === 'model_proposal') {
    return <span className="record__detail">{words.notCitable}</span>
  }
  return null
}

/** One verification entry, as the ledger recorded it. */
function VerificationRow({ entry }: { readonly entry: VerificationRecord }): JSX.Element {
  const words = usePanelWords().proposals
  return (
    <li className="record">
      <span className="record__name">{entry.check}</span>
      <span className={`record__flag record__flag--${entry.outcome}`}>{entry.outcome}</span>
      <span className="record__detail">{words.checkedBy(entry.checker_id, entry.checked_at)}</span>
      <span className="record__detail">{entry.detail}</span>
    </li>
  )
}

/**
 * One record: what it says first, and the ledger's own fields on demand.
 *
 * **The reader sees the claim, not the ledger.** The raw ids, anchors,
 * kinds, status words and verification rows stay verifiable under the
 * disclosure, so nothing is hidden — it is just not shouted at a reader who
 * came to read what the record claims.
 */
function RecordBody({
  record,
  label,
}: {
  readonly record: EvidenceRecord
  /** What the panel calls this record, by whose words it is. */
  readonly label: string
}): JSX.Element {
  const words = usePanelWords().proposals
  const log = record.verification_log ?? []
  const anchors = record.anchor_ids ?? []
  return (
    <li className="record record--artefact">
      <span className="record__name">{label}</span>
      <span className="record__flag">{words.whoseWord(record.created_by)}</span>
      {record.text !== null ? <p className="proposal__text">{record.text}</p> : null}
      {record.value !== undefined && record.value !== null ? (
        <p className="proposal__text">
          {record.value}
          {record.unit !== undefined && record.unit !== null ? ` ${record.unit}` : ''}
          {record.tolerance !== undefined && record.tolerance !== null
            ? `（${words.tolerance(record.tolerance)}）`
            : ''}
        </p>
      ) : null}
      <span className="record__detail">{words.statusLabel(record.status)}</span>
      {citability(record, words)}
      <details className="record__more">
        <summary>{words.details}</summary>
        <span className="record__detail">{words.writtenBy(record.created_by_id)}</span>
        <span className="record__detail">{words.kind(record.kind)}</span>
        <span className="record__detail">{words.record(record.evidence_id)}</span>
        <span className="record__detail">
          {words.anchors(anchors.length === 0 ? words.none : anchors.join(', '))}
        </span>
        {record.extracted_span !== undefined && record.extracted_span !== null ? (
          <span className="record__detail">{words.span(record.extracted_span)}</span>
        ) : null}
        <span className="record__detail">{words.createdAt(record.created_at)}</span>
        {record.superseded_by !== undefined && record.superseded_by !== null ? (
          <span className="record__detail">{words.supersededBy(record.superseded_by)}</span>
        ) : null}
        {log.length === 0 ? null : (
          <RecordList>
            {log.map((entry) => (
              <VerificationRow
                entry={entry}
                key={`${entry.check}|${entry.checked_at}|${entry.checker_id}|${entry.outcome}`}
              />
            ))}
          </RecordList>
        )}
      </details>
    </li>
  )
}

/**
 * The records the ledger holds, and the proposals among them.
 *
 * **The proposals are the model's records, and nothing else is.** A record a
 * person wrote is a claim of their own, and a rule's record is the rule's:
 * neither is a proposal, and neither is drawn as one.
 */
function split(records: EvidenceRecord[]): {
  readonly proposals: EvidenceRecord[]
  readonly others: EvidenceRecord[]
} {
  const proposals: EvidenceRecord[] = []
  const others: EvidenceRecord[] = []
  // The records the proposals were settled by, in one pass: a record the
  // panel draws beside its proposal is not drawn again under its own
  // heading, and the order the ledger answered in does not decide that.
  const settled = new Set<string>()
  for (const record of records) {
    if (
      record.created_by === 'model_proposal' &&
      record.superseded_by !== undefined &&
      record.superseded_by !== null
    ) {
      settled.add(record.superseded_by)
    }
  }
  for (const record of records) {
    if (record.created_by === 'model_proposal') {
      proposals.push(record)
    } else if (!settled.has(record.evidence_id)) {
      others.push(record)
    }
  }
  return { proposals, others }
}

interface ProposalsViewProps {
  /**
   * The workbench's cycle.
   *
   * **The panel reads again when the workbench reads again**, so a proposal
   * the roles wrote after the panel last looked is on the screen when the
   * page refreshes rather than only after a reload.
   */
  readonly cycle: number
  /** Ask the workbench to read again after a settlement lands. */
  readonly onChanged?: () => void
}

/** What a settlement met: the panel's own refusal, or the service's answer. */
interface ActOutcome {
  readonly message: string
}

export function ProposalsView({ cycle, onChanged }: ProposalsViewProps): JSX.Element {
  // A write's answer is one record; the panel draws the ledger. So the panel
  // reads `/records` again after the write, and this counter is what asks
  // `usePanelRead` for a later question \u2014 the workbench's own cycle may not
  // have turned yet.
  const [localCycle, setLocalCycle] = useState(0)
  const records = usePanelRead<EvidenceRecord[]>(API_PATHS.records, cycle + localCycle)
  const panel: ApiRead<EvidenceRecord[]> = asApiRead(records)
  const personId = useId()
  const noteId = useId()
  const [person, setPerson] = useState('')
  const [note, setNote] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [outcome, setOutcome] = useState<ActOutcome | null>(null)
  const words = usePanelWords().proposals

  async function settle(proposalId: string, verdict: 'confirmed' | 'disputed'): Promise<void> {
    if (person.trim() === '') {
      setOutcome({
        message: words.namePerson,
      })
      return
    }
    if (verdict === 'disputed' && note.trim() === '') {
      setOutcome({ message: words.disputeNeedsNote })
      return
    }
    setPending(`${proposalId}:${verdict}`)
    setOutcome(null)
    try {
      await api.post<ProposalSettled>(proposalAcceptPath(proposalId), {
        user_id: person.trim(),
        verdict,
        note: verdict === 'disputed' ? note.trim() : '',
      })
      setNote('')
      setLocalCycle((value) => value + 1)
      onChanged?.()
    } catch (error) {
      const described = describeError(error)
      setOutcome({ message: described.message })
    } finally {
      setPending(null)
    }
  }

  return (
    <Panel title={words.title} read={panel}>
      {(data) => {
        const { proposals, others } = split(data)
        const byId = new Map(data.map((record) => [record.evidence_id, record]))
        return (
          <>
            <p className="panel__note">{words.howTo}</p>
            <p className="proposal__privacy">{words.selfReported}</p>
            <div className="proposal__act">
              <label htmlFor={personId}>{words.yourName}</label>
              <input
                id={personId}
                onChange={(event) => setPerson(event.target.value)}
                value={person}
              />
              <label htmlFor={noteId}>{words.noteLabel}</label>
              <input id={noteId} onChange={(event) => setNote(event.target.value)} value={note} />
            </div>
            {outcome === null ? null : (
              <p className="panel__status" role="alert">
                {outcome.message}
              </p>
            )}
            {proposals.length === 0 ? <p className="panel__status">{words.noProposals}</p> : null}
            {proposals.map((proposal, index) => {
              const superseded = proposal.superseded_by ?? null
              const verdict = superseded === null ? null : (byId.get(superseded) ?? null)
              return (
                <div key={proposal.evidence_id}>
                  <h3 className="panel__subtitle">{words.proposal(index + 1)}</h3>
                  <ul className="records proposals__pair">
                    <RecordBody
                      label={words.answer(whoseWords(proposal, words))}
                      record={proposal}
                    />
                    {verdict === null ? (
                      <li className="panel__status">
                        {superseded === null ? words.noSuperseding : words.supersededMissing}
                      </li>
                    ) : (
                      <RecordBody
                        label={words.verdict(whoseWords(verdict, words))}
                        record={verdict}
                      />
                    )}
                  </ul>
                  {superseded === null ? (
                    <div className="proposal__act">
                      <button
                        disabled={pending !== null}
                        onClick={() => void settle(proposal.evidence_id, 'confirmed')}
                        type="button"
                      >
                        {words.confirmAsIs}
                      </button>
                      <button
                        disabled={pending !== null}
                        onClick={() => void settle(proposal.evidence_id, 'disputed')}
                        type="button"
                      >
                        {words.dispute}
                      </button>
                    </div>
                  ) : null}
                </div>
              )
            })}
            {others.length === 0 ? null : (
              <>
                <h3 className="panel__subtitle">{words.notProposals}</h3>
                <RecordList>
                  {others.map((record) => (
                    <RecordBody
                      key={record.evidence_id}
                      label={words.whoseRecord(whoseWords(record, words))}
                      record={record}
                    />
                  ))}
                </RecordList>
              </>
            )}
          </>
        )
      }}
    </Panel>
  )
}

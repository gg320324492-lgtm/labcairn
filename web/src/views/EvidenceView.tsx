/**
 * The evidence status: where the task is in its evidence work.
 *
 * **What the contract can say about evidence.** The service's routes answer
 * about the task, its plan, its runtime stages, its material and its
 * artefacts, and they answer about the ledger's records — `GET /records`
 * serves them, and the Proposals panel draws them. What this panel draws is
 * the two things the contract says about the task's **evidence work**: how far
 * the **declared** workflow has got through its evidence stage, and what the
 * **runtime** stages named `evidence` recorded when they ran.
 *
 * **And the gate's verdict, when this page has one.** The evidence gate
 * judges a *set* of records and says so: it passes or it does not, and it
 * names the records it judged and the records it did not. The service answers
 * a report render with that statement, and **the statement does not travel
 * with the report** — it is in the response body and nowhere else: no row
 * holds it, no event carries it, and the report's own bytes do not print it.
 * So the answer this panel draws is the one the service gave, held as it was
 * given, and the panel says where it came from.
 *
 * **Why it is held rather than read again.** The tree's rule is that a
 * panel's own read must be a question the service can answer twice, and the
 * gate's verdict is not such a question: no route serves it, so a panel that
 * asked would have nothing to show. Holding the answer of the write that
 * produced it is the same shape the Figure panel uses for its own run, and it
 * is honest about what it is — **the service's answer to the last report
 * render this page made**, and not a second reading of the task.
 *
 * **What this panel does not draw.** A record's own words. What travels is the
 * id, so a reader can look the record up in the ledger — the same rule the
 * command line follows when it draws the gate's statement.
 */

import type { JSX } from 'react'

import type { ApiError } from '../api/client'
import type { ApiRead } from '../app/useWorkbench'
import { combineReads } from '../app/useWorkbench'
import type { GateResult, TaskPlan, TaskStep } from '../api/generated'
import { usePanelWords } from '../app/englishState'
import { Panel, RecordList } from './Panel'

/**
 * What the gate said, and how sure the page is of it.
 *
 * **Three states, and none of them is invented.** The page knows the gate's
 * verdict only when the service sent it: in the body of an accepted report
 * render. A render the service refused carries no verdict, so the page says
 * that the refusal is the service's own sentence rather than inventing a
 * verdict beside it.
 */
export type GateVerdict =
  /** The gate judged a set of records and the report was written. */
  | {
      readonly kind: 'judged'
      /** What the gate concluded, and what it objected to. */
      readonly gate: GateResult
      /** The records the report named and the gate did not judge. */
      readonly unjudged: readonly string[]
    }
  /** The last render was refused; the service's own sentence carries the reason. */
  | { readonly kind: 'refused'; readonly refusal: ApiError }
  /** No render has been answered on this page yet. */
  | { readonly kind: 'none' }

interface EvidenceViewProps {
  /** The declared workflow and how far this task has got through it. */
  readonly plan: ApiRead<TaskPlan>
  /** The runtime stages the store holds. */
  readonly steps: ApiRead<TaskStep[]>
  /**
   * The gate's verdict over the records the last report render stated as
   * established, and the records that render named and the gate did not judge.
   */
  readonly verdict: GateVerdict
}

/** The name the declared workflow gives the evidence stage. */
// **Typed as a plain string, because the plan does not have to declare it.** The
// round's plan declares no evidence stage — the report line's did — so this is a
// name looked for, not a member of the plan's vocabulary.
const EVIDENCE_STAGE: string = 'evidence'

/**
 * What the gate said, in the words the command line uses.
 *
 * **The two lists are one statement.** The gate judged *these* records and
 * passed them, and *those* records the report names are outside the gate. A
 * reader who sees only the judged list cannot tell what the other list holds,
 * and the two together are every record the report carries.
 */
function GateStatement({
  gate,
  unjudged,
}: {
  readonly gate: GateResult
  readonly unjudged: readonly string[]
}): JSX.Element {
  const judged = gate.considered ?? []
  const findings = gate.findings
  const words = usePanelWords().evidence
  return (
    <>
      <h3 className="panel__subtitle">{words.gateVerdict}</h3>
      <p className="panel__status">
        {words.gateSubject}{' '}
        <strong className={`record__flag record__flag--${gate.passed ? 'passed' : 'failed'}`}>
          {gate.passed ? words.passed : words.didNotPass}
        </strong>{' '}
        {words.gateOver(judged.length)}
      </p>
      <RecordList>
        <li className="record">
          <span className="record__name">{words.judged}</span>
          <span className="record__detail">
            {judged.length === 0 ? words.none : judged.join(', ')}
          </span>
        </li>
        <li className="record">
          <span className="record__name">{words.unjudged}</span>
          <span className="record__detail">
            {unjudged.length === 0 ? words.none : unjudged.join(', ')}
          </span>
        </li>
        <li className="record">
          <span className="record__name">{words.findings}</span>
          <span className="record__detail">{findings.length}</span>
        </li>
      </RecordList>
      {findings.length === 0 ? null : (
        <RecordList>
          {findings.map((finding) => (
            <li className="record" key={`${finding.evidence_id}|${finding.kind}`}>
              <span className="record__name">{finding.evidence_id}</span>
              <span className="record__flag record__flag--failed">{finding.kind}</span>
              <span className="record__detail">{finding.reason}</span>
            </li>
          ))}
        </RecordList>
      )}
    </>
  )
}

export function EvidenceView({ plan, steps, verdict }: EvidenceViewProps): JSX.Element {
  const both = combineReads(plan, steps)
  const words = usePanelWords().evidence
  return (
    <Panel title={words.title} read={both}>
      {([declared, runtime]) => {
        const stage = declared.steps.find((entry) => entry.stage === EVIDENCE_STAGE) ?? null
        const ran = runtime.filter((step) => step.stage.name === EVIDENCE_STAGE)
        return (
          <>
            <p className="panel__note">{words.note}</p>
            {stage !== null ? (
              <p className="panel__status">
                {words.declaredStage} <strong>{stage.stage}</strong> {words.stageIs}{' '}
                <strong className={`record__flag record__flag--${stage.status}`}>
                  {stage.status}
                </strong>
                {stage.blocked_reason !== undefined && stage.blocked_reason !== null
                  ? ` — ${stage.blocked_reason}`
                  : ''}
              </p>
            ) : (
              <p className="panel__status">{words.noEvidenceStage}</p>
            )}
            {ran.length > 0 ? (
              <>
                <h3 className="panel__subtitle">{words.runtimeStages}</h3>
                <RecordList>
                  {ran.map((step) => (
                    <li className="record" key={step.stage.stage_id ?? step.stage.run_id}>
                      <span className="record__name">{step.stage.name}</span>
                      <span
                        className={`record__flag record__flag--${step.stage.status ?? 'unknown'}`}
                      >
                        {step.stage.status ?? 'unknown'}
                      </span>
                      <span className="record__detail">{words.attempt(step.attempt)}</span>
                      {step.stage.blocked_reason !== undefined &&
                      step.stage.blocked_reason !== null ? (
                        <span className="record__detail">{step.stage.blocked_reason}</span>
                      ) : null}
                    </li>
                  ))}
                </RecordList>
              </>
            ) : null}
            {verdict.kind === 'judged' ? (
              <GateStatement gate={verdict.gate} unjudged={verdict.unjudged} />
            ) : verdict.kind === 'refused' ? (
              <div className="panel__error" role="alert">
                <p>{words.refused}</p>
                <p>
                  {verdict.refusal.reason === null
                    ? verdict.refusal.message
                    : `${verdict.refusal.reason} — ${verdict.refusal.message}`}
                </p>
              </div>
            ) : (
              <p className="panel__status">{words.noRender}</p>
            )}
          </>
        )
      }}
    </Panel>
  )
}

/**
 * The advisor's trajectory: what was written, what changed in answer, and how
 * the versions stand.
 *
 * **What the contract carries.** The route serves the chain's own facts —
 * `application.chain`'s comments, edits and response states — and the
 * project's versions with **only its accepted edges**. An edge nobody
 * accepted is a proposal, and a proposal may not decide an order, so the
 * graph this panel draws is the one the accepted edges describe.
 *
 * **Four things, written down rather than discovered.**
 *
 * ***The panel lists what there is to look at.*** The chain holds its
 * comments under keys a person gave, and the service serves **the list of
 * those keys for a project** — so the panel asks for the list, draws it,
 * and the reader names an issue out of it rather than out of memory. A
 * panel that cannot list what there is to look at has no way in.
 *
 * ***The list is names, and the names are all it carries.*** A key says
 * *which problem*, not *what the advisor wrote*: the contract carries no
 * comment's words, no anchored text and no author beside the keys, so the
 * panel draws names and has nothing else to draw. **A key the contract did
 * not carry is not drawn either** — the panel does not keep a list of its
 * own, and a key it invented would be a second spelling of the chain that
 * a reader would believe.
 *
 * ***The chain's rows carry no time and no sequence.*** So the comments'
 * order cannot be read from the contract at all: the panel draws the order
 * the service answered in, and the only order that exists is the accepted
 * edges'. **The corpus's own revisions are dated** — the handoff record
 * (`docs/handoff/CURRENT.md`) names the dates — so the order of the *edits*
 * could be read from them; but the contract carries a version's id and
 * nothing else, so this panel draws no order for the edits either.
 *
 * ***The versions are a set, and this panel does not pretend otherwise.*** The
 * layer answers with a `frozenset`, so the array the contract serialises has
 * **no stable order**: the same graph asked twice may arrive in two orders.
 * The panel therefore draws the versions as the set it is — sorted, and
 * numbered by nothing — and puts the only order the contract carries, the
 * edges', beside it. A panel that numbered the versions would be drawing a
 * chronology the contract does not carry, and a reader would believe it.
 *
 * **The issue keys are not a set, and the panel does not treat them as
 * one.** The layer sorts them, so the contract carries an order and the
 * panel draws it as it arrives — **the order is the service's, and the
 * panel invents none of its own.** The versions are sorted *here* because
 * the contract carries no order for them; the keys are not, because it
 * does.
 *
 * **What the panel does not draw.** A version is an id and nothing else, so
 * the panel shows the id and no words of the paper. The route serves only
 * accepted edges, so there is no proposed edge to draw and none is invented.
 */

import { useId, useState } from 'react'
import type { JSX } from 'react'

import type { ApiRead } from '../app/useWorkbench'
import type { ChainEdit, IssueKeys, ProjectGraph, Trajectory } from '../api/generated'
import { issueKeysPath, trajectoryGraphPath, trajectoryPath } from '../api/paths'
import { usePanelWords } from '../app/englishState'
import { Panel, RecordList } from './Panel'
import { usePanelRead } from './usePanelRead'

/** What the trajectory panel draws: the answer, or the panel's own state. */
type TrajectoryAnswer =
  { readonly asked: false } | { readonly asked: true; readonly trajectory: Trajectory }

/** What the issue panel draws: the answer, or the panel's own state. */
type IssueKeysAnswer =
  | { readonly asked: false; readonly why: string }
  | { readonly asked: true; readonly keys: IssueKeys }

/** What the version panel draws: the answer, or the panel's own state. */
type GraphAnswer =
  | { readonly asked: false; readonly why: string }
  | {
      readonly asked: true
      readonly graph: ProjectGraph
      /** The versions the panel asked about, so the reader can see what it named. */
      readonly versions: readonly string[]
    }

/** What the panel is asked about. */
interface Question {
  /** The chain's key for the issue, as the caller named it. */
  readonly issue: string
  /** The paper project, as the caller named it. */
  readonly project: string
}

interface TrajectoryViewProps {
  /**
   * The workbench's cycle.
   *
   * **The panel reads again when the workbench reads again**, so a comment
   * the advisor wrote after the panel last looked is on the screen when the
   * page refreshes rather than only after a reload.
   */
  readonly cycle: number
}

/**
 * The versions the comments name, without repeats and in a stable order.
 *
 * **The order is the query's, not the chain's.** The comments arrive in the
 * service's order, which the contract does not promise, so the versions are
 * sorted before they are named in the query: the same chain asked twice asks
 * the same question.
 */
function versionIdsOf(trajectory: Trajectory | null): string[] {
  if (trajectory === null) {
    return []
  }
  const named = new Set<string>()
  for (const comment of trajectory.comments) {
    named.add(comment.version_id)
  }
  return [...named].sort()
}

/** The edits that answer the comment named, and the ones that answer none. */
function editsFor(trajectory: Trajectory): {
  answered: Map<string, ChainEdit[]>
  loose: ChainEdit[]
} {
  const answered = new Map<string, ChainEdit[]>()
  const loose: ChainEdit[] = []
  for (const edit of trajectory.edits) {
    if (edit.feedback_id === null) {
      loose.push(edit)
      continue
    }
    const group = answered.get(edit.feedback_id)
    if (group === undefined) {
      answered.set(edit.feedback_id, [edit])
    } else {
      group.push(edit)
    }
  }
  return { answered, loose }
}

/** The states the answer ties to the comment named. */
function statesFor(trajectory: Trajectory, feedbackId: string): string[] {
  const response = trajectory.responses.find((entry) => entry.feedback_id === feedbackId)
  return response === undefined ? [] : response.states
}

/** One change, as the chain holds it. */
function EditRow({ edit }: { readonly edit: ChainEdit }): JSX.Element {
  const words = usePanelWords().trajectory
  return (
    <li className="record">
      <span className="record__name">{edit.actor_kind}</span>
      <span className="record__detail">{words.grade(edit.grade)}</span>
      <span className="record__detail">{words.edge(edit.version_edge_id)}</span>
      <span className="record__detail">{words.edit(edit.edit_action_id)}</span>
    </li>
  )
}

export function TrajectoryView({ cycle }: TrajectoryViewProps): JSX.Element {
  const [issueKey, setIssueKey] = useState('')
  const [projectId, setProjectId] = useState('')
  const [question, setQuestion] = useState<Question | null>(null)
  const [keysQuestion, setKeysQuestion] = useState<string | null>(null)
  const headingId = useId()
  const field = (name: string): string => `${headingId}-${name}`
  const words = usePanelWords().trajectory

  const keys = usePanelRead<IssueKeys>(
    keysQuestion === null || keysQuestion === '' ? null : issueKeysPath(keysQuestion),
    cycle,
  )
  const trajectory = usePanelRead<Trajectory>(
    question === null || question.issue === '' ? null : trajectoryPath(question.issue),
    cycle,
  )
  const versions = versionIdsOf(trajectory.kind === 'answered' ? trajectory.data : null)
  const graph = usePanelRead<ProjectGraph>(
    question === null || question.project === '' || versions.length === 0
      ? null
      : trajectoryGraphPath(question.project, versions),
    cycle,
  )

  const keysAnswer: IssueKeysAnswer | null =
    keys.kind === 'idle'
      ? {
          asked: false,
          why: words.noProjectNamed,
        }
      : keys.kind === 'answered'
        ? { asked: true, keys: keys.data }
        : null
  const keysPanel: ApiRead<IssueKeysAnswer> =
    keys.kind === 'failed' ? { data: null, error: keys.error } : { data: keysAnswer, error: null }

  const trajectoryAnswer: TrajectoryAnswer | null =
    trajectory.kind === 'idle'
      ? { asked: false }
      : trajectory.kind === 'answered'
        ? { asked: true, trajectory: trajectory.data }
        : null
  const trajectoryPanel: ApiRead<TrajectoryAnswer> =
    trajectory.kind === 'failed'
      ? { data: null, error: trajectory.error }
      : { data: trajectoryAnswer, error: null }

  const graphAnswer: GraphAnswer | null =
    graph.kind === 'idle'
      ? {
          asked: false,
          why:
            question === null
              ? words.nothingAsked
              : question.project === ''
                ? words.noProjectForVersions
                : words.noVersionNamed,
        }
      : graph.kind === 'answered'
        ? { asked: true, graph: graph.data, versions }
        : null
  const graphPanel: ApiRead<GraphAnswer> =
    graph.kind === 'failed'
      ? { data: null, error: graph.error }
      : { data: graphAnswer, error: null }

  const ask = (): void => {
    setQuestion({ issue: issueKey.trim(), project: projectId.trim() })
  }

  const listTheIssues = (): void => {
    setKeysQuestion(projectId.trim())
  }

  const pick = (key: string): void => {
    setIssueKey(key)
    if (keysQuestion !== null) {
      setQuestion({ issue: key, project: keysQuestion })
    }
  }

  return (
    <>
      <Panel title={words.issuesTitle} read={keysPanel}>
        {(answer) => (
          <>
            <p className="panel__note">{words.issuesNote}</p>
            <p className="panel__note">{words.issuesOrderNote}</p>
            {answer.asked ? (
              <IssueKeyBody answer={answer.keys} onPick={pick} />
            ) : (
              <p className="panel__status">{answer.why}</p>
            )}
          </>
        )}
      </Panel>
      <Panel title={words.trajectoryTitle} read={trajectoryPanel}>
        {(answer) => (
          <>
            <p className="panel__note">{words.trajectoryNote}</p>
            <p className="panel__note">{words.trajectoryOrderNote}</p>
            <div className="figure-form">
              <label htmlFor={field('issueKey')}>
                {words.issueKey}
                <input
                  id={field('issueKey')}
                  value={issueKey}
                  onChange={(event) => {
                    setIssueKey(event.target.value)
                  }}
                />
              </label>
              <label htmlFor={field('projectId')}>
                {words.projectId}
                <input
                  id={field('projectId')}
                  value={projectId}
                  onChange={(event) => {
                    setProjectId(event.target.value)
                  }}
                />
              </label>
            </div>
            <p className="panel__actions">
              <button className="button" type="button" onClick={listTheIssues}>
                {words.listTheIssues}
              </button>{' '}
              <button className="button" type="button" onClick={ask}>
                {words.drawTheTrajectory}
              </button>
            </p>
            {answer.asked ? (
              <TrajectoryBody trajectory={answer.trajectory} />
            ) : (
              <p className="panel__status">{words.noIssueNamed}</p>
            )}
          </>
        )}
      </Panel>
      <Panel title={words.graphTitle} read={graphPanel}>
        {(answer) => (
          <>
            <p className="panel__note">{words.graphNote}</p>
            {answer.asked ? (
              <GraphBody graph={answer.graph} versions={answer.versions} />
            ) : (
              <p className="panel__status">{answer.why}</p>
            )}
          </>
        )}
      </Panel>
    </>
  )
}

/**
 * The chain's issue keys, and the way into each one.
 *
 * **The rows are the contract's rows and nothing else.** The list is drawn
 * as it arrived — the service's order — and a key the contract did not
 * carry is not drawn: the panel keeps no list of its own, and a key it
 * invented would be a second spelling of the chain that a reader would
 * believe.
 */
function IssueKeyBody({
  answer,
  onPick,
}: {
  readonly answer: IssueKeys
  readonly onPick: (key: string) => void
}): JSX.Element {
  const words = usePanelWords().trajectory
  return (
    <>
      <p className="panel__status">{words.keysFor(answer.project_id)}</p>
      {answer.issue_keys.length === 0 ? (
        <p className="panel__status">{words.noKeyedComment}</p>
      ) : (
        <RecordList>
          {answer.issue_keys.map((key) => (
            <li className="record record--artefact" key={key}>
              <span className="record__name">{key}</span>
              <span className="record__detail">{words.keyLabel}</span>
              <p className="panel__actions">
                <button
                  className="button"
                  type="button"
                  onClick={() => {
                    onPick(key)
                  }}
                >
                  {words.drawThisIssue}
                </button>
              </p>
            </li>
          ))}
        </RecordList>
      )}
    </>
  )
}

/** The comments, the edits that answered them, and the states. */
function TrajectoryBody({ trajectory }: { readonly trajectory: Trajectory }): JSX.Element {
  const { answered, loose } = editsFor(trajectory)
  const words = usePanelWords().trajectory
  return (
    <>
      <h3 className="panel__subtitle">{words.comments}</h3>
      {trajectory.comments.length === 0 ? (
        <p className="panel__status">{words.noComment}</p>
      ) : (
        <RecordList>
          {trajectory.comments.map((comment) => {
            const edits = answered.get(comment.feedback_id) ?? []
            const states = statesFor(trajectory, comment.feedback_id)
            return (
              <li className="record record--artefact" key={comment.feedback_id}>
                <span className="record__name">{comment.comment_text}</span>
                <span className="record__detail">{words.comment(comment.feedback_id)}</span>
                <span className="record__detail">{words.issue(comment.issue_key)}</span>
                <span className="record__detail">{words.version(comment.version_id)}</span>
                <span className="record__detail">{words.anchor(comment.anchor_text ?? '')}</span>
                <span className="record__detail">
                  {words.states(states.length === 0 ? words.noStates : states.join(', '))}
                </span>
                {edits.length === 0 ? (
                  <span className="record__detail">{words.noEditAnswers}</span>
                ) : (
                  <RecordList>
                    {edits.map((edit) => (
                      <EditRow edit={edit} key={edit.edit_action_id} />
                    ))}
                  </RecordList>
                )}
              </li>
            )
          })}
        </RecordList>
      )}
      {loose.length > 0 ? (
        <>
          <h3 className="panel__subtitle">{words.looseChanges}</h3>
          <RecordList>
            {loose.map((edit) => (
              <EditRow edit={edit} key={edit.edit_action_id} />
            ))}
          </RecordList>
        </>
      ) : null}
    </>
  )
}

/** The versions, and the accepted edges between them. */
function GraphBody({
  graph,
  versions,
}: {
  readonly graph: ProjectGraph
  readonly versions: readonly string[]
}): JSX.Element {
  const held = [...graph.version_ids].sort()
  const edges = [...graph.edges].sort((left, right) => left.edge_id.localeCompare(right.edge_id))
  const words = usePanelWords().trajectory
  return (
    <>
      <p className="panel__status">{words.askedAbout(versions.join(', '))}</p>
      <h3 className="panel__subtitle">{words.versions}</h3>
      {held.length === 0 ? (
        <p className="panel__status">{words.holdsNone}</p>
      ) : (
        <RecordList>
          {held.map((versionId) => (
            <li className="record" key={versionId}>
              <span className="record__name">{words.version(versionId)}</span>
            </li>
          ))}
        </RecordList>
      )}
      <h3 className="panel__subtitle">{words.acceptedEdges}</h3>
      {edges.length === 0 ? (
        <p className="panel__status">{words.noEdge}</p>
      ) : (
        <RecordList>
          {edges.map((edge) => (
            <li className="record" key={edge.edge_id}>
              <span className="record__name">
                {words.edgeArrow(edge.parent_version_id, edge.child_version_id)}
              </span>
              <span className="record__detail">{words.edge(edge.edge_id)}</span>
            </li>
          ))}
        </RecordList>
      )}
    </>
  )
}

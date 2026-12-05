/**
 * The workbench: the task, drawn.
 *
 * **What state this holds.** Four things, and none of them is a decision
 * about the task: the API's last answer, the outcome of the last request the
 * page made, whether a request is in flight, and **the gate's verdict over
 * the last report this page rendered**. What is on the screen is the
 * database's state, read again on every render — so a reload recovers that
 * state rather than a copy of it. The verdict is the exception, and the
 * exception is the service's own answer to the write that produced it:
 * **the gate's verdict is not persisted**, so no read can recover it, and the
 * only honest place for it is beside the answer it came in.
 *
 * **What it changes.** Four things, and each is a write the service asks the
 * session token for: granting a pending approval, asking for the consent an
 * analysis needs, rendering a report, and moving the service's selection to
 * another task. The figure's run is the fifth, and it spends the consent the
 * Figure panel asked for. The token goes in a header the client builds — this
 * component never holds it and never shows it. Every button is disabled while
 * its request is in flight, because the plan's rule is that the operation that
 * follows is applied **once**: a double click that sent two grants would be
 * two operations, and one of them would be a grant nobody asked for.
 *
 * **What it does not do.** It does not decide whether a report is ready, and
 * it does not draw the report's wording. The report says what it says; the
 * workbench shows the artefacts and their preview. It does not decide whether
 * a figure may be drawn either: the Figure panel asks, the Approval panel
 * answers, and the service's refusal is what the screen shows. **It does not
 * decide what the gate concluded either** — it draws the gate's own verdict,
 * over the records the gate judged and the records it did not, exactly as the
 * service answered it.
 *
 * **And the panels that read for themselves read with it.** The mentor's
 * panels hold their own answers, because their questions carry parameters
 * this batch does not. They take the **cycle** — a number that turns when
 * the workbench is asked to read again and when its answer changes — so a
 * record written elsewhere appears when the page refreshes, rather than the
 * panel holding a memory of the service the service has already moved past.
 */

import type { JSX } from 'react'
import { useCallback, useState } from 'react'

import { api, describeError } from '../api/client'
import { suggestionAuthorisation } from './authorisation'
import type { ApprovalGranted, Health, ReportRendered } from '../api/generated'
import {
  API_PATHS,
  approvalGrantPath,
  REPORT_RENDER_PATH,
  reportRenderBody,
  taskSelectBody,
} from '../api/paths'
import { DeliveryCenterView } from '../views/DeliveryCenterView'
import { StageFeedbackBar } from '../views/StageFeedbackBar'
import { ApprovalView } from '../views/ApprovalView'
import { ArtefactsView } from '../views/ArtefactsView'
import { EventsView } from '../views/EventsView'
import { EvidenceView } from '../views/EvidenceView'
import type { GateVerdict } from '../views/EvidenceView'
import { FigureView } from '../views/FigureView'
import { GuidanceView } from '../views/GuidanceView'
import { IssuesView } from '../views/IssuesView'
import { MultiSourceSearchView } from '../views/MultiSourceSearchView'
import { PlanView } from '../views/PlanView'
import { ProposalsView } from '../views/ProposalsView'
import { ProjectsView } from '../views/ProjectsView'
import { ReviewDeskView } from '../views/ReviewDeskView'
import { ReviewView } from '../views/ReviewView'
import { RevisionsView } from '../views/RevisionsView'
import { SourcesView } from '../views/SourcesView'
import { StepsView } from '../views/StepsView'
import { TrajectoryView } from '../views/TrajectoryView'
import { VersionSelect } from '../views/VersionSelect'
import { MotionPreference } from './MotionPreference'
import { useWorkbench } from './useWorkbench'

/** What the last request did, and whether one is in flight. */
interface ActionState {
  /** Whether a grant is on its way to the service. */
  readonly granting: boolean
  /** Whether a report render is on its way to the service. */
  readonly rendering: boolean
  /** Whether a task selection is on its way to the service. */
  readonly selecting: boolean
  /** Why the last request was refused, when it was. */
  readonly refusal: string | null
}

const IDLE: ActionState = { granting: false, rendering: false, selecting: false, refusal: null }

export function Workbench(): JSX.Element {
  const { reads, readAgain, readCycle } = useWorkbench(api)
  const [action, setAction] = useState<ActionState>(IDLE)
  const [verdict, setVerdict] = useState<GateVerdict>({ kind: 'none' })

  const onGrant = useCallback(
    (approvalId: string) => {
      setAction({ ...IDLE, granting: true })
      void api.post<ApprovalGranted>(approvalGrantPath(approvalId)).then(
        () => {
          setAction(IDLE)
          // Read the task again rather than marking the approval granted
          // here: the service's record is the answer, and this page's guess
          // at it is not.
          readAgain()
        },
        (error: unknown) => {
          setAction({ ...IDLE, refusal: describeError(error).message })
        },
      )
    },
    [readAgain],
  )

  const onRenderReport = useCallback(() => {
    setAction({ ...IDLE, rendering: true })
    void api.post<ReportRendered>(REPORT_RENDER_PATH, reportRenderBody()).then(
      (rendered) => {
        setAction(IDLE)
        // The artefact list is the answer, not this page's memory of the
        // receipt the POST returned: the revision the service wrote is a
        // record, and the screen shows records.
        readAgain()
        // The gate's verdict is the one thing in that answer that no read can
        // recover: it is in this body and nowhere else — no row holds it, no
        // event carries it, and the report's own bytes do not print it. So
        // the page keeps the service's answer, verbatim, and draws it.
        setVerdict({
          kind: 'judged',
          gate: rendered.evidence_gate,
          unjudged: rendered.unjudged_records ?? [],
        })
      },
      (error: unknown) => {
        // A refused report writes nothing, so the only thing worth showing is
        // the service's own reason — including the common one, that this task
        // holds no record a report may carry.
        setAction({ ...IDLE, refusal: describeError(error).message })
        // A refused render judged nothing, so there is no verdict to show and
        // the panel says the refusal is the service's own sentence.
        setVerdict({ kind: 'refused' })
      },
    )
  }, [readAgain])

  const onSelectTask = useCallback(
    (taskId: string) => {
      setAction({ ...IDLE, selecting: true })
      void api.post<Health>(API_PATHS.taskSelect, taskSelectBody(taskId)).then(
        () => {
          setAction(IDLE)
          // The verdict belongs to the task that was rendered, and another
          // task's gate would be a different gate: the page forgets it rather
          // than showing it beside the task that was not judged.
          setVerdict({ kind: 'none' })
          // Read everything again rather than marking the task selected here:
          // the service's answer is the binding, and the page's guess at it is
          // not. The event panel is keyed by the bound task, so this also
          // restarts its stream against the task now selected.
          readAgain()
        },
        (error: unknown) => {
          setAction({ ...IDLE, refusal: describeError(error).message })
        },
      )
    },
    [readAgain],
  )

  const task = reads.state.data?.task ?? null
  const boundTaskId = reads.health.data?.task_id ?? null

  return (
    <main className="workbench">
      <header className="workbench__header">
        <h1 className="workbench__title">{task?.title ?? 'LabCairn'}</h1>
        {task !== null ? (
          <p className="workbench__goal">
            {task.goal.objective}
            <span className="workbench__criterion">Success: {task.goal.success_criterion}</span>
          </p>
        ) : null}
        {reads.health.error !== null ? (
          <p className="workbench__banner" role="status">
            The local service did not answer: {reads.health.error.message}
          </p>
        ) : null}
        {action.refusal !== null ? (
          <p className="workbench__banner workbench__banner--refusal" role="status">
            The service refused that: {action.refusal}
          </p>
        ) : null}
        <MotionPreference />
      </header>

      <StageFeedbackBar plan={reads.plan.data} state={reads.state.data} />

      <p className="workbench__actions">
        <button
          className="button"
          type="button"
          disabled={action.rendering}
          onClick={onRenderReport}
        >
          {action.rendering ? 'Rendering…' : 'Render the report'}
        </button>
      </p>

      <ProjectsView
        health={reads.health}
        tasks={reads.tasks}
        onSelect={onSelectTask}
        selecting={action.selecting}
      />
      {boundTaskId !== null ? <EventsView key={boundTaskId} /> : null}
      <ReviewDeskView authorisation={suggestionAuthorisation(reads.authorisation.data)} />
      <DeliveryCenterView />
      <PlanView plan={reads.plan} />
      <StepsView steps={reads.steps} />
      <ApprovalView state={reads.state} onGrant={onGrant} granting={action.granting} />
      <FigureView sources={reads.sources} onChanged={readAgain} />
      <SourcesView sources={reads.sources} />
      <EvidenceView plan={reads.plan} steps={reads.steps} verdict={verdict} />
      <ArtefactsView artifacts={reads.artifacts} />
      <VersionSelect artifacts={reads.artifacts} />
      <RevisionsView artifacts={reads.artifacts} />
      <ReviewView artifacts={reads.artifacts.data ?? []} cycle={readCycle} />
      <TrajectoryView cycle={readCycle} />
      <MultiSourceSearchView cycle={readCycle} onChanged={readAgain} />
      <GuidanceView cycle={readCycle} onChanged={readAgain} />
      <IssuesView cycle={readCycle} onChanged={readAgain} />
      <ProposalsView cycle={readCycle} onChanged={readAgain} />

      <footer className="workbench__footer">
        <p>
          The session token is held in this page&rsquo;s memory and is presented as a header. It is
          not in the URL, not in the DOM and not in any log.
          {reads.session.data !== null ? ` The service wrote it to ${reads.session.data}.` : ''}
        </p>
        <p>
          This page talks to the local API and to nothing else. It loads no remote font, no remote
          script and no analytics.
        </p>
        <p>
          The Events panel reads the service&rsquo;s event stream and says whether it is connected;
          everything else on this page shows the task as the service says it stands, read again when
          something changes.
        </p>
      </footer>
    </main>
  )
}

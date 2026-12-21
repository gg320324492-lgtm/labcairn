"""Writing the store's records: runs, stages, operations and approvals.

Every write in this layer goes through here, so the rules that hold for all of
them are stated once rather than repeated in each operation:

* **an event and the state it describes commit together.** ADR-0003 C3
  requires it, and :meth:`~labcairn.db.repository.TaskStore.unit` is the only
  way to do it: the events are staged first and the state rows second, so an
  ``operation_intent`` may name an operation whose row does not exist yet.
* **a transition event carries the states it moved between**, so the event log
  can say what happened without the rows being read.
* **no refusal writes a state row that could look like a partial success —
  and every refusal is a fact the log holds.** A refused operation leaves no
  run in ``running``, no stage in ``entered`` and no operation in
  ``intent``; those are the trace that could be mistaken for work that
  started. **The path that records a denial is the one that writes**: the
  stage layer asks the policy for a verdict
  (:func:`labcairn.application.consent.decide`), and a ``DENY`` there is
  recorded as an operation in state ``denied`` — carrying the reason the
  permission layer produced — and *then* refused, because a refusal nobody
  can see is a refusal the operator cannot act on, and a row whose state
  says ``denied`` is not a trace that could be mistaken for a partial
  success.
  A refusal with no operation to belong to is recorded by
  :func:`record_refusal` as a **Task-level event**, which carries no run,
  stage, operation or transition: it says the task asked for something and
  the product said no, and it cannot be read as an attempt. The pilot
  measured the gap this closes — ``roles run`` refused with exit code 3 and
  a message, and the task's log held no entry for it. Every other path asks
  the policy through :func:`labcairn.application.consent.evaluate`, which
  raises ``PERMISSION_DENIED`` and writes no *state* row — and that is the
  right shape: a request for approval that the policy refuses never got as
  far as a write, so there is no run, no stage and no operation for a
  denial to belong to, and inventing them would be the very trace that
  could be mistaken for a partial success.
* **a denial's whole trace is one transaction.** The run, the stage, the
  operation and the events that describe them are written by one unit of
  work, so they commit together or not at all: a denial whose
  ``operation_denied`` event cannot be written leaves **nothing** behind,
  because a run in ``running`` and a stage in ``entered`` are exactly the
  trace that could be mistaken for a partial success. The unit of work commits
  on a clean exit and rolls back on an exception, which is what makes the
  operation's row and the event that describes it one fact — ADR-0003 C3
  requires it, and
  :meth:`~labcairn.db.repository.TaskStore.unit` is the only way to do it.
* **a stage's status and its reason are written together.** The schema pairs
  them — a stage is ``blocked`` if and only if it carries a reason — so the
  two are set in one update. A stage that is waiting says why it is waiting;
  a stage that has finished says nothing, because it is waiting for nothing.

The runs and stages are created here rather than by the caller, because a Run
and a Stage are not free parameters: a Run's attempt number is derived from
the task's other runs, and a Stage belongs to exactly one Run. A caller that
minted its own would have to know both rules, and two callers would know them
differently.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime

from labcairn.application.context import ApplicationContext, store_refusals
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.core.ids import ApprovalId, OperationId, RunId, StageId, new_id
from labcairn.db.repository import (
    UnitOfWork,
    list_approvals,
    list_operations,
    list_runs,
    list_stages,
)
from labcairn.reports.receipt import ArtifactReceipt
from labcairn.runtime.event import EventTransition, EventType
from labcairn.runtime.lifecycle import Run, RunStatus, Stage, StageStatus
from labcairn.runtime.operation import Approval, ApprovalState, Operation, OperationState


def _planned_run(
    context: ApplicationContext, run_id: RunId | None, *, now: datetime
) -> tuple[Run, bool]:
    """The task's run, and whether it still has to be created.

    **Planning is separate from writing** so that a caller that needs the
    run's id *inside* a larger unit of work — the denial does, because its
    operation's row names the run — can have the answer without committing
    anything yet.

    A resume is a **new** Run against the same Task and never a new Task
    (ADR-0003 C1, R-02), so the attempt number is one more than the highest
    the task's runs already carry. Deriving it rather than counting the rows
    means two runs cannot both claim to be the first.
    """
    with store_refusals():
        runs = list_runs(context.store.session, context.task_id)
    chosen = RunId(new_id()) if run_id is None else run_id
    existing = next((run for run in runs if run.run_id == chosen), None)
    if existing is not None:
        return existing, False

    attempt = max((run.attempt for run in runs), default=0) + 1
    started = Run(
        run_id=chosen,
        task_id=context.task_id,
        status=RunStatus.RUNNING,
        attempt=attempt,
        started_at=now,
    )
    return started, True


def _write_run(work: UnitOfWork, run: Run, *, now: datetime) -> None:
    """The run's event and its row, into a unit of work the caller owns.

    The two are written together because ADR-0003 C3 requires it: an event
    and the state it describes commit together, or not at all.
    """
    work.emit(
        EventType.RUN_STARTED,
        run_id=run.run_id,
        transition=EventTransition(
            from_state=RunStatus.PENDING.value,
            to_state=RunStatus.RUNNING.value,
        ),
        occurred_at=now,
    )
    work.put_run(run)


def ensure_run(context: ApplicationContext, run_id: RunId | None, *, now: datetime) -> Run:
    """The task's run, created if it does not exist.

    The attempt number is **derived rather than counted** — one more than the
    highest the task's runs already carry — so two runs cannot both claim to
    be the first; :func:`_planned_run` is where that happens.

    The run is created in a unit of work of its own, because a run on its own
    is a fact on its own: a caller that wanted the run and something else to
    be one fact asks :func:`record_denial` instead, which writes both in one
    transaction.
    """
    run, created = _planned_run(context, run_id, now=now)
    if not created:
        return run
    with context.store.unit(context.task_id) as work:
        _write_run(work, run, now=now)
    return run


def _planned_stage(context: ApplicationContext, run: Run, stage_name: str) -> tuple[Stage, bool]:
    """The named stage in that run, and whether it still has to be created.

    Scoped to the Run, because a stage name repeats across Runs of the same
    Task and a name-only lookup would silently bridge two different attempts.
    """
    with store_refusals():
        stages = list_stages(context.store.session, context.task_id)
    existing = next(
        (stage for stage in stages if stage.run_id == run.run_id and stage.name == stage_name),
        None,
    )
    if existing is not None:
        return existing, False

    entered = Stage(
        stage_id=StageId(new_id()),
        task_id=context.task_id,
        run_id=run.run_id,
        name=stage_name,
        status=StageStatus.ENTERED,
    )
    return entered, True


def _write_stage(work: UnitOfWork, stage: Stage, *, now: datetime) -> None:
    """The stage's event and its row, into a unit of work the caller owns."""
    work.emit(
        EventType.STAGE_ENTERED,
        run_id=stage.run_id,
        stage_id=stage.stage_id,
        transition=EventTransition(
            from_state=StageStatus.PENDING.value,
            to_state=StageStatus.ENTERED.value,
        ),
        occurred_at=now,
    )
    work.put_stage(stage)


def ensure_stage(context: ApplicationContext, run: Run, stage_name: str, *, now: datetime) -> Stage:
    """The named stage in that run, created if it does not exist.

    Scoped to the Run, because a stage name repeats across Runs of the same
    Task and a name-only lookup would silently bridge two different attempts.
    """
    stage, created = _planned_stage(context, run, stage_name)
    if not created:
        return stage
    with context.store.unit(context.task_id) as work:
        _write_stage(work, stage, now=now)
    return stage


def move_operation(
    context: ApplicationContext,
    operation: Operation,
    *,
    event: EventType,
    to_state: OperationState,
    now: datetime,
) -> Operation:
    """An operation moving to another state, and the event that says so.

    The state it moved *from* is the operation's own current state, so a
    caller cannot assert a transition that did not happen.
    """
    moved = operation.model_copy(update={"state": to_state})
    with context.store.unit(context.task_id) as work:
        work.emit(
            event,
            run_id=moved.run_id,
            stage_id=moved.stage_id,
            operation_id=moved.operation_id,
            transition=EventTransition(
                from_state=operation.state.value,
                to_state=to_state.value,
            ),
            occurred_at=now,
        )
        work.put_operation(moved)
    return moved


def _finished(stage: Stage, status: StageStatus, output_hashes: tuple[str, ...]) -> Stage:
    """The stage in the status it has finished in, with nothing left to wait for.

    A reason belongs to a stage that is waiting for something, and the schema
    pairs the two: ``(status = 'blocked') = (blocked_reason IS NOT NULL)``. A
    stage that has finished is waiting for nothing, so the reason goes when the
    wait ends — and it goes here, where the status is set, because that is
    where the two halves are one decision and are written together.

    Left on the row, it is a row the database refuses to write, and the refusal
    reaches the caller as a raw ``IntegrityError`` out of the middle of the
    transaction rather than as a finished stage.

    Re-validated rather than copied, for the reason
    :mod:`labcairn.recovery.reconciliation` gives: ``model_copy`` does not run
    the model's validators, and the ``Stage`` model's ``blocked_reason``
    validator is what keeps a reason attached only to a blocked stage. Going
    through :meth:`Stage.model_validate` means a mistake here fails here
    instead of producing a row that cannot be loaded back.
    """
    return Stage.model_validate(
        {
            **stage.model_dump(),
            "status": status,
            "output_hashes": output_hashes,
            "blocked_reason": None,
        }
    )


def _the_finish_moment(run: Run, now: datetime) -> datetime:
    """When a run finished, as the Run model will accept it.

    **Wall clock is not monotonic**, and the event module says so: a
    caller-supplied ``now`` can be earlier than the moment the run was
    started with — the ask and the spend are two calls, and a clock that
    moved between them, or a test that fixes one moment and lets the other
    read the wall clock, both produce that order. The Run model refuses a
    finish that precedes its start, and it is right to: a row that says a
    run ended before it began records nothing.

    So the row carries the later of the two moments. The run's duration
    then reads as zero rather than negative, and the event's ``occurred_at``
    still says when the closure ran — which is the informational use that
    field has always had.
    """
    if run.started_at is None or now >= run.started_at:
        return now
    return run.started_at


def complete_operation(
    context: ApplicationContext,
    operation: Operation,
    stage: Stage,
    artifacts: tuple[ArtifactReceipt, ...],
    *,
    run_id: RunId | None,
    output_hashes: tuple[str, ...],
    now: datetime,
    run_to_finish: Run | None = None,
) -> tuple[Operation, Stage, Run | None]:
    """The operation confirmed, the stage completed and the artefacts recorded.

    One transaction, because they are one fact: the work happened, here is
    what it produced. Split across three transactions, a crash between them
    would leave an operation claiming to have landed with no artefact
    describing what it produced — which is exactly the reconciliation
    ADR-0003 C3 exists to avoid.

    ``run_to_finish`` closes the Run in the same transaction. **A stage that
    completed and a run left ``running`` is the gap this parameter exists to
    remove**: when the approval a stage was waiting on has been consumed and
    its request answered, the stage is complete *and* the run that held it
    is finished, or the log says a run is still going after its last stage
    said it was done. The Run's own transition is written after the
    operation's and the stage's, in the order they happened.

    **The finish is idempotent on an already-finished run.** A run that holds
    more than one stage — the CLI's ``task run`` continues the task's current
    run, so two stage runs can share one — must not have the transition
    written twice: a second ``run_finished`` over a run that already finished
    is an event describing a movement that did not happen. The run is
    returned in its finished shape either way, so the caller's reading of it
    agrees with the store.
    """
    confirmed = operation.model_copy(update={"state": OperationState.CONFIRMED})
    completed = _finished(stage, StageStatus.COMPLETED, output_hashes)
    finished: Run | None = None
    run_from_state: RunStatus | None = None
    if run_to_finish is not None and run_to_finish.status is not RunStatus.FINISHED:
        finished = Run.model_validate(
            {
                **run_to_finish.model_dump(),
                "status": RunStatus.FINISHED,
                "finished_at": _the_finish_moment(run_to_finish, now),
            }
        )
        run_from_state = run_to_finish.status
    elif run_to_finish is not None:
        finished = run_to_finish
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.OPERATION_CONFIRMED,
            run_id=confirmed.run_id,
            stage_id=confirmed.stage_id,
            operation_id=confirmed.operation_id,
            transition=EventTransition(
                from_state=operation.state.value,
                to_state=OperationState.CONFIRMED.value,
            ),
            occurred_at=now,
        )
        work.emit(
            EventType.STAGE_COMPLETED,
            run_id=completed.run_id,
            stage_id=completed.stage_id,
            transition=EventTransition(
                from_state=stage.status.value,
                to_state=StageStatus.COMPLETED.value,
            ),
            occurred_at=now,
        )
        for receipt in artifacts:
            work.put_artifact(receipt, run_id=run_id)
        if artifacts:
            work.emit(EventType.ARTIFACT_RECORDED, occurred_at=now)
        if finished is not None and run_from_state is not None:
            work.emit(
                EventType.RUN_FINISHED,
                run_id=finished.run_id,
                transition=EventTransition(
                    from_state=run_from_state.value,
                    to_state=RunStatus.FINISHED.value,
                ),
                occurred_at=now,
            )
        work.put_operation(confirmed)
        work.put_stage(completed)
        if finished is not None:
            work.put_run(finished)
    return confirmed, completed, finished


def record_completed_stage(
    context: ApplicationContext,
    stage_name: str,
    *,
    output_hashes: tuple[str, ...],
    now: datetime,
) -> tuple[Run, Stage]:
    """A stage that ran to completion in one call: its run, its row, and the run finished.

    **Why this exists.** :func:`complete_operation` closes an operation and its
    stage together, because an approval-gated effect is both. The round's import
    and export are neither: the import reads the original through the read-only
    door and writes its receipt, the export reads a closed binding's manifest and
    renders four files. Neither spends an operation — and both still have to
    leave a stage row, because a step the product runs and records nothing for is
    a step the plan can only draw as waiting.

    **One transaction, because they are one fact.** The run starts, the stage is
    entered, the stage completes and the run finishes, or none of them happened.
    Written across four calls, a crash between two of them would leave a run
    still ``running`` over a stage that never completed — the bookkeeping gap
    ``run_to_finish`` exists to remove on the gated path, reached here by a
    different route.

    **Each call is a run of its own.** A run is opened for the effect this call
    records and finished in the same transaction, so an import and a later export
    are two runs — attempt one and attempt two — each carrying its own stage.
    That is what an ask does when it names no run, and it is deliberate: the
    round's effects are bounded, and a run that gathered the whole round would
    still read ``running`` while the next effect began. This function takes no
    run id for that reason.

    :returns: the finished run and the completed stage, as the store holds them.
    """
    run, _ = _planned_run(context, None, now=now)
    stage, _ = _planned_stage(context, run, stage_name)
    completed = _finished(stage, StageStatus.COMPLETED, output_hashes)
    finished = Run.model_validate(
        {
            **run.model_dump(),
            "status": RunStatus.FINISHED,
            "finished_at": _the_finish_moment(run, now),
        }
    )
    with context.store.unit(context.task_id) as work:
        _write_run(work, run, now=now)
        _write_stage(work, stage, now=now)
        work.emit(
            EventType.STAGE_COMPLETED,
            run_id=completed.run_id,
            stage_id=completed.stage_id,
            transition=EventTransition(
                from_state=stage.status.value,
                to_state=StageStatus.COMPLETED.value,
            ),
            occurred_at=now,
        )
        work.emit(
            EventType.RUN_FINISHED,
            run_id=finished.run_id,
            transition=EventTransition(
                from_state=run.status.value,
                to_state=RunStatus.FINISHED.value,
            ),
            occurred_at=now,
        )
        work.put_stage(completed)
        work.put_run(finished)
    return finished, completed


def complete_consumed_approval(
    context: ApplicationContext,
    *,
    approval_id: ApprovalId,
    now: datetime,
) -> tuple[Operation, Stage]:
    """Close the operation, the stage and the run a consumed approval authorised.

    **The gap this closes was measured on the pilot workspace.** A model
    request under the consent gate wrote ``run_started``, ``stage_entered``,
    ``operation_awaiting_approval``, ``approval_requested``, ``stage_blocked``,
    ``approval_granted``, ``approval_consumed``, ``operation_intent`` and
    ``model_exchanged`` — and then stopped. No ``stage_completed``, no
    ``run_finished``: the stage still read ``blocked`` although its approval
    was spent and its request answered, and the run still read ``running``
    after its work was done. A state row that disagrees with the log beside
    it is a bookkeeping gap, not a crash: nothing failed, nothing was left
    half-written, and the product simply stopped saying what happened.

    **The lookup is by the approval, because the approval is what the caller
    holds.** The path that spends consent has the ticket's ``approval_id``;
    the operation, its stage and its run are the rows the ask created, and
    reading them back keeps this function from taking four identifiers a
    caller could pair wrongly.

    **Idempotent on the closed shape.** A retry that finds the operation
    confirmed, the stage completed and the run finished returns those rows
    and writes nothing — a closure that ran twice is not two closures. Any
    other combination is refused rather than guessed at, because a stage
    completed over an operation that never got its intent is a record of
    something that did not happen.

    :raises ApplicationRefusedError: the store holds no approval under this
        id, the approval was never consumed, or the rows it names are missing
        or in a state the closure does not describe.
    """
    with store_refusals():
        approvals = list_approvals(context.store.session, context.task_id)
        operations = list_operations(context.store.session, context.task_id)
        stages = list_stages(context.store.session, context.task_id)
        runs = list_runs(context.store.session, context.task_id)

    approval = next((row for row in approvals if row.approval_id == approval_id), None)
    if approval is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.OPERATION_NOT_FOUND,
            f"the store holds no approval {approval_id}, and a closure without the "
            "consent it closes would be a closure over nothing",
        )
    if approval.state is not ApprovalState.CONSUMED:
        raise ApplicationRefusedError(
            ApplicationRefusal.OPERATION_NOT_FOUND,
            f"the approval {approval_id} is {approval.state.value}, not consumed, and "
            "only a consumed approval has a request whose stage can be completed",
        )
    operation = next((row for row in operations if row.operation_id == approval.operation_id), None)
    if operation is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.OPERATION_NOT_FOUND,
            f"the approval {approval_id} names operation {approval.operation_id}, "
            "which the store does not hold",
        )
    stage = next((row for row in stages if row.stage_id == operation.stage_id), None)
    run = next((row for row in runs if row.run_id == operation.run_id), None)
    if stage is None or run is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.OPERATION_NOT_FOUND,
            f"operation {operation.operation_id} names stage {operation.stage_id} and "
            f"run {operation.run_id}, and the store does not hold both",
        )

    if (
        operation.state is OperationState.CONFIRMED
        and stage.status is StageStatus.COMPLETED
        and run.status is RunStatus.FINISHED
    ):
        return operation, stage
    if operation.state is not OperationState.AUTHORIZED:
        raise ApplicationRefusedError(
            ApplicationRefusal.OPERATION_NOT_FOUND,
            f"operation {operation.operation_id} is {operation.state.value}, and only "
            "an authorised operation has a stage to complete",
        )
    confirmed, completed, _finished_run = complete_operation(
        context,
        operation,
        stage,
        (),
        run_id=run.run_id,
        output_hashes=stage.output_hashes,
        now=now,
        run_to_finish=run,
    )
    return confirmed, completed


def record_role_run(
    context: ApplicationContext,
    *,
    project_id: str,
    roles: Sequence[str],
    rule_id: str | None,
    now: datetime,
) -> None:
    """Record that a role run finished, and the rule id it used.

    **The identity is the rule id, never the statement.** The repository
    stores ids, digests and counts; the rule's words belong to the memory and
    the prompt, not to a row in the event log. A run without a rule records
    ``None`` rather than an empty string, so a reader can tell "no rule was
    named" from "a rule id was left blank".
    """
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.ROLE_RUN_RECORDED,
            payload={
                "project_id": project_id,
                "roles": list(roles),
                "rule_id": rule_id,
            },
            occurred_at=now,
        )


def record_role_abstention(
    context: ApplicationContext,
    *,
    project_id: str,
    roles: Sequence[str],
    missing: Mapping[str, str],
    run_id: RunId | None,
    stage_id: StageId | None,
    now: datetime,
) -> None:
    """Record that the mentor loop ran and abstained, and close what it ran.

    **The record is an annotation, and the run state beside it is closed.**
    An abstention is not an attempt: no model was called, no approval was
    spent, and there is no operation for it to belong to. **So the event
    carries no run and no operation** -- inventing a Run for it would be the
    trace that could be mistaken for work that was attempted.

    **And the run that ran it is finished anyway.** The pilot measured the
    gap: a run that did its work and stopped left its stage ``blocked`` and
    its run ``running`` although nothing was waiting. A run that abstained
    has done everything it was asked to do, so its stage is completed and its
    run is finished -- **in the same transaction as the annotation**, so a
    reader never sees a finished run without the record of what it did, nor
    a record of an abstention inside a run that claims to be going.

    **The run and stage are written only if the caller had them.** A run
    over a comment-less document may be reached without a stage of its own
    -- nothing was planned and nothing was approved -- and then the
    annotation is the whole of the record, which is the honest shape for a
    run that touched nothing.

    :param project_id: the project whose chain was read.
    :param roles: the roles the request named.
    :param missing: what each role could not answer, keyed by role id.
    :param run_id: the run the abstention belongs to, when there is one.
    :param stage_id: the stage the abstention belongs to, when there is one.
    """
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.ROLE_ABSTENTION_RECORDED,
            payload={
                "project_id": project_id,
                "roles": list(roles),
                "missing": dict(missing),
            },
            occurred_at=now,
        )
        if stage_id is not None and run_id is not None:
            stage = _the_stage(context, run_id, stage_id)
            if stage is not None:
                completed = _finished(stage, StageStatus.COMPLETED, ())
                work.emit(
                    EventType.STAGE_COMPLETED,
                    run_id=run_id,
                    stage_id=stage_id,
                    transition=EventTransition(
                        from_state=stage.status.value,
                        to_state=StageStatus.COMPLETED.value,
                    ),
                    occurred_at=now,
                )
                work.put_stage(completed)
        if run_id is not None:
            run = _the_run(context, run_id)
            if run is not None:
                finished = Run.model_validate(
                    {
                        **run.model_dump(),
                        "status": RunStatus.FINISHED,
                        "finished_at": _the_finish_moment(run, now),
                    }
                )
                work.emit(
                    EventType.RUN_FINISHED,
                    run_id=run_id,
                    transition=EventTransition(
                        from_state=run.status.value,
                        to_state=RunStatus.FINISHED.value,
                    ),
                    occurred_at=now,
                )
                work.put_run(finished)


def _the_run(context: ApplicationContext, run_id: RunId) -> Run | None:
    """The run with that id, when the task holds it."""
    with store_refusals():
        runs = list_runs(context.store.session, context.task_id)
    return next((run for run in runs if run.run_id == run_id), None)


def _the_stage(context: ApplicationContext, run_id: RunId, stage_id: StageId) -> Stage | None:
    """The stage with that id, when the task holds it."""
    with store_refusals():
        stages = list_stages(context.store.session, context.task_id)
    return next(
        (stage for stage in stages if stage.stage_id == stage_id and stage.run_id == run_id),
        None,
    )


def record_refusal(
    context: ApplicationContext,
    *,
    reason: str,
    message: str,
    asked_for: Mapping[str, str],
    now: datetime,
) -> None:
    """Record a refusal on the task's own event log, then let the caller refuse.

    **Before this function, a refusal was visible only to whoever watched it
    happen.** The pilot measured it: ``roles run`` refused with exit code 3
    and the message ``role_comment_not_in_the_chain``, and the task's event
    log for that day — seventeen events, seq 57 to 73 — held no entry for
    it. An exit code and a stderr line live and die with the process; a
    person reading the log the next morning cannot tell that anything was
    asked for and anything said no.

    The event is **Task-level**: it carries no run, no stage, no operation
    and no transition, because a refused request changed nothing. Inventing
    an attempt for it would be the trace that could be mistaken for a
    partial success — the same rule
    :func:`record_denial` follows for a policy denial, which is the one
    refusal that already had a row to belong to.

    ``reason`` and ``message`` are the refusal's own two fields — the closed
    code a machine branches on and the message a person reads — and
    ``asked_for`` names the request by ids, keys and counts, never by the
    material's text.
    """
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.REFUSAL_RECORDED,
            payload={
                "reason": reason,
                "message": message,
                "asked_for": dict(asked_for),
            },
            occurred_at=now,
        )


def record_source_removed(
    context: ApplicationContext,
    *,
    source_id: str,
    relative_path: str,
    content_sha256: str,
    released_task_ids: tuple[str, ...],
    now: datetime,
) -> None:
    """Record the removal of a source's row on the task's own event log.

    **Before this function, a removal left no entry that named the source.**
    The pilot measured it: ``sources remove --source src-0738f31ecf1e750b``
    took the row back and wrote exactly one event, ``task_revised``, whose
    payload was empty. The binding release was in the log; the removal was
    not, and the next morning the log could not say what had been taken back.

    The event is an **annotation** — no run, stage, operation or transition —
    for the same reason :func:`record_refusal` is: taking a stale location
    back changes no attempt, and inventing one would be the trace a reader
    could mistake for work that started. The source it names is the *row*
    that left; ``source_changed`` is a different fact, the material moving
    under a source that stays.

    **The removal's state change rides in this unit, not before it.** The
    caller deletes the row inside the same session and leaves the commit to
    this function: ADR-0003 C3 puts a state row and the event that describes
    it in one transaction, so a store that cannot take the event does not
    take the deletion either. A deletion committed first and an event written
    afterwards would leave the log silent about a row that is gone — the
    failure this function exists to end, one direction or the other.
    """
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.SOURCE_REMOVED,
            payload={
                "source_id": source_id,
                "relative_path": relative_path,
                "content_sha256": content_sha256,
                "released_task_ids": list(released_task_ids),
            },
            occurred_at=now,
        )


def fail_operation(
    context: ApplicationContext,
    operation: Operation,
    stage: Stage,
    *,
    now: datetime,
) -> tuple[Operation, Stage]:
    """The operation failed, and the stage it failed in.

    **The event vocabulary has no ``stage_failed``.** ADR-0003 C1's closed list
    has ``stage_entered``, ``stage_completed`` and ``stage_blocked``, and C3
    forbids a state-row update that no event describes. So the failure is
    recorded where the vocabulary has room for it — on the operation, whose
    state machine does have ``FAILED`` — and the stage row records where it
    happened, in the same transaction.

    Leaving the stage ``ENTERED`` instead was the alternative, and it is
    worse: it would report a stage as still running after it had failed.
    """
    failed = operation.model_copy(update={"state": OperationState.FAILED})
    stopped = _finished(stage, StageStatus.FAILED, stage.output_hashes)
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.OPERATION_FAILED,
            run_id=failed.run_id,
            stage_id=failed.stage_id,
            operation_id=failed.operation_id,
            transition=EventTransition(
                from_state=operation.state.value,
                to_state=OperationState.FAILED.value,
            ),
            occurred_at=now,
        )
        work.put_operation(failed)
        work.put_stage(stopped)
    return failed, stopped


def record_denial(
    context: ApplicationContext,
    *,
    run_id: RunId | None,
    stage_name: str,
    capability: str,
    resource_key: str,
    depends_on: tuple[str, ...],
    args_digest: str,
    reason: str,
    matched_rule: str | None = None,
    matched_spelling: str | None = None,
    now: datetime,
) -> tuple[Operation, Stage]:
    """The denial, and everything it needs, in one transaction.

    **One unit of work holds the whole trace.** The run, the stage, the
    operation and the three events that describe them are written together, so
    they commit together or not at all: if the ``operation_denied`` event
    cannot be written, nothing the denial created survives — no run, no stage,
    no operation. Three transactions would not do that, because the run and
    the stage would be committed before the event that says the write was
    refused, and a failure at the last step would leave the first two behind:
    a run in ``running`` and a stage in ``entered`` are precisely the trace
    that could be mistaken for a partial success.

    **The operation's row and its event are one fact**, written in the same
    unit as the run and the stage. ADR-0003 C3 requires it, and the unit of
    work commits on a clean exit and rolls back on an exception — so a
    denial that cannot be written leaves nothing behind rather than half of
    something.

    **The reason is the permission layer's own word** — a
    :class:`~labcairn.security.policy.DecisionReason` value rather than
    prose, because a reader asking "was this the default deny, or a rule of
    mine?" needs the word and only the word answers it. The rule that
    matched, and which spelling of the path matched it, ride with it.

    **The stage is written twice, and the second write is the one that
    stands.** It enters as ``ENTERED`` and stops as ``FAILED``, because a
    stage that is still reported as running after the policy stopped it is
    worse than one that says it failed. Both writes are in the same unit, so
    a reader sees the same end state it saw when they were two units — and
    an interruption between them leaves neither.

    **The digest is the caller's to compute, and it comes first.** The
    operation's row is bound to a digest of the arguments, and a row carrying
    a digest no reader could reproduce would be a lie — so the caller
    computes the digest and the run and the stage are created only once it is
    in hand.
    """
    run, run_is_new = _planned_run(context, run_id, now=now)
    stage, stage_is_new = _planned_stage(context, run, stage_name)
    operation = Operation(
        operation_id=OperationId(new_id()),
        task_id=context.task_id,
        run_id=run.run_id,
        stage_id=stage.stage_id,
        state=OperationState.PLANNED,
        capability=capability,
        resource_key=resource_key,
        depends_on=depends_on,
        args_digest=args_digest,
    )
    denied = operation.model_copy(update={"state": OperationState.DENIED})
    stopped = _finished(stage, StageStatus.FAILED, stage.output_hashes)
    with context.store.unit(context.task_id) as work:
        if run_is_new:
            _write_run(work, run, now=now)
        if stage_is_new:
            _write_stage(work, stage, now=now)
        work.emit(
            EventType.OPERATION_DENIED,
            run_id=denied.run_id,
            stage_id=denied.stage_id,
            operation_id=denied.operation_id,
            transition=EventTransition(
                from_state=operation.state.value,
                to_state=OperationState.DENIED.value,
            ),
            payload={
                "reason": reason,
                "matched_rule": matched_rule,
                "matched_spelling": matched_spelling,
            },
            occurred_at=now,
        )
        work.put_operation(denied)
        work.put_stage(stopped)
    return denied, stopped


def block_stage(
    context: ApplicationContext,
    stage: Stage,
    reason: str,
    *,
    now: datetime,
) -> Stage:
    """The stage parked, waiting for something that has not happened.

    The operation is left where it is: the effect did not happen, and an
    operation that was authorised and never attempted is the honest state.
    """
    blocked = stage.model_copy(update={"status": StageStatus.BLOCKED, "blocked_reason": reason})
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.STAGE_BLOCKED,
            run_id=blocked.run_id,
            stage_id=blocked.stage_id,
            transition=EventTransition(
                from_state=stage.status.value,
                to_state=StageStatus.BLOCKED.value,
            ),
            occurred_at=now,
        )
        work.put_stage(blocked)
    return blocked


def plan_approval(
    context: ApplicationContext,
    operation: Operation,
    approval: Approval,
    stage: Stage,
    reason: str,
    *,
    run_id: RunId,
    now: datetime,
) -> tuple[Operation, Approval, Stage]:
    """The operation awaiting approval, the approval asked for, and the stage parked.

    One transaction, because they are one fact: a question was put about this
    operation, and the stage that asked it is waiting for the answer. Two
    transactions would leave an approval with no operation or an operation with
    no approval, and neither is a state the audit log should be able to show.

    The stage is parked as ``BLOCKED`` here rather than left ``ENTERED``, and
    the reason is on the row: a stage that is waiting for a human and a stage
    that is running look identical otherwise, and only one of them is true.
    """
    awaiting = operation.model_copy(update={"state": OperationState.AWAITING_APPROVAL})
    blocked = stage.model_copy(update={"status": StageStatus.BLOCKED, "blocked_reason": reason})
    with context.store.unit(context.task_id) as work:
        work.emit(
            EventType.OPERATION_AWAITING_APPROVAL,
            run_id=run_id,
            stage_id=awaiting.stage_id,
            operation_id=awaiting.operation_id,
            transition=EventTransition(
                from_state=operation.state.value,
                to_state=OperationState.AWAITING_APPROVAL.value,
            ),
            occurred_at=now,
        )
        work.emit(
            EventType.APPROVAL_REQUESTED,
            run_id=run_id,
            transition=EventTransition(
                from_state=ApprovalState.PENDING.value,
                to_state=ApprovalState.PENDING.value,
            ),
            occurred_at=now,
        )
        work.emit(
            EventType.STAGE_BLOCKED,
            run_id=run_id,
            stage_id=blocked.stage_id,
            transition=EventTransition(
                from_state=stage.status.value,
                to_state=StageStatus.BLOCKED.value,
            ),
            occurred_at=now,
        )
        work.put_operation(awaiting)
        work.put_approval(approval)
        work.put_stage(blocked)
    return awaiting, approval, blocked


def move_approval(
    context: ApplicationContext,
    approval: Approval,
    *,
    event: EventType,
    from_state: ApprovalState,
    to_state: ApprovalState,
    run_id: RunId,
    now: datetime,
    granted_at: datetime | None = None,
    consumed_at: datetime | None = None,
) -> Approval:
    """An approval moving between two states, and the event that says so.

    Approval events are run-scoped, so the Run the approval belongs to is
    named: it is the Run of the operation the approval was asked for.
    """
    moved = approval.model_copy(
        update={
            "state": to_state,
            "granted_at": granted_at if granted_at is not None else approval.granted_at,
            "consumed_at": consumed_at if consumed_at is not None else approval.consumed_at,
        }
    )
    with context.store.unit(context.task_id) as work:
        work.emit(
            event,
            run_id=run_id,
            transition=EventTransition(
                from_state=from_state.value,
                to_state=to_state.value,
            ),
            occurred_at=now,
        )
        work.put_approval(moved)
    return moved


__all__ = [
    "block_stage",
    "complete_consumed_approval",
    "complete_operation",
    "ensure_run",
    "ensure_stage",
    "fail_operation",
    "move_approval",
    "move_operation",
    "plan_approval",
    "record_completed_stage",
    "record_denial",
    "record_refusal",
    "record_role_abstention",
]

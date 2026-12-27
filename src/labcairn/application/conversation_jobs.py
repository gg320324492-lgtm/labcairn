"""Asynchronous conversation reply jobs: queued, running, cancellable, retryable.

**The reply is a job, not a request.** A provider can take seconds or minutes
to answer, and a page that waited on the POST would show nothing while it
waited and lose the turn on a refresh. The route records the reader's turn,
starts a job, and returns the job's first state; the job runs on its own
thread with a forked store session and writes its state to the workspace's
``.labcairn/conversation-jobs`` directory after every transition.

**A failed job is the failed turn's record.** A provider timeout or transport
error leaves the reader's turn in the conversation and records the failure on
the job, with an error class and a refusal reason a surface renders. The job
can be retried with a fresh approval; the reader's words are not recorded a
second time.

**Cancellation is cooperative.** The job carries a cancel event; the reply
path checks it before building a transport, before spending the approval and
before recording the agent's turn. A transport already on the wire finishes
its call, and its answer is discarded when the job was cancelled.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from labcairn.application.context import ApplicationContext, approval_ledger_for
from labcairn.application.conversation_reply import (
    ConversationReplyBackend,
    reply_to_conversation,
)
from labcairn.application.home import ConversationJob, ConversationJobList
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.core.ids import ApprovalId, new_id
from labcairn.providers.registry import RegistryModel

#: The job states a surface renders.
JOB_QUEUED: Final[str] = "queued"
JOB_RUNNING: Final[str] = "running"
JOB_SUCCEEDED: Final[str] = "succeeded"
JOB_FAILED: Final[str] = "failed"
JOB_CANCELLED: Final[str] = "cancelled"

_JOBS_DIR_NAME: Final[str] = "conversation-jobs"


def _is_timeout(error: BaseException) -> bool:
    """Whether a provider failure is a timeout rather than a transport error."""
    return isinstance(error, TimeoutError) or "timeout" in type(error).__name__.lower()


class ConversationJobManager:
    """The service's conversation reply jobs, in memory and on disk."""

    def __init__(self, *, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = threading.RLock()
        self._jobs: dict[str, ConversationJob] = {}
        self._cancel: dict[str, threading.Event] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._active: set[str] = set()

    # -- paths and persistence ---------------------------------------------- #

    def _now(self) -> datetime:
        return self._clock()

    def _jobs_dir(self, context: ApplicationContext) -> Path:
        return context.workspace.selected_root / ".labcairn" / _JOBS_DIR_NAME

    def _job_path(self, context: ApplicationContext, job_id: str) -> Path:
        return self._jobs_dir(context) / f"{job_id}.json"

    def _save(self, context: ApplicationContext, job: ConversationJob) -> None:
        path = self._job_path(context, job.job_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(job.model_dump_json(indent=2), encoding="utf-8")
        temporary.replace(path)

    def _load(self, context: ApplicationContext, job_id: str) -> ConversationJob | None:
        path = self._job_path(context, job_id)
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            return None
        try:
            job = ConversationJob.model_validate_json(raw)
        except ValueError:
            return None
        with self._lock:
            if job.state in (JOB_QUEUED, JOB_RUNNING) and job.job_id not in self._active:
                job = job.model_copy(
                    update={
                        "state": JOB_FAILED,
                        "error_class": "interrupted",
                        "error_reason": "service_restarted",
                        "error_message": "the service restarted before the reply finished.",
                        "finished_at": self._now(),
                    }
                )
                self._jobs[job.job_id] = job
                self._save(context, job)
        return job

    def _view(self, job: ConversationJob) -> ConversationJob:
        if job.started_at is None:
            elapsed = 0
        elif job.finished_at is not None:
            elapsed = max(0, int((job.finished_at - job.started_at).total_seconds() * 1000))
        else:
            elapsed = max(0, int((self._now() - job.started_at).total_seconds() * 1000))
        return job.model_copy(update={"elapsed_ms": elapsed})

    # -- reads --------------------------------------------------------------- #

    def get(
        self, context: ApplicationContext, *, conversation_id: str, job_id: str
    ) -> ConversationJob:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            job = self._load(context, job_id)
        if job is None or job.conversation_id != conversation_id:
            raise ApplicationRefusedError(
                ApplicationRefusal.CONVERSATION_JOB_NOT_FOUND,
                f"the conversation {conversation_id!r} holds no reply job {job_id!r}.",
            )
        return self._view(job)

    def list(self, context: ApplicationContext, *, conversation_id: str) -> ConversationJobList:
        found: dict[str, ConversationJob] = {}
        with self._lock:
            for job in self._jobs.values():
                if job.conversation_id == conversation_id:
                    found[job.job_id] = job
        directory = self._jobs_dir(context)
        if directory.is_dir():
            for path in directory.glob("*.json"):
                if path.stem in found:
                    continue
                loaded = self._load(context, path.stem)
                if loaded is not None and loaded.conversation_id == conversation_id:
                    found[loaded.job_id] = loaded
        ordered = sorted(found.values(), key=lambda job: job.created_at, reverse=True)
        return ConversationJobList(jobs=tuple(self._view(job) for job in ordered))

    # -- lifecycle ----------------------------------------------------------- #

    def start(
        self,
        context: ApplicationContext,
        *,
        conversation_id: str,
        project_id: str | None,
        reader_message_id: str,
        model: RegistryModel,
        prompt: str,
        text: str,
        approval_id: ApprovalId,
        backend: ConversationReplyBackend | None,
        organization_id: str | None = None,
        retry_of: str | None = None,
    ) -> ConversationJob:
        moment = self._now()
        job = ConversationJob(
            job_id=str(new_id()),
            conversation_id=conversation_id,
            project_id=project_id,
            reader_message_id=reader_message_id,
            state=JOB_QUEUED,
            model_id=model.id,
            prompt=prompt,
            text=text,
            approval_id=str(approval_id),
            retry_of=retry_of,
            created_at=moment,
        )
        with self._lock:
            self._jobs[job.job_id] = job
            self._cancel[job.job_id] = threading.Event()
            self._active.add(job.job_id)
        self._save(context, job)
        thread = threading.Thread(
            target=self._run,
            args=(context, job.job_id, model, approval_id, backend, organization_id),
            name=f"conversation-job-{job.job_id}",
            daemon=True,
        )
        with self._lock:
            self._threads[job.job_id] = thread
        thread.start()
        return self._view(job)

    def cancel(
        self, context: ApplicationContext, *, conversation_id: str, job_id: str
    ) -> ConversationJob:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            job = self._load(context, job_id)
        if job is None or job.conversation_id != conversation_id:
            raise ApplicationRefusedError(
                ApplicationRefusal.CONVERSATION_JOB_NOT_FOUND,
                f"the conversation {conversation_id!r} holds no reply job {job_id!r}.",
            )
        with self._lock:
            if job.state not in (JOB_QUEUED, JOB_RUNNING):
                return self._view(job)
            event = self._cancel.get(job_id)
            if event is not None:
                event.set()
            job = job.model_copy(
                update={
                    "state": JOB_CANCELLED,
                    "error_class": "cancelled",
                    "error_reason": ApplicationRefusal.CONVERSATION_CANCELLED.value,
                    "error_message": "the reader cancelled this reply.",
                    "reply_refusal": ApplicationRefusal.CONVERSATION_CANCELLED.value,
                    "finished_at": self._now(),
                }
            )
            self._jobs[job_id] = job
        self._save(context, job)
        return self._view(job)

    def retry(
        self,
        context: ApplicationContext,
        *,
        conversation_id: str,
        job_id: str,
        model: RegistryModel,
        approval_id: ApprovalId,
        backend: ConversationReplyBackend | None,
        organization_id: str | None = None,
    ) -> ConversationJob:
        with self._lock:
            old = self._jobs.get(job_id)
        if old is None:
            old = self._load(context, job_id)
        if old is None or old.conversation_id != conversation_id:
            raise ApplicationRefusedError(
                ApplicationRefusal.CONVERSATION_JOB_NOT_FOUND,
                f"the conversation {conversation_id!r} holds no reply job {job_id!r}.",
            )
        if old.state not in (JOB_FAILED, JOB_CANCELLED):
            raise ApplicationRefusedError(
                ApplicationRefusal.CONVERSATION_JOB_NOT_RETRYABLE,
                f"reply job {job_id!r} is {old.state!r}; only a failed or cancelled "
                "job may be retried.",
            )
        if old.prompt is None or old.text is None:
            raise ApplicationRefusedError(
                ApplicationRefusal.CONVERSATION_JOB_NOT_RETRYABLE,
                f"reply job {job_id!r} carries no prompt or text to retry.",
            )
        return self.start(
            context,
            conversation_id=conversation_id,
            project_id=old.project_id,
            reader_message_id=old.reader_message_id,
            model=model,
            prompt=old.prompt,
            text=old.text,
            approval_id=approval_id,
            backend=backend,
            organization_id=organization_id,
            retry_of=old.job_id,
        )

    # -- the worker ---------------------------------------------------------- #

    def _finish(
        self,
        context: ApplicationContext,
        job_id: str,
        *,
        state: str,
        error_class: str | None = None,
        error_reason: str | None = None,
        error_message: str | None = None,
        reply_refusal: str | None = None,
        agent_message_id: str | None = None,
        agent_reply: object | None = None,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            if job.state == JOB_CANCELLED and state != JOB_CANCELLED:
                return
            job = job.model_copy(
                update={
                    "state": state,
                    "error_class": error_class,
                    "error_reason": error_reason,
                    "error_message": error_message,
                    "reply_refusal": reply_refusal,
                    "agent_message_id": agent_message_id,
                    "agent_reply": agent_reply,
                    "finished_at": self._now(),
                }
            )
            self._jobs[job_id] = job
        self._save(context, job)

    def _run(
        self,
        context: ApplicationContext,
        job_id: str,
        model: RegistryModel,
        approval_id: ApprovalId,
        backend: ConversationReplyBackend | None,
        organization_id: str | None,
    ) -> None:
        del organization_id
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.state == JOB_CANCELLED:
                self._active.discard(job_id)
                self._threads.pop(job_id, None)
                return
            job = job.model_copy(update={"state": JOB_RUNNING, "started_at": self._now()})
            self._jobs[job_id] = job
        self._save(context, job)
        forked = context.store.fork()
        try:
            job_context = replace(
                context,
                store=forked,
                ledger=approval_ledger_for(forked),
                accounts=None,
            )
            event = self._cancel.get(job_id)

            def cancelled() -> bool:
                return event is not None and event.is_set()

            try:
                reply = reply_to_conversation(
                    job_context,
                    conversation_id=job.conversation_id,
                    model=model,
                    prompt=job.prompt or "",
                    text=job.text or "",
                    approval_id=approval_id,
                    backend=backend,
                    cancelled=cancelled,
                )
            except ApplicationRefusedError as error:
                if error.reason is ApplicationRefusal.CONVERSATION_CANCELLED or cancelled():
                    self._finish(
                        context,
                        job_id,
                        state=JOB_CANCELLED,
                        error_class="cancelled",
                        error_reason=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                        error_message=error.detail,
                        reply_refusal=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                    )
                else:
                    self._finish(
                        context,
                        job_id,
                        state=JOB_FAILED,
                        error_class="refusal",
                        error_reason=error.reason.value,
                        error_message=error.detail,
                        reply_refusal=error.reason.value,
                    )
            except Exception as error:
                if cancelled():
                    self._finish(
                        context,
                        job_id,
                        state=JOB_CANCELLED,
                        error_class="cancelled",
                        error_reason=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                        error_message="the reader cancelled this reply.",
                        reply_refusal=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                    )
                elif _is_timeout(error):
                    self._finish(
                        context,
                        job_id,
                        state=JOB_FAILED,
                        error_class="timeout",
                        error_reason="provider_timeout",
                        error_message=str(error) or "the provider timed out.",
                        reply_refusal=ApplicationRefusal.CONVERSATION_PROVIDER_TIMEOUT.value,
                    )
                else:
                    self._finish(
                        context,
                        job_id,
                        state=JOB_FAILED,
                        error_class="transport",
                        error_reason="provider_transport_error",
                        error_message=f"{type(error).__name__}: {error}",
                        reply_refusal=ApplicationRefusal.CONVERSATION_TRANSPORT_ERROR.value,
                    )
            else:
                if cancelled():
                    self._finish(
                        context,
                        job_id,
                        state=JOB_CANCELLED,
                        error_class="cancelled",
                        error_reason=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                        error_message="the reader cancelled this reply.",
                        reply_refusal=ApplicationRefusal.CONVERSATION_CANCELLED.value,
                    )
                else:
                    self._finish(
                        context,
                        job_id,
                        state=JOB_SUCCEEDED,
                        agent_message_id=reply.message.message_id,
                        agent_reply=reply.message,
                    )
        finally:
            forked.session.close()
            with self._lock:
                self._active.discard(job_id)
                self._threads.pop(job_id, None)


__all__ = [
    "JOB_CANCELLED",
    "JOB_FAILED",
    "JOB_QUEUED",
    "JOB_RUNNING",
    "JOB_SUCCEEDED",
    "ConversationJobManager",
]

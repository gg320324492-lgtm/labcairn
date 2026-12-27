"""The home conversation's reply, watched through the gates it walks.

**What is under test.** The home workbench's record
(``docs/acceptance/home-workbench-backend-2026-12-10.md``) deferred the agent's
turn; this file watches the answer. A turn posted to a conversation resolves
its model through the service's registry, spends the ``model.request`` approval
it was given against an ``external_transmit`` grant written for the
``conversation`` purpose, and records the reply under the conversation's next
``seq`` — where the existing read path serves it.

The table below is the property each witness holds:

=================================  =======================================
the property                       the witness
=================================  =======================================
the reply is recorded and read     a granted approval and a grant produce
                                   an ``agent`` turn the read returns, and
                                   the model registered is the one chosen
the request is the prompt+turn     what the transport was sent is the
                                   composed prompt and the reader's words
the approval is spent once         a second turn with the same approval is
                                   refused ``approval_missing`` and no
                                   second ``agent`` turn is written
the grant must reach the place     a grant whose scope covers another place
                                   does not answer a conversation's request
no transport means no reply        a service with no backend records the
                                   turn and reports
                                   ``model_suggestion_no_provider``
no chosen model means no reply     a turn naming none, on a thread that
                                   chose none, reports
                                   ``conversation_model_not_chosen``
no registry means no resolution    a thread whose model the service cannot
                                   resolve reports
                                   ``conversation_model_unresolved``
the reader's turn survives         every refusal above still leaves the
                                   reader's row readable
=================================  =======================================

**No real model request is made.** The transport here is a scripted double, and
the service's own wiring builds none (§4 says so in the acceptance record).
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from store_support import StoreEnv, ensure_workspace
from store_support import env as _env_fixture

from labcairn.api.app import create_app
from labcairn.application import ApplicationContext, create_task
from labcairn.application.approvals import (
    ApprovalRequest,
    grant_approval,
    request_approval,
)
from labcairn.application.conversation_reply import (
    CONVERSATION_PURPOSE,
    ConversationReplyBackend,
    conversation_reply_use,
)
from labcairn.application.home import agent_prompt, start_conversation
from labcairn.core.providers.protocol import ModelRequest
from labcairn.db.models import PaperProjectRow
from labcairn.providers.credentials import Protocol
from labcairn.providers.registry import ModelRegistry, RegistryModel
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.permissions import Grant
from labcairn.security.policy import Permission, PermissionPolicy, Rule

env = _env_fixture

pytestmark = pytest.mark.integration

OWN_ORIGIN = "http://127.0.0.1:8000"
DESTINATION = "https://models.example.test/v1"
#: The tests write in the past: a reply spends its approval at the wall clock,
#: and an approval granted in the future cannot be spent.
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


class _NoEvents:
    """An event source the route witnesses never read."""

    def page(self, session: Any, request: Any) -> Any:  # pragma: no cover - unused
        raise AssertionError("these witnesses do not read the event stream")

    def state(self, session: Any) -> Any:  # pragma: no cover - unused
        raise AssertionError("these witnesses do not read the event stream")


class BlockingTransport:
    """A transport that holds the wire open until the witness releases it."""

    def __init__(self) -> None:
        self.model_id = "minimax-flash"
        self.started = threading.Event()
        self.release = threading.Event()
        self.sent: list[str] = []

    def send(self, request: ModelRequest) -> str:
        self.sent.append(request.prompt)
        self.started.set()
        self.release.wait(timeout=5.0)
        return "The second comment is still undecided."


class FlakyTransport:
    """A transport that raises once, then answers on the retry."""

    def __init__(self, error: BaseException) -> None:
        self.model_id = "minimax-flash"
        self.error = error
        self.calls = 0

    def send(self, request: ModelRequest) -> str:
        self.calls += 1
        if self.calls == 1:
            raise self.error
        return "The second comment is still undecided."


class ScriptedTransport:
    """A transport that answers with a fixed line and records what it was sent.

    **It records the request text**, so a witness can say the reader's words
    were what left the machine rather than a summary of them.
    """

    def __init__(self, answer: str = "The second comment is still undecided.") -> None:
        self.model_id = "minimax-flash"
        self.answer = answer
        self.sent: list[str] = []

    def send(self, request: ModelRequest) -> str:
        self.sent.append(request.prompt)
        return self.answer


def _model(**changes: object) -> RegistryModel:
    fields: dict[str, object] = {
        "id": "minimax-flash",
        "display_name": "MiniMax M3.1 Flash",
        "protocol": Protocol.ANTHROPIC,
        "model_id": "MiniMax-M3.1",
        "base_url": DESTINATION,
        "timeout_s": 30.0,
        "max_output_tokens": None,
        "available": True,
        "note": None,
        "credential_env": "LABCAIRN_TEST_CREDENTIAL",
        "credential_file": None,
    }
    fields.update(changes)
    return RegistryModel(**fields)  # type: ignore[arg-type]


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    store = env.store()
    policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
    created = create_task(
        store=store,
        policy=policy,
        workspace_root=workspace_root,
        title="The conversation reply",
        goal=TaskGoal(
            objective="Answer a reader's turn.",
            success_criterion="An answer the gates permitted, or a refusal.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=policy,
        ledger=ApprovalLedger(),
    )


@pytest.fixture
def project_id(context: ApplicationContext) -> str:
    identifier = "proj-conversation"
    ensure_workspace(context.store.session, str(context.workspace.task_id))
    context.store.session.add(
        PaperProjectRow(
            project_id=identifier,
            workspace_id=str(context.workspace.task_id),
            subject_pseudonym="subject",
            consent_ref=None,
            created_at=NOW,
        )
    )
    context.store.session.commit()
    return identifier


def _grant(
    *,
    task_id: str,
    purpose: str = CONVERSATION_PURPOSE,
    destination: str = DESTINATION,
    scope: str = "output/**",
) -> Grant:
    """The transmit grant an operator's record would supply.

    **The subject is the task**, the way the reply path reads it, and the
    scope is the task area the approval addresses — ``output/**`` covers the
    task's output directory and everything under it.
    """
    return Grant(
        grant_id=f"g-conversation-{purpose}-{task_id}",
        subject_ref=task_id,
        permission="external_transmit",
        purpose=purpose,
        scope=scope,
        destination=destination,
        granted_by="the owner",
        #
        granted_at=NOW - timedelta(days=1),
        expires_at=None,
        state="active",
        withdrawn_at=None,
        withdrawn_by=None,
        withdrawal_reason=None,
    )


def _granted_approval(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model: RegistryModel,
    text: str,
) -> str:
    """Ask for a reply's approval and grant it, the way the doors do."""
    prompt = agent_prompt(context, conversation_id=conversation_id).text
    use = conversation_reply_use(context, model=model, prompt=prompt, text=text)
    asked = request_approval(
        context,
        #
        # The window has to outlast the wall clock, because a reply spends its
        # approval at the moment of the request: a window measured from the
        # test's own moment would already have closed when the route ran.
        ApprovalRequest(use=use, expires_at=NOW + timedelta(days=3650)),
        now=NOW,
    )
    grant_approval(context, asked.approval.approval_id, now=NOW)
    return str(asked.approval.approval_id)


class Recorder:
    """The transports a backend built, in order, so a witness can read them."""

    def __init__(self) -> None:
        self.built: list[ScriptedTransport] = []

    def factory(self, model: RegistryModel) -> ScriptedTransport:
        transport = ScriptedTransport()
        self.built.append(transport)
        return transport


def _backend(recorder: Recorder, grants: Sequence[Grant]) -> ConversationReplyBackend:
    return ConversationReplyBackend(transport_factory=recorder.factory, grants=tuple(grants))


def _app(
    context: ApplicationContext,
    *,
    registry: ModelRegistry | None,
    backend: ConversationReplyBackend | None,
) -> TestClient:
    app = create_app(
        context,
        event_source=_NoEvents(),
        model_registry=registry,
        conversation_reply=backend,
    )
    return TestClient(app)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Origin": OWN_ORIGIN}


def _open(client: TestClient, token: str, project_id: str) -> str:
    started = client.post("/conversations", json={"project_id": project_id}, headers=_auth(token))
    assert started.status_code == 201, started.text
    return str(started.json()["conversation_id"])


def _wait_job(
    client: TestClient,
    token: str,
    conversation_id: str,
    job_id: str,
    *,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Poll one reply job until it reaches a terminal state."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(
            f"/conversations/{conversation_id}/jobs/{job_id}", headers=_auth(token)
        )
        assert response.status_code == 200, response.text
        job: dict[str, Any] = response.json()
        if job["state"] in ("succeeded", "failed", "cancelled"):
            return job
        time.sleep(0.01)
    raise AssertionError(f"reply job {job_id!r} did not finish within {timeout}s")


def _fixed_backend(transport: Any, grants: Sequence[Grant]) -> ConversationReplyBackend:
    return ConversationReplyBackend(
        transport_factory=lambda _model: transport, grants=tuple(grants)
    )


# --------------------------------------------------------------------------- #
# the reply is recorded through the gates, and the read serves it
# --------------------------------------------------------------------------- #


def test_a_granted_turn_records_the_reply_and_the_read_serves_it(
    context: ApplicationContext, project_id: str
) -> None:
    """One turn in, one gated call, one agent turn out — read back by seq."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )

        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        body = sent.json()
        assert body["reply_refusal"] is None
        assert body["reply_deferred"] is True
        assert body["agent_reply"] is None
        assert body["job"] is not None
        job = _wait_job(client, token, conversation_id, body["job"]["job_id"])
        assert job["state"] == "succeeded", job
        reply = job["agent_reply"]
        assert reply["role"] == "agent"
        assert reply["seq"] == 2
        assert reply["model_id"] == model.id
        assert reply["text"] == "The second comment is still undecided."

        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["seq"] for message in read["messages"]] == [1, 2]
        assert [message["role"] for message in read["messages"]] == ["reader", "agent"]
        assert read["messages"][1]["text"] == reply["text"]
        assert read["current_model_id"] == model.id


def test_the_request_is_the_composed_prompt_and_the_reader_words(
    context: ApplicationContext, project_id: str
) -> None:
    """What left the machine is the prompt and the turn, and nothing else."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Summarise the open comments."
        prompt = agent_prompt(context, conversation_id=conversation_id).text
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        answer = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert answer.status_code == 200, answer.text
        job = _wait_job(client, token, conversation_id, answer.json()["job"]["job_id"])
        assert job["state"] == "succeeded", job

    assert len(recorder.built) == 1
    sent_text = recorder.built[0].sent[-1]
    assert text in sent_text
    assert "You read and propose" in sent_text
    # The prompt the approve step covered is the prompt that was sent. It is
    # read before the request, because a read on the same session after a write
    # would wait on the session's own lock.
    assert sent_text.startswith(prompt)


# --------------------------------------------------------------------------- #
# the approval is spent once, and the purpose is the conversation's
# --------------------------------------------------------------------------- #


def test_a_spent_approval_is_refused_and_the_reader_turn_survives(
    context: ApplicationContext, project_id: str
) -> None:
    """The approval is single-use: a second turn refuses, and keeps the turn."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        first = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert first.status_code == 200 and first.json()["job"] is not None
        first_job = _wait_job(client, token, conversation_id, first.json()["job"]["job_id"])
        assert first_job["state"] == "succeeded", first_job

        second = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert second.status_code == 200, second.text
        body = second.json()
        assert body["reply_deferred"] is True
        assert body["agent_reply"] is None
        assert body["job"] is not None
        second_job = _wait_job(client, token, conversation_id, body["job"]["job_id"])
        assert second_job["state"] == "failed", second_job
        assert second_job["agent_reply"] is None
        assert second_job["reply_refusal"] == "approval_missing"

        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader", "agent", "reader"]

    # The second turn reached no wire: only the first was sent.
    assert sum(len(transport.sent) for transport in recorder.built) == 1


def test_a_grant_for_another_place_does_not_cover_a_conversation(
    context: ApplicationContext, project_id: str
) -> None:
    """The grant's scope must reach the task area the request addresses."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id), scope="elsewhere/**")]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        refused = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert refused.status_code == 200, refused.text
        body = refused.json()
        assert body["reply_deferred"] is True
        assert body["agent_reply"] is None
        assert body["job"] is not None
        job = _wait_job(client, token, conversation_id, body["job"]["job_id"])
        assert job["state"] == "failed", job
        assert job["agent_reply"] is None
        assert job["reply_refusal"] == "consent_scope_not_covered"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]

    assert sum(len(transport.sent) for transport in recorder.built) == 0, (
        "the gate refused, so nothing should have been sent"
    )


# --------------------------------------------------------------------------- #
# no transport, no chosen model, no registry: three refusals that keep the turn
# --------------------------------------------------------------------------- #


def test_a_service_with_no_transport_records_the_turn_and_refuses_the_reply(
    context: ApplicationContext, project_id: str
) -> None:
    """No backend is the honest unauthorised state, not a simulated answer."""
    with _app(context, registry=ModelRegistry(models=(_model(),)), backend=None) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        text = "Which comments are still undecided?"
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": "minimax-flash"},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        body = sent.json()
        assert body["reply_deferred"] is True
        assert body["agent_reply"] is None
        assert body["reply_refusal"] == "model_suggestion_no_provider"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]


def test_a_turn_naming_no_model_is_refused_and_its_words_are_kept(
    context: ApplicationContext, project_id: str
) -> None:
    """No model and no conversation choice is a refusal, not a default."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": "Which comments are still undecided?"},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        body = sent.json()
        assert body["reply_deferred"] is True
        assert body["reply_refusal"] == "conversation_model_not_chosen"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["text"] for message in read["messages"]] == [
            "Which comments are still undecided?"
        ]
    assert recorder.built == []


def test_a_conversation_whose_model_the_service_does_not_hold_is_refused(
    context: ApplicationContext, project_id: str
) -> None:
    """An unresolvable model refuses the reply rather than substituting one."""
    recorder = Recorder()
    conversation_id = start_conversation(
        context, project_id=project_id, title=None, model_id="minimax-flash", now=NOW
    ).conversation_id
    with _app(
        context, registry=None, backend=_backend(recorder, [_grant(task_id=str(context.task_id))])
    ) as client:
        token = str(client.get("/session").json()["token"])
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": "Which comments are still undecided?", "model_id": None},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        body = sent.json()
        assert body["reply_deferred"] is True
        assert body["reply_refusal"] == "conversation_model_unresolved"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]
    assert recorder.built == []


def _canonical(value: Any) -> str:
    """A JSON spelling that does not care whether a sequence was a tuple."""
    return json.dumps(value, sort_keys=True, default=str)


def test_the_conversation_answers_under_the_model_it_chose(
    context: ApplicationContext, project_id: str
) -> None:
    """Two models on offer: a turn that names none answers under the thread's own.

    **The registry is asked for the chosen id, not for the first entry.** With
    one model the two answers coincide, and a witness that offered one model
    would stay green under a resolution that took whichever came first. The
    first turn names the model so the thread registers it; the second names
    none, and must still be answered by it.
    """
    other = _model(
        id="sonnet-long",
        display_name="Sonnet Long",
        model_id="Sonnet-Long",
        base_url="https://long.example.test/v1",
    )
    registry = ModelRegistry(models=(other, _model()))
    recorder = Recorder()
    with _app(
        context,
        registry=registry,
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        first_text = "Which comments are still undecided?"
        first_approval = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=first_text
        )
        first = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": first_text, "model_id": model.id, "approval_id": first_approval},
            headers=_auth(token),
        )
        assert first.status_code == 200 and first.json()["job"] is not None
        first_job = _wait_job(client, token, conversation_id, first.json()["job"]["job_id"])
        assert first_job["state"] == "succeeded", first_job

        second_text = "And which of them mention section 3?"
        second_approval = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=second_text
        )
        second = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": second_text, "approval_id": second_approval},
            headers=_auth(token),
        )
        assert second.status_code == 200, second.text
        body = second.json()
        assert body["reply_refusal"] is None, body["reply_refusal"]
        assert body["job"] is not None
        second_job = _wait_job(client, token, conversation_id, body["job"]["job_id"])
        assert second_job["state"] == "succeeded", second_job
        assert second_job["agent_reply"]["model_id"] == "minimax-flash"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert read["current_model_id"] == "minimax-flash"


# --------------------------------------------------------------------------- #
# the reply is a job: running, elapsed, cancel, timeout, retry, refresh
# --------------------------------------------------------------------------- #


def test_a_slow_reply_job_reports_running_elapsed_and_can_be_cancelled(
    context: ApplicationContext, project_id: str
) -> None:
    """A slow provider shows running and elapsed, and cancel keeps the turn."""
    transport = BlockingTransport()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_fixed_backend(transport, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        job_id = sent.json()["job"]["job_id"]
        assert transport.started.wait(timeout=2.0), "the worker never reached the transport"
        time.sleep(0.05)
        running = client.get(
            f"/conversations/{conversation_id}/jobs/{job_id}", headers=_auth(token)
        )
        assert running.status_code == 200, running.text
        assert running.json()["state"] == "running"
        assert running.json()["elapsed_ms"] >= 1

        cancelled = client.post(
            f"/conversations/{conversation_id}/jobs/{job_id}/cancel", headers=_auth(token)
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["state"] == "cancelled"
        assert cancelled.json()["reply_refusal"] == "conversation_cancelled"
        transport.release.set()
        time.sleep(0.05)
        after = client.get(
            f"/conversations/{conversation_id}/jobs/{job_id}", headers=_auth(token)
        ).json()
        assert after["state"] == "cancelled"
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]


def test_a_timed_out_reply_job_is_failed_and_retryable(
    context: ApplicationContext, project_id: str
) -> None:
    """A provider timeout is a failed turn, and a fresh approval retries it."""
    transport = FlakyTransport(TimeoutError("provider timed out"))
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_fixed_backend(transport, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        first_job_id = sent.json()["job"]["job_id"]
        failed = _wait_job(client, token, conversation_id, first_job_id)
        assert failed["state"] == "failed", failed
        assert failed["error_class"] == "timeout"
        assert failed["error_reason"] == "provider_timeout"
        assert failed["reply_refusal"] == "conversation_provider_timeout"
        assert failed["agent_reply"] is None
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]

        fresh_approval = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        retried = client.post(
            f"/conversations/{conversation_id}/jobs/{first_job_id}/retry",
            json={"approval_id": fresh_approval},
            headers=_auth(token),
        )
        assert retried.status_code == 200, retried.text
        retry_job = retried.json()
        assert retry_job["retry_of"] == first_job_id
        assert retry_job["reader_message_id"] == failed["reader_message_id"]
        succeeded = _wait_job(client, token, conversation_id, retry_job["job_id"])
        assert succeeded["state"] == "succeeded", succeeded
        assert succeeded["agent_reply"]["text"] == "The second comment is still undecided."
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader", "agent"]
        jobs = client.get(f"/conversations/{conversation_id}/jobs", headers=_auth(token)).json()
        assert [job["job_id"] for job in jobs["jobs"]] == [
            retry_job["job_id"],
            first_job_id,
        ]
    assert transport.calls == 2


def test_a_transport_error_is_recorded_as_a_failed_turn(
    context: ApplicationContext, project_id: str
) -> None:
    """A wire failure is a failed job, not a lost reader turn."""
    transport = FlakyTransport(RuntimeError("wire broke"))
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_fixed_backend(transport, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        failed = _wait_job(client, token, conversation_id, sent.json()["job"]["job_id"])
        assert failed["state"] == "failed", failed
        assert failed["error_class"] == "transport"
        assert failed["error_reason"] == "provider_transport_error"
        assert failed["reply_refusal"] == "conversation_transport_error"
        assert failed["agent_reply"] is None
        read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
        assert [message["role"] for message in read["messages"]] == ["reader"]


def test_a_refresh_reads_the_job_back_from_the_workspace(
    context: ApplicationContext, project_id: str
) -> None:
    """A new service instance reads the failed job the workspace persisted."""
    transport = FlakyTransport(TimeoutError("provider timed out"))
    registry = ModelRegistry(models=(_model(),))
    backend = _fixed_backend(transport, [_grant(task_id=str(context.task_id))])
    with _app(context, registry=registry, backend=backend) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        job_id = sent.json()["job"]["job_id"]
        failed = _wait_job(client, token, conversation_id, job_id)
        assert failed["state"] == "failed"

    with _app(context, registry=registry, backend=backend) as refreshed:
        token = str(refreshed.get("/session").json()["token"])
        listed = refreshed.get(f"/conversations/{conversation_id}/jobs", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        jobs = listed.json()["jobs"]
        assert [job["job_id"] for job in jobs] == [job_id]
        assert jobs[0]["state"] == "failed"
        assert jobs[0]["error_class"] == "timeout"
        one = refreshed.get(f"/conversations/{conversation_id}/jobs/{job_id}", headers=_auth(token))
        assert one.status_code == 200, one.text
        assert one.json()["error_reason"] == "provider_timeout"


def test_a_succeeded_job_cannot_be_retried_and_cancel_is_idempotent(
    context: ApplicationContext, project_id: str
) -> None:
    """Only a failed or cancelled job retries; cancelling a finished job is a read."""
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        approval_id = _granted_approval(
            context, conversation_id=conversation_id, model=model, text=text
        )
        sent = client.post(
            f"/conversations/{conversation_id}/messages",
            json={"text": text, "model_id": model.id, "approval_id": approval_id},
            headers=_auth(token),
        )
        assert sent.status_code == 200, sent.text
        job_id = sent.json()["job"]["job_id"]
        succeeded = _wait_job(client, token, conversation_id, job_id)
        assert succeeded["state"] == "succeeded"

        retried = client.post(
            f"/conversations/{conversation_id}/jobs/{job_id}/retry",
            json={},
            headers=_auth(token),
        )
        assert retried.status_code == 403, retried.text
        assert retried.json()["reason"] == "conversation_job_not_retryable"
        cancelled = client.post(
            f"/conversations/{conversation_id}/jobs/{job_id}/cancel", headers=_auth(token)
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["state"] == "succeeded"


# --------------------------------------------------------------------------- #
# the derivation the approval door reads
# --------------------------------------------------------------------------- #


def test_the_approval_use_route_answers_the_derivation_the_reply_spends(
    context: ApplicationContext, project_id: str
) -> None:
    """The door and the spend derive one approval use, not two."""
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(Recorder(), [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        prompt = agent_prompt(context, conversation_id=conversation_id).text
        # The read above opened a transaction on this session; the service
        # reads through a fork of its own, and an open read here would hold the
        # lock the service's next read waits for.
        context.store.session.rollback()
        answer = client.post(
            f"/conversations/{conversation_id}/approval-use",
            json={"model_id": model.id, "prompt": prompt, "text": text},
            headers=_auth(token),
        )
        assert answer.status_code == 200, answer.text
        body = answer.json()

    derived = conversation_reply_use(context, model=model, prompt=prompt, text=text)
    assert body["capability"] == "model.request"
    assert body["root_id"] == derived.root_id
    assert body["resource_key"] == derived.resource_key
    # The route answers JSON and the derivation answers Python; the two are the
    # same arguments once both are in their canonical JSON form.
    assert _canonical(body["arguments"]) == _canonical(derived.arguments)
    assert body["arguments"]["purpose"] == CONVERSATION_PURPOSE


def test_a_body_with_no_prompt_is_derived_from_the_conversation_itself(
    context: ApplicationContext, project_id: str
) -> None:
    """The route composes the prompt the send will send when the body omits it.

    **This is what lets a page walk the door at all.** The prompt depends on the
    project's newest round and the requesting organization's skill, so a page
    holds no copy of it before a turn has been recorded; the derivation answers
    from ``agent_prompt`` — the same call the send makes — and an approval
    minted from that answer covers the bytes the reply sends.
    """
    recorder = Recorder()
    with _app(
        context,
        registry=ModelRegistry(models=(_model(),)),
        backend=_backend(recorder, [_grant(task_id=str(context.task_id))]),
    ) as client:
        token = str(client.get("/session").json()["token"])
        conversation_id = _open(client, token, project_id)
        model = _model()
        text = "Which comments are still undecided?"
        prompt = agent_prompt(context, conversation_id=conversation_id).text
        _ = recorder
        context.store.session.rollback()
        answer = client.post(
            f"/conversations/{conversation_id}/approval-use",
            json={"model_id": model.id, "text": text},
            headers=_auth(token),
        )
        assert answer.status_code == 200, answer.text
        body = answer.json()

    derived = conversation_reply_use(context, model=model, prompt=prompt, text=text)
    assert body["capability"] == "model.request"
    assert body["root_id"] == derived.root_id
    assert body["resource_key"] == derived.resource_key
    assert _canonical(body["arguments"]) == _canonical(derived.arguments)

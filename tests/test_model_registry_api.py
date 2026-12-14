"""The model registry at the service's edge: read, resolution and registration.

These witnesses exercise the routes with a registry wired into the app. They
check that the read answer is exactly the agreed five fields, that a request
naming a model resolves it before writing, that unknown and unavailable ids
have their own refusal reasons, that an absent choice keeps the earlier
behaviour, that a conversation registers each distinct model once, and that
the suggestion transport is built from the resolved model's settings.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from store_support import StoreEnv, ensure_workspace
from store_support import env as _env_fixture

from labcairn.api.app import create_app
from labcairn.application import ApplicationContext, create_task
from labcairn.core.ids import new_id
from labcairn.db.models import PaperProjectRow
from labcairn.providers.credentials import Protocol
from labcairn.providers.registry import ModelRegistry, RegistryModel
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

env = _env_fixture

pytestmark = pytest.mark.integration


class _NoEvents:
    """An event source the route witnesses never read."""

    def page(self, session: Any, request: Any) -> Any:  # pragma: no cover - unused
        raise AssertionError("the route witnesses do not read the event stream")

    def state(self, session: Any) -> Any:  # pragma: no cover - unused
        raise AssertionError("the route witnesses do not read the event stream")


def _model(**changes: object) -> RegistryModel:
    fields: dict[str, object] = {
        "id": "minimax-flash",
        "display_name": "MiniMax M3.1 Flash",
        "protocol": Protocol.ANTHROPIC,
        "model_id": "MiniMax-M3.1-Flash",
        "base_url": "https://api.example.invalid/anthropic",
        "timeout_s": 60.0,
        "max_output_tokens": 6089,
        "available": True,
        "note": None,
        "credential_env": "LABCAIRN_TEST_MODEL_KEY",
        "credential_file": None,
    }
    fields.update(changes)
    return RegistryModel(**fields)  # type: ignore[arg-type]


@pytest.fixture
def registry() -> ModelRegistry:
    return ModelRegistry(
        (
            _model(),
            _model(
                id="second-model",
                display_name="Second model",
                model_id="Second-Model",
                base_url="https://api.example.invalid/second",
            ),
            _model(
                id="retired",
                display_name="Retired model",
                model_id="Old-Model",
                available=False,
                note="endpoint withdrawn",
            ),
        )
    )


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
        title="Registry witness task",
        goal=TaskGoal(objective="Resolve models", success_criterion="The choice is honoured."),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=policy,
        ledger=ApprovalLedger(),
    )


@pytest.fixture
def client(context: ApplicationContext, registry: ModelRegistry) -> Any:
    app = create_app(context, event_source=_NoEvents(), model_registry=registry)
    with TestClient(app) as wired:
        yield wired


@pytest.fixture
def token(client: TestClient) -> str:
    answer = client.get("/session")
    assert answer.status_code == 200
    return str(answer.json()["token"])


@pytest.fixture
def project_id(context: ApplicationContext) -> str:
    identifier = str(new_id())
    ensure_workspace(context.store.session, str(context.workspace.task_id))
    context.store.session.add(
        PaperProjectRow(
            project_id=identifier,
            workspace_id=str(context.workspace.task_id),
            subject_pseudonym="subject",
            consent_ref=None,
            created_at=datetime(2026, 12, 11, tzinfo=UTC),
        )
    )
    context.store.session.commit()
    return identifier


OWN_ORIGIN = "http://127.0.0.1:8000"


def _write_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Origin": OWN_ORIGIN}


def test_get_models_serves_the_agreed_fields_and_nothing_else(client: TestClient) -> None:
    answer = client.get("/models")
    assert answer.status_code == 200
    body = answer.json()
    assert body == [
        {
            "id": "minimax-flash",
            "display_name": "MiniMax M3.1 Flash",
            "protocol": "anthropic",
            "available": True,
            "note": None,
        },
        {
            "id": "second-model",
            "display_name": "Second model",
            "protocol": "anthropic",
            "available": True,
            "note": None,
        },
        {
            "id": "retired",
            "display_name": "Retired model",
            "protocol": "anthropic",
            "available": False,
            "note": "endpoint withdrawn",
        },
    ]
    rendered = json.dumps(body)
    assert "base_url" not in rendered
    assert "credential" not in rendered
    assert "MiniMax-M3.1-Flash" not in rendered
    assert "Second-Model" not in rendered


def test_a_service_without_a_registry_answers_an_empty_list(
    context: ApplicationContext,
) -> None:
    with TestClient(create_app(context, event_source=_NoEvents())) as client:
        assert client.get("/models").json() == []


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/conversations", {"project_id": "proj-absent", "model_id": "not-here"}),
        ("/conversations/conv-absent/messages", {"text": "hello", "model_id": "not-here"}),
    ],
)
def test_an_unknown_id_is_refused_before_any_write(
    client: TestClient, token: str, path: str, body: dict[str, object]
) -> None:
    answer = client.post(path, json=body, headers=_write_headers(token))
    assert answer.status_code == 403
    assert answer.json()["reason"] == "registry_model_not_registered"


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/conversations", {"project_id": "proj-absent", "model_id": "retired"}),
        ("/conversations/conv-absent/messages", {"text": "hello", "model_id": "retired"}),
    ],
)
def test_an_unavailable_id_is_refused_with_its_own_reason(
    client: TestClient, token: str, path: str, body: dict[str, object]
) -> None:
    answer = client.post(path, json=body, headers=_write_headers(token))
    assert answer.status_code == 403
    assert answer.json()["reason"] == "registry_model_unavailable"


def test_an_absent_or_null_choice_keeps_the_existing_refusal(
    client: TestClient, token: str
) -> None:
    for body in (
        {"project_id": "proj-absent", "model_id": None},
        {"project_id": "proj-absent"},
    ):
        answer = client.post("/conversations", json=body, headers=_write_headers(token))
        assert answer.status_code == 403
        assert answer.json()["reason"] != "registry_model_not_registered"


def _started(client: TestClient, token: str, project_id: str, model_id: str) -> str:
    started = client.post(
        "/conversations",
        json={"project_id": project_id, "model_id": model_id},
        headers=_write_headers(token),
    )
    assert started.status_code == 201, started.text
    assert started.json()["model_id"] == model_id
    return str(started.json()["conversation_id"])


def _sent(client: TestClient, token: str, conversation_id: str, model_id: str) -> Any:
    return client.post(
        f"/conversations/{conversation_id}/messages",
        json={"text": "hello", "model_id": model_id},
        headers=_write_headers(token),
    )


def test_the_first_turn_registers_the_model_once(
    client: TestClient, token: str, context: ApplicationContext, project_id: str
) -> None:
    from labcairn.db.models import ConversationModelRegistrationRow

    conversation_id = _started(client, token, project_id, "minimax-flash")
    turn = _sent(client, token, conversation_id, "minimax-flash")
    assert turn.status_code == 200, turn.text
    assert turn.json()["reader_message"]["model_id"] == "minimax-flash"
    rows = context.store.session.query(ConversationModelRegistrationRow).all()
    context.store.session.commit()
    assert len(rows) == 1
    assert rows[0].model_id == "minimax-flash"
    assert rows[0].provider == "anthropic"
    assert rows[0].provider_model == "MiniMax-M3.1-Flash"
    assert rows[0].registering_turn_id == turn.json()["reader_message"]["message_id"]


def test_two_turns_on_the_same_model_leave_one_row(
    client: TestClient, token: str, context: ApplicationContext, project_id: str
) -> None:
    from labcairn.db.models import ConversationModelRegistrationRow

    conversation_id = _started(client, token, project_id, "minimax-flash")
    assert _sent(client, token, conversation_id, "minimax-flash").status_code == 200
    assert _sent(client, token, conversation_id, "minimax-flash").status_code == 200
    rows = context.store.session.query(ConversationModelRegistrationRow).all()
    context.store.session.commit()
    assert [row.model_id for row in rows] == ["minimax-flash"]


def test_a_switch_registers_the_new_model_and_moves_the_read(
    client: TestClient, token: str, context: ApplicationContext, project_id: str
) -> None:
    from labcairn.db.models import ConversationModelRegistrationRow

    conversation_id = _started(client, token, project_id, "minimax-flash")
    assert _sent(client, token, conversation_id, "minimax-flash").status_code == 200
    assert _sent(client, token, conversation_id, "second-model").status_code == 200
    rows = context.store.session.query(ConversationModelRegistrationRow).all()
    context.store.session.commit()
    assert sorted(row.model_id for row in rows) == ["minimax-flash", "second-model"]
    read = client.get(f"/conversations/{conversation_id}")
    assert read.status_code == 200
    assert read.json()["current_model_id"] == "second-model"
    assert read.json()["current_model_display_name"] == "Second model"


def test_a_refused_id_registers_nothing(
    client: TestClient, token: str, context: ApplicationContext, project_id: str
) -> None:
    from labcairn.db.models import ConversationModelRegistrationRow

    conversation_id = _started(client, token, project_id, "minimax-flash")
    before = context.store.session.query(ConversationModelRegistrationRow).count()
    context.store.session.commit()
    refused = _sent(client, token, conversation_id, "not-here")
    assert refused.status_code == 403
    assert refused.json()["reason"] == "registry_model_not_registered"
    assert context.store.session.query(ConversationModelRegistrationRow).count() == before
    context.store.session.commit()


def test_the_transport_is_built_from_the_resolved_model(
    registry: ModelRegistry, context: ApplicationContext, tmp_path: Path
) -> None:
    """The real transport names the provider model, not the authorisation's."""
    from labcairn.api.routes import _model_transport

    credential = tmp_path / "model-key.txt"
    credential.write_text("test-key-value", encoding="utf-8")
    chosen = registry.get("minimax-flash")
    assert chosen is not None
    chosen = replace(chosen, credential_env=None, credential_file=credential)
    transport = _model_transport(chosen, context)
    assert transport is not None
    assert transport.model_id == "MiniMax-M3.1-Flash"

"""The home workbench's backend reads, witnessed against a real chain.

**What is under test.** ``docs/design/home-workbench-2026-12-10.md`` section 6
lists what the service lacked for the home screen. This file watches the four
answers:

=================================  =======================================
the gap                            the witness
=================================  =======================================
project cards' facts               ``GET /projects/cards`` carries the
                                   derived title, the newest round and
                                   the round's opinion/undecided counts,
                                   and a recorded verdict moves the
                                   undecided count
opening a specific round           ``GET /review/round`` with a pair names
                                   that round rather than the newest, and
                                   one id without its partner is refused
the agent's configuration          ``GET /agent/configuration`` reports
                                   protocol, destination, model and
                                   credential presence without the path
the conversation surface           list / new / read / send, the send on
                                   the session token, the list carrying
                                   counts and no prose, and the deferred
                                   reply said plainly
=================================  =======================================

**The fixture is the chain's own.** The project, its two versions and its
comment are written the way the chain's own tests write them, and the comment
is *recorded*, the product's own read. The opinions the card counts are
therefore opinions the desk would read.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from feedback_chain_fixtures import MOMENT, PARAGRAPH, ChainEnv, a_comment, build_chain
from sqlalchemy import select
from store_support import StoreEnv, ensure_workspace
from store_support import env as _shared_env

from labcairn.api import create_app
from labcairn.api.events import UnwiredEventSource
from labcairn.db.models import FeedbackEventRow
from labcairn.papers.feedback import record_feedback

pytestmark = pytest.mark.integration

env = _shared_env

OWN_ORIGIN = "http://127.0.0.1:8000"
FOREIGN_ORIGIN = "https://evil.example"


# --------------------------------------------------------------------------- #
# the fixture
# --------------------------------------------------------------------------- #


@pytest.fixture
def chain(env: StoreEnv, tmp_path: Path) -> ChainEnv:
    """Two versions, one comment each, and the comments recorded by the product.

    **The newest version carries a comment too.** A card's counts are about
    the project's *newest* round, so the round the counts are read from has to
    hold an opinion; the second manuscript therefore carries one, and it is
    recorded rather than inserted.
    """
    built = build_chain(
        env.store(),
        tmp_path / "workspace",
        comments=(a_comment("201"),),
        second_comments=(a_comment("202"),),
    )
    for version_id in (built.version_id, built.second_version_id):
        record_feedback(
            built.context,
            project_id=built.project_id,
            version_id=version_id,
            now=MOMENT,
        )
    built.context.store.session.commit()
    return built


@pytest.fixture
def api(chain: ChainEnv) -> Iterator[tuple[TestClient, str]]:
    """The service over the chain's own task, with its session token."""
    app = create_app(chain.context, event_source=UnwiredEventSource())
    with TestClient(app) as wired:
        token = wired.get("/session").json()["token"]
        yield wired, token


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Origin": OWN_ORIGIN}


def _newest_feedback_id(chain: ChainEnv, version_id: str) -> str:
    return str(
        chain.context.store.session.scalar(
            select(FeedbackEventRow.feedback_id).where(FeedbackEventRow.version_id == version_id)
        )
    )


# --------------------------------------------------------------------------- #
# row 1: the project cards
# --------------------------------------------------------------------------- #


def test_project_cards_carry_title_round_and_counts(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """The card names the project, its newest round and that round's counts."""
    client, token = api
    response = client.get("/projects/cards", headers=_auth(token))
    assert response.status_code == 200, response.text
    cards = response.json()
    assert len(cards) == 1

    card = cards[0]
    assert card["kind"] == "paper"
    assert card["project_id"] == chain.project_id
    # The newest version was recorded second, so it is the project's round.
    assert card["latest_round"]["version_id"] == chain.second_version_id
    # The title is the manuscript's own first paragraph, not the author's
    # file name (the newest version's label is "manuscript-2.docx").
    assert card["title"] == PARAGRAPH
    assert card["title_source"] == "content_first_paragraph"
    # One comment was recorded against the newest version, and nobody has
    # decided it.
    assert card["opinion_count"] == 1
    assert card["undecided_count"] == 1
    assert card["latest_round_applied"] is False
    assert card["source_unreadable"] is False


def test_a_recorded_verdict_moves_the_undecided_count(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """A verdict on the newest round's opinion leaves it decided, not counted."""
    from labcairn.application.review import record_review_decision

    client, token = api
    feedback_id = _newest_feedback_id(chain, chain.second_version_id)
    record_review_decision(
        chain.context,
        project_id=chain.project_id,
        feedback_id=feedback_id,
        verdict="rejected",
        operator="reviewer",
        decided_at=MOMENT,
    )
    chain.context.store.session.commit()

    card = client.get("/projects/cards", headers=_auth(token)).json()[0]
    assert card["opinion_count"] == 1
    assert card["undecided_count"] == 0


def test_project_cards_list_a_project_with_no_round(tmp_path: Path, env: StoreEnv) -> None:
    """A project with no version is still a card, with no round and no counts."""
    from labcairn.application import ApplicationContext, create_task
    from labcairn.db.models import PaperProjectRow
    from labcairn.runtime.lifecycle import TaskGoal
    from labcairn.security.approval import ApprovalLedger
    from labcairn.security.policy import Permission, PermissionPolicy, Rule

    workspace_root = tmp_path / "no-round-workspace"
    (workspace_root / "materials").mkdir(parents=True)
    policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
    created = create_task(
        store=env.store(),
        policy=policy,
        workspace_root=workspace_root,
        title="A project without a round",
        goal=TaskGoal(
            objective="Serve a card with an address and no round.",
            success_criterion="A card, not a refusal.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    context = ApplicationContext(
        workspace=created.workspace,
        store=env.store(),
        policy=policy,
        ledger=ApprovalLedger(),
    )
    ensure_workspace(env.session, "ws-1")
    env.session.add(
        PaperProjectRow(
            project_id="proj-empty",
            workspace_id="ws-1",
            subject_pseudonym="subject-1",
            consent_ref=None,
            created_at=MOMENT,
        )
    )
    env.session.commit()

    app = create_app(context, event_source=UnwiredEventSource())
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        cards = client.get("/projects/cards", headers=_auth(token)).json()

    assert [card["project_id"] for card in cards] == ["proj-empty"]
    assert cards[0]["latest_round"] is None
    assert cards[0]["title"] is None
    assert cards[0]["title_source"] == "none"
    assert cards[0]["opinion_count"] == 0
    assert cards[0]["undecided_count"] == 0
    assert cards[0]["latest_round_applied"] is False
    assert cards[0]["source_unreadable"] is False


def test_project_cards_separate_unapplied_no_opinion_and_unreadable_rounds(
    env: StoreEnv, tmp_path: Path
) -> None:
    """A clean zero-opinion round is not *applied*, and a broken source is unreadable.

    The card carries the round's own apply state and whether its material
    could be read, so the home can tell a fresh clean import from a round
    whose opinions were all handled and from a file whose container was
    unreadable.
    """
    from datetime import timedelta

    from labcairn.application.material_ingestion import ingest_material
    from labcairn.application.sources import list_sources
    from labcairn.db.models import (
        PaperProjectRow,
        PaperVersionRow,
        SourceRow,
        VersionEdgeRow,
    )

    built = build_chain(env.store(), tmp_path / "workspace")
    built.context.store.session.commit()
    materials = tmp_path / "workspace" / "materials"
    (materials / "not_a_docx_v2.docx").write_bytes(b"this is not a zip file at all")
    ingest_material(built.context, now=MOMENT)
    sources = {
        view.source.relative_path.rsplit("/", 1)[-1]: view.source
        for view in list_sources(built.context)
    }
    broken = sources["not_a_docx_v2.docx"]
    session = built.context.store.session
    session.add(
        PaperProjectRow(
            project_id="proj-broken",
            workspace_id="ws-1",
            subject_pseudonym="subject-broken",
            consent_ref=None,
            created_at=MOMENT,
        )
    )
    session.add(
        PaperVersionRow(
            version_id="ver-broken",
            project_id="proj-broken",
            source_id=broken.source_id,
            source_content_sha256=broken.content_sha256,
            version_label_raw="not_a_docx_v2.docx",
            stage_candidate="draft",
            status="resolved",
            created_at=MOMENT,
        )
    )
    session.commit()

    app = create_app(built.context, event_source=UnwiredEventSource())
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        cards = {
            card["project_id"]: card
            for card in client.get("/projects/cards", headers=_auth(token)).json()
        }
    clean = cards[built.project_id]
    assert clean["opinion_count"] == 0
    assert clean["undecided_count"] == 0
    assert clean["latest_round_applied"] is False
    assert clean["source_unreadable"] is False
    assert cards["proj-broken"]["source_unreadable"] is True
    assert cards["proj-broken"]["latest_round_applied"] is False

    second_version = session.get(PaperVersionRow, built.second_version_id)
    assert second_version is not None
    session.add(
        PaperVersionRow(
            version_id="ver-output",
            project_id=built.project_id,
            source_id=built.second_source_id,
            source_content_sha256=second_version.source_content_sha256,
            version_label_raw="manuscript-output.docx",
            stage_candidate="draft",
            status="resolved",
            created_at=MOMENT - timedelta(hours=1),
        )
    )
    session.add(
        VersionEdgeRow(
            edge_id="edge-apply",
            project_id=built.project_id,
            parent_version_id=built.second_version_id,
            child_version_id="ver-output",
            source="human",
            confidence=1.0,
            evidence_spans=[{"kind": "revision", "text": "revised"}],
            accepted_by="Dr. Chen",
            accepted_at=MOMENT,
            edge_version=1,
            superseded_by=None,
            created_at=MOMENT,
        )
    )
    session.commit()
    with TestClient(create_app(built.context, event_source=UnwiredEventSource())) as client:
        token = client.get("/session").json()["token"]
        cards = {
            card["project_id"]: card
            for card in client.get("/projects/cards", headers=_auth(token)).json()
        }
    assert cards[built.project_id]["latest_round_applied"] is True

    source_row = session.scalar(select(SourceRow).where(SourceRow.source_id == broken.source_id))
    assert source_row is not None
    source_row.readability = "readable"
    source_row.readability_disclosure = None
    session.commit()
    with TestClient(create_app(built.context, event_source=UnwiredEventSource())) as client:
        token = client.get("/session").json()["token"]
        cards = {
            card["project_id"]: card
            for card in client.get("/projects/cards", headers=_auth(token)).json()
        }
    assert cards["proj-broken"]["source_unreadable"] is True


# --------------------------------------------------------------------------- #
# row 2: opening a specific round
# --------------------------------------------------------------------------- #


def test_review_round_with_a_pair_opens_that_round(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """The pair names the older round; without it the newest is unchanged."""
    client, token = api

    newest = client.get("/review/round", headers=_auth(token)).json()
    assert newest["version_id"] == chain.second_version_id

    older = client.get(
        "/review/round",
        params={"project_id": chain.project_id, "version_id": chain.version_id},
        headers=_auth(token),
    )
    assert older.status_code == 200, older.text
    assert older.json()["version_id"] == chain.version_id
    assert older.json()["source_root_id"] == newest["source_root_id"]


def test_review_round_refuses_half_a_pair(api: tuple[TestClient, str]) -> None:
    """One id without the other names no round, and says so."""
    client, token = api
    response = client.get("/review/round", params={"project_id": "proj-1"}, headers=_auth(token))
    assert response.status_code == 403
    assert response.json()["reason"] == "arguments_invalid"


def test_review_round_refuses_a_pair_the_store_does_not_hold(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """A version of no project is the same answer as a denied one."""
    client, token = api
    response = client.get(
        "/review/round",
        params={"project_id": chain.project_id, "version_id": "no-such-version"},
        headers=_auth(token),
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "source_not_found"


# --------------------------------------------------------------------------- #
# row 3: the agent's configuration
# --------------------------------------------------------------------------- #


def _write_providers(root: Path, *, credential_file: Path) -> None:
    (root / "providers.json").write_text(
        json.dumps(
            {
                "providers": {
                    "local": {
                        "protocol": "openai_compatible",
                        "model": "reader-model",
                        "base_url": "https://models.example.test/v1",
                        "credential_file": str(credential_file),
                    }
                }
            }
        ),
        encoding="utf-8",
    )


def test_agent_configuration_reports_the_entry_without_the_path(
    api: tuple[TestClient, str], chain: ChainEnv, tmp_path: Path
) -> None:
    """The status names the protocol, destination and model, and hides the path."""
    from labcairn.providers.authorisation import PROVIDERS_FILE_NAME

    client, token = api
    credential = tmp_path / "credential.txt"
    credential.write_text("not-a-real-key", encoding="utf-8")
    root = chain.context.workspace.selected_root
    _write_providers(root, credential_file=credential)

    response = client.get("/agent/configuration", headers=_auth(token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {
        "configured": True,
        "provider": "local",
        "protocol": "openai_compatible",
        "model": "reader-model",
        "destination": "https://models.example.test/v1",
        "credential_present": True,
        "credential_source": "file",
    }
    # Neither the key nor the file the operator pointed at reaches the page.
    assert "not-a-real-key" not in response.text
    assert str(credential) not in response.text
    assert PROVIDERS_FILE_NAME not in response.text


def test_agent_configuration_without_a_file_is_explicitly_unconfigured(
    api: tuple[TestClient, str],
) -> None:
    """No providers file is an answer, not a 404."""
    client, token = api
    body = client.get("/agent/configuration", headers=_auth(token)).json()
    assert body["configured"] is False
    assert body["provider"] is None


# --------------------------------------------------------------------------- #
# row 4: the conversation surface
# --------------------------------------------------------------------------- #


def test_conversation_round_trip_keeps_the_turn_and_defers_the_reply(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """New, list, read and send; the reply is deferred and said to be."""
    client, token = api

    started = client.post(
        "/conversations",
        json={"project_id": chain.project_id},
        headers=_auth(token),
    )
    assert started.status_code == 201, started.text
    conversation_id = started.json()["conversation_id"]

    listed = client.get("/conversations", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["conversation_id"] == conversation_id
    assert listed[0]["message_count"] == 0
    # The list is addresses, counts and timestamps: no turn field at all.
    assert "text" not in listed[0] and "messages" not in listed[0]

    prose = "Which comments are still undecided?"
    sent = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"text": prose},
        headers=_auth(token),
    )
    assert sent.status_code == 200, sent.text
    body = sent.json()
    assert body["reply_deferred"] is True
    assert body["agent_reply"] is None
    assert body["reader_message"]["role"] == "reader"
    assert body["reader_message"]["text"] == prose

    read = client.get(f"/conversations/{conversation_id}", headers=_auth(token)).json()
    assert [message["text"] for message in read["messages"]] == [prose]

    listed = client.get("/conversations", headers=_auth(token)).json()
    assert listed[0]["message_count"] == 1
    assert prose not in json.dumps(listed)


def test_conversation_writes_require_the_session_token(
    api: tuple[TestClient, str], chain: ChainEnv
) -> None:
    """Starting and sending are writes, so the token guard covers them."""
    client, _token = api
    unauthenticated = {"Origin": OWN_ORIGIN}
    started = client.post(
        "/conversations",
        json={"project_id": chain.project_id},
        headers=unauthenticated,
    )
    assert started.status_code == 401

    # A foreign origin is refused before the token is even considered.
    foreign = client.post(
        "/conversations",
        json={"project_id": chain.project_id},
        headers={"Authorization": "Bearer anything", "Origin": FOREIGN_ORIGIN},
    )
    assert foreign.status_code == 403


def test_a_conversation_about_an_unknown_project_is_refused(
    api: tuple[TestClient, str],
) -> None:
    """A thread is bound to a project the store holds, or it is refused."""
    client, token = api
    response = client.post(
        "/conversations",
        json={"project_id": "no-such-project"},
        headers=_auth(token),
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_project_not_found"


def test_sending_to_an_unknown_conversation_is_refused(
    api: tuple[TestClient, str],
) -> None:
    """A turn needs a thread; a thread nobody opened is refused."""
    client, token = api
    response = client.post(
        "/conversations/no-such-conversation/messages",
        json={"text": "hello"},
        headers=_auth(token),
    )
    assert response.status_code == 403

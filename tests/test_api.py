"""The local API: the three guards, the event stream, and the typed contract.

What is asserted here, and why each assertion is written the way it is
-----------------------------------------------------------------------

**The guards are properties of the wire, not of a function.** An origin
header, a bearer token and a status code exist only on the wire, so every
guard test drives the service over HTTP. A test that called the guard
function directly would be testing the function, not the service.

**A test that only exercises the happy path observes nothing.** Every guard
is therefore asserted twice: once showing that the guarded request is
refused, and once showing that the *same* request is served when the thing
that triggered the refusal is removed. Without the second half, a guard that
refused everything would pass every test in the file.

**A parameter that is accepted and ignored is a parameter that lies.** The
origin allow-list, the bind address and the port are each exercised with a
value that is *not* the default, and each test shows that the value changed
what happened.

**The typed contract is checked, not asserted.** The checked-in TypeScript is
compared with the document the Python models produce now, so a model that
changes without the TypeScript being regenerated is a failing test.

**This package does not reach the store.** The application layer is the only
way to the store — ``tests/test_application_layer.py`` says so — and this
file asserts it for the API package too, so a future route that reached past
the layer would fail here as well as there.
"""

from __future__ import annotations

import ast
import hashlib
import hmac
import json
import logging
import os
import secrets
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from feedback_chain_fixtures import PARAGRAPH, ChainEnv, a_comment, build_chain
from sqlalchemy import Connection, Engine, select, text
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from store_support import StoreEnv, make_receipt
from store_support import env as _shared_env

# The role loop's own scaffolding: its chain, contracts, confirmed rule and
# its authorisation fixture are the ones the loop's entry witnesses use, so
# the service's wiring is measured against a run the product writes rather
# than a second, test-only assembly. Imported by name because pytest binds a
# fixture from the module namespace it is found in.
from test_role_run_entry import _ask as _role_run_ask
from test_role_run_entry import _auth as _role_run_auth
from test_role_run_entry import _body as _role_run_body
from test_role_run_entry import loop as _role_run_loop_fixture
from test_role_run_entry import wired as _role_run_wired_fixture

from labcairn.api import (
    BindRefusedError,
    GuardRefusal,
    contract_app,
    create_app,
    ensure_loopback,
)
from labcairn.api import session as session_module
from labcairn.api.app import refusal_response
from labcairn.api.events import UnwiredEventSource
from labcairn.api.session import SessionToken, read_bearer
from labcairn.api.typescript import render_types
from labcairn.application import (
    ApplicationContext,
    ApplicationRefusedError,
    ClaimExtractionBackend,
    ClaimRequest,
    ExtractClaimRequest,
    RuleDraft,
    attest_claim,
    claim_extraction_use,
    create_task,
    ingest_material,
    list_source_addresses,
    list_sources,
    read_guidance_rule,
    read_task_state,
    record_claim,
    record_model_proposal,
    write_guidance_counterexample,
    write_guidance_rule_version,
)
from labcairn.application.approvals import (
    ApprovalRequest,
    grant_approval,
    request_approval,
)
from labcairn.application.model_request import ModelInvocation
from labcairn.application.refusal import ApplicationRefusal
from labcairn.core.ids import TaskId, new_id
from labcairn.db import create_db_engine
from labcairn.db.models import (
    EditActionRow,
    ResponseLinkRow,
    TaskRow,
    VersionEdgeRow,
)
from labcairn.db.repository import events_after
from labcairn.guidance.models import GuidanceRule
from labcairn.papers.feedback import record_feedback, set_issue_key
from labcairn.providers.capabilities import (
    ALL_CAPABILITIES,
    Capability,
    CapabilityOutcome,
    ProviderCapabilities,
)
from labcairn.reports.receipt import ArtifactKind, ArtifactProducerKind, ArtifactReceipt
from labcairn.runtime.event import EventStreamPage, EventStreamRequest, EventType
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.permissions import Grant
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

# pytest resolves a fixture by the parameter name in a test's signature, so the
# shared `env` fixture must be bound under that name here.
env = _shared_env

# The role loop's two fixtures, bound so pytest can find them here: the
# module-level name is the fixture's name, and ``role_wired`` takes ``loop``
# as a parameter, which pytest resolves in *this* module's namespace.
#
# **``role_wired`` is not called ``wired`` on purpose.** Many tests in this
# file open a client with ``with TestClient(app) as wired:``, and the
# refusal-enumeration gate reads the names a test's body uses to decide
# whether it reaches the CLI. A module-level binding called ``wired`` made
# every one of those tests a candidate witness of the CLI's refusals, which
# left one refusal with two candidates and no witness.
loop = _role_run_loop_fixture
role_wired = _role_run_wired_fixture

#: The origin the service answers to by default.
OWN_ORIGIN = "http://127.0.0.1:8000"

#: An origin that is not the service's own. A page on another site sends
#: exactly this.
FOREIGN_ORIGIN = "https://evil.example"

#: A moment far enough ahead that an approval asked for now has not lapsed.
_FUTURE = datetime(2027, 1, 1, tzinfo=UTC)

#: The one moment the mentor line's tests write. **No wall clock**, for the
#: project's reason.
_MOMENT = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)

#: The material the ledger's tests record claims against.
_CSV_TEXT = "group,mean\ncontrol,4.253\ntreated,5.101\n"


# --------------------------------------------------------------------------- #
# the environment
# --------------------------------------------------------------------------- #


def _allow_all() -> PermissionPolicy:
    """A policy that allows everything, so a test can vary one thing at a time."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _deny_all() -> PermissionPolicy:
    """A policy that denies everything."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.DENY, pattern="**")])


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    """A workspace with a source directory in it."""
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


def _make_context(
    env: StoreEnv,
    workspace_root: Path,
    policy: PermissionPolicy | None = None,
) -> ApplicationContext:
    """A context for a task that exists, under the policy the test wants."""
    store = env.store()
    created = create_task(
        store=store,
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="API test task",
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=policy if policy is not None else _allow_all(),
        ledger=ApprovalLedger(),
    )


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    """A context for a task that exists."""
    return _make_context(env, workspace_root)


@pytest.fixture
def client(context: ApplicationContext) -> Iterator[TestClient]:
    """A client for the service, with the event stream wired to the store."""
    app = create_app(context, event_source=_StoreEventSource())
    with TestClient(app) as wired:
        yield wired


@pytest.fixture
def token(client: TestClient) -> str:
    """The service's session token, read the way a client reads it."""
    response = client.get("/session")
    assert response.status_code == 200
    return str(response.json()["token"])


def _authorization(value: str) -> dict[str, str]:
    """The header a client presents the token in."""
    return {"Authorization": f"Bearer {value}"}


def _approval_body() -> dict[str, Any]:
    """A request for consent, as the API accepts it.

    The resource is a key *inside* the task's output area: a key that names
    the root it sits in is refused, because a directory that is a root reduces
    to the root.
    """
    return {
        "capability": "fs.read",
        "arguments": {},
        "root_id": "output",
        "resource_key": "report.md",
        "expires_at": _FUTURE.isoformat(),
    }


class _StoreEventSource:
    """The event source the service's host would give it.

    It reads the store's event log, which is what the port is for. It lives
    in this file because the API package may not reach the store: the
    application layer is the only way to the store, and the layer's frozen
    operation list has no event read for the port to sit on yet.

    **It holds no session.** The caller hands it the session to read on, so
    two requests that read the stream never share one.
    """

    def page(self, session: Session, request: EventStreamRequest) -> EventStreamPage:
        """The events after the request's cursor, and the cursor to resume from."""
        events = events_after(
            session, request.task_id, after_seq=request.after_seq, limit=request.limit
        )
        return EventStreamPage(
            task_id=request.task_id,
            events=events,
            next_after_seq=events[-1].seq if events else request.after_seq,
            caught_up=len(events) < request.limit,
        )


# --------------------------------------------------------------------------- #
# guard one: the bind address
# --------------------------------------------------------------------------- #


def test_the_service_refuses_to_start_on_a_non_loopback_address(
    context: ApplicationContext,
) -> None:
    """A service that listens on a routable address is a service on the network.

    Each address here is refused, and the refusal is a refusal to *start*:
    there is no service to warn with, because there is no service.
    """
    for host in ("0.0.0.0", "192.168.1.10", "::", "10.0.0.1", "example.test", "localhost", ""):
        with pytest.raises(BindRefusedError):
            create_app(context, host=host)


def test_the_service_binds_the_loopback_addresses(context: ApplicationContext) -> None:
    """The addresses it will bind, and they are the platform's idea of loopback.

    ``::1`` is not the default, so this shows the address is read rather than
    hardcoded: a service that ignored the argument and always bound
    ``127.0.0.1`` would fail the second half of this.
    """
    for host in ("127.0.0.1", "::1"):
        app = create_app(context, host=host)
        assert app.state.host == host
        assert app.state.origins.allowed == frozenset({f"http://{host}:8000"})


def test_the_bind_check_is_not_hardcoded_to_one_address() -> None:
    """The check asks the platform, so a non-loopback address is refused.

    Asserted against the function rather than through the factory, because
    the factory's refusal is already covered; what is being pinned here is
    that the verdict comes from the address and not from a list in this
    repository.
    """
    assert ensure_loopback("127.0.0.1") == "127.0.0.1"
    assert ensure_loopback("::1") == "::1"
    for host in ("0.0.0.0", "8.8.8.8", "fe80::1"):
        with pytest.raises(BindRefusedError):
            ensure_loopback(host)


def test_the_port_is_part_of_the_service_s_own_origin(context: ApplicationContext) -> None:
    """A different port is a different origin, and the guard knows it.

    The port used here is not the default, so the test shows the port is
    read rather than assumed: a service that compared only the host would
    accept the second request below, and this test would fail.
    """
    app = create_app(context, port=8765)
    with TestClient(app) as wired:
        assert wired.get("/task", headers={"Origin": "http://127.0.0.1:8765"}).status_code == 200
        assert wired.get("/task", headers={"Origin": OWN_ORIGIN}).status_code == 403


# --------------------------------------------------------------------------- #
# guard two: the origin
# --------------------------------------------------------------------------- #


def test_a_foreign_origin_is_refused_with_and_without_a_token(
    client: TestClient, token: str
) -> None:
    """The real defence, in both of the forms it can be attempted in.

    The token makes no difference: a token is not a pass to a page on
    another site. The third assertion is the one that gives the first two
    their meaning — the same request without the foreign origin is served, so
    what refused it was the origin and not something incidental.
    """
    for headers in (
        {"Origin": FOREIGN_ORIGIN},
        {"Origin": FOREIGN_ORIGIN, **_authorization(token)},
    ):
        response = client.get("/task", headers=headers)
        assert response.status_code == 403
        assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value
    assert client.get("/task").status_code == 200


def test_the_origin_check_covers_every_route(client: TestClient) -> None:
    """Every request is checked, whatever it asks for.

    A guard on the mutating routes only would leave the reads open, and a
    read is a read of the user's research: the task, the material, the
    artefacts and the event log are all the user's work.
    """
    for path in (
        "/health",
        "/session",
        "/task",
        "/tasks",
        "/projects",
        "/plan",
        "/steps",
        "/sources",
        "/artifacts",
        "/events",
        "/trajectory",
        "/trajectory/graph",
        "/trajectory/issue-keys",
        "/guidance/rules",
        "/records",
    ):
        response = client.get(path, headers={"Origin": FOREIGN_ORIGIN})
        assert response.status_code == 403, f"{path} was served to a foreign origin"
        assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_a_mutation_from_a_foreign_origin_is_refused_before_the_session_is_read(
    client: TestClient,
) -> None:
    """The origin is checked first, and the token does not get past it.

    The order matters: a service that read the session first and the origin
    second would leak the difference between "no token" and "wrong origin"
    to a page on another site, and would be one refactor away from serving
    the wrong one.
    """
    response = client.post("/approvals", json=_approval_body(), headers={"Origin": FOREIGN_ORIGIN})
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_an_added_origin_changes_what_is_refused(context: ApplicationContext) -> None:
    """The allow-list is honoured, and it is empty unless somebody fills it.

    Two services, one with the development origin named and one without, and
    the same request to both. A setting that was accepted and ignored would
    refuse the request in both, and this test would fail.
    """
    development = "http://localhost:5173"
    without = create_app(context)
    with TestClient(without) as plain:
        assert plain.get("/task", headers={"Origin": development}).status_code == 403
    with_extra = create_app(context, extra_origins=[development])
    with TestClient(with_extra) as wired:
        assert wired.get("/task", headers={"Origin": development}).status_code == 200
        assert wired.get("/task", headers={"Origin": FOREIGN_ORIGIN}).status_code == 403


# --------------------------------------------------------------------------- #
# guard three: the session
# --------------------------------------------------------------------------- #


def test_a_mutation_from_the_right_origin_without_the_token_is_refused(
    client: TestClient,
) -> None:
    """The right origin is not consent to act.

    The last assertion is the one that gives the first its meaning: a read
    from the same client with no token is served, so what refused the
    mutation was the missing session and not the origin.
    """
    response = client.post("/approvals", json=_approval_body(), headers={"Origin": OWN_ORIGIN})
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value
    assert client.get("/task", headers={"Origin": OWN_ORIGIN}).status_code == 200


def test_a_mutation_with_the_token_is_applied(client: TestClient, token: str) -> None:
    """The token does not merely unlock the route: the work happens.

    The approval is fetched back afterwards, because a 201 that recorded
    nothing would satisfy a test that only looked at the status code.
    """
    response = client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 201
    state = client.get("/task").json()
    assert len(state["approvals"]) == 1
    assert state["approvals"][0]["state"] == "pending"


def test_a_mutation_with_the_wrong_token_is_refused(client: TestClient, token: str) -> None:
    """The token's *identity* is checked, and not only its presence.

    The origin guard trusts a header that only a browser sets honestly, and
    **a local process is not a browser**: it can send the service's own
    origin freely. So the token is the only barrier between a local process
    and the store's mutations, and what makes it a barrier is that it is
    *this service's* token. A check that only asked whether a token was
    present would let any local process through, and the acceptance clause
    — *"a local authenticated session/token even if launched on loopback"* --
    would be prose.

    The right token is sent afterwards, because a guard that refused every
    mutation would pass this test too.
    """
    refused = client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, "Authorization": "Bearer not-this-service's-token"},
    )
    assert refused.status_code == 401
    assert refused.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value

    accepted = client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert accepted.status_code == 201


def test_the_token_is_read_only_from_the_authorization_header(
    client: TestClient, token: str
) -> None:
    """One header, and one place to look for the token.

    :meth:`SessionGuard.read` says it is *"the only reading of the
    ``Authorization`` header in the service, so there is one place to look
    when asking where a token could come from"*. That is a claim about
    **which headers are read**, and it is watched here rather than asserted:
    a token offered under any other name is not a token at all.

    The scheme is the other half of the same claim: a scheme the service
    does not use is a token the service did not issue.

    The request is made over the wire as well as read directly, because the
    claim is about the service and not about a function.
    """
    from labcairn.api.guards import SessionGuard

    assert SessionGuard.read({"authorization": f"Bearer {token}"}) == token
    for name in ("token", "x-token", "x-auth-token", "session-token", "x-api-key", "cookie"):
        assert SessionGuard.read({name: f"Bearer {token}"}) is None, (
            f"the token was read from the {name!r} header"
        )

    assert read_bearer("Bearer abc") == "abc"
    assert read_bearer("bearer abc") == "abc"
    assert read_bearer("Basic abc") is None
    assert read_bearer("Bearer   ") is None
    assert read_bearer(None) is None

    offered_elsewhere = client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, "X-Token": token},
    )
    assert offered_elsewhere.status_code == 401
    assert offered_elsewhere.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_a_read_needs_no_token(client: TestClient) -> None:
    """A read is served without a session.

    Stated rather than assumed, because it is the other half of the rule:
    the token is required on the requests that change something, and only on
    those.
    """
    assert client.get("/task").status_code == 200
    assert client.get("/task", headers={"Origin": OWN_ORIGIN}).status_code == 200


def test_the_token_is_never_accepted_from_a_url(client: TestClient, token: str) -> None:
    """A URL is pasted; a header is not.

    The token in the query string is the real token, presented correctly and
    in the wrong place, and it is refused. A service that read it from
    anywhere but the header would serve this request, and this test would
    fail.
    """
    response = client.post(
        f"/approvals?token={token}",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_the_token_is_written_to_a_file_the_client_can_point_at(
    context: ApplicationContext,
) -> None:
    """The token is in a file, and the file holds the token that is in use.

    The file is the service's own, under the workspace the user selected, and
    it is not in the task's output area: an artefact is something a report
    may cite, and a secret is not a finding.
    """
    app = create_app(context)
    written = Path(app.state.session.path)
    assert written.is_file()
    assert written.read_text(encoding="utf-8") == app.state.session.value
    assert written.parent.name == ".labcairn"
    assert "output" not in written.relative_to(context.workspace.selected_root).parts


def test_each_service_gets_its_own_token(context: ApplicationContext) -> None:
    """A new service is a new session.

    Two services over one context, and the tokens differ: a token that were
    the same would make the session worthless.
    """
    first = create_app(context)
    second = create_app(context)
    assert first.state.session.value != second.state.session.value


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_the_session_directory_can_still_be_entered(context: ApplicationContext) -> None:
    """The session directory carries a *directory's* mode, not a file's.

    On POSIX a directory is traversed with the **execute** bit, and a
    directory without one cannot be entered — not even by its owner. The
    session directory was given the token file's ``0o600``, which has no
    execute bit, so the **first** token could be written into it and the
    **second** raised ``PermissionError``: the directory could no longer be
    entered. Windows does not see it — there ``chmod`` only toggles the
    read-only attribute and every directory stays traversable — so this is
    asserted where the bits exist.

    The narrowest mode a directory can carry and still be usable is ``0o700``:
    the owner may enter it, and nobody else may.
    """
    app = create_app(context)
    directory = Path(app.state.session.path).parent

    assert directory.stat().st_mode & 0o700 == 0o700
    # The behaviour, not just the bits: a directory that cannot be entered
    # cannot hold a second token either.
    (directory / "probe").write_text("written", encoding="utf-8")


# --------------------------------------------------------------------------- #
# the browser's fetch metadata
# --------------------------------------------------------------------------- #


#: A request that another site's page made, as a subresource load. It carries
#: no ``Origin``, which is what the origin check permits by omission.
_CROSS_SITE_SUBRESOURCE = {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "no-cors"}

#: The same request, made by a link the user clicked.
_CROSS_SITE_NAVIGATION = {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"}


def test_a_cross_site_subresource_with_no_origin_is_refused(client: TestClient) -> None:
    """The subresource load is the request the origin check waves through.

    A page on another site embeds this service with an ``<img>``, a
    ``<script>`` or an ``<embed>``, and the browser puts no ``Origin`` on
    any of them — so there is nothing for the origin check to judge. The
    browser's own metadata says where it came from, and the rule refuses it.

    Checked on the token endpoint as well as on a read: the subresource load
    of ``/session`` is the one that would hand a page the token.
    """
    for path in ("/session", "/task"):
        response = client.get(path, headers=_CROSS_SITE_SUBRESOURCE)
        assert response.status_code == 403, f"{path} was served to a cross-site subresource"
        assert response.json()["reason"] == "cross_site_refused"


def test_a_cross_site_navigation_is_served(tmp_path: Path, context: ApplicationContext) -> None:
    """A link the user clicked still opens the workbench.

    A navigation is a thing the *user* did; a subresource load is something a
    page did to the user. The rule permits the first, and this is what
    ``Sec-Fetch-Mode: navigate`` buys — the workbench page and the API's own
    reads are both served.
    """
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>workbench</title>", encoding="utf-8")
    with TestClient(create_app(context, static_dir=dist)) as wired:
        for path in ("/", "/task", "/health"):
            response = wired.get(path, headers=_CROSS_SITE_NAVIGATION)
            assert response.status_code == 200, f"{path} refused a navigation the user made"


def test_an_allow_listed_origin_is_judged_by_the_origin_check_alone(
    context: ApplicationContext,
) -> None:
    """The development web server keeps working, cross-site metadata and all.

    ``http://localhost:5173`` is **cross-site** to ``http://127.0.0.1:8000`` —
    an address is its own site — so the request carries ``cross-site`` even
    though the origin is the one the operator allow-listed. The rule does not
    touch a request that carries an origin, and this is what says so: the
    fetch metadata is sent, and the request is still served.
    """
    development = "http://localhost:5173"
    with TestClient(create_app(context, extra_origins=[development])) as wired:
        response = wired.get(
            "/task",
            headers={"Origin": development, **_CROSS_SITE_SUBRESOURCE},
        )
        assert response.status_code == 200


def test_a_request_with_no_fetch_metadata_is_judged_by_the_origin_check_alone(
    client: TestClient,
) -> None:
    """A client that says nothing about where it is is judged by the origin.

    That is every client that is not a browser, and it is also the request
    the rule must not touch. The second assertion is the one that gives the
    first its meaning: the origin check is still in force, and a foreign
    origin is still refused.
    """
    assert client.get("/task").status_code == 200
    assert client.get("/task", headers={"Origin": FOREIGN_ORIGIN}).status_code == 403
    assert client.get("/task", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert client.get("/task", headers={"Sec-Fetch-Site": "none"}).status_code == 200


# --------------------------------------------------------------------------- #
# what the artefact route serves
# --------------------------------------------------------------------------- #


def _media_type(headers: Mapping[str, str]) -> str:
    """The media type in a response's headers, without the parameters.

    ``text/markdown; charset=utf-8`` is the same media type as
    ``text/markdown``, and a test that compared the whole header would be
    asserting the charset as well.
    """
    return headers["content-type"].split(";")[0].strip().lower()


def _put_artifact(
    context: ApplicationContext, *, name: str, body: bytes, media_type: str | None
) -> str:
    """An artefact in the store, with its bytes on disk and its receipt.

    The receipt is written the way the store holds one, and the file is put
    where the receipt says it is, so the layer's own read finds both.
    """
    relative = f"output/{context.task_id}/{name}"
    path = context.workspace.selected_root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    receipt = ArtifactReceipt(
        receipt_id=f"artifact-{new_id()}",
        task_id=str(context.task_id),
        kind=ArtifactKind.REPORT,
        relative_path=relative,
        content_sha256=hashlib.sha256(body).hexdigest(),
        size_bytes=len(body),
        produced_by=ArtifactProducerKind.STAGE,
        producer_id="draft",
        media_type=media_type,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    with context.store.unit(context.task_id) as work:
        work.put_artifact(receipt, run_id=None)
    return receipt.receipt_id


def test_the_artefact_route_serves_a_sandboxed_response(
    context: ApplicationContext, client: TestClient
) -> None:
    """An artefact is a document, and a document must not run in our origin.

    ``Content-Security-Policy: sandbox`` puts the document in an opaque
    origin: it cannot read this service's origin, cannot script it, and
    cannot reach the token. Without it, a page on another site could frame
    an HTML or SVG artefact, and the framed document — running in *our*
    origin, where every guard passes — could fetch ``/session`` and hand
    the token back.

    The bytes are unchanged, so the report's own HTML form renders as it
    did; a frame cannot be rendered in this suite, so the checkable form of
    the property is the header.
    """
    body = b"<html><body>report</body></html>"
    receipt_id = _put_artifact(context, name="sandboxed.html", body=body, media_type="text/html")
    response = client.get(f"/artifacts/{receipt_id}/content")
    assert response.status_code == 200
    assert response.headers["content-security-policy"] == "sandbox"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.content == body


def test_the_artefact_content_type_is_the_receipt_s_own(
    context: ApplicationContext, client: TestClient
) -> None:
    """The content type is declared, not guessed from the file's name.

    A route that guessed would call an artefact called ``.html`` a document,
    and a document loaded in a frame runs in this service's origin. The
    names here end in ``.html`` and the receipts say otherwise, and the
    receipt is what the response carries — the receipt's own contract says
    the media type is "not inferred from the extension".

    The second case is the one that matters for a receipt that declares
    nothing: the fallback is an opaque type, not a guess.
    """
    declared = _put_artifact(
        context, name="declared.html", body=b"# Report\n", media_type="text/markdown"
    )
    response = client.get(f"/artifacts/{declared}/content")
    assert _media_type(response.headers) == "text/markdown"

    undeclared = _put_artifact(context, name="undeclared.html", body=b"# Report\n", media_type=None)
    fallback = client.get(f"/artifacts/{undeclared}/content")
    assert _media_type(fallback.headers) == "application/octet-stream"


def test_the_session_response_is_not_sniffable(client: TestClient) -> None:
    """The browser must not decide that the token is something else.

    The session response is ``application/json`` already, and
    ``nosniff`` says the browser must not decide otherwise — which is the
    difference between a media type that is right and a media type that is
    merely declared.
    """
    response = client.get("/session")
    assert response.headers["x-content-type-options"] == "nosniff"


# --------------------------------------------------------------------------- #
# the two absences the session endpoint depends on
# --------------------------------------------------------------------------- #


#: The media types a browser will run as a classic script. The list is the
#: HTML standard's JavaScript MIME types, and it is spelled out here rather
#: than imported because the point of the test is what the browser does with
#: a type, not what a library calls one.
_JAVASCRIPT_MEDIA_TYPES = frozenset(
    {
        "application/ecmascript",
        "application/javascript",
        "application/x-ecmascript",
        "application/x-javascript",
        "text/ecmascript",
        "text/javascript",
        "text/javascript1.0",
        "text/javascript1.1",
        "text/javascript1.2",
        "text/javascript1.3",
        "text/javascript1.4",
        "text/javascript1.5",
        "text/jscript",
        "text/livescript",
        "text/x-ecmascript",
        "text/x-javascript",
    }
)


def test_no_response_carries_an_access_control_allow_origin(client: TestClient) -> None:
    """The browser's cross-origin read rule is what stands between a page and the token.

    A response with no ``Access-Control-Allow-Origin`` is one a browser will
    not let another origin's script read, and that absence is the *whole*
    defence of the session endpoint against a page on another site. The
    origin guard refuses a request that **carries** a foreign origin, which
    stops a page that would ask; this stops a page that loads the response
    as a subresource and reads what it can.

    An absence is not a property until something watches it. One line of
    ``app.add_middleware(CORSMiddleware, allow_origins=["*"])`` — which is
    exactly what somebody would add to make the development server work —
    would let every page on the internet read this service's session token,
    and nothing else in this suite would notice.

    The token endpoint, a read and a refusal are all checked, because the
    property is about the service and not about one route.

    The requests carry an ``Origin``, and that is load-bearing rather than
    incidental: a CORS middleware only answers a request that has an origin
    to answer about, so a check made without one would see no header
    whether the middleware was installed or not. The service's own origin is
    used for the two that are served, because that is the request a
    permissive middleware would answer with ``Access-Control-Allow-Origin:
    *``.
    """
    for response in (
        client.get("/session", headers={"Origin": OWN_ORIGIN}),
        client.get("/task", headers={"Origin": OWN_ORIGIN}),
        client.get("/task", headers={"Origin": FOREIGN_ORIGIN}),
    ):
        assert "access-control-allow-origin" not in response.headers
        assert "access-control-allow-credentials" not in response.headers


def test_the_session_response_is_not_a_javascript_type(client: TestClient) -> None:
    """A classic script load is not a CORS-restricted fetch, so the MIME type is what stops it.

    ``<script src=".../session">`` is not a CORS request: the browser
    fetches it and, if the media type is a JavaScript type, runs it in the
    page that asked for it. The session response is ``application/json``,
    which the browser refuses to execute, and that refusal is the second of
    the two things the session endpoint's safety rests on.

    The check is on the *type*, not on the one value it happens to have
    today, so a change of content type to something a browser would run is
    caught whatever it is called.

    The artefact content route is deliberately not in this list: it serves
    the artefact's own media type, because the bytes are the artefact's. An
    artefact is a document, not a script, and the type it declares is the
    caller's business.
    """
    response = client.get("/session")
    media_type = response.headers["content-type"].split(";")[0].strip().lower()
    assert media_type not in _JAVASCRIPT_MEDIA_TYPES
    assert media_type == "application/json"


# --------------------------------------------------------------------------- #
# the token does not leak
# --------------------------------------------------------------------------- #


def _service_log(caplog: pytest.LogCaptureFixture) -> str:
    """What the *service* logged.

    Scoped to the service's own logger on purpose. The test client is an
    HTTP client and it logs the URL it was given, query string and all —
    which is a fact about the client, and one of the reasons a token is never
    put in a URL. The rule this repository states is about the service's
    events, traces and exports, so the service's log is what is asserted.
    """
    return "\n".join(
        f"{record.getMessage()} {record.__dict__}"
        for record in caplog.records
        if record.name == "labcairn.api"
    )


def test_the_token_appears_in_no_response_but_the_session_endpoint(
    client: TestClient, token: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The architecture's rule: no credential in a response, an event or a log.

    The session endpoint is the one place the token is meant to be, and it is
    excluded deliberately rather than forgotten. Everywhere else — the task
    state, the artefacts, the event log, the log records — it must not be.
    """
    caplog.set_level(logging.DEBUG)
    bodies = [
        client.get("/task").text,
        client.get("/tasks").text,
        client.get("/plan").text,
        client.get("/steps").text,
        client.get("/sources").text,
        client.get("/artifacts").text,
        client.get("/events").text,
        client.get("/health").text,
        client.post(
            "/approvals",
            json=_approval_body(),
            headers={"Origin": OWN_ORIGIN, **_authorization(token)},
        ).text,
        # A token in the query string, refused — and the refusal must not
        # quote it back.
        client.post(f"/approvals?token={token}", json=_approval_body()).text,
    ]
    for body in bodies:
        assert token not in body
    assert token not in _service_log(caplog)


def test_the_log_records_the_path_and_not_the_query_string(
    client: TestClient, token: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A log that recorded the query string would record a pasted token.

    The request is refused, and the refusal is logged; what the log holds is
    the path and the reason, and the query string is not among them.
    """
    caplog.set_level(logging.DEBUG)
    client.post(f"/approvals?token={token}", json=_approval_body())
    paths = [
        record.path
        for record in caplog.records
        if record.name == "labcairn.api" and hasattr(record, "path")
    ]
    assert paths == ["/approvals"]
    assert token not in _service_log(caplog)


# --------------------------------------------------------------------------- #
# a refusal is a response
# --------------------------------------------------------------------------- #


def test_a_layer_refusal_is_a_response_and_not_a_crash(env: StoreEnv, workspace_root: Path) -> None:
    """The layer's refusal becomes a status code and the layer's own payload.

    The body is compared with the refusal the layer raises when it is called
    directly, so the test pins the *bytes* rather than the shape.
    """
    context = _make_context(env, workspace_root, policy=_deny_all())
    with TestClient(create_app(context)) as wired:
        response = wired.get("/task")
    assert response.status_code == 403
    with pytest.raises(ApplicationRefusedError) as caught:
        read_task_state(context)
    assert response.json() == caught.value.to_payload()
    assert response.json()["reason"] == "permission_denied"


def test_every_refusal_carries_the_same_two_fields(env: StoreEnv, workspace_root: Path) -> None:
    """One shape for every refusal, whatever produced it.

    A layer refusal and a guard refusal are the same two fields, so a script
    branches on one field either way and never has to ask which kind it got.
    """
    context = _make_context(env, workspace_root, policy=_deny_all())
    with TestClient(create_app(context)) as wired:
        layer = wired.get("/task")
        guard = wired.get("/task", headers={"Origin": FOREIGN_ORIGIN})
    assert set(layer.json()) == {"reason", "message"}
    assert set(guard.json()) == {"reason", "message"}
    assert layer.json()["reason"] != guard.json()["reason"]


def test_a_refusal_response_is_built_from_the_refusal_s_own_payload() -> None:
    """The response body is the refusal's payload, not a hand-built dictionary."""
    error = ApplicationRefusedError(ApplicationRefusal.TASK_NOT_FOUND, "no such task")
    response = refusal_response(error, 403)
    assert response.status_code == 403
    assert json.loads(bytes(response.body)) == error.to_payload()


# --------------------------------------------------------------------------- #
# the event stream
# --------------------------------------------------------------------------- #


def test_the_stream_carries_events_and_never_a_command(client: TestClient) -> None:
    """The stream is facts about what happened, and nothing else.

    Every event is one of the runtime's closed vocabulary of event types,
    and the page has no field that could carry an instruction. That is what
    makes a reconnecting browser safe: it can ask for what it missed and
    cannot ask for anything to be done.
    """
    page = client.get("/events").json()
    assert page["events"], "the task was created, so the log is not empty"
    known = {member.value for member in EventType}
    for event in page["events"]:
        assert event["type"] in known
        assert set(event) <= {
            "schema_version",
            "event_id",
            "seq",
            "task_id",
            "run_id",
            "stage_id",
            "operation_id",
            "type",
            "transition",
            "payload",
            "occurred_at",
        }
    assert set(page) == {
        "schema_version",
        "task_id",
        "events",
        "next_after_seq",
        "caught_up",
    }


def test_the_service_serves_the_workbench_from_the_same_origin(
    tmp_path: Path, context: ApplicationContext
) -> None:
    """The API serves the built web app, so there is exactly one origin.

    This is the shape the origin guard assumes: the page the browser runs
    and the API it talks to are the same origin, so the check means what it
    says. The API's own routes are registered before the mount, so they win
    over the workbench's files.
    """
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>workbench</title>", encoding="utf-8")
    with TestClient(create_app(context, static_dir=dist)) as wired:
        served = wired.get("/")
        assert served.status_code == 200
        assert "workbench" in served.text
        assert wired.get("/task").status_code == 200
        assert wired.get("/task", headers={"Origin": FOREIGN_ORIGIN}).status_code == 403


def test_the_task_response_is_the_layer_s_own_value(
    client: TestClient, context: ApplicationContext, token: str
) -> None:
    """The API serves the layer's value, field for field.

    The response is compared with the value the layer returns when it is
    called directly, so a route that answered with a subset — an
    "API-shaped" view of the task — would fail here. §1.4.2's decision is
    that the CLI and the API serve the same bytes, and this is the test
    that says so: there is one model, and this body is it.

    The state is given something in *every* field first. A fresh task has
    no runs, no stages, no artefacts and no approvals, and comparing an
    empty state with an empty state observes nothing at all: a route that
    dropped a field would look identical.
    """
    with context.store.unit(context.task_id) as work:
        work.put_artifact(make_receipt(context.task_id), run_id=None)
    client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    expected = read_task_state(context)
    assert expected.runs and expected.stages and expected.artifacts and expected.approvals
    # The layer's read left a transaction open on the test's own session, and
    # the store's engine opens every transaction with ``BEGIN IMMEDIATE``: that
    # session holds SQLite's write lock. The service reads on a session of its
    # own, so it would wait for the lock this one holds. The value is already
    # materialised, so the transaction can end here.
    context.store.session.rollback()
    response = client.get("/task")
    assert response.status_code == 200
    assert response.json() == json.loads(expected.model_dump_json())


def test_the_stream_resumes_from_its_cursor(client: TestClient, token: str) -> None:
    """A browser that reconnects asks for what it missed, and gets exactly that.

    The cursor is the runtime's own ``after_seq``, and the events after it
    are the ones with a higher sequence. The approval is asked for first, so
    that the log holds more than one event: without it there would be
    nothing after the first one to resume from, and the test would be
    asserting that an empty page is empty.
    """
    client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    first = client.get("/events").json()
    assert len(first["events"]) > 1
    cursor = first["events"][0]["seq"]
    after = client.get(f"/events?after_seq={cursor}").json()
    assert after["events"]
    assert all(event["seq"] > cursor for event in after["events"])
    assert after["events"] == first["events"][1:]
    assert after["next_after_seq"] == after["events"][-1]["seq"]


def test_the_stream_endpoint_takes_no_request_body(client: TestClient) -> None:
    """The contract says the stream cannot be written to.

    Read from the OpenAPI document rather than from the code, because the
    document is what the web app is built against: a request body on the
    stream route would be a way to ask for something to happen.

    Every path under ``/events`` is checked, not the two the service serves
    today, because a route added tomorrow is exactly the case this is meant
    to catch. A fixed list of two paths would have passed while a third one
    sat in the contract taking a body.
    """
    document = contract_app().openapi()
    event_paths = [path for path in document["paths"] if path.startswith("/events")]
    assert event_paths, "the contract has no event path at all, which is also wrong"
    for path in event_paths:
        for method, operation in document["paths"][path].items():
            assert "requestBody" not in operation, f"{method.upper()} {path} takes a body"
            assert method in {"get", "head"}, f"{method.upper()} {path} is not a read"


def test_the_mutating_surface_of_the_service_is_exactly_the_routes_it_admits() -> None:
    """What this service can be *asked to do* is nine routes and no more.

        Every other route reads. That is the whole of the "the stream carries
        events and never commands" claim at the level of the contract: a browser
        that has the token can ask for consent, ask for a stage to run, ask for
        the report to be rendered, and settle a guidance rule — and can do nothing
        else at all. A route that changed something else — a route that could
        delete an artefact, say — would be a permission the CLI does not have
        either.

        **The analysis run is on this list for the same reason the report is: LC-P1-12
    asks the local service to reach the layer's operations, and a figure the user
    cannot ask the service to draw is a figure with no surface at all. **It is not
    the consent's own route** — the approval is asked for over `POST /approvals` and
    answered over `/approvals/{approval_id}/grant`, and a run that could mint its own
    consent would not be a consented run.

    **The report render is on this list because G4's exit test is *"CLI and Web
        produce same versioned report"*.** That sentence asks the web to be able to
        *produce* the report, not only to read one the CLI happened to write; the
        route is the layer's own operation and the layer's own result model, so the
        bytes are the same bytes whichever surface asked.

    **The claim route is here because the web could not otherwise make a task
    reportable.** Recording a claim is what gives a report something to carry
    (§2.2), and a service that could render a report but not record what it is
    made of would be a surface that can only show work another surface did.

    **The guidance door is here because a rule that no person can settle is a
    rule that stays a candidate for ever.** The work order's own sentence is
    *"without a door, no rule can ever become confirmed, and the roles have
    nothing citable to work from"*, and the door is this route — the same
    operation the CLI runs, with the second-reader rule enforced by the memory
    and not by the route.

    **The selection route is the one write that does not touch the task's
    rows.** It moves the workspace's ``current_task`` — the pointer
    ``labcairn task create`` already writes and ``task status`` reads without
    ``--task`` — so it is not a permission the other surface lacks: it is the
    same selection, reached from the page. It still presents the session
    token, because a page that could move the pointer could make every later
    write land on a task nobody chose.

    **The evidence acts are writes too.** ``POST /claims/extract`` spends
    a model call and writes a proposal; ``POST /records/{id}/accept`` writes
    the person's record and marks the proposal superseded;
    ``POST /records/{id}/verify`` runs a rule and writes its verdict and the
    record's status. All are the layer's own operations, and all present the
    token — an extraction a page could start without it would be a model call
    nobody authorised.
    """
    document = contract_app().openapi()
    mutating = {
        f"{method.upper()} {path}"
        for path, operations in document["paths"].items()
        for method in operations
        if method not in {"get", "head", "options"}
    }
    assert mutating == {
        "POST /approvals",
        "POST /approvals/{approval_id}/grant",
        "POST /approvals/{approval_id}/consume",
        "POST /stages",
        "POST /report",
        "POST /analysis",
        "POST /claims",
        "POST /claims/extract",
        "POST /records/{evidence_id}/accept",
        # The rule's door (LC-P4-PILOT, verified-by-rule reach): a check runs
        # against the record and its pass moves the record to
        # ``verified_by_rule``. It writes the verdict and the status, and it
        # is the layer's own operation — the CLI's ``task claim-verify`` is
        # the same one.
        "POST /records/{evidence_id}/verify",
        # The relocation's door (LC-P4-PILOT, the round replay): a record
        # whose material moved is re-bound to the bytes the source holds now
        # and returned to ``extracted``, which is the state the verify and
        # attestation doors write from. It writes the binding and the status,
        # and it is the layer's own operation — the CLI's
        # ``task claim-relocate`` is the same one.
        "POST /records/{evidence_id}/relocate",
        "POST /guidance/rules/{rule_id}/confirm",
        "POST /task/select",
        # The review workbench's writes (Phase 4, LC-P4-CAP): a suggestion
        # the model proposed is recorded, a person's verdict is recorded,
        # and the approved set is applied through the binding. The preview
        # is a POST because it takes the apply body — it is the dry run of
        # that same round, and it writes nothing. All of them are the
        # layer's own operations behind the same token and origin guard.
        "POST /review/suggestion",
        "POST /review/decision",
        "POST /review/apply",
        "POST /review/preview",
        # The suggestion loop's own run (Phase 4, P4-CAP real-model loop):
        # one POST per run, over a version's pending opinions. It records
        # suggestions and a run row, and it spends only approvals the body
        # presents — the substitute mode sends nothing out of the machine.
        "POST /review/suggest",
        # The deck index's write (Phase 4, P4-MS second source): index one
        # deck's objects into the searchable store. It reads the deck
        # through the workspace's own source gate, and the bytes never
        # travel in the request.
        "POST /ppt/ingest",
        # The meeting-text index's write (Phase 4, P4-MS third source):
        # index one transcript's or one notes file's records into the
        # searchable store. It reads the file through the workspace's own
        # source gate, and the bytes never travel in the request.
        "POST /meeting/ingest",
        # The trajectory index's write (Phase 4, P4-MS first source): index
        # one paper project's revision trajectory into the searchable store.
        # The comments and tracked changes are read through the workspace's
        # own source gate (``source.inventory``, per version), and the
        # request carries only the project's id.
        "POST /trajectory/ingest",
        # The pilot's in-system issue record (Phase 4, P4-PILOT §9.4): an
        # issue is recorded against a trial round, and its status is moved
        # along the four states -- the walk the record's own history is.
        # Both are the layer's own operations behind the same guard.
        "POST /issues",
        "PATCH /issues/{issue_id}/status",
        # The group sharing of a confirmed rule (Phase 4, P4-G3 §8.5): a
        # mentor publishes a confirmed rule to the group and retracts the
        # sharing again. Both are the layer's own operations behind the
        # same guard, and the second-reader rule is the layer's.
        "POST /guidance/rules/{rule_id}/publish",
        "POST /guidance/rules/{rule_id}/retract",
        # Restart recovery and round quality at the surface (Phase 4,
        # window G): the interrupted publication is resolved by a probe and
        # replayed under a fresh consent, both writes behind the same guard.
        # The find is a GET and the quality report is a GET — they read.
        "POST /revision/interrupted/{receipt_id}/resolve",
        "POST /revision/interrupted/{receipt_id}/replay",
        # The operator's cancellation of a running apply round (Phase 4,
        # §7.3): the page asks the round it is watching to stop, and the
        # binding answers at its next publication checkpoint. Same guard as
        # the apply it cancels.
        "POST /review/apply/cancel",
        # The role loop on demand (Phase 4, §8.2, window M): the ask writes
        # the question down -- it spends nothing, and it is a POST because
        # it mints a pending approval row; the run spends a granted
        # approval and records the model's exchange. Both are the layer's
        # own operation behind the same guard, and the CLI's `roles run`
        # reaches the same operation.
        "POST /roles/run-questions",
        "POST /roles/run",
        # The home workbench's conversations (2026-12-10). Opening a thread
        # binds it to a project; sending records the reader's turn. Both are
        # writes and both present the session token. Nothing here decides,
        # applies or exports -- the conversation is read-only and
        # propose-only by construction.
        "POST /conversations",
        "POST /conversations/{conversation_id}/messages",
        # The reply's approval derivation (2026-12-14). It answers what a
        # consent ask would cover for one turn's reply; it writes nothing,
        # and it presents the token because every route of the conversation
        # surface does.
        "POST /conversations/{conversation_id}/approval-use",
        # The account system (Phase 5, workstream 5.1). Four of these are
        # the no-account routes a signed-out reader must be able to reach --
        # asking for a code, signing up with it, signing in, and resetting a
        # forgotten password -- and they sit behind the *service* token the
        # guard requires of every mutation. The rest are the account's own
        # writes, and each authenticates the person's session and is scoped
        # to the caller's organization.
        "POST /accounts/verifications",
        "POST /accounts/verifications/{challenge_id}/resend",
        "POST /accounts/signup",
        "POST /accounts/signin",
        "POST /accounts/recover",
        "PATCH /accounts/me",
        "POST /accounts/me/password",
        "POST /accounts/me/session/extend",
        "POST /accounts/me/join",
        "POST /accounts/signout",
        "POST /organizations/invites",
        "DELETE /organizations/invites/{code}",
        # The Skills library (Phase 5, workstream 5.4). Distilling writes a
        # skill with its counts and its provenance; archiving retires one
        # from selection; the two round routes write and remove a round's
        # selection. All four are the layer's own operations behind the same
        # guard, and all four also require a signed-in account — the service
        # token is the local origin's defence, not the person's.
        "POST /skills",
        "POST /skills/{skill_id}/archive",
        # The curation runbook's O2 and O3: the mentor's consent is the
        # operator's record (recorded and withdrawn through the operator's
        # own guard), and publishing is the moment a draft is verified. All
        # three require the signed-in operator the distillation requires.
        "POST /skills/consents",
        "POST /skills/consents/{consent_record_id}/withdraw",
        "POST /skills/{skill_id}/publish",
        "PUT /review/round/skill",
        "DELETE /review/round/skill",
    }


def test_a_report_render_from_a_foreign_origin_is_refused(client: TestClient) -> None:
    """The route that writes an artefact is behind the same origin guard.

    **Why it is watched separately.** A CSRF-able route that produces a file is
    worth guarding more than one that only reads: the page on another site could
    make this workspace write a revision of a report nobody asked for.
    """
    response = client.post(
        "/report",
        json={"path": "report", "template_id": "default"},
        headers={"Origin": FOREIGN_ORIGIN},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_a_report_render_without_the_token_is_refused(client: TestClient) -> None:
    """The right origin is not consent to write."""
    response = client.post(
        "/report", json={"path": "report", "template_id": "default"}, headers={"Origin": OWN_ORIGIN}
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_a_report_render_with_the_token_reaches_the_layer_and_reports_its_reason(
    client: TestClient, token: str
) -> None:
    """The route is the layer's operation, and the answer is the layer's answer.

    **What this proves, and what it deliberately does not.** The task under test
    has no record and no figure, and the document builder refuses a report with
    nothing to carry — so what comes back is ``report_content_refused``, the
    layer's own reason, delivered through the service's own refusal shape. That
    is the plumbing proved end to end: HTTP request → typed body → the layer's
    ``render_report`` → its refusal → this response.

    **It is not a claim that a report was written.** None was, and nothing was:
    a refusal that left a file behind would be the worst failure this route could
    have. The assertion below is that the output area holds no report.

    **The success path is the claim route's**: the task under test is refused
    because it holds no record, and
    :func:`test_a_claim_recorded_through_the_service_makes_the_task_reportable`
    records one through this service and then renders the report. What this
    test proves is the other half — the refusal is the layer's, and nothing was
    written.
    """
    response = client.post(
        "/report",
        json={"path": "report", "template_id": "default"},
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.REPORT_CONTENT_REFUSED.value
    assert "Nothing was written" in response.json()["message"], (
        "the refusal must say the output area is untouched"
    )

    listed = client.get("/artifacts", headers={"Origin": OWN_ORIGIN})
    assert listed.status_code == 200
    assert listed.json() == [], "a refused report must leave no artefact behind"


def test_a_claim_recorded_through_the_service_makes_the_task_reportable(
    context: ApplicationContext,
    client: TestClient,
    token: str,
    workspace_root: Path,
) -> None:
    """The success path: ingest, read an address, record the claim, render.

    Every step except the ingestion is a request to this service, and the
    ingestion is the layer's (the service has no ingest route). The report that
    comes back is rendered from a record this service wrote, which is the
    property §2.2 exists for: a surface can make a task reportable without
    writing the ledger rows itself.
    """
    (workspace_root / "materials" / "one.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    ingestion = ingest_material(context)
    source_id = ingestion.source_ids[0]

    addresses = client.get(f"/sources/{source_id}/addresses", headers={"Origin": OWN_ORIGIN})
    assert addresses.status_code == 200, addresses.text
    address = next(item for item in addresses.json() if item["text"].strip() == "2")

    claimed = client.post(
        "/claims",
        json={
            "source_id": source_id,
            "locator_key": address["locator_key"],
            "kind": "numeric",
            "value": 2,
            "unit": "dimensionless",
        },
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )

    assert claimed.status_code == 201, claimed.text
    recorded = claimed.json()
    assert recorded["record"]["status"] == "extracted"
    assert recorded["record"]["value"] == 2.0
    assert recorded["anchor_id"]

    reported = client.post(
        "/report",
        json={"path": "report", "template_id": "default"},
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert reported.status_code == 200, reported.text
    assert reported.json()["resource_key"] == "report"

    listed = client.get("/artifacts", headers={"Origin": OWN_ORIGIN})
    assert listed.status_code == 200
    assert listed.json(), "the rendered report is not in the ledger"


def test_a_claim_from_a_foreign_origin_is_refused(client: TestClient) -> None:
    """The route that writes a record is behind the same origin guard."""
    response = client.post(
        "/claims",
        json={"source_id": "src-0123456789abcdef", "locator_key": "k=3:csv|r=1:1|c=1:a"},
        headers={"Origin": FOREIGN_ORIGIN},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_a_claim_without_the_token_is_refused(client: TestClient) -> None:
    """The right origin is not consent to write a record."""
    response = client.post(
        "/claims",
        json={"source_id": "src-0123456789abcdef", "locator_key": "k=3:csv|r=1:1|c=1:a"},
        headers={"Origin": OWN_ORIGIN},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_a_report_render_names_the_template_it_was_asked_for(
    client: TestClient, token: str
) -> None:
    """One template exists, and a request for another is refused rather than guessed.

    **The refusal is the request's, not the content's**: an unknown template is a
    caller error, and serving the default instead would be the service deciding
    what the caller meant.
    """
    response = client.post(
        "/report",
        json={"path": "report", "template_id": "no-such-template"},
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] != GuardRefusal.SESSION_REQUIRED.value
    assert "no-such-template" in response.json()["message"]


def test_the_stream_delivers_the_same_page_as_the_json_endpoint(client: TestClient) -> None:
    """One serialization, two deliveries.

    The server-sent frame carries the same page the JSON endpoint returns,
    serialised by the same model, so a client that reconnects reads the same
    cursor either way.
    """
    page = client.get("/events").json()
    with client.stream("GET", "/events/stream", params={"follow": "false"}) as response:
        body = "".join(response.iter_text())
    frames = [line for line in body.splitlines() if line.startswith("data: ")]
    assert len(frames) == 1
    assert json.loads(frames[0][len("data: ") :]) == page


def test_the_stream_is_refused_from_a_foreign_origin(client: TestClient) -> None:
    """The guard covers the stream as it covers everything else."""
    response = client.get("/events", headers={"Origin": FOREIGN_ORIGIN})
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_an_unwired_stream_says_so_rather_than_looking_empty(
    context: ApplicationContext,
) -> None:
    """A stream that cannot see the events says it cannot see them.

    An empty page would say the task has no events, and the task has one:
    the ``task_created`` the store wrote. A service that quietly reported
    nothing would be lying about the state of the work.
    """
    with TestClient(create_app(context)) as wired:
        response = wired.get("/events")
    assert response.status_code == 403
    assert response.json()["reason"] == "not_implemented"


def test_the_unwired_source_refuses_rather_than_returning_an_empty_page() -> None:
    """The refusal is the source's own, and it is not an empty page."""
    source = UnwiredEventSource()
    request = EventStreamRequest(task_id=TaskId(new_id()), after_seq=0)
    with pytest.raises(ApplicationRefusedError) as caught:
        source.page(MagicMock(spec=Session), request)
    assert caught.value.reason.value == "not_implemented"


def test_the_service_the_runbook_starts_answers_the_event_stream(
    context: ApplicationContext,
) -> None:
    """``GET /events`` answers on the service **the runbook starts**.

    **The port existed and nothing was behind it.** ``create_app`` takes
    an ``event_source`` and falls back to the unwired source, which
    refuses in the layer's own vocabulary — ``not_implemented``, HTTP 403
    — so the service the runbook starts answered the stage timeline's own
    route with a refusal, and runbook step 4 could not be carried out on
    it. The events were in the store the whole time; the service could
    not say them back.

    **The host supplies it.** The service is built by ``service_app``,
    which is what ``serve`` calls, and that is where the store's own
    reader is handed over — the port's own docstring says the host that
    starts the service supplies the thing that answers it.

    **So the witness goes through the same door the runbook does**: the
    command's own wiring, not a test-only assembly of the API. A witness
    that built its own app with a source of its own would stay green if
    the command stopped supplying one.
    """
    from labcairn.cli.commands import service_app

    app = service_app(
        context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as wired:
        response = wired.get("/events")
    assert response.status_code == 200, response.text
    page = response.json()
    assert page["events"], "the task was created, so the log is not empty"
    assert page["task_id"] == str(context.task_id)


def test_the_service_the_command_starts_runs_the_inventory_stage(
    ledger_context: ApplicationContext,
) -> None:
    """``POST /stages`` answers on the service ``serve`` builds.

    **The route existed and the host supplied no effect.** ``create_app``
    takes a ``stage_work`` and refuses in the layer's vocabulary —
    ``not_implemented``, HTTP 403 — when it is not given one, so the stage
    route could not run a stage on the service the command starts. The
    effect the command's host knows is the inventory stage's, and it is the
    same body ``task run`` performs: ``inspect_source`` over the source the
    request's resource names.

    **The witness goes through the command's own door**, not a test-only
    assembly of the API, so it fails if the command stops supplying the
    work. The resource the body names is the source's own root and key,
    read from the layer's listing rather than spelled by the test.
    """
    from labcairn.cli.commands import service_app

    (view,) = list_sources(ledger_context)
    resource = ledger_context.resource_for(view.source.relative_path)
    # The listing opened a read transaction on the fixture's own session, and
    # the engine opens every transaction IMMEDIATE: the request's forked
    # session would meet a write lock held by this thread. The read is done
    # with, so it is committed before the service runs.
    ledger_context.store.session.commit()

    app = service_app(
        ledger_context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as service:
        token = service.get("/session").json()["token"]
        response = service.post(
            "/stages",
            json={
                "stage_name": "inventory",
                "capability": "source.inventory",
                "arguments": {},
                "root_id": resource.root_id,
                "resource_key": resource.resolved_key,
            },
            headers={"Origin": OWN_ORIGIN, **_authorization(token)},
        )
    assert response.status_code == 200, response.text
    run = response.json()
    assert run["stage"]["name"] == "inventory"
    assert run["stage"]["status"] == "completed"
    assert run["stage"]["output_hashes"] == [view.source.content_sha256], (
        "the stage recorded the hash of the material it inspected"
    )


def test_the_service_the_command_starts_runs_a_role_through_the_wired_backend(
    loop: ChainEnv, role_wired: Any
) -> None:
    """``POST /roles/run`` answers on the service ``serve`` builds.

    **The route existed and the host supplied no backend.** ``create_app``
    takes a ``role_runs`` backend, and without one the loop's own operation
    refuses a run that needs a model judgement with ``role_run_no_provider``
    — the honest state of a service nobody authorised. The command's
    workspace authorisation is what supplies it, through the same
    ``providers.json`` record the suggestion loop reads.

    **So the witness carries the granted approval the ask mints and the
    body the loop's own entry tests use**, and the transport behind the
    backend is a scripted one: the wiring and the layer run whole, and no
    real model is asked. Delete ``role_runs=`` from the command's assembly
    and this run is refused for want of a provider.

    **The grant is made on the approval door**, which is the surface a
    person consents through; the run then spends it. Granting it from the
    test's own session would be a second path to the same row.
    """
    from labcairn.cli.commands import service_app

    app = service_app(
        loop.context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as service:
        token = service.get("/session").json()["token"]
        approval_id = _role_run_ask(service, token)
        granted = service.post(f"/approvals/{approval_id}/grant", headers=_role_run_auth(token))
        assert granted.status_code == 200, granted.text
        response = service.post(
            "/roles/run",
            json=_role_run_body(approval_id=approval_id),
            headers=_role_run_auth(token),
        )
    assert response.status_code == 201, response.text
    assert response.json()["roles"] == ["trajectory"]


def test_a_service_with_no_authorisation_still_refuses_the_role_run(
    loop: ChainEnv,
) -> None:
    """The honest refusal survives the wiring: no record, no provider.

    The workspace carries no ``providers.json``, so the command's assembly
    resolves no backend and the loop refuses the run that needs a model
    judgement with ``role_run_no_provider`` — the refusal an operator reads
    when the owner has authorised nothing. The wiring added a place to
    supply a backend; it did not invent one.
    """
    from labcairn.cli.commands import service_app

    app = service_app(
        loop.context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as service:
        token = service.get("/session").json()["token"]
        approval_id = _role_run_ask(service, token)
        granted = service.post(f"/approvals/{approval_id}/grant", headers=_role_run_auth(token))
        assert granted.status_code == 200, granted.text
        response = service.post(
            "/roles/run",
            json=_role_run_body(approval_id=approval_id),
            headers=_role_run_auth(token),
        )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "role_run_no_provider"


# --------------------------------------------------------------------------- #
# the typed contract
# --------------------------------------------------------------------------- #


def test_the_checked_in_typescript_is_what_the_python_models_produce(
    repo_root: Path,
) -> None:
    """Drift is a test failure, not a note.

    The file is generated from the OpenAPI document, which is generated from
    the application layer's models. A model that changes without the file
    being regenerated makes the two differ, and this fails.
    """
    generated = render_types(contract_app().openapi())
    path = repo_root / "web" / "src" / "api" / "generated.ts"
    raw = path.read_bytes()
    assert b"\r\n" not in raw, (
        "the generated file must have LF endings on every platform; the "
        "repository's .gitattributes says the checkout is LF, and a file that "
        "changed its endings between two machines would be a byte difference "
        "for no reason at all"
    )
    assert raw.decode("utf-8") == generated, (
        "the checked-in TypeScript is not what the Python models produce. "
        "Regenerate it with: uv run python -m labcairn.api.typescript "
        "web/src/api/generated.ts"
    )


def test_the_contract_names_the_layer_s_response_models() -> None:
    """The contract is the layer's models, not an API-shaped copy of them.

    Each name here is a class in :mod:`labcairn.application` or in the
    runtime, and the contract is what the web app is built against.
    """
    schemas = contract_app().openapi()["components"]["schemas"]
    for name in (
        "TaskState",
        "TaskPlan",
        "TaskStep",
        "SourceView",
        "ArtifactView",
        "ArtifactReceipt",
        "ApprovalRequested",
        "ApprovalGranted",
        "ApprovalConsumed",
        "StageRun",
        "EventStreamPage",
        "Event",
        "RefusalBody",
        # The mentor line's own objects. They are the layer's, and the
        # routes serve them as they are.
        "ChainComment",
        "ChainEdit",
        "ChainEdge",
        "ProjectGraph",
        # The Skills library's models, and the download's document. The
        # download route answers bytes, so its 200 names its model in the
        # route's own declarations; a document with no schema in the
        # contract would be a file a client had to guess the shape of.
        "SkillSummary",
        "SkillDetail",
        "SkillDownload",
    ):
        assert name in schemas, f"{name} is not in the contract"


def test_the_running_service_and_the_contract_agree(context: ApplicationContext) -> None:
    """The contract is read from the same routes the service serves.

    If the two documents ever differ, the contract the web app is built
    against is not the contract the service honours.
    """
    assert create_app(context).openapi() == contract_app().openapi()


def test_the_generator_spells_the_shapes_it_is_given() -> None:
    """The generator is tested on the shapes it has to handle.

    A generator with a bug would produce a file that is stable and wrong,
    and a test that only compared the file with the generator would not
    notice.
    """
    document = {
        "components": {
            "schemas": {
                "Thing": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}, "count": {"type": "integer"}},
                    "required": ["name"],
                },
                "Colour": {"enum": ["red", "green"]},
                "Maybe": {
                    "anyOf": [
                        {"$ref": "#/components/schemas/Thing"},
                        {"type": "null"},
                    ]
                },
                "Things": {"type": "array", "items": {"$ref": "#/components/schemas/Thing"}},
                "Anything": {"type": "object", "additionalProperties": True},
            }
        }
    }
    rendered = render_types(document)
    assert "export type Thing = {" in rendered
    assert "  name: string" in rendered
    assert "  count?: number" in rendered
    assert "export type Colour = 'red' | 'green'" in rendered
    assert "export type Maybe = Thing | null" in rendered
    assert "export type Things = Thing[]" in rendered
    assert "export type Anything = Record<string, unknown>" in rendered


def test_the_generator_refuses_a_shape_it_does_not_know() -> None:
    """An unknown shape is a failure, not a silent ``any``.

    A generator that shrugged would turn a model change into a type that
    says nothing, and the drift test would still pass.
    """
    document = {"components": {"schemas": {"Odd": {"type": "quaternion"}}}}
    with pytest.raises(ValueError):
        render_types(document)


# --------------------------------------------------------------------------- #
# the seam
# --------------------------------------------------------------------------- #


def test_no_module_of_the_api_reaches_the_store(repo_root: Path) -> None:
    """The API package does not read the store.

    The application layer is the only way to the store, and
    ``tests/test_application_layer.py`` says so for the package as a whole.
    This says it for the API package in particular: a route that read the
    store itself would be a caller the capability model's guards do not
    reach.
    """
    package = repo_root / "src" / "labcairn" / "api"
    offenders: list[str] = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            imported: list[str] = []
            if isinstance(node, ast.Import):
                imported = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported = [node.module]
            for name in imported:
                if name == "labcairn.db" or name.startswith("labcairn.db."):
                    offenders.append(f"{path.relative_to(repo_root)} imports {name}")
    assert not offenders, (
        "the API package reaches the store: " + "; ".join(offenders) + ". The "
        "application layer is the only way to the store."
    )


def test_the_api_package_calls_the_layer_and_nothing_else(
    repo_root: Path,
) -> None:
    """Every route's data comes from the application layer.

    Checked by name rather than by behaviour: the layer's operations are the
    ones the routes call, and a route that grew a second way to the task
    state would show up here.
    """
    from labcairn.api import routes

    layer = {
        "list_tasks",
        "read_task_state",
        "read_plan",
        "read_steps",
        "list_sources",
        "inspect_source",
        "list_artifacts",
        "read_artifact",
        "request_approval",
        "grant_approval",
        "consume_approval",
        "run_stage",
        # The mentor line's three outlets. The chain's facts, the rule
        # memory's rules and the task's own evidence records, each read
        # through the layer — so a guard applied to one of them reaches
        # this route as well as every other caller.
        "read_comments",
        "read_edits",
        "read_response_states",
        "read_project_graph",
        "read_issue_keys",
        "read_guidance_rule",
        "read_guidance_rules",
        "list_task_records",
    }
    called = {name for name in dir(routes) if name in layer and callable(getattr(routes, name))}
    assert called == layer, f"the routes do not call every layer operation: {layer - called}"


# --------------------------------------------------------------------------- #
# the session token's own type
# --------------------------------------------------------------------------- #


def test_the_session_token_compares_in_constant_time_over_bytes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The token is compared with the constant-time comparison, over bytes.

    **Watched at the call, and not by the clock.** A timing test would be
    flaky, and it would not be the property either: the property is *which*
    comparison is made. So the comparison is intercepted — every name it can
    be reached by is patched, because :func:`secrets.compare_digest` and
    :func:`hmac.compare_digest` are one function under two names — and what
    the module does with it is asserted.

    Three things, each of which can be broken on its own:

    * **the comparison is made at all.** A comparison made with ``==`` makes
      no call, and answers exactly the same way.
    * **it is made on every candidate.** A comparison that answered a
      candidate of a different length without comparing would leak the
      token's length through its running time, which is what the module's
      own docstring says it does not do.
    * **its answer is the answer.** A call made and then ignored, the
      comparison's result thrown away for one of the module's own, would
      compare in constant time and still not be the comparison.
    """
    original = secrets.compare_digest
    calls: list[tuple[Any, Any]] = []

    def recording(left: Any, right: Any) -> bool:
        calls.append((left, right))
        if isinstance(left, bytes) and isinstance(right, bytes):
            return original(left, right)
        return False

    def always_agrees(left: Any, right: Any) -> bool:
        return True

    for owner in (secrets, hmac, session_module):
        if hasattr(owner, "compare_digest"):
            monkeypatch.setattr(owner, "compare_digest", recording)

    token = SessionToken(value="abc", path=Path("token"))
    verified = (
        token.verify("abc"),
        token.verify("abd"),
        token.verify("ab"),
        token.verify("é"),
    )

    assert all(isinstance(argument, bytes) for call in calls for argument in call), (
        f"the comparison was made over {calls!r} and not over bytes: a candidate "
        "carrying non-ASCII characters would raise rather than be refused"
    )
    assert verified == (True, False, False, False), (
        f"the token verified as {verified!r} and not as (True, False, False, False)"
    )
    for candidate in (b"abc", b"abd", b"ab", "é".encode()):
        assert any({left, right} == {b"abc", candidate} for left, right in calls), (
            f"the token and {candidate!r} were not compared with each other: "
            f"{calls!r}. A comparison that answers without comparing leaks the "
            "length it answered on."
        )

    for owner in (secrets, hmac, session_module):
        if hasattr(owner, "compare_digest"):
            monkeypatch.setattr(owner, "compare_digest", always_agrees)
    assert token.verify("abd") is True, (
        "verify answered from a comparison of its own rather than from the "
        "constant-time one: the call is made and its answer thrown away"
    )


def test_the_session_module_makes_no_comparison_but_the_constant_time_one(
    repo_root: Path,
) -> None:
    """``SessionToken.verify`` compares the token, and nothing else.

    **The constant-time comparison is the only comparison the method
    makes.** A fast path that decided the answer before handing the two
    strings over — an equality test, a length test, a prefix test — would
    still call the constant-time comparison, and would still leak through
    its running time everything the constant-time comparison was there to
    hide. A test that watched only the call would see that call made and
    pass.

    Checked in the module's own source, because the claim is about the code
    as written: a test that ran the comparison would watch one run of it.
    """
    source = (repo_root / "src" / "labcairn" / "api" / "session.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    session_class = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "SessionToken"
    )
    verify = next(
        node
        for node in session_class.body
        if isinstance(node, ast.FunctionDef) and node.name == "verify"
    )

    comparisons = [node for node in ast.walk(verify) if isinstance(node, ast.Compare)]
    assert not comparisons, (
        "SessionToken.verify compares the token with something other than the "
        "constant-time comparison. A comparison that answers as soon as the two "
        "differ leaks the token through its running time, and the constant-time "
        "comparison is there to stop exactly that."
    )

    called = {ast.unparse(node.func) for node in ast.walk(verify) if isinstance(node, ast.Call)}
    modules = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    bound = {
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module in {"secrets", "hmac"}
        for alias in node.names
        if alias.name == "compare_digest"
    }
    acceptable = {f"{module}.compare_digest" for module in ("secrets", "hmac") if module in modules}
    acceptable |= bound
    assert called & acceptable, (
        f"SessionToken.verify calls {sorted(called)} and not the constant-time "
        "comparison: a comparison that is not constant-time leaks the token "
        "through its running time"
    )


def test_the_service_refuses_a_bind_address_before_it_mints_anything(
    context: ApplicationContext,
) -> None:
    """The bind check comes first, so a refused service leaves no token behind.

    A token file written by a service that then refused to start would be a
    secret lying on disk for a service nobody is running.
    """
    workspace = context.workspace.selected_root
    with pytest.raises(BindRefusedError):
        create_app(context, host="0.0.0.0")
    assert not (workspace / ".labcairn" / "session-token").exists()


# --------------------------------------------------------------------------- #
# the store between requests
# --------------------------------------------------------------------------- #


def _another_process(db_path: Path) -> Engine:
    """An engine of its own on the same database, as a second process has.

    Its own engine rather than a second session on the service's: a second
    *process* has its own engine, and the lock this is about is a lock on the
    file, not on the session.
    """
    return create_db_engine(db_path, busy_timeout_ms=250)


def _event_seqs(connection: Connection, task_id: TaskId) -> list[int]:
    """A Task's committed ``seq`` values, read through a plain connection."""
    rows: Sequence[Any] = (
        connection.execute(
            text("SELECT seq FROM events WHERE task_id = :t ORDER BY seq"),
            {"t": str(task_id)},
        )
        .scalars()
        .all()
    )
    return [int(value) for value in rows]


def _event_types(connection: Connection, task_id: TaskId) -> list[str]:
    """A Task's committed event types, read through a plain connection."""
    rows: Sequence[Any] = (
        connection.execute(
            text("SELECT type FROM events WHERE task_id = :t ORDER BY seq"),
            {"t": str(task_id)},
        )
        .scalars()
        .all()
    )
    return [str(value) for value in rows]


def test_the_service_lets_go_of_the_write_lock_between_requests(
    client: TestClient, env: StoreEnv
) -> None:
    """A second process may take the write lock while the service is idle.

    **The store opens every transaction with ``BEGIN IMMEDIATE``** — ADR-0003
    C3's clause, and the right one for a write, because two writers must not
    interleave. A read is a transaction too, so a read takes SQLite's *write*
    lock, and the session the service holds lives as long as the process
    does. If the service did not end the transaction at the end of a request
    it would hold that lock from its first read until its next commit, and
    the other surface of the same workspace — the CLI — would be refused
    with "database is locked".

    The probe opens the transaction through the engine rather than issuing
    ``BEGIN IMMEDIATE`` itself: the engine's ``begin`` event issues one
    already, and a second one lands inside it and is refused with "cannot
    start a transaction within a transaction" whether or not the service is
    holding anything.
    """
    served = client.get("/task", headers={"Origin": OWN_ORIGIN})
    assert served.status_code == 200, served.text

    other = _another_process(env.db_path)
    try:
        with other.connect() as connection, connection.begin():
            connection.exec_driver_sql("SELECT 1")
    except OperationalError as error:
        pytest.fail(f"the service holds the store's write lock: {error}")
    finally:
        other.dispose()


def test_a_write_through_the_service_is_committed_exactly_once(
    client: TestClient, env: StoreEnv, context: ApplicationContext, token: str
) -> None:
    """The service's write is committed, and it is committed once.

    **Nothing is lost.** The approval is in the store afterwards, and a
    second process reads it *there* — not from the service's memory of it.

    **Nothing is written twice.** The log holds exactly one more
    ``approval_requested`` event than it did, and the ledger holds exactly
    one approval. A write applied twice would leave two of each, and the log
    is append-only, so a second event is the only shape a duplicate can take.
    """
    other = _another_process(env.db_path)
    try:
        with other.connect() as before:
            types_before = _event_types(before, context.task_id)
            seqs_before = _event_seqs(before, context.task_id)
    finally:
        other.dispose()

    response = client.post(
        "/approvals",
        json=_approval_body(),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 201

    other = _another_process(env.db_path)
    try:
        with other.connect() as after:
            types_after = _event_types(after, context.task_id)
            seqs_after = _event_seqs(after, context.task_id)
            approvals: int = after.execute(
                text("SELECT COUNT(*) FROM approvals WHERE task_id = :t"),
                {"t": str(context.task_id)},
            ).scalar_one()
    finally:
        other.dispose()

    asked = EventType.APPROVAL_REQUESTED.value
    assert types_after.count(asked) == types_before.count(asked) + 1, (
        f"the request was recorded {types_after.count(asked) - types_before.count(asked)} "
        f"times: {types_after}"
    )
    assert int(approvals) == 1, "the approval was not committed exactly once"
    assert seqs_after[: len(seqs_before)] == seqs_before, "the log's earlier events changed"
    assert seqs_after == list(range(1, len(seqs_after) + 1)), "the sequence has a hole in it"


def test_the_next_request_reads_the_database_and_not_the_last_request_s_memory(
    client: TestClient, env: StoreEnv, context: ApplicationContext
) -> None:
    """A change another process made is visible to the next request.

    The service's session is long-lived, so the objects it loaded are
    long-lived too, and the session's identity map answers a query with the
    object it already holds rather than with the row. If those objects were
    not let go of at the end of a request, the next request would be answered
    from the last request's memory of the database — and the CLI's and the
    web's answers would disagree about a task the CLI had just changed.

    **The test holds the row itself, and that is the point of it.** A
    session's identity map holds its objects *weakly*, so an object nothing
    else refers to is collected and the map empties by itself: the property
    would then hold by the garbage collector's cooperation rather than by the
    code's doing. Holding the row keeps it in the map, and makes the
    property the code's to keep.
    """
    session = context.store.session
    held = session.execute(
        select(TaskRow).where(TaskRow.task_id == str(context.task_id))
    ).scalar_one()
    # The test's own transaction ends here, so that the other process below
    # can take the write lock. The row stays loaded: the session does not
    # expire what it holds when it commits.
    session.commit()
    assert held.title == "API test task"

    first = client.get("/task", headers={"Origin": OWN_ORIGIN}).json()
    assert first["task"]["title"] == "API test task"

    other = _another_process(env.db_path)
    try:
        with other.begin() as connection:
            connection.execute(
                text("UPDATE tasks SET title = :title WHERE task_id = :id"),
                {"title": "changed by another process", "id": str(context.task_id)},
            )
    finally:
        other.dispose()

    second = client.get("/task", headers={"Origin": OWN_ORIGIN}).json()
    assert second["task"]["title"] == "changed by another process"


def test_the_write_path_still_opens_its_transaction_with_begin_immediate(
    client: TestClient, env: StoreEnv, token: str
) -> None:
    """The write path's SQL is the one ADR-0003 C3 asks for.

    Letting go of the transaction between requests must not have changed how
    a write opens one: ``BEGIN IMMEDIATE``, the write lock taken up front,
    and never a deferred ``BEGIN`` that would take the lock at the first
    write and fail with ``SQLITE_BUSY`` instead of waiting for it.

    Every ``BEGIN`` the request issued is checked, not the first one: a
    transaction that began IMMEDIATE and a second that began deferred would
    both have issued *a* ``BEGIN``.
    """
    statements: list[str] = []

    def record(
        conn: Any,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: Any,
        executemany: bool,
    ) -> None:
        statements.append(" ".join(statement.split()))

    sa_event.listen(env.engine, "before_cursor_execute", record)
    try:
        response = client.post(
            "/approvals",
            json=_approval_body(),
            headers={"Origin": OWN_ORIGIN, **_authorization(token)},
        )
        assert response.status_code == 201
    finally:
        sa_event.remove(env.engine, "before_cursor_execute", record)

    begins = [statement for statement in statements if statement.upper().startswith("BEGIN")]
    assert begins, f"no BEGIN was issued at all; captured: {statements[:5]}"
    assert all(statement.upper() == "BEGIN IMMEDIATE" for statement in begins), (
        f"every transaction must begin IMMEDIATE, saw: {sorted(set(begins))}"
    )


def _analysis_body(approval_id: str) -> dict[str, object]:
    """A figure run the service can be asked for, with no material behind it."""
    return {
        "root_id": "source:0",
        "path": "one.csv",
        "operator_id": "labcairn.analysis.mean",
        "recipe": "recipe.json",
        "parameters": {},
        "approval_id": approval_id,
    }


def test_an_analysis_run_from_a_foreign_origin_is_refused(client: TestClient) -> None:
    """The route that draws a file is behind the origin guard like every change."""
    response = client.post(
        "/analysis",
        json=_analysis_body(str(new_id())),
        headers={"Origin": FOREIGN_ORIGIN},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


def test_an_analysis_run_without_the_token_is_refused(client: TestClient) -> None:
    """The right origin is not consent to run, and not consent to spend either."""
    response = client.post(
        "/analysis",
        json=_analysis_body(str(new_id())),
        headers={"Origin": OWN_ORIGIN},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_an_analysis_run_reaches_the_layer_and_returns_its_reason(
    client: TestClient, token: str
) -> None:
    """HTTP body -> the layer's request -> the seam's own refusal, in its shape.

    **What this proves and what it does not.** The task under test has no recipe
    file, so the seam answers `recipe_unreadable` — before the consent, and before
    the material. That the layer's reason arrives through the service's refusal
    shape is the plumbing; **it is not a claim that a figure was drawn**, and none
    was. The run's success path at a surface is witnessed where a material exists:
    `tests/test_cli.py::test_the_figure_command_refuses_before_the_run_with_the_layers_reasons`
    walks the same order at the console script, and the seam's own tests cover the
    consent, the operator and the receipts.
    """
    response = client.post(
        "/analysis",
        json=_analysis_body(str(new_id())),
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.RECIPE_UNREADABLE.value


# --------------------------------------------------------------------------- #
# the mentor line's three outlets
# --------------------------------------------------------------------------- #


@pytest.fixture
def chain(env: StoreEnv, workspace_root: Path) -> ChainEnv:
    """A chain: a manuscript with a comment, a project, two versions, an accepted edge.

    **The chain's rows belong to a paper project, not to a task.** The
    scaffolding is the one the chain's own tests use, so the rows this
    route serves are rows the product wrote rather than rows a test made
    up — and the version graph they hang on is a real accepted edge.
    """
    return build_chain(env.store(), workspace_root, comments=(a_comment("201"),))


@pytest.fixture
def chain_client(chain: ChainEnv) -> Iterator[TestClient]:
    """A client over the chain's own task."""
    app = create_app(chain.context, event_source=_StoreEventSource())
    with TestClient(app) as wired:
        yield wired


@pytest.fixture
def ledger_context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    """A task whose material has been ingested, so the ledger can hold records."""
    (workspace_root / "materials" / "groups.csv").write_text(_CSV_TEXT, encoding="utf-8")
    context = _make_context(env, workspace_root)
    ingest_material(context)
    return context


@pytest.fixture
def ledger_client(ledger_context: ApplicationContext) -> Iterator[TestClient]:
    """A client over the task whose ledger holds records."""
    app = create_app(ledger_context, event_source=_StoreEventSource())
    with TestClient(app) as wired:
        yield wired


def _the_advisor_s_comment(chain: ChainEnv, *, issue_key: str) -> str:
    """The advisor's comment, read out of the manuscript and keyed.

    **The product's own path, not a row made up here.** The reader reads
    the comment out of the file and the key is given afterwards, so the row
    the route serves is a row the product wrote — with the words, the
    anchor and the key in it.

    :returns: the comment's own id.
    """
    (event,) = record_feedback(
        chain.context,
        project_id=chain.project_id,
        version_id=chain.version_id,
        now=_MOMENT,
    )
    set_issue_key(
        chain.context,
        feedback_id=event.feedback_id,
        issue_key=issue_key,
        now=_MOMENT,
    )
    return event.feedback_id


def _the_edit(chain: ChainEnv, *, feedback_id: str, edit_action_id: str) -> EditActionRow:
    """The change made in answer to that comment."""
    return EditActionRow(
        edit_action_id=edit_action_id,
        feedback_id=feedback_id,
        version_edge_id=chain.edge_id,
        actor_kind="student",
        actor_id=None,
        grade="observed",
        created_at=_MOMENT,
    )


def _the_response(*, feedback_id: str, edit_action_id: str) -> ResponseLinkRow:
    """The judgement that the change answered the comment."""
    return ResponseLinkRow(
        response_link_id="link-1",
        feedback_id=feedback_id,
        edit_action_id=edit_action_id,
        state="addressed",
        grade="human_verified",
        decided_by="user",
        decided_at=_MOMENT,
        evidence_refs=[edit_action_id],
        created_at=_MOMENT,
    )


def test_the_trajectory_route_carries_the_chain_s_own_facts(
    chain: ChainEnv, chain_client: TestClient
) -> None:
    """The first outlet: the advisor's comments, the edits, and the responses.

    **The words and the anchor travel together.** A role may not put words
    in the advisor's mouth, so a comment is served with the text it was
    written against — and a reader that had only the anchor would be
    reading a place, not a remark.

    **And the state belongs to its comment.** The layer answers with the
    states themselves, so the route asks once per comment: a list of
    states with no comment beside them would leave a reader to guess which
    answer belonged to which question, and a guess is not a fact.
    """
    session = chain.context.store.session
    feedback_id = _the_advisor_s_comment(chain, issue_key="iss-1")
    session.add(_the_edit(chain, feedback_id=feedback_id, edit_action_id="edit-1"))
    session.add(_the_response(feedback_id=feedback_id, edit_action_id="edit-1"))
    session.commit()

    body = chain_client.get("/trajectory", params={"issue_key": "iss-1"}).json()

    assert [comment["issue_key"] for comment in body["comments"]] == ["iss-1"]
    assert body["comments"][0]["comment_text"] == "Define the parameter."
    assert body["comments"][0]["anchor_text"] == PARAGRAPH
    assert [edit["edit_action_id"] for edit in body["edits"]] == ["edit-1"]
    assert body["edits"][0]["feedback_id"] == feedback_id
    assert body["edits"][0]["actor_kind"] == "student"
    assert body["responses"] == [{"feedback_id": feedback_id, "states": ["addressed"]}]


def test_the_trajectory_route_asks_for_no_key_and_serves_nothing(
    chain: ChainEnv, chain_client: TestClient
) -> None:
    """A key the chain holds nothing under is an empty answer, not a refusal.

    **The route does not invent a reading.** The chain holds a comment
    here, under a key nobody asked for — and the answer says the chain
    holds nothing under the keys asked for, rather than answering with the
    comment it happens to hold. A panel that drew a comment the reader
    did not ask for would be a second spelling of the chain, and a reader
    would believe it.
    """
    _the_advisor_s_comment(chain, issue_key="iss-nobody-asked-for")
    body = chain_client.get("/trajectory").json()
    assert body == {"comments": [], "edits": [], "responses": []}


def test_the_graph_route_carries_only_the_accepted_edges(
    chain: ChainEnv, chain_client: TestClient
) -> None:
    """The version graph, as the accepted edges have it.

    **An edge nobody accepted is a proposal, and a proposal may not decide
    an order.** So the unaccepted edge below is absent from the answer
    even though it is in the table and even though it carries the highest
    confidence: a similarity score may never silently decide an order.

    **And the versions are the ones the project holds.** A version the
    project does not hold is absent rather than present — a missing round
    is not a round.
    """
    session = chain.context.store.session
    session.add(
        VersionEdgeRow(
            edge_id="edge-proposed",
            project_id=chain.project_id,
            parent_version_id=chain.second_version_id,
            child_version_id=chain.version_id,
            source="model",
            confidence=0.99,
            evidence_spans=[{"kind": "revision", "text": "revised"}],
            accepted_by=None,
            accepted_at=None,
            edge_version=1,
            superseded_by=None,
            created_at=_MOMENT,
        )
    )
    session.commit()

    response = chain_client.get(
        "/trajectory/graph",
        params={
            "project_id": chain.project_id,
            "version_id": [chain.version_id, chain.second_version_id, "ver-absent"],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert [edge["edge_id"] for edge in body["edges"]] == ["edge-1"]
    assert body["edges"][0]["parent_version_id"] == chain.version_id
    assert body["edges"][0]["child_version_id"] == chain.second_version_id
    assert sorted(body["version_ids"]) == sorted([chain.version_id, chain.second_version_id])


@pytest.fixture
def keyed_chain(env: StoreEnv, workspace_root: Path) -> ChainEnv:
    """A chain with three comments: two of them keyed, and one nobody keyed.

    **The comments are the product's own** — read out of the manuscript by
    the reader — so the rows the route lists are rows the product wrote.
    """
    return build_chain(
        env.store(),
        workspace_root,
        comments=(
            a_comment("201", text="Define the parameter."),
            a_comment("202", text="Name the core."),
            a_comment("203", text="Give the units."),
        ),
    )


@pytest.fixture
def keyed_client(keyed_chain: ChainEnv) -> Iterator[TestClient]:
    """A client over the chain whose comments are keyed.

    **Its own chain, and not the one above**: the scaffolding writes the
    project row itself, so two chains in one store would be two rows
    wearing one name.
    """
    app = create_app(keyed_chain.context, event_source=_StoreEventSource())
    with TestClient(app) as wired:
        yield wired


def _the_keyed_comments(chain: ChainEnv) -> None:
    """The chain's comments, recorded, and two of them keyed.

    **The keys are given out of order on purpose**, so a list that came
    back in the order the rows were written would not pass: the list is
    sorted, and the sort is the point.

    **And one comment is left uncategorised**, because a comment nobody
    keyed is not an issue and must not become one.
    """
    events = record_feedback(
        chain.context,
        project_id=chain.project_id,
        version_id=chain.version_id,
        now=_MOMENT,
    )
    by_text = {event.comment_text: event for event in events}
    set_issue_key(
        chain.context,
        feedback_id=by_text["Define the parameter."].feedback_id,
        issue_key="iss-b",
        now=_MOMENT,
    )
    set_issue_key(
        chain.context,
        feedback_id=by_text["Name the core."].feedback_id,
        issue_key="iss-a",
        now=_MOMENT,
    )


def test_the_issue_keys_route_lists_what_there_is_to_look_at(
    keyed_chain: ChainEnv, keyed_client: TestClient
) -> None:
    """The outlet the panel needed: the chain's issue keys, and nothing else.

    **The list is the chain's own keys, sorted.** The keys are given out of
    order on purpose — the chain holds ``iss-b`` before ``iss-a`` — and the
    answer is sorted, because **the chain's rows carry no time and no
    sequence**: there is no chronology to read an order out of, so an order
    taken from the rows would be the storage engine's and not the chain's.
    A panel that draws the list twice must draw the same thing.

    **And the comment nobody keyed is not in it.** A key is a person's
    judgement and it is given; a comment with no key is uncategorised, and
    the list does not turn it into an issue.

    **And the body carries names and nothing else.** No comment's words, no
    anchored text, no author, no date: **a key says which problem, not what
    the advisor wrote**, and a panel that drew more than the names would be
    drawing a second spelling of the chain.
    """
    _the_keyed_comments(keyed_chain)

    response = keyed_client.get(
        "/trajectory/issue-keys", params={"project_id": keyed_chain.project_id}
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["issue_keys"] == ["iss-a", "iss-b"], (
        "the list is the chain's own keys, sorted, and the comment nobody keyed is not in it"
    )
    assert body["project_id"] == keyed_chain.project_id
    assert set(body) == {"project_id", "issue_keys"}, (
        f"the body carries names and nothing else, and it carries {sorted(body)}"
    )


def test_the_issue_keys_route_refuses_a_project_the_chain_does_not_hold(
    chain: ChainEnv, chain_client: TestClient
) -> None:
    """A project nobody holds is refused by name, not answered with an empty list.

    **An empty list would say the project has no issues**, and that is a
    different fact from *"there is no such project"*: the first is a
    statement about the chain, and the second is a statement about the
    question. A reader who was told the first would believe the project
    exists and has nothing to say.
    """
    _the_advisor_s_comment(chain, issue_key="iss-1")

    response = chain_client.get("/trajectory/issue-keys", params={"project_id": "proj-absent"})

    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.CHAIN_PROJECT_NOT_FOUND.value


def test_the_issue_keys_route_refuses_a_version_that_is_not_the_project_s(
    chain: ChainEnv, chain_client: TestClient
) -> None:
    """A version outside the project is refused rather than ignored.

    **Ignoring it would answer about a chain that is not this one.** The
    caller named a version the project does not hold, and a list that
    quietly dropped it would be a list of a narrower question than the one
    asked — and the caller would not know that.

    **And the project's own version is served.** The refusal is about the
    version that does not belong, not about the route.
    """
    _the_advisor_s_comment(chain, issue_key="iss-1")

    refused = chain_client.get(
        "/trajectory/issue-keys",
        params={"project_id": chain.project_id, "version_id": "ver-of-another-project"},
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["reason"] == ApplicationRefusal.CHAIN_VERSION_NOT_FOUND.value

    served = chain_client.get(
        "/trajectory/issue-keys",
        params={"project_id": chain.project_id, "version_id": chain.version_id},
    )
    assert served.status_code == 200, served.text
    assert served.json()["issue_keys"] == ["iss-1"]


def test_the_guidance_route_carries_the_state_the_scope_the_sources_and_the_cases(
    context: ApplicationContext, client: TestClient
) -> None:
    """The second outlet: a rule with everything a reader needs to judge it.

    **The cases come with the rule.** A counterexample is part of the
    answer and not a footnote beside it, so the route serves it in the
    same read — a workbench that showed a rule without the case against
    it would be showing the rule as though it were the whole truth.

    **And the state is the rule's own.** A rule is a candidate until a
    person confirms it, so the state travels with the rule rather than
    being something the reader has to remember.
    """
    rule = write_guidance_rule_version(
        context,
        RuleDraft(
            rule_id="rule-1",
            version=1,
            issue_type="method_and_hypothesis",
            statement="Name the baseline in the same paragraph as the comparison.",
            rule_context="A results section whose claim is comparative.",
            scope="Empirical papers in this group's field.",
            example="The comment of 2026-03-02 on the ablation paragraph.",
            proposed_by="distil-run-7",
            sources=("iss-gold-a-r1",),
            proposed_at=_MOMENT,
        ),
    )
    write_guidance_counterexample(
        context,
        rule_id=rule.rule_id,
        statement="The ablation paragraph of 2026-03-09 named its baseline.",
        recorded_by="reader-2",
        recorded_at=_MOMENT,
        issue_key="iss-gold-a-r2",
    )
    context.store.session.commit()

    body = client.get("/guidance/rules").json()

    assert len(body) == 1
    served = body[0]
    assert served["rule_id"] == "rule-1"
    assert served["state"] == "candidate"
    assert served["scope"] == "Empirical papers in this group's field."
    assert served["sources"] == ["iss-gold-a-r1"]
    assert len(served["counterexamples"]) == 1
    assert (
        served["counterexamples"][0]["statement"]
        == "The ablation paragraph of 2026-03-09 named its baseline."
    )
    assert served["counterexamples"][0]["recorded_by"] == "reader-2"


def test_one_rule_is_served_with_its_own_cases(
    context: ApplicationContext, client: TestClient
) -> None:
    """One rule, by its own id — and the cases travel with it.

    **The same read, asked about one rule.** The counterexamples are not
    a second request here, and a route that served the rule without them
    would be serving half the answer.
    """
    rule = write_guidance_rule_version(
        context,
        RuleDraft(
            rule_id="rule-1",
            version=1,
            issue_type="figures",
            statement="A figure's caption states what the axes are.",
            rule_context="A figure a reader cannot read without the caption.",
            scope="Every figure in the group's papers.",
            example="The figure of 2026-03-11.",
            proposed_by="distil-run-9",
            sources=("iss-gold-a-r3",),
            proposed_at=_MOMENT,
        ),
    )
    write_guidance_counterexample(
        context,
        rule_id=rule.rule_id,
        statement="The axis label of 2026-04-02 carried its unit instead.",
        recorded_by="reader-3",
        recorded_at=_MOMENT,
        issue_key=None,
    )
    context.store.session.commit()

    response = client.get(f"/guidance/rules/{rule.rule_id}")
    assert response.status_code == 200, response.text
    served = response.json()
    assert served["rule_id"] == "rule-1"
    assert served["issue_type"] == "figures"
    assert len(served["counterexamples"]) == 1
    assert served["counterexamples"][0]["recorded_by"] == "reader-3"


def test_a_rule_that_is_not_there_is_refused_by_name(client: TestClient) -> None:
    """A rule nobody proposed is refused, with a reason a script can branch on.

    **An empty rule would be a lie.** A rule with no statement, no scope
    and no sources is exactly the row the work order forbids, and
    answering with one would put it on the screen as though a person had
    written it.
    """
    response = client.get("/guidance/rules/rule-nobody-proposed")
    assert response.status_code == 403
    assert response.json()["reason"] == ApplicationRefusal.GUIDANCE_RULE_NOT_FOUND.value


def _the_first_address(context: ApplicationContext) -> tuple[str, str]:
    """The id of the ingested material, and one address in it."""
    source_id = ""
    for view in list_sources(context):
        if view.source.relative_path.endswith("groups.csv"):
            source_id = view.source.source_id
            break
    assert source_id, "the task holds no groups.csv"
    address = list_source_addresses(context, source_id)[0]
    return source_id, address.locator_key


def test_the_records_route_carries_whose_words_each_record_is(
    ledger_context: ApplicationContext, ledger_client: TestClient
) -> None:
    """The third outlet: the ledger's own records, each saying whose words it is.

    **The model's proposal and the person's attestation are told apart.**
    A workbench that could not tell them apart would show a model's
    answer as though a person had stood behind it — and the two creators
    exist for exactly that reason.

    **And the person is named.** The record's own creator field says "a
    person"; the attestation's entry says *which* one, and a reader told
    only that somebody signed is told nothing.
    """
    source_id, locator_key = _the_first_address(ledger_context)
    claim = record_claim(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The control group measured 4.253.",
            span="The control group measured 4.253.",
        ),
    )
    attest_claim(
        ledger_context,
        claim.record.evidence_id,
        user_id="reader-2",
        note="I measured this myself.",
    )
    record_model_proposal(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The treated group measured 5.101.",
            span="The treated group measured 5.101.",
        ),
    )
    ledger_context.store.session.commit()

    body = ledger_client.get("/records").json()

    by_creator = {record["created_by"]: record for record in body}
    assert set(by_creator) == {"user", "model_proposal"}
    assert by_creator["user"]["status"] == "user_attested"
    assert by_creator["model_proposal"]["status"] == "planned"
    assert by_creator["user"]["verification_log"][0]["checker_id"] == "reader-2"
    assert by_creator["model_proposal"]["verification_log"] == []


# --------------------------------------------------------------------------- #
# the two evidence acts: extraction and acceptance
# --------------------------------------------------------------------------- #

_EXTRACTION_DESTINATION = "https://model.example"
_EXTRACTION_SUBJECT = "proj-extract-1"


def _the_first_address_text(context: ApplicationContext, source_id: str, locator_key: str) -> str:
    """The ledger's stored text at the first address, for a grounded quotation."""
    return next(
        address.text
        for address in list_source_addresses(context, source_id)
        if address.locator_key == locator_key
    )


def _extraction_request(context: ApplicationContext) -> ExtractClaimRequest:
    source_id, locator_key = _the_first_address(context)
    return ExtractClaimRequest(
        source_id=source_id,
        locator_key=locator_key,
        user_id="the-advisor",
        provider="fake",
        model="scripted",
        destination=_EXTRACTION_DESTINATION,
        subject_ref=_EXTRACTION_SUBJECT,
    )


def _the_material_grant() -> Grant:
    return Grant(
        grant_id="g-extract-1",
        subject_ref=_EXTRACTION_SUBJECT,
        permission="external_transmit",
        purpose="transmit",
        scope="groups.csv",
        destination=_EXTRACTION_DESTINATION,
        granted_by="Dr. Chen",
        granted_at=_MOMENT,
        expires_at=None,
        state="active",
        withdrawn_at=None,
        withdrawn_by=None,
        withdrawal_reason=None,
    )


def _approved_extraction(context: ApplicationContext, request: ExtractClaimRequest) -> str:
    """An approval asked for with the extraction's own arguments, and granted."""
    asked = request_approval(
        context,
        ApprovalRequest(use=claim_extraction_use(context, request), expires_at=_FUTURE),
        now=_MOMENT,
    )
    grant_approval(context, asked.approval.approval_id, now=_MOMENT)
    return str(asked.approval.approval_id)


def _probed_for_extraction() -> ProviderCapabilities:
    """A probe record that licenses prompted structured output and nothing else.

    An extraction asks for a schema, so an unprobed provider is refused with
    ``model_schema_unprobed`` before anything is sent — the capability gate's
    own rule, not this test's.
    """
    outcomes = {
        capability: (
            CapabilityOutcome.OK
            if capability is Capability.STRUCTURED_OUTPUT_PROMPTED
            else CapabilityOutcome.UNSUPPORTED
        )
        for capability in ALL_CAPABILITIES
    }
    return ProviderCapabilities.from_outcomes(
        endpoint_fingerprint="fp-" + "e" * 16,
        model="scripted",
        protocol="openai-chat",
        outcomes=outcomes,
        unsupported_reason=dict.fromkeys(
            ALL_CAPABILITIES, "the probe asked and it did not do the thing"
        ),
    )


def _invocation(claim: str, quote: str) -> ModelInvocation:
    """One call's record, in the provider layer's wire form."""
    return ModelInvocation(
        answer=claim,
        provider="fake",
        model="scripted",
        exchanges=(
            {
                "provider": "fake",
                "model": "scripted",
                "transcript_step": "claim-extraction",
                "prompt_digest": "a" * 64,
                "tool_names": [],
                "outbound": {"destination": _EXTRACTION_DESTINATION, "digest": "b" * 64},
                "provider_attempts": 1,
                "observed_at": _MOMENT.isoformat(),
                "usage_input": {"kind": "known", "tokens": 120},
                "usage_output": {"kind": "known", "tokens": 40},
            },
        ),
        credential_fingerprint="fp-" + "c" * 16,
        cost_micros=1200,
        structured={"text": claim, "quote": quote},
    )


def _scripted_backend(claim: str, quote: str) -> ClaimExtractionBackend:
    """A provider that answers with the claim and the quotation it was asked for."""

    def send(prompt: str) -> ModelInvocation:
        assert quote in prompt, "the material the approval covers is what was sent"
        return _invocation(claim, quote)

    return ClaimExtractionBackend(
        send=send,
        grants=(_the_material_grant(),),
        capabilities=_probed_for_extraction(),
    )


def _extraction_body(request: ExtractClaimRequest, approval_id: str | None) -> dict[str, str]:
    body = {
        "source_id": request.source_id,
        "locator_key": request.locator_key,
        "user_id": request.user_id,
        "provider": request.provider,
        "model": request.model,
        "destination": request.destination,
        "subject_ref": request.subject_ref,
    }
    if approval_id is not None:
        body["approval_id"] = approval_id
    return body


def test_an_extraction_writes_a_model_proposal_and_never_a_persons_claim(
    ledger_context: ApplicationContext,
) -> None:
    """The owner's first decision: extraction is always a proposal.

    **Even when a person pressed the button, the record is the model's.** The
    proposal says ``created_by=model_proposal``, names the model that answered
    in ``created_by_id``, and stays ``planned``; no record with
    ``created_by=user`` is written. A proposal that carried the person's name
    would be the second spelling of "whose words this is" that ADR-0016
    exists to prevent.
    """
    request = _extraction_request(ledger_context)
    quote = _the_first_address_text(ledger_context, request.source_id, request.locator_key)
    approval_id = _approved_extraction(ledger_context, request)
    app = create_app(
        ledger_context,
        event_source=_StoreEventSource(),
        claim_extraction=_scripted_backend("The control group measured 4.253.", quote),
    )
    with TestClient(app) as client:
        authorization = _authorization(client.get("/session").json()["token"])
        response = client.post(
            "/claims/extract",
            json=_extraction_body(request, approval_id),
            headers=authorization,
        )
        assert response.status_code == 201, response.text
        records = client.get("/records").json()

    record = response.json()["record"]
    assert record["created_by"] == "model_proposal"
    assert record["created_by_id"] == "fake:scripted", (
        "the proposal names the model that answered, not the person who pressed the button"
    )
    assert record["status"] == "planned"
    assert record["text"] == "The control group measured 4.253."
    assert record["extracted_span"] == quote, "the proposal is bound to the quotation"
    assert [item["created_by"] for item in records] == ["model_proposal"], (
        "the extraction wrote no person's claim"
    )


def test_accepting_a_proposal_supersedes_it_and_attests_the_persons_record(
    ledger_context: ApplicationContext, ledger_client: TestClient
) -> None:
    """The route calls the layer's own settlement, and the layer's own result is served.

    **The proposal is kept and marked, and the person's record is what a report
    may cite.** ``user_id`` is a self-reported string: this one names an
    account that does not exist, and the settlement still happens — the
    product keeps no accounts and proves no identity.
    """
    source_id, locator_key = _the_first_address(ledger_context)
    proposed = record_model_proposal(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The control group measured 4.253.",
        ),
        now=_MOMENT,
    )
    ledger_context.store.session.commit()

    authorization = _authorization(ledger_client.get("/session").json()["token"])
    response = ledger_client.post(
        f"/records/{proposed.record.evidence_id}/accept",
        json={"user_id": "an-account-that-does-not-exist", "verdict": "confirmed", "note": ""},
        headers=authorization,
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["verdict"] == "confirmed"
    assert body["proposal"]["superseded_by"] == body["confirmation"]["evidence_id"]
    assert body["proposal"]["status"] == "planned", "the proposal is not promoted"
    assert body["confirmation"]["created_by"] == "user"
    assert body["confirmation"]["created_by_id"] == "an-account-that-does-not-exist"
    assert body["confirmation"]["status"] == "user_attested"
    assert body["confirmation"]["text"] == "The control group measured 4.253.", (
        "acceptance is as-is: the person's record carries the proposal's words"
    )


def test_a_dispute_without_a_note_is_refused_and_writes_nothing(
    ledger_context: ApplicationContext, ledger_client: TestClient
) -> None:
    """A disagreement nobody states is an accusation with no content."""
    source_id, locator_key = _the_first_address(ledger_context)
    proposed = record_model_proposal(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The control group measured 4.253.",
        ),
        now=_MOMENT,
    )
    ledger_context.store.session.commit()

    authorization = _authorization(ledger_client.get("/session").json()["token"])
    response = ledger_client.post(
        f"/records/{proposed.record.evidence_id}/accept",
        json={"user_id": "the-advisor", "verdict": "disputed", "note": "  "},
        headers=authorization,
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.PROPOSAL_NOTE_MISSING.value

    kept = next(
        record
        for record in ledger_client.get("/records").json()
        if record["evidence_id"] == proposed.record.evidence_id
    )
    assert kept["superseded_by"] is None, "a refused settlement leaves the proposal unsettled"


def test_a_confirmation_that_carries_a_note_is_refused(
    ledger_context: ApplicationContext, ledger_client: TestClient
) -> None:
    """Acceptance is as-is; a confirmation with a correction is an amendment."""
    source_id, locator_key = _the_first_address(ledger_context)
    proposed = record_model_proposal(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The control group measured 4.253.",
        ),
        now=_MOMENT,
    )
    ledger_context.store.session.commit()

    authorization = _authorization(ledger_client.get("/session").json()["token"])
    response = ledger_client.post(
        f"/records/{proposed.record.evidence_id}/accept",
        json={"user_id": "the-advisor", "verdict": "confirmed", "note": "I would say 4.2."},
        headers=authorization,
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.PROPOSAL_NOTE_UNEXPECTED.value


def test_a_proposal_whose_source_changed_is_refused_at_acceptance(
    ledger_context: ApplicationContext, ledger_client: TestClient
) -> None:
    """C1's question, asked at the act that makes the person's record citable.

    The proposal was written against one set of bytes; the source is
    re-ingested with different bytes; accepting would attest words the
    proposal was not written about, so the settlement is refused and the
    proposal stays unsettled.
    """
    source_id, locator_key = _the_first_address(ledger_context)
    proposed = record_model_proposal(
        ledger_context,
        ClaimRequest(
            source_id=source_id,
            locator_key=locator_key,
            text="The control group measured 4.253.",
        ),
        now=_MOMENT,
    )
    ledger_context.store.session.commit()
    before = next(
        view.source.content_sha256
        for view in list_sources(ledger_context)
        if view.source.source_id == source_id
    )

    material = ledger_context.workspace.selected_root / "materials" / "groups.csv"
    material.write_text("group,mean\ncontrol,9.999\ntreated,9.999\n", encoding="utf-8")
    ingest_material(ledger_context)
    ledger_context.store.session.commit()
    after = next(
        view.source.content_sha256
        for view in list_sources(ledger_context)
        if view.source.source_id == source_id
    )
    assert after != before, "the source's recorded bytes moved"
    ledger_context.store.session.rollback()

    authorization = _authorization(ledger_client.get("/session").json()["token"])
    response = ledger_client.post(
        f"/records/{proposed.record.evidence_id}/accept",
        json={"user_id": "the-advisor", "verdict": "confirmed", "note": ""},
        headers=authorization,
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.SOURCE_DRIFTED.value

    kept = next(
        record
        for record in ledger_client.get("/records").json()
        if record["evidence_id"] == proposed.record.evidence_id
    )
    assert kept["superseded_by"] is None


def test_an_extraction_with_no_provider_is_refused_and_writes_nothing(
    ledger_context: ApplicationContext,
) -> None:
    """No provider, no extraction — never an empty or invented proposal."""
    request = ExtractClaimRequest(
        source_id="src-0000000000000000",
        locator_key="k=0:csv",
        user_id="the-advisor",
        provider="fake",
        model="scripted",
        destination=_EXTRACTION_DESTINATION,
        subject_ref=_EXTRACTION_SUBJECT,
    )
    app = create_app(ledger_context, event_source=_StoreEventSource())
    with TestClient(app) as client:
        authorization = _authorization(client.get("/session").json()["token"])
        response = client.post(
            "/claims/extract",
            json=_extraction_body(request, None),
            headers=authorization,
        )
        records = client.get("/records").json()

    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.CLAIM_EXTRACTION_NO_PROVIDER.value
    assert records == []


def test_an_extraction_with_no_approval_is_refused_before_anything_is_asked(
    ledger_context: ApplicationContext,
) -> None:
    """A model call may only be spent with an approval; this operation asks for none."""
    request = ExtractClaimRequest(
        source_id="src-0000000000000000",
        locator_key="k=0:csv",
        user_id="the-advisor",
        provider="fake",
        model="scripted",
        destination=_EXTRACTION_DESTINATION,
        subject_ref=_EXTRACTION_SUBJECT,
    )
    quote = "a quotation the provider would have been asked about"
    asked: list[str] = []

    def send(prompt: str) -> ModelInvocation:
        asked.append(prompt)
        return _invocation("unused", quote)

    app = create_app(
        ledger_context,
        event_source=_StoreEventSource(),
        claim_extraction=ClaimExtractionBackend(send=send, grants=(_the_material_grant(),)),
    )
    with TestClient(app) as client:
        authorization = _authorization(client.get("/session").json()["token"])
        response = client.post(
            "/claims/extract",
            json=_extraction_body(request, None),
            headers=authorization,
        )
        records = client.get("/records").json()

    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.APPROVAL_MISSING.value
    assert asked == [], "nothing was asked of the provider"
    assert records == []


def test_the_records_route_is_refused_when_the_policy_denies_the_task_s_area(
    ledger_context: ApplicationContext,
) -> None:
    """The read of the task's own records is guarded, and the refusal is machine-readable.

    **The records belong to the task, so the policy is asked about the
    task's own area** — the same resource, and the same question, that
    the task's state is read under. A reading that asked nothing would
    serve one task's records to a reader the policy refused, and the
    refusal it answers with is a reason a script can branch on.
    """
    denied = replace(ledger_context, policy=_deny_all())
    app = create_app(denied, event_source=_StoreEventSource())
    with TestClient(app) as refused:
        response = refused.get("/records")
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.PERMISSION_DENIED.value


def test_the_mentor_line_s_routes_ask_no_permission_of_the_task_s_area(
    chain: ChainEnv,
) -> None:
    """The chain's rows name no path, so the routes ask no permission of the task's area.

    **A guard here would be a guard on the wrong question.** The chain's
    rows belong to a paper project and name no path of their own, so the
    permission that governs what a reader may be shown is the permission on
    the material, and it is asked where the material is named (ADR-0003
    C5). **A task-area check here would refuse a reader who may read the
    material**, and the retrieval's own witness already pins that the
    memory is read for exactly such a reader.

    **The rule memory's rows are the same case.** They name no path
    either, so the route that serves them is refused by nothing but the
    layer's own refusals — and a rule that is not there is refused by
    name, as its own witness says.
    """
    _the_advisor_s_comment(chain, issue_key="iss-1")
    denied = replace(chain.context, policy=_deny_all())
    app = create_app(denied, event_source=_StoreEventSource())
    with TestClient(app) as refused:
        trajectory = refused.get("/trajectory", params={"issue_key": "iss-1"})
        guidance = refused.get("/guidance/rules")
    assert trajectory.status_code == 200, trajectory.text
    assert [comment["issue_key"] for comment in trajectory.json()["comments"]] == ["iss-1"]
    assert guidance.status_code == 200, guidance.text


def test_the_service_carries_the_mentor_line_s_routes(
    context: ApplicationContext,
) -> None:
    """The routes the work order asked for are on the running service.

    **Building the app is the step that builds a schema for every response
    model the service carries**, so this asserts two things at once: that
    the service starts, and that these routes are on it. A route that is
    defined but not mounted is a route that is not there, and a reader
    asking "does the service carry these?" deserves an answer that is not
    inferred from another test's outcome.

    **And the contract carries them too**, because the workbench's types
    are generated from the contract's document — a route the contract does
    not name is a route the front end cannot have a type for.
    """
    app = create_app(context, event_source=_StoreEventSource())
    served = set(app.openapi()["paths"])
    contracted = set(contract_app().openapi()["paths"])
    for path in (
        "/trajectory",
        "/trajectory/graph",
        "/trajectory/issue-keys",
        "/guidance/rules",
        "/guidance/rules/{rule_id}",
        "/guidance/rules/{rule_id}/confirm",
        "/records",
    ):
        assert path in served, f"{path} is not on the service"
        assert path in contracted, f"{path} is not in the contract"


def test_the_contract_carries_the_mentor_line_s_shapes() -> None:
    """The three outlets' shapes are in the contract, and the front end gets them.

    **A shape the contract does not carry is a shape a view would have to
    invent** — and a view that invented one would be showing the reader
    something the service never said.
    """
    schemas = contract_app().openapi()["components"]["schemas"]
    for name in (
        # The rule memory's own rule, and the case against it.
        "GuidanceRule",
        "RuleCounterexample",
        # The door a person settles a rule through, and the verdict it takes.
        "GuidanceRuleVerdictBody",
        # The ledger's own record, and the entry in its log.
        "EvidenceRecord",
        "VerificationRecord",
        # The one shape the API composes, and the tie it adds.
        "Trajectory",
        "CommentResponses",
        # The list of names the panel draws, and the scope it is about.
        "IssueKeys",
    ):
        assert name in schemas, f"{name} is not in the contract"


# --------------------------------------------------------------------------- #
# the guidance door
# --------------------------------------------------------------------------- #


@pytest.fixture
def candidate_rule(context: ApplicationContext) -> GuidanceRule:
    """A candidate rule in the memory, proposed by a distillation run.

    **Written through the layer, and not through the service**, because the
    service's half of the door is the settling and not the proposing: a rule
    is a candidate until a person says otherwise, and the rule under test is
    a candidate.

    **It carries a case against it**, because a rule the door serves without
    its cases would be a rule served as though it were the whole truth — and
    a witness that only ever saw a rule with nothing against it would not
    notice.

    **The write is committed here**, so the request that follows reads a row
    the store holds rather than a row the test's own session is holding —
    and so the session's transaction is closed before the service asks for
    the write lock.
    """
    rule = write_guidance_rule_version(
        context,
        RuleDraft(
            rule_id="rule-1",
            version=1,
            issue_type="figures",
            statement="A figure's caption states what the axes are.",
            rule_context="A figure a reader cannot read without the caption.",
            scope="Every figure in the group's papers.",
            example="The figure of 2026-03-11.",
            proposed_by="distil-run-7",
            sources=("iss-gold-a-r1",),
            proposed_at=_MOMENT,
        ),
    )
    write_guidance_counterexample(
        context,
        rule_id=rule.rule_id,
        statement="The figure of 2026-03-20 carried its unit in the axis label.",
        recorded_by="reader-2",
        recorded_at=_MOMENT,
        issue_key="iss-gold-a-r2",
    )
    context.store.session.commit()
    return rule


def _verdict(
    client: TestClient,
    token: str,
    rule_id: str,
    body: dict[str, Any],
) -> Any:
    """The door, asked over the wire the way a client asks it."""
    return client.post(
        f"/guidance/rules/{rule_id}/confirm",
        json=body,
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )


def test_the_guidance_door_confirms_a_rule_and_the_rule_says_so(
    context: ApplicationContext,
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """The door's first door: a second reader's confirmation lands.

    **The answer is the rule itself** — its state, its scope, its sources,
    its cases and the reader's name — so a workbench that draws the answer
    draws the rule and not a second spelling of it. **And the rule the
    service serves afterwards says the same thing**, because the write is
    the write and not a copy of one.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "confirmed", "user_id": "the-advisor"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["rule_id"] == "rule-1"
    assert body["state"] == "confirmed"
    assert body["confirmed_by"] == "the-advisor"
    assert body["proposed_by"] == "distil-run-7"
    assert body["sources"] == ["iss-gold-a-r1"]

    served = client.get(f"/guidance/rules/{candidate_rule.rule_id}")
    assert served.status_code == 200, served.text
    assert served.json() == body


def test_the_guidance_door_serves_the_layers_own_rule(
    context: ApplicationContext,
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """The route's body is the memory's rule, in the layer's bytes.

    **The comparison is with the model's own rendering**, not with a
    hand-written dictionary: a route that spelled the rule a second time
    would carry the same fields and would not carry these bytes.
    """
    from pydantic import TypeAdapter

    from labcairn.guidance.models import GuidanceRule

    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "confirmed", "user_id": "the-advisor"},
    )
    assert response.status_code == 200, response.text

    stored = read_guidance_rule(context, rule_id=candidate_rule.rule_id)
    context.store.session.commit()
    assert response.content.decode("utf-8") == TypeAdapter(GuidanceRule).dump_json(stored).decode(
        "utf-8"
    )


def test_the_guidance_door_refuses_the_proposer(
    context: ApplicationContext,
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """The second-reader rule, at the route: one person reading twice is one reading.

    **This is the acceptance clause, at the service's door.** Whoever
    proposed a rule cannot be the one who confirms it, and the refusal says
    who was missing — so the caller learns that the rule needs *another*
    reader.

    **And nothing is written.** A refusal that moved the rule would be a
    refusal that did the thing it refused.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "confirmed", "user_id": "distil-run-7"},
    )

    assert response.status_code == 403, response.text
    body = response.json()
    assert body["reason"] == ApplicationRefusal.GUIDANCE_CONFIRMER_IS_PROPOSER.value
    assert "distil-run-7" in body["message"]

    served = client.get(f"/guidance/rules/{candidate_rule.rule_id}")
    assert served.status_code == 200, served.text
    assert served.json()["state"] == "candidate"
    assert served.json()["confirmed_by"] is None


def test_the_guidance_door_refuses_a_verdict_outside_the_vocabulary(
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """The contract's own closed vocabulary, refused by the contract.

    **The verdict is a type in the request body, so the service refuses a
    word it does not accept and names the two it does** — and the front
    end's generated types say the same, because they are generated from the
    same document.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "maybe", "user_id": "the-advisor"},
    )

    assert response.status_code == 422, response.text
    detail = response.json()["detail"][0]
    assert detail["loc"] == ["body", "verdict"]
    assert "confirmed" in detail["msg"]
    assert "disputed" in detail["msg"]


def test_the_guidance_door_refuses_a_person_nobody_names(
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """A confirmation nobody signs is not a confirmation.

    **The route refuses it before the memory is asked**, because the
    memory's own write would fail the schema's check on the row — and a
    constraint error out of the middle of a transaction is a crash.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "confirmed", "user_id": "   "},
    )

    assert response.status_code == 403, response.text
    body = response.json()
    assert body["reason"] == ApplicationRefusal.ARGUMENTS_INVALID.value
    assert "nobody signs" in body["message"]


def test_the_guidance_door_refuses_a_reason_it_cannot_keep(
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """A reason belongs to a dispute, and a confirmation cannot keep one.

    **The route refuses it rather than dropping it**, because the memory
    holds no reason on a rule that stands — so a reason given with a
    confirmation would be accepted and then lost, and a client that
    believed it was recorded would be wrong.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {
            "verdict": "confirmed",
            "user_id": "the-advisor",
            "reason": "I read it against the table.",
        },
    )

    assert response.status_code == 403, response.text
    body = response.json()
    assert body["reason"] == ApplicationRefusal.ARGUMENTS_INVALID.value
    assert "a reason belongs to a dispute" in body["message"]


def test_the_guidance_door_refuses_a_rule_that_is_not_there(
    client: TestClient,
    token: str,
) -> None:
    """A rule nobody proposed is refused by name, not answered with an empty one.

    **The memory's own reason**, rendered the way the service renders every
    other refusal, so a caller that asked for a rule which does not exist
    learns that and not a rule that looks like a rule.
    """
    response = _verdict(
        client,
        token,
        "rule-nobody-proposed",
        {"verdict": "confirmed", "user_id": "the-advisor"},
    )

    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.GUIDANCE_RULE_NOT_FOUND.value


def test_the_guidance_door_refuses_a_dispute_without_a_reason(
    context: ApplicationContext,
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """A dispute without a reason is a shrug, and the memory refuses one.

    **The reason is the memory's business, and the refusal is the
    memory's** — the route asks it rather than ruling on the reason itself.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {"verdict": "disputed", "user_id": "reader-2"},
    )

    assert response.status_code == 403, response.text
    assert response.json()["reason"] == ApplicationRefusal.GUIDANCE_RESOLUTION_WITHOUT_REASON.value

    served = client.get(f"/guidance/rules/{candidate_rule.rule_id}")
    assert served.status_code == 200, served.text
    assert served.json()["state"] == "candidate"


def test_the_guidance_door_disputes_a_rule(
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """A dispute moves the rule, and the reason travels with it.

    **The dispute is not a retraction.** The rule stays in the memory, in
    the ``disputed`` state, with the case against it — and the reason the
    person gave is on the rule.
    """
    response = _verdict(
        client,
        token,
        candidate_rule.rule_id,
        {
            "verdict": "disputed",
            "user_id": "reader-2",
            "reason": "The ablation paragraph of 2026-03-09 named its baseline.",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "disputed"
    assert body["resolution_reason"] == "The ablation paragraph of 2026-03-09 named its baseline."


def test_the_guidance_door_needs_the_session_token(
    client: TestClient,
    candidate_rule: GuidanceRule,
) -> None:
    """The door changes something, so the session token is asked for.

    **The right origin is not consent to act**, and the refusal is the
    guard's own — the same one every other mutating route answers with.
    """
    response = client.post(
        f"/guidance/rules/{candidate_rule.rule_id}/confirm",
        json={"verdict": "confirmed", "user_id": "the-advisor"},
        headers={"Origin": OWN_ORIGIN},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_the_guidance_door_is_refused_from_a_foreign_origin(
    client: TestClient,
    token: str,
    candidate_rule: GuidanceRule,
) -> None:
    """A page on another site cannot settle a rule.

    **The token does not get past the origin**, and the origin is checked
    before the session is read — so a refusal here says nothing about the
    token and everything about the page that asked.
    """
    response = client.post(
        f"/guidance/rules/{candidate_rule.rule_id}/confirm",
        json={"verdict": "confirmed", "user_id": "the-advisor"},
        headers={"Origin": FOREIGN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value


# --------------------------------------------------------------------------- #
# selecting the task the service is bound to
# --------------------------------------------------------------------------- #


def _another_task(env: StoreEnv, workspace_root: Path) -> Any:
    """A second task in the same store, so a selection has somewhere to go."""
    created = create_task(
        store=env.store(),
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="The other task",
        goal=TaskGoal(
            objective="Check the second observation.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return created.task


def _selecting() -> Any:
    """A selector that binds the workspace and validates the task.

    The same shape the CLI wires to the service, without the workspace file:
    the route's property is that it asks the port and adopts what the port
    returns, and the port's own persistence is watched in the live-service
    test where a real workspace exists.
    """

    def select(
        base: ApplicationContext,
        request_context: ApplicationContext,
        task_id: TaskId,
    ) -> ApplicationContext:
        workspace = replace(request_context.workspace, task_id=task_id)
        read_task_state(replace(request_context, workspace=workspace))
        return replace(base, workspace=workspace)

    return select


def test_selecting_a_task_binds_the_service_to_it(
    env: StoreEnv,
    workspace_root: Path,
    context: ApplicationContext,
) -> None:
    """The service answers about the task the selection named.

    The response is the service's own binding, and the reads after it are
    about the new task — so the property is checked on the wire and not on
    the context the test handed in.
    """
    other = _another_task(env, workspace_root)
    app = create_app(context, select_task=_selecting())
    with TestClient(app) as wired:
        token = str(wired.get("/session").json()["token"])
        response = wired.post(
            "/task/select",
            json={"task_id": str(other.task_id)},
            headers={"Origin": OWN_ORIGIN, **_authorization(token)},
        )

        assert response.status_code == 200, response.text
        assert response.json()["task_id"] == str(other.task_id)

        state = wired.get("/task").json()
        assert state["task"]["task_id"] == str(other.task_id)
        assert state["task"]["title"] == "The other task"
        assert wired.get("/health").json()["task_id"] == str(other.task_id)

        # The other task is still in the store, and still listed: a selection
        # decides which one is current, and does not hide or remove the rest.
        listed = {task["task_id"] for task in wired.get("/tasks").json()}
        assert listed == {str(other.task_id), str(context.task_id)}


def test_selecting_a_task_the_store_does_not_hold_is_refused(
    env: StoreEnv,
    workspace_root: Path,
    context: ApplicationContext,
) -> None:
    """A mistyped id moves nothing.

    **The binding is read back after the refusal**, because the property is
    that the service is still bound to the task it was bound to — a route
    that answered 403 after already moving would pass a test that only read
    the status code.
    """
    del env, workspace_root
    app = create_app(context, select_task=_selecting())
    with TestClient(app) as wired:
        token = str(wired.get("/session").json()["token"])
        response = wired.post(
            "/task/select",
            json={"task_id": str(new_id())},
            headers={"Origin": OWN_ORIGIN, **_authorization(token)},
        )

        assert response.status_code == 403
        assert response.json()["reason"] == ApplicationRefusal.TASK_NOT_FOUND.value
        assert wired.get("/health").json()["task_id"] == str(context.task_id)


def test_selecting_a_malformed_task_id_is_the_layers_refusal(
    client: TestClient,
    token: str,
) -> None:
    """A string that is not a task id is ``arguments_invalid``.

    The reason is the layer's and not the schema's: the caller supplied one
    field, and a caller that branches on the service's reasons should not
    have to branch on a second shape for it.
    """
    response = client.post(
        "/task/select",
        json={"task_id": "not-a-task-id"},
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == ApplicationRefusal.ARGUMENTS_INVALID.value


def test_an_unwired_selection_refuses_rather_than_pretending(
    client: TestClient,
    token: str,
    context: ApplicationContext,
) -> None:
    """A service with no selector says so, in the layer's vocabulary.

    The fixture's app is built without one. The refusal is ``not_implemented``
    and not a 200: a service that said it had selected a task and stayed on
    the old one would be lying about its own binding.
    """
    response = client.post(
        "/task/select",
        json={"task_id": str(new_id())},
        headers={"Origin": OWN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == ApplicationRefusal.NOT_IMPLEMENTED.value
    assert client.get("/health").json()["task_id"] == str(context.task_id)


def test_selecting_a_task_needs_the_session_token(client: TestClient) -> None:
    """The selection changes what later requests are about, so it is a change."""
    response = client.post(
        "/task/select",
        json={"task_id": str(new_id())},
        headers={"Origin": OWN_ORIGIN},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == GuardRefusal.SESSION_REQUIRED.value


def test_selecting_a_task_from_a_foreign_origin_is_refused(client: TestClient, token: str) -> None:
    """A page on another site cannot move the workspace's selection."""
    response = client.post(
        "/task/select",
        json={"task_id": str(new_id())},
        headers={"Origin": FOREIGN_ORIGIN, **_authorization(token)},
    )
    assert response.status_code == 403
    assert response.json()["reason"] == GuardRefusal.ORIGIN_REFUSED.value

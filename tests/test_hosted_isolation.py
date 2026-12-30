"""Tenant isolation at the API, including writes and anonymous requests."""

from __future__ import annotations

import contextlib
import shutil
import sqlite3
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from hosted_support import HostedHarness, build_hosted
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.accounts.service import ACCOUNT_SESSION_COOKIE, ACCOUNT_SESSION_HEADER

pytestmark = pytest.mark.integration

env = _shared_env


@pytest.fixture(scope="module")
def hosted(
    tmp_path_factory: pytest.TempPathFactory,
    migrated_database_template: Path,
) -> Iterator[HostedHarness]:
    """One hosted harness for the module, so its setup is paid once."""
    from labcairn.db import create_db_engine, create_session_factory

    root = tmp_path_factory.mktemp("hosted-isolation")
    db_path = root / "labcairn.db"
    shutil.copyfile(migrated_database_template, db_path)
    engine = create_db_engine(db_path)
    factory = create_session_factory(engine)
    session = factory()
    store_env = StoreEnv(db_path=db_path, engine=engine, factory=factory, session=session)
    try:
        with build_hosted(root / "hosted", store_env) as harness:
            yield harness
    finally:
        session.close()
        engine.dispose()


def _ids(response: Any, key: str) -> set[str]:
    assert response.status_code == 200, response.text
    return {row[key] for row in response.json()}


def test_each_organization_reads_only_its_own_projects(hosted: HostedHarness) -> None:
    assert _ids(hosted.get("/projects", hosted.first.session), "project_id") == {
        hosted.first.project_id
    }
    assert _ids(hosted.get("/projects", hosted.second.session), "project_id") == {
        hosted.second.project_id
    }


def test_a_hosted_read_does_not_wait_for_a_writer(hosted: HostedHarness) -> None:
    """A hosted GET reads the tenant file on the read-only engine, not the write lock."""
    path = hosted.stores.store_path(hosted.first.organization_id)
    locked = threading.Event()
    release = threading.Event()

    def hold() -> None:
        holder = sqlite3.connect(str(path), timeout=5.0, isolation_level=None)
        try:
            holder.execute("BEGIN IMMEDIATE")
            locked.set()
            release.wait(5.0)
            holder.rollback()
        finally:
            holder.close()

    thread = threading.Thread(target=hold)
    thread.start()
    try:
        assert locked.wait(5.0), "the holder did not take the tenant write lock"
        started = time.perf_counter()
        response = hosted.get("/projects", hosted.first.session)
        elapsed_ms = (time.perf_counter() - started) * 1000
        assert response.status_code == 200, response.text
        assert elapsed_ms < 100.0, (
            f"the hosted GET waited {elapsed_ms:.1f} ms behind a tenant writer; "
            "a read must not wait for SQLite's write lock"
        )
    finally:
        release.set()
        thread.join(timeout=5.0)


def test_each_organization_reads_only_its_own_conversations(hosted: HostedHarness) -> None:
    assert _ids(hosted.get("/conversations", hosted.first.session), "conversation_id") == {
        hosted.first.conversation_id
    }
    assert _ids(hosted.get("/conversations", hosted.second.session), "conversation_id") == {
        hosted.second.conversation_id
    }


def test_another_organizations_conversation_is_not_readable_by_id(hosted: HostedHarness) -> None:
    response = hosted.get(f"/conversations/{hosted.second.conversation_id}", hosted.first.session)
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_project_not_found"


def test_another_organizations_project_cannot_be_used_for_a_write(
    hosted: HostedHarness,
) -> None:
    response = hosted.post(
        "/conversations",
        {"project_id": hosted.second.project_id, "title": "cross-tenant"},
        hosted.first.session,
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_project_not_found"
    assert hosted.second.conversation_id in _ids(
        hosted.get("/conversations", hosted.second.session), "conversation_id"
    )
    assert "cross-tenant" not in {
        row["title"] for row in hosted.get("/conversations", hosted.second.session).json()
    }


def test_another_organizations_conversation_cannot_be_written(hosted: HostedHarness) -> None:
    response = hosted.post(
        f"/conversations/{hosted.second.conversation_id}/messages",
        {"text": "cross-tenant write"},
        hosted.first.session,
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_project_not_found"
    own = hosted.get(
        f"/conversations/{hosted.second.conversation_id}", hosted.second.session
    ).json()
    assert all(message["text"] != "cross-tenant write" for message in own["messages"])


def test_another_organizations_task_is_not_readable(hosted: HostedHarness) -> None:
    response = hosted.post("/task/select", {"task_id": hosted.second.task_id}, hosted.first.session)
    assert response.status_code == 403
    assert response.json()["reason"] == "task_not_found"
    response = hosted.get("/task", hosted.first.session)
    assert response.status_code == 200, response.text
    assert response.json()["task"]["task_id"] == hosted.first.task_id


def test_task_selection_is_per_organization_not_process_global(hosted: HostedHarness) -> None:
    response = hosted.post("/task/select", {"task_id": hosted.first.task_id}, hosted.first.session)
    assert response.status_code == 200, response.text
    assert (
        hosted.get("/task", hosted.first.session).json()["task"]["task_id"] == hosted.first.task_id
    )
    assert (
        hosted.get("/task", hosted.second.session).json()["task"]["task_id"]
        == hosted.second.task_id
    )


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/projects", None),
        ("GET", "/projects/cards", None),
        ("GET", "/conversations", None),
        ("GET", "/conversations/missing", None),
        ("GET", "/task", None),
        ("GET", "/tasks", None),
        ("POST", "/conversations", {"project_id": "project", "title": "anonymous"}),
        ("POST", "/task/select", {"task_id": "00000000-0000-7000-8000-000000000000"}),
        ("POST", "/conversations/missing/messages", {"text": "anonymous"}),
    ],
)
def test_tenant_data_refuses_a_request_without_an_account_session(
    hosted: HostedHarness, method: str, path: str, body: dict[str, object] | None
) -> None:
    response = hosted.client.request(method, path, json=body, headers=hosted.headers())
    assert response.status_code == 401, response.text
    assert response.json()["reason"] == "session_missing"


def test_the_hosted_session_endpoint_requires_an_account_session(hosted: HostedHarness) -> None:
    anonymous = hosted.client.get("/session")
    assert anonymous.status_code == 401, anonymous.text
    assert anonymous.json()["reason"] == "session_missing"

    invalid = hosted.client.get("/session", headers={ACCOUNT_SESSION_HEADER: "not-a-session"})
    assert invalid.status_code == 401, invalid.text
    assert invalid.json()["reason"] == "session_invalid"

    valid = hosted.client.get("/session", headers={ACCOUNT_SESSION_HEADER: hosted.first.session})
    assert valid.status_code == 200, valid.text
    body = valid.json()
    assert body["token"] == hosted.service_token
    assert body["path"].endswith("session-token")
    assert valid.headers["x-content-type-options"] == "nosniff"

    cookie = hosted.client.get(
        "/session", headers={"Cookie": f"{ACCOUNT_SESSION_COOKIE}={hosted.first.session}"}
    )
    assert cookie.status_code == 200, cookie.text
    assert cookie.json() == body


def test_hosted_public_sign_in_needs_no_service_token_but_other_mutations_do(
    hosted: HostedHarness,
) -> None:
    signed_in = hosted.client.post(
        "/accounts/signin",
        json={
            "destination": "first@example.com",
            "password": "a sentence of twelve",
            "stay_signed_in": False,
        },
    )
    assert signed_in.status_code == 200, signed_in.text
    assert (
        signed_in.json()["account"]["organization"]["organization_id"]
        == hosted.first.organization_id
    )

    refused = hosted.client.post(
        "/task/select",
        json={"task_id": hosted.first.task_id},
        headers={ACCOUNT_SESSION_HEADER: hosted.first.session},
    )
    assert refused.status_code == 401, refused.text
    assert refused.json()["reason"] == "session_required"


def test_hosted_health_hides_host_port_origins_and_task_id(hosted: HostedHarness) -> None:
    response = hosted.client.get("/health")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "ok",
        "host": "",
        "port": 0,
        "origins": [],
        "task_id": "",
    }


def test_every_organization_has_a_different_physical_store(hosted: HostedHarness) -> None:
    first_path = hosted.stores.store_path(hosted.first.organization_id)
    second_path = hosted.stores.store_path(hosted.second.organization_id)
    assert first_path != second_path
    assert first_path.is_file() and second_path.is_file()
    assert hosted.first.project_id.encode() not in first_path.read_bytes()
    assert hosted.second.project_id.encode() not in first_path.read_bytes()


def test_the_other_store_path_cannot_be_resolved_from_a_request(
    hosted: HostedHarness,
) -> None:
    foreign_path = str(hosted.stores.store_path(hosted.second.organization_id))
    response = hosted.post(
        "/conversations",
        {
            "project_id": hosted.second.project_id,
            "title": "path injection",
            "organization_id": hosted.second.organization_id,
            "store_path": foreign_path,
        },
        hosted.first.session,
    )
    # The request model forbids unknown fields; it never reaches a resolver.
    assert response.status_code == 422
    assert hosted.get("/projects", hosted.first.session).json()[0]["project_id"] == (
        hosted.first.project_id
    )


def test_skills_are_physically_scoped_to_their_organization(hosted: HostedHarness) -> None:
    first = hosted.get("/skills", hosted.first.session)
    second = hosted.get("/skills", hosted.second.session)
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert {row["skill_id"] for row in first.json()} == {hosted.first.skill_id}
    assert {row["skill_id"] for row in second.json()} == {hosted.second.skill_id}
    assert hosted.get(f"/skills/{hosted.second.skill_id}", hosted.first.session).status_code == 403
    archived = hosted.post(f"/skills/{hosted.second.skill_id}/archive", {}, hosted.first.session)
    assert archived.status_code == 403
    assert (
        hosted.get(f"/skills/{hosted.second.skill_id}", hosted.second.session).json()["status"]
        == "active"
    )


def test_the_author_name_crosses_from_the_accounts_store_into_a_skill_row(
    hosted: HostedHarness,
) -> None:
    """The tenant's own file holds no account table, and the name still arrives.

    The seed writes the signed-up member's real account id into
    ``skills.distilled_by``; the display name lives only in the deployment's
    ``accounts.db``. A response built solely from the tenant store would send
    that id with an empty name, so both fields are asserted on the list and
    on the detail.
    """
    rows = hosted.get("/skills", hosted.first.session)
    assert rows.status_code == 200, rows.text
    assert [(row["distilled_by"], row["distilled_by_display_name"]) for row in rows.json()] == [
        (hosted.first.account_id, "first")
    ]
    detail = hosted.get(f"/skills/{hosted.first.skill_id}", hosted.first.session)
    assert detail.status_code == 200, detail.text
    assert detail.json()["distilled_by"] == hosted.first.account_id
    assert detail.json()["distilled_by_display_name"] == "first"


def test_a_download_is_served_inside_its_organization_only(hosted: HostedHarness) -> None:
    """The download route is scoped exactly as the detail is, and it serves the file.

    **The hosted deployment is the case the route is for.** Each organization
    has its own store file, so a refusal here is physical as well as read:
    the other organization's id is not in this organization's database at
    all, and the answer says only that the id is unknown — never that it
    belongs to somebody else.
    """
    served = hosted.get(f"/skills/{hosted.first.skill_id}/download", hosted.first.session)
    assert served.status_code == 200, served.text
    document = served.json()
    assert document["format"] == "labcairn.skill/1"
    assert document["skill"]["skill_id"] == hosted.first.skill_id
    assert document["skill"]["organization_id"] == hosted.first.organization_id
    assert document["skill"]["distilled_by"] == hosted.first.account_id
    assert document["skill"]["distilled_by_display_name"] == "first"
    assert (
        served.headers["content-disposition"]
        == f'attachment; filename="{document["skill"]["display_name"]}'
        f'-v{document["skill"]["version"]}.skill.json"'
    )

    other = hosted.get(f"/skills/{hosted.second.skill_id}/download", hosted.first.session)
    assert other.status_code == 403, other.text
    assert other.json()["reason"] == "skill_not_found"
    assert "content-disposition" not in other.headers


def test_request_headers_and_queries_cannot_choose_another_organization(
    hosted: HostedHarness,
) -> None:
    headers = hosted.headers(hosted.first.session)
    headers["X-Labcairn-Organization"] = hosted.second.organization_id
    response = hosted.client.get(
        "/projects",
        params={"organization_id": hosted.second.organization_id, "store_path": "other.db"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert {row["project_id"] for row in response.json()} == {hosted.first.project_id}


def test_a_tenant_setup_failure_closes_the_request_session(
    hosted: HostedHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    from labcairn.db.repository import TaskStore
    from labcairn.hosted.errors import HostedStoreError
    from labcairn.security.policy import PermissionPolicy

    opened: list[TaskStore] = []
    original = hosted.stores.store
    original_read = hosted.stores.read_store

    def recorded(organization_id: str) -> TaskStore:
        store = original(organization_id)
        opened.append(store)
        return store

    def recorded_read(organization_id: str) -> TaskStore:
        store = original_read(organization_id)
        opened.append(store)
        return store

    def invalid_policy(workspace_root: Path) -> PermissionPolicy:
        del workspace_root
        raise HostedStoreError("hosted_policy_invalid", "invalid policy")

    monkeypatch.setattr(hosted.stores, "store", recorded)
    monkeypatch.setattr(hosted.stores, "read_store", recorded_read)
    monkeypatch.setattr("labcairn.api.request_context.hosted_policy", invalid_policy)
    response = hosted.get("/projects", hosted.first.session)
    assert response.status_code == 403
    assert response.json()["reason"] == "hosted_policy_invalid"
    assert opened
    assert all(not store.session.in_transaction() for store in opened)


def test_the_hosted_account_cookie_is_secure_and_http_only(hosted: HostedHarness) -> None:
    headers = hosted.headers()
    headers["Origin"] = "https://labcairn.example.com"
    response = hosted.client.post(
        "/accounts/signin",
        json={
            "destination": "first@example.com",
            "password": "a sentence of twelve",
            "stay_signed_in": False,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["token"] is None
    cookie = response.headers["set-cookie"]
    assert "Secure" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie


def test_accounts_routes_remain_deployment_scoped(hosted: HostedHarness) -> None:
    response = hosted.get("/accounts/me", hosted.first.session)
    assert response.status_code == 200, response.text
    assert response.json()["organization"]["organization_id"] == hosted.first.organization_id
    assert hosted.first.organization_id != hosted.second.organization_id


def test_each_organization_has_its_own_policy_file(tmp_path: Path) -> None:
    """Two organizations' policies are two files, and one cannot reach the other.

    **The defect this witnesses.** ``hosted_policy`` resolved
    ``workspace_root.parent.parent/.labcairn/policy.json``, which for
    ``<root>/<org>/workspace`` is ``<root>/.labcairn/policy.json`` — **one
    file shared by every organization**. A tenant that widened its policy
    widened every tenant's, and the module's own docstring says the opposite
    ("an operator can edit the organization's policy without reaching another
    tenant"). The path is ``workspace_root.parent`` now.

    Red when: the path goes back to the shared directory (the second
    organization then reads the first one's rules), or the writer puts the
    file somewhere other than beside the organization's workspace.
    """
    from labcairn.cli.workspace import DEFAULT_POLICY_RULES
    from labcairn.hosted.policy import hosted_policy, write_hosted_policy
    from labcairn.hosted.stores import HostedStores
    from labcairn.security.policy import PermissionPolicy

    stores = HostedStores(tmp_path)
    try:
        first_root = stores.workspace_root("org_one")
        second_root = stores.workspace_root("org_two")

        write_hosted_policy(first_root)
        write_hosted_policy(second_root)

        first_path = first_root.parent / ".labcairn" / "policy.json"
        second_path = second_root.parent / ".labcairn" / "policy.json"
        assert first_path.is_file() and second_path.is_file()
        assert first_path != second_path, "one policy file for two tenants is the defect"
        assert not (tmp_path / ".labcairn" / "policy.json").exists(), (
            "the hosted root must not hold a policy shared by every organization"
        )

        # Widen only the first organization's policy and read both back.
        import json

        first_path.write_text(
            json.dumps(
                {"rules": [{"effect": "allow", "pattern": "**", "capabilities": ["source.read"]}]}
            ),
            encoding="utf-8",
        )
        widened = hosted_policy(first_root)
        untouched = hosted_policy(second_root)
        assert widened.rules, "the widened policy is read"
        assert untouched.rules != widened.rules, (
            "the second organization must not read the first one's rules"
        )
        assert untouched.rules == PermissionPolicy.from_rules(DEFAULT_POLICY_RULES).rules, (
            "an organization with no policy file keeps the defaults"
        )
    finally:
        stores.close()


# --------------------------------------------------------------------------- #
# The event stream and the store's write lock.
#
# The service opens **every** transaction with ``BEGIN IMMEDIATE`` (ADR-0003
# C3), and a hosted request's context used to leave that transaction open on
# its own session until the response ended. For a short response that is a few
# milliseconds; for a server-sent stream it is the life of the client's
# connection. The stream's own poller is a second connection on the same
# organization file, so it waited on the write lock its own request was
# holding, gave up after the busy timeout, and the ``200`` that was already
# sent was followed by no frame at all (measured on the 2026-12-23 release:
# ``database is locked`` at ``routes.py``'s ``frames``). A concurrent request's
# ``ensure_organization`` failed the same way, which is the one ``500`` on
# ``GET /sources`` in the same journal.
#
# The stream is observed through a real socket, because the in-process test
# client buffers the whole response before its caller sees anything — and the
# defect is exactly what the *open* stream holds. So these tests serve the same
# hosted app with uvicorn on a loopback port the kernel chose, read the stream
# on a thread, and ask the questions while it is open.
# --------------------------------------------------------------------------- #


@contextlib.contextmanager
def _served(hosted: HostedHarness) -> Iterator[int]:
    """The hosted app on a real loopback port, for as long as the block runs."""
    import socket
    import threading
    import time

    import uvicorn

    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = int(probe.getsockname()[1])
    probe.close()
    server = uvicorn.Server(
        uvicorn.Config(hosted.client.app, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10.0
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.01)
    assert server.started, "the uvicorn server did not start"
    try:
        yield port
    finally:
        server.should_exit = True
        thread.join(timeout=10.0)


class _OpenStream:
    """``GET /events/stream?follow=true`` on a thread, and its first frame."""

    def __init__(self, port: int, session: str) -> None:
        import threading

        self.port = port
        self.session = session
        self.lines: list[str] = []
        self.failure: list[BaseException] = []
        self.first_frame = threading.Event()
        self.head = threading.Event()
        self._thread = threading.Thread(target=self._read, daemon=True)

    def _read(self) -> None:
        import urllib.request

        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/events/stream?after_seq=0&follow=true&poll_seconds=0.05",
            headers={
                "Authorization": f"Bearer {self._service_token}",
                "X-Labcairn-Session": self.session,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=10.0) as response:
                assert response.status == 200
                self.head.set()
                for raw in response:
                    line = raw.decode("utf-8").strip()
                    if line:
                        self.lines.append(line)
                        self.first_frame.set()
                        break
        except BaseException as error:
            self.failure.append(error)

    def start(self, service_token: str) -> None:
        self._service_token = service_token
        self._thread.start()

    def finish(self) -> None:
        self._thread.join(timeout=5.0)
        if self.failure:
            raise self.failure[0]


@pytest.mark.scheduled
def test_the_event_stream_holds_no_store_transaction_while_it_is_open(
    hosted: HostedHarness,
) -> None:
    """A separate connection can take the write lock while the stream is open.

    The probe is the one the defect was: a connection on the same organization
    file asks for the write lock with a short busy timeout. A request context
    that is still inside ``BEGIN IMMEDIATE`` refuses it; one that ended its
    transaction lets it through. The stream must also deliver its first frame.
    """
    import sqlite3
    import time

    with _served(hosted) as port:
        stream = _OpenStream(port, hosted.first.session)
        stream.start(hosted.service_token)
        try:
            assert stream.head.wait(timeout=5.0), (
                "the stream's response head did not arrive; the query cannot "
                "be asked of a request that never started"
            )
            probe = sqlite3.connect(
                hosted.stores.store_path(hosted.first.organization_id), timeout=1.0
            )
            try:
                started = time.monotonic()
                try:
                    probe.execute("BEGIN IMMEDIATE")
                    probe.rollback()
                except sqlite3.OperationalError as error:
                    raise AssertionError(
                        "the open stream's request context left a BEGIN IMMEDIATE "
                        f"on the organization store: {error}"
                    ) from error
                assert time.monotonic() - started < 1.0, (
                    "the write lock was only available after the busy timeout"
                )
            finally:
                probe.close()
            assert stream.first_frame.wait(timeout=5.0), (
                "the stream sent no frame within five seconds; an open stream "
                "that is silent is the defect this test exists for"
            )
        finally:
            stream.finish()


@pytest.mark.scheduled
def test_a_read_and_a_write_answer_while_the_event_stream_is_open(
    hosted: HostedHarness,
) -> None:
    """The service answers a read and a write while the stream is open.

    ``GET /sources`` is the path that answered ``500`` once on the release
    (``ensure_organization`` at ``request_context.py``'s context), and
    ``POST /conversations`` is a write. Both must answer, and the stream must
    have delivered a frame.
    """
    import json
    import urllib.error
    import urllib.request

    headers = {
        "Authorization": f"Bearer {hosted.service_token}",
        "X-Labcairn-Session": hosted.first.session,
    }

    def ask(method: str, path: str, body: bytes | None = None) -> tuple[int, bytes]:
        sent = dict(headers)
        if body is not None:
            sent["Content-Type"] = "application/json"
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}", method=method, headers=sent, data=body
        )
        try:
            with urllib.request.urlopen(request, timeout=10.0) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as refused:
            return refused.code, refused.read()

    with _served(hosted) as port:
        stream = _OpenStream(port, hosted.first.session)
        stream.start(hosted.service_token)
        try:
            assert stream.first_frame.wait(timeout=5.0), (
                "the stream sent no frame within five seconds; an open stream "
                "that is silent is the defect this test exists for"
            )
            status, payload = ask("GET", "/sources")
            assert status == 200, payload[:300]
            status, payload = ask(
                "POST",
                "/conversations",
                json.dumps(
                    {"project_id": hosted.first.project_id, "title": "while the stream is open"}
                ).encode("utf-8"),
            )
            assert status == 201, payload[:300]
        finally:
            stream.finish()

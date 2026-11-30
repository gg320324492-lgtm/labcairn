"""The API's refusals, watched on the words the product writes.

``tests/test_cli_refusal_enumeration.py`` watches the CLI's refusals the
same way, and its own record says why a table counted by hand is wrong the
moment the code moves. The API has no such enumeration: the witnesses that
reach its routes compare the *reason* the layer names — ``arguments_invalid``,
``origin_refused``, ``not_implemented`` — and not the words the product
writes beside it. A reason is the branch a caller takes; the words are what a
person reads, and a refusal whose words changed while its reason did not
would be watched by every one of those tests and missed by all of them.

**This file is the gap, not the remedy for every gap.** It watches the
refusals whose words nothing compared, one witness per refusal, and each
witness compares the product's own words — so the witness fails when the
words change and not when the reason does. The enumeration that asks
whether *every* refusal is watched is a separate property, recorded in
``docs/acceptance/api-refusal-words-2026-11-30.md``.

**The rig is this file's own**, built the way ``tests/test_api.py`` builds
one, because a witness that borrowed another file's fixtures would stop
being a witness the moment that file moved.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api import create_app
from labcairn.application import ApplicationContext, create_task
from labcairn.core.ids import new_id
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.negative

# pytest resolves a fixture by the parameter name in a test's signature, so the
# shared ``env`` fixture must be bound under that name here.
env = _shared_env

#: The service's own origin, as a client presents it.
OWN_ORIGIN = "http://127.0.0.1:8000"

#: An origin on another site, as a page there would present it.
FOREIGN_ORIGIN = "https://evil.example"


def _allow_all() -> PermissionPolicy:
    """A policy that allows everything, so a test can vary one thing at a time."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _authorization(value: str) -> dict[str, str]:
    """The token, presented the one way the service reads it."""
    return {"Authorization": f"Bearer {value}"}


def _make_context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    """A context for a task that exists, under a policy that allows everything."""
    store = env.store()
    created = create_task(
        store=store,
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="API refusal words task",
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    """A workspace with a source directory in it."""
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    """A context for a task that exists."""
    return _make_context(env, workspace_root)


@pytest.fixture
def client(context: ApplicationContext) -> Iterator[TestClient]:
    """A client for the service, with the event stream unwired.

    The unwired stream is the default a service started without one gets,
    and it refuses rather than answering an empty page.
    """
    app = create_app(context)
    with TestClient(app) as wired:
        yield wired


@pytest.fixture
def token(client: TestClient) -> str:
    """The service's session token, read the way a client reads it."""
    response = client.get("/session")
    assert response.status_code == 200
    return str(response.json()["token"])


def _headers(token: str) -> dict[str, str]:
    """An honest client's headers: the service's own origin and the token."""
    return {"Origin": OWN_ORIGIN, **_authorization(token)}


def test_a_task_id_that_is_a_uuid_of_another_version_is_the_layers_refusal(
    client: TestClient, token: str
) -> None:
    """A UUID that is not a task id says so, in the words the product writes.

    The CLI's ``--task`` refuses the same value with the same words, and its
    witness quotes *task ids are UUIDv7*; the API's route performs the same
    check and no witness quoted it — the tests that reach this route quote
    the reason and not the sentence, so a message that said *task ids are
    UUIDv4* would pass every one of them.
    """
    response = client.post(
        "/task/select",
        json={"task_id": str(uuid.uuid4())},
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "task ids are UUIDv7" in response.json()["message"], response.json()


def test_an_approval_id_that_is_not_a_uuid_is_the_layers_refusal(
    client: TestClient, token: str
) -> None:
    """An approval id is the store's own mint, and the route says so.

    The extraction door parses the id the caller presents and refuses a
    value that is not a UUID in the layer's vocabulary; the witnesses that
    reach it quote the reason, and the words the door writes — *approval
    ids are UUIDs* — were never quoted at all.
    """
    response = client.post(
        "/claims/extract",
        json={
            "source_id": "src-1",
            "locator_key": "loc-1",
            "user_id": "the-advisor",
            "provider": "prov-1",
            "model": "model-1",
            "destination": "dest-1",
            "subject_ref": "subject-1",
            "approval_id": "approval-1",
        },
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "approval ids are UUIDs" in response.json()["message"], response.json()


def test_a_foreign_origin_is_refused_in_the_words_the_guard_writes(
    client: TestClient,
) -> None:
    """The origin guard's sentence, not only its reason.

    ``origin_refused`` is the branch a caller takes; *a page on another
    site cannot drive a local service* is what the operator reads, and no
    witness quoted it — a message that named a different defence would
    pass every test that compared the reason.
    """
    response = client.get("/task", headers={"Origin": FOREIGN_ORIGIN})
    assert response.status_code == 403, response.text
    assert "cannot drive a local service" in response.json()["message"], response.json()


def test_a_mutation_without_the_session_is_refused_in_the_words_the_guard_writes(
    client: TestClient,
) -> None:
    """The session guard's sentence, not only its reason.

    The token is the credential, and *the token is in the Authorization
    header* is the remedy the operator is given; a message that dropped
    the remedy would pass a test that compared ``session_required``.
    """
    response = client.post("/approvals", json={}, headers={"Origin": OWN_ORIGIN})
    assert response.status_code == 401, response.text
    assert "did not present the session token" in response.json()["message"], response.json()


def test_the_stage_work_the_service_was_not_given_is_refused_by_name(
    client: TestClient, token: str
) -> None:
    """A service with no stage work says so, in the words it writes.

    The reason is ``not_implemented`` and the sentence is *the effect a
    stage performs belongs to the package that owns it*; the witness that
    reaches this route quotes the reason, so a message that described a
    different missing piece would pass it.
    """
    response = client.post(
        "/stages",
        json={
            "stage_name": "no-such-stage",
            "capability": "fs.read",
            "arguments": {},
            "root_id": "root-1",
            "resource_key": "key-1",
        },
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "was not given a stage work to perform" in response.json()["message"], response.json()


def test_a_replay_of_a_receipt_the_store_never_heard_of_names_nothing_to_replay(
    client: TestClient, token: str
) -> None:
    """A receipt the record does not hold is refused by name, in words.

    The reason is ``identifier_not_found``; the sentence says *a loop that
    is not interrupted, or was never opened, names nothing to resolve or
    replay* — and the words are the part that tells an operator whether
    their receipt was wrong or their loop was never opened.
    """
    response = client.post(
        "/revision/interrupted/00000000-0000-7000-8000-000000000000/replay",
        json={
            "edited_base64": "ZWRpdGVkIGJ5dGVzCg==",
            "approval_id": str(uuid.uuid4()),
        },
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "names nothing to resolve or replay" in response.json()["message"], response.json()


def test_a_publication_nobody_signs_is_refused_in_the_words_the_door_writes(
    client: TestClient, token: str
) -> None:
    """The publication door's sentence, not only its status code.

    The confirmation door's witness quotes *nobody signs*; the
    publication door's witness asserts the status and not the sentence,
    so a message that named a different person would pass it — and the
    person the record says published it is the record's fact.
    """
    response = client.post(
        "/guidance/rules/00000000-0000-7000-8000-000000000000/publish",
        json={"user_id": "   "},
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "Name the mentor whose word it is" in response.json()["message"], response.json()


def test_a_service_with_no_way_to_select_says_so_in_the_words_it_writes(
    client: TestClient, token: str, context: ApplicationContext
) -> None:
    """The unwired selector's sentence, not only its reason.

    The reason is ``not_implemented`` and the sentence says the service
    *stays bound to the task it was started with* — the part that tells a
    reader the request did not move anything, and that the service is not
    pretending it did. A message that dropped that would pass a witness
    that compared the reason.
    """
    response = client.post(
        "/task/select",
        json={"task_id": str(new_id())},
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert "stays bound to the task it was started with" in response.json()["message"], (
        response.json()
    )
    assert client.get("/health").json()["task_id"] == str(context.task_id)

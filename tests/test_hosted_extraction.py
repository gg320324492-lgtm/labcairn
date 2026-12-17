"""The hosted claim-extraction seam: the configured path, and the unchanged refusal.

**What is under test.** The hosted alignment (2026-12-12) deferred hosted
claim extraction: ``POST /claims/extract`` refused with
``claim_extraction_no_provider`` because no provider was wired. This is the
seam that lets the owner wire one from configuration, and these witnesses
hold both of its paths:

* **A filled record wires a backend** — ``providers.json``'s
  ``claim_extraction`` record, resolved against the provider entry it names,
  reaches the hosted service as a :class:`ClaimExtractionBackend`, and an
  extraction the caller holds an approval for records the model's proposal.
  The transport is the fixture in :mod:`tests.extraction_fixtures`, so no key
  is spent and nothing leaves the machine; what is witnessed is the *wiring*,
  from the file on disk to the record in the ledger.
* **Every way the record can fail to wire resolves to the refusal, unchanged**
  — no file, no record, a draft still carrying ``TBD by owner``, a provider
  name the file does not configure, a credential the environment does not
  hold. The service starts, the route answers the same
  ``claim_extraction_no_provider`` it answered before the seam existed, and
  nothing is written.
* **The seam's shape is the interface's** — one prompt in, a
  :class:`~labcairn.application.model_request.ModelInvocation` out, and the
  record's grant is the one the transmit gate reads.

**No credential is printed.** The fixture key is obviously fake; it lives in
an environment variable the fixture names, appears in no record, and the
assertions below say so.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from extraction_fixtures import (
    CREDENTIAL_ENV,
    DESTINATION,
    FAKE_KEY,
    PROVIDER,
    SUBJECT_REF,
    install_fixture_transport,
    write_providers_file,
)
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application import (
    ApplicationContext,
    ExtractClaimRequest,
    claim_extraction_use,
    create_task,
    ingest_material,
    list_source_addresses,
    list_sources,
)
from labcairn.application.approvals import (
    ApprovalRequest,
    grant_approval,
    request_approval,
    transmit_grant_from_record,
)
from labcairn.application.refusal import ApplicationRefusal
from labcairn.hosted import extraction
from labcairn.hosted.backends import HostedBackendFactories
from labcairn.providers.authorisation import (
    CLAIM_EXTRACTION_KEY,
    read_claim_extraction_record,
)
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

env = _shared_env

#: The material the extraction is asked about. Its second field is what the
#: fixture provider quotes, so the quotation the layer checks is in these
#: bytes rather than in a string this file made up.
_CSV_TEXT = "group,mean\ncontrol,4.253\ntreated,5.101\n"

#: The claim the fixture provider answers with, and the exact substring of the
#: material that supports it. A CSV's address text is the cell's value, and
#: the first address in this file is the control group's mean
#: (``k=3:csv|r=1:2|c=4:mean`` holds ``4.253``) — so the quotation is that
#: cell, not the row.
_CLAIM = "The control group measured 4.253."
_QUOTE = "4.253"

_MOMENT = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
#: **An expiry is read against the wall clock, not the fixture's moment.**
#: A horizon fixed a day after ``_MOMENT`` made this witness pass on the day
#: it was written and fail the next, with a refusal that had nothing to do
#: with the extraction it watches. The horizon is measured from now.
_FUTURE = datetime.now(UTC) + timedelta(days=30)


# --------------------------------------------------------------------------- #
# an extraction rig: a task with material, and a hosted service over it
# --------------------------------------------------------------------------- #


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


def _allow_all() -> PermissionPolicy:
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    (workspace_root / "materials" / "groups.csv").write_text(_CSV_TEXT, encoding="utf-8")
    store = env.store()
    created = create_task(
        store=store,
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="Extraction seam task",
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    context = ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )
    ingest_material(context)
    return context


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    return _context(env, workspace_root)


def _first_address(context: ApplicationContext) -> tuple[str, str]:
    """The id of the ingested material, and one address in it."""
    source_id = ""
    for view in list_sources(context):
        if view.source.relative_path.endswith("groups.csv"):
            source_id = view.source.source_id
            break
    assert source_id, "the task holds no groups.csv"
    return source_id, list_source_addresses(context, source_id)[0].locator_key


def _request(context: ApplicationContext, *, provider: str = PROVIDER) -> ExtractClaimRequest:
    source_id, locator_key = _first_address(context)
    return ExtractClaimRequest(
        source_id=source_id,
        locator_key=locator_key,
        user_id="the-advisor",
        provider=provider,
        model="fixture-model",
        destination=DESTINATION,
        subject_ref=SUBJECT_REF,
    )


def _approved(context: ApplicationContext, request: ExtractClaimRequest) -> str:
    asked = request_approval(
        context,
        ApprovalRequest(use=claim_extraction_use(context, request), expires_at=_FUTURE),
        now=_MOMENT,
    )
    grant_approval(context, asked.approval.approval_id, now=_MOMENT)
    # The approval is written on the test's session; the request runs on a
    # fork of it, and an uncommitted ``BEGIN IMMEDIATE`` holds the file lock.
    context.store.session.commit()
    return str(asked.approval.approval_id)


def _release(context: ApplicationContext) -> None:
    """End the test session's read transaction before the service runs.

    **Every statement on this engine opens ``BEGIN IMMEDIATE``, reads
    included.** The test's own address read leaves that transaction open on
    the base session, and the request's forked session then waits on the
    file lock until it times out — a database error, not the refusal under
    test. Ending the transaction hands the lock back; nothing here writes,
    so nothing is lost.
    """
    context.store.session.rollback()


def _hosted_app(context: ApplicationContext) -> Any:
    """The service as the hosted assembly builds it: extraction through the seam."""
    from labcairn.cli.commands import _claim_extraction_backend

    factories = HostedBackendFactories(
        stage_work=lambda _context: (_ for _ in ()).throw(AssertionError("unused")),
        model_suggestions=lambda _context: None,
        role_runs=lambda _context: None,
        claim_extraction=_claim_extraction_backend,
        conversation_reply=lambda _context: None,
    )
    return create_app(context, hosted_backends=factories)


def _body(request: ExtractClaimRequest, approval_id: str | None) -> dict[str, str]:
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


def _authorization(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# --------------------------------------------------------------------------- #
# the configured path
# --------------------------------------------------------------------------- #


def test_a_filled_record_wires_a_backend_and_the_extraction_lands(
    context: ApplicationContext,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The record, resolved against its provider, reaches the route whole.

    Red when: the seam stops reading the record, stops resolving the provider
    entry, stops building the grant, or the route stops asking the seam for
    the hosted backend. Any of those and the extraction is refused
    ``claim_extraction_no_provider`` — the sentence this seam exists to
    replace *when the owner authorises it*.
    """
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    write_providers_file(context.workspace.selected_root)
    transport = install_fixture_transport(
        monkeypatch, answer=json.dumps({"text": _CLAIM, "quote": _QUOTE})
    )
    request = _request(context)
    approval_id = _approved(context, request)
    _release(context)

    app = _hosted_app(context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        response = client.post(
            "/claims/extract", json=_body(request, approval_id), headers=_authorization(token)
        )
        records = client.get("/records").json()

    assert response.status_code == 201, response.text
    record = response.json()["record"]
    assert record["created_by"] == "model_proposal"
    assert record["created_by_id"] == "fixture:fixture-model"
    assert record["text"] == _CLAIM
    assert len(records) == 1, "one proposal and no person's record"

    assert transport.prompts, "the model was actually asked"
    assert _QUOTE in transport.prompts[0], "the material the approval covers is what was sent"
    assert FAKE_KEY not in capsys.readouterr().out


def test_the_record_is_the_grant_the_transmit_gate_reads(tmp_path: Path) -> None:
    """The record's fields become the grant, with the feature's own id prefix.

    Red when: the seam stops using the shared grant builder, or the prefix
    collides with the suggestion loop's — two features authorising one
    subject are two grants, and a shared id would make one of them invisible.
    """
    record = read_claim_extraction_record(write_providers_file(tmp_path))
    assert record is not None

    grant = transmit_grant_from_record(record, grant_id_prefix=extraction.GRANT_ID_PREFIX)

    assert grant is not None
    assert grant.grant_id == f"{extraction.GRANT_ID_PREFIX}-{SUBJECT_REF}"
    assert grant.permission == "external_transmit"
    assert grant.purpose == "transmit"
    assert grant.destination == DESTINATION
    assert grant.subject_ref == SUBJECT_REF


def test_the_configuration_point_is_the_tenant_providers_file(
    context: ApplicationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The backend is built from the tenant's own file, and names its provider.

    Red when: the seam reads a different file, a different key, or resolves
    the record's provider to an entry the file does not hold — the backend
    then comes back ``None`` and the configured path is dead.
    """
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    write_providers_file(context.workspace.selected_root)
    install_fixture_transport(monkeypatch)

    backend = extraction.extraction_backend_for(context)

    assert backend is not None
    assert len(backend.grants) == 1
    assert backend.grants[0].destination == DESTINATION
    assert backend.capabilities is not None, "a schema request is licensed by the probe record"


# --------------------------------------------------------------------------- #
# every way the record fails to wire: the refusal, unchanged
# --------------------------------------------------------------------------- #


def _refused_without_writing(context: ApplicationContext) -> tuple[int, str, list[Any]]:
    body = _body(_request(context), None)
    _release(context)
    app = _hosted_app(context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        response = client.post("/claims/extract", json=body, headers=_authorization(token))
        records = client.get("/records").json()
    return response.status_code, str(response.json().get("reason")), records


def test_with_no_providers_file_the_seam_wires_nothing_and_the_refusal_stands(
    context: ApplicationContext,
) -> None:
    """No file is the ordinary state: the service starts and the route refuses."""
    status, reason, records = _refused_without_writing(context)
    assert status == 403
    assert reason == ApplicationRefusal.CLAIM_EXTRACTION_NO_PROVIDER.value
    assert records == []


@pytest.mark.parametrize(
    "overrides",
    [
        {CLAIM_EXTRACTION_KEY: None},
        {"provider": "not-configured"},
    ],
    ids=["no-record", "unknown-provider"],
)
def test_a_record_that_names_nothing_wired_refuses(
    context: ApplicationContext,
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
) -> None:
    """A missing record, or one pointing at an unconfigured provider, wires nothing."""
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    path = write_providers_file(context.workspace.selected_root)
    if CLAIM_EXTRACTION_KEY in overrides:
        document = json.loads(path.read_text(encoding="utf-8"))
        document.pop(CLAIM_EXTRACTION_KEY)
        path.write_text(json.dumps(document), encoding="utf-8")
    elif "provider" in overrides:
        write_providers_file(
            context.workspace.selected_root, record_overrides={"provider": "not-configured"}
        )

    status, reason, records = _refused_without_writing(context)

    assert status == 403
    assert reason == ApplicationRefusal.CLAIM_EXTRACTION_NO_PROVIDER.value
    assert records == []


def test_a_draft_record_refuses_and_wires_nothing(
    context: ApplicationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record still carrying ``TBD by owner`` authorises nothing."""
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    write_providers_file(context.workspace.selected_root, draft=True)

    assert extraction.extraction_backend_for(context) is None
    status, reason, _records = _refused_without_writing(context)
    assert status == 403
    assert reason == ApplicationRefusal.CLAIM_EXTRACTION_NO_PROVIDER.value


def test_a_missing_credential_refuses_and_prints_no_value(
    context: ApplicationContext, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A credential the environment does not hold is the unauthorised state."""
    monkeypatch.delenv(CREDENTIAL_ENV, raising=False)
    write_providers_file(context.workspace.selected_root)

    backend = extraction.extraction_backend_for(context)

    assert backend is None
    captured = capsys.readouterr()
    assert FAKE_KEY not in captured.out + captured.err


def test_a_broken_providers_file_does_not_break_the_service(
    context: ApplicationContext,
) -> None:
    """A file an operator is editing is the refusal path, not a crash."""
    (context.workspace.selected_root / "providers.json").write_text("{not json", encoding="utf-8")

    assert extraction.extraction_backend_for(context) is None


def test_the_real_seam_reads_capabilities_as_an_attribute(
    context: ApplicationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The production seam's ``capabilities`` is a property, and the wiring reads it as one.

    **The defect this witnesses.** ``_ExtractionTransport.capabilities``
    called ``self._adapter.capabilities()``, but the adapter it wraps
    (``PydanticAiModelProvider``) answers ``capabilities`` as a **property**,
    so the call raised ``TypeError`` against the real provider. The fixture
    transport answered the member as a method, so every existing witness
    passed while every real extraction failed. This test builds the seam over
    an adapter whose member is a property — the shape production has — and
    asserts the wiring reaches it without raising.

    Red when: the seam calls the member, or the adapter's shape stops being a
    property. A method call here raises ``TypeError``, which is the failure
    this test exists to catch.
    """
    from labcairn.hosted.extraction import _ExtractionTransport
    from labcairn.providers.capabilities import ProviderCapabilities

    class _PropertyAdapter:
        """The adapter's member shape: a property, not a callable."""

        @property
        def capabilities(self) -> ProviderCapabilities | None:
            return None

        def exchanges(self) -> tuple[Any, ...]:
            return ()

        def send(self, request: Any) -> str:
            return "{}"

    transport = _ExtractionTransport(
        _PropertyAdapter(),
        label="openai_compatible",
        model="deepseek-chat",
        credential_fingerprint="fp",
    )

    # A method call against this adapter raises ``TypeError``; an attribute
    # read returns the record (here ``None``, the unprobed state).
    assert transport.capabilities is None

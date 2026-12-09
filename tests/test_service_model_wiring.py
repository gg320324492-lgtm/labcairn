"""The service's real-model wiring, witnessed end to end.

**What is under test.** Phase 4 §7.2's last gap: the mechanism in
``labcairn.application.model_suggestions`` was complete, but the service the
CLI assembles never carried a backend, so ``POST /review/suggest`` in ``real``
mode was refused ``model_suggestion_no_provider`` whatever the workspace said.
These witnesses hold the assembly's own contract:

* **An authorised workspace wires a backend** — the record under
  ``model_suggestions`` in ``providers.json``, resolved against the provider
  entry it names, reaches the service as a :class:`ModelSuggestionBackend`,
  and a real run through the route is no longer refused for want of a
  provider. The transport is a capturing stub over the same seam, so no
  credential and no network is involved; what is witnessed is the *wiring*,
  not the provider.
* **An unauthorised workspace starts the same service** — no file, no record,
  a draft record still carrying ``TBD by owner``, a field missing, an
  unknown field, an unparseable timestamp, a provider name the file does not
  configure, a credential that is not there: every one resolves to no
  backend, the service starts, and the real-mode route refuses with the same
  ``model_suggestion_no_provider`` it always refused with. Nothing crashes,
  and no credential is printed.
* **A broken file is not a broken service** — a ``providers.json`` that is
  not JSON, or not the shape the reader expects, leaves the service up and
  the refusal path intact.

The authorisation record's fields are the ones
``docs/plans/LC-P4-PILOT-model-authorisation-draft.md`` lays out; the
credential stays in the provider entry's own sources, never beside the
record.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from binding_support import MOMENT, build_binding_fixture
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application.model_suggestions import ModelSuggestionBackend
from labcairn.cli.commands import model_suggestion_backend
from labcairn.core.providers.protocol import ModelRequest
from labcairn.papers.feedback import record_feedback
from labcairn.providers.authorisation import (
    MODEL_SUGGESTIONS_KEY,
    PROVIDERS_FILE_NAME,
    TBD_BY_OWNER,
)

pytestmark = pytest.mark.integration

env = _shared_env

#: The provider name the authorisation record points at, and the name the
#: ``providers`` object configures. The record authorises *this* provider and
#: no other, which is what makes a record pointing elsewhere a refusal.
PROVIDER = "pilot-provider"

#: The destination the record names. The grant the wiring builds covers this
#: destination and no other.
DESTINATION = "api.pilot-provider.example"

#: The subject the record names — the project the suggestions are made for.
SUBJECT_REF = "proj-binding"

#: A subject a signed record names instead: the material pointer, not the
#: project id. ``may_use`` matches ``grant.subject_ref == subject_ref``
#: exactly, so the two are not interchangeable — and the 2026-12-08 run
#: measured what happens when the route substitutes one for the other
#: (``LC-P4-PILOT-G2-3-real-run-2026-12-08.md`` §7: 0 requests, every
#: opinion ``consent_no_grant``, 5 approvals unspent).
MATERIAL_SUBJECT_REF = "pilot/LC-P4-PILOT/desensitised-copy"

#: The credential variable the provider entry names. Set for the tests that
#: wire a backend; deliberately unset everywhere else.
CREDENTIAL_ENV = "LABCAIRN_TEST_ONLY_KEY"

#: A synthetic key. The repository forbids real credentials in tests; this
#: one is obviously fake and lives only in the process environment.
FAKE_KEY = "sk-pilot-not-a-real-key-0123456789"


def _authorisation(**overrides: object) -> dict[str, object]:
    """The owner's answers, as the authorisation draft asks them.

    Every field is filled — this is the record *after* the owner signed it.
    The tests that witness the draft state mutate it from here.
    """
    record: dict[str, object] = {
        "provider": PROVIDER,
        "destination": DESTINATION,
        "subject_ref": SUBJECT_REF,
        "granted_by": "Prof. Lin",
        "granted_at": MOMENT.isoformat(),
    }
    record.update(overrides)
    return record


def _providers_file(record: dict[str, object] | None, **provider_overrides: object) -> str:
    """A ``providers.json`` body: one provider, and the record when given."""
    provider: dict[str, object] = {
        "protocol": "openai_compatible",
        "model": "pilot-model",
        "base_url": "http://127.0.0.1:9/v1",
        "credential_env": CREDENTIAL_ENV,
    }
    provider.update(provider_overrides)
    document: dict[str, object] = {"providers": {PROVIDER: provider}}
    if record is not None:
        document[MODEL_SUGGESTIONS_KEY] = record
    return json.dumps(document)


def _write_providers(workspace: Path, body: str) -> None:
    workspace.joinpath(PROVIDERS_FILE_NAME).write_text(body, encoding="utf-8")


class RecordingTransport:
    """The transport the wired backend carries, in these witnesses.

    The seam a real adapter satisfies — one desensitised request in, one
    answer out — with the requests kept so a witness can assert the route's
    real run reached *this* transport and not the substitute. It answers
    with the passage unchanged, which the loop records as an honest empty
    set: the witness is about the wiring, not about the suggestion.
    """

    model_id = "pilot-model"
    #: The seam's credential fingerprint names the credential and never its
    #: value; this stub stands for one.
    credential_fingerprint = "fp-" + "c" * 16

    def __init__(self) -> None:
        self.requests: list[ModelRequest] = []

    def send(self, request: ModelRequest) -> str:
        self.requests.append(request)
        return ""

    @property
    def capabilities(self) -> Any:
        """No probe record: what this witness exercises is the suggestion loop."""
        return None

    def exchanges(self) -> tuple[Any, ...]:
        """No exchange records: this stub's calls are not recorded as exchanges."""
        return ()


@pytest.fixture
def workspace(env: StoreEnv, tmp_path: Path) -> Path:
    """The workspace directory the service is started against."""
    return tmp_path / "workspace"


@pytest.fixture
def fixture(env: StoreEnv, workspace: Path) -> Any:
    """One workspace, one task, one commented manuscript — the service's task."""
    built = build_binding_fixture(env.store(), workspace)
    record_feedback(
        built.context,
        project_id=built.project_id,
        version_id=built.version_id,
        now=MOMENT,
    )
    built.context.store.session.commit()
    return built


@pytest.fixture
def wired_backend(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[ModelRequest]]:
    """The transport the *next* built backend carries, captured.

    The transport a real wiring builds is the provider adapter; these
    witnesses stub the construction seam — not the loop, not the gates — so
    the assembly is exercised whole and the paid SDK is never imported. The
    returned list receives every request the transport was handed.
    """
    from labcairn.cli import commands

    transport = RecordingTransport()

    def _stub(settings: Any, credential: Any, probe_cache: Any = None) -> Any:
        return transport

    monkeypatch.setattr(commands, "_suggestion_transport", _stub)
    yield transport.requests


# --------------------------------------------------------------------------- #
# an authorised workspace wires a backend
# --------------------------------------------------------------------------- #


def test_an_authorised_workspace_wires_a_backend(
    fixture: Any, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The record, resolved against its provider, reaches the service whole.

    The backend carries the provider the record names, the destination it
    names, and the transmit grant the record describes — the material-purpose
    grants a real run is judged against.
    """
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    _write_providers(workspace, _providers_file(_authorisation()))
    context = fixture.context

    backend = model_suggestion_backend(context)

    assert backend is not None, "an authorised workspace wires a backend"
    assert isinstance(backend, ModelSuggestionBackend)
    assert backend.provider == PROVIDER
    assert backend.destination == DESTINATION
    assert backend.real_transport is not None
    grants = list(backend.grants)
    assert len(grants) == 1, "the record's own transmit grant is on the backend"
    grant = grants[0]
    assert grant.permission == "external_transmit"
    assert grant.purpose == "transmit"
    assert grant.destination == DESTINATION
    assert grant.subject_ref == SUBJECT_REF
    assert grant.state == "active"


def test_a_real_run_through_the_route_reaches_the_wired_transport(
    fixture: Any,
    workspace: Path,
    wired_backend: list[ModelRequest],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The route's real mode asks the wired transport, not the substitute.

    The run carries one approval per opinion, derived through the loop's own
    derivation; the opinions are locatable, so the transport is asked, and
    the requests are the desensitised ones the loop builds. The transport
    answers with the passage unchanged, so the run records an honest empty
    set — and, decisively, **not** ``model_suggestion_no_provider``.
    """
    from labcairn.application.approvals import ApprovalRequest, grant_approval, request_approval
    from labcairn.application.model_suggestions import (
        MODEL_SUGGESTION_MODE_REAL,
        suggest_for_version,
        suggestion_approval_use,
    )
    from labcairn.papers.feedback import list_feedback_events

    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    _write_providers(workspace, _providers_file(_authorisation()))
    context = fixture.context

    backend = model_suggestion_backend(context)
    assert backend is not None
    assert backend.real_transport is not None

    approvals: dict[str, Any] = {}
    events = list_feedback_events(
        context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    asked = 0
    for event in events:
        if not event.comment_text.strip():
            continue
        if event.anchor_text is None or not event.anchor_text.strip():
            continue
        result = request_approval(
            context,
            ApprovalRequest(
                use=suggestion_approval_use(
                    context, event, provider=backend.provider, model="pilot-model"
                ),
                expires_at=MOMENT.replace(year=2027),
            ),
        )
        grant_approval(context, result.approval.approval_id, now=MOMENT)
        approvals[event.feedback_id] = result.approval.approval_id
        asked += 1
    context.store.session.commit()
    assert asked > 0, "the fixture holds locatable opinions to ask about"

    run = suggest_for_version(
        context,
        run_id="run-wired-1",
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        mode=MODEL_SUGGESTION_MODE_REAL,
        provider=backend.provider,
        transport=backend.real_transport,
        approvals=approvals,
        grants=backend.grants,
        destination=backend.destination,
        subject_ref=SUBJECT_REF,
    )
    assert run.mode == MODEL_SUGGESTION_MODE_REAL
    assert len(wired_backend) == asked, "every locatable opinion reached the transport"
    assert run.suggestions_recorded == 0, "an unchanged passage is an honest empty set"
    for request in wired_backend:
        assert "Prof. Lin" not in request.prompt, "the request is desensitised"


def test_the_route_spends_an_approval_whose_subject_is_not_the_project_id(
    fixture: Any,
    workspace: Path,
    wired_backend: list[ModelRequest],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The subject the grant names is the record's, not the caller's project id.

    **The defect this closes.** ``POST /review/suggest`` passed
    ``subject_ref=body.project_id`` while the permission layer matches
    ``grant.subject_ref == subject_ref`` exactly. A signed authorisation
    names a material pointer (``pilot/…/desensitised-copy``) and a real
    workspace's project id is ``proj-…``, so a project id never matched the
    grant and **every opinion was refused ``consent_no_grant`` before
    anything was spent**. That is measured, not supposed: run
    ``01a254c9…`` recorded 0 requests, 3 opinions refused, 5 approvals
    unspent, 113 ms (``LC-P4-PILOT-G2-3-real-run-2026-12-08.md`` §7).

    **Why the existing witness did not catch it.** Its fixture's project id
    *is* its grant subject (``proj-binding``), so the substitution was
    invisible — a green test over the same wiring. Here the two differ by
    construction: the record names the material pointer and the run is for
    the fixture's own project id.

    **What is asserted.** The run reaches the transport — so an approval was
    spent, not refused — and no entry says ``consent_no_grant``.

    Red when: the route passes ``body.project_id`` again, or the backend
    stops carrying the record's ``subject_ref``.
    """
    from labcairn.application.approvals import (
        ApprovalRequest,
        grant_approval,
        request_approval,
    )
    from labcairn.application.model_suggestions import suggestion_approval_use
    from labcairn.cli.commands import service_app
    from labcairn.papers.feedback import list_feedback_events

    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    _write_providers(
        workspace,
        _providers_file(_authorisation(subject_ref=MATERIAL_SUBJECT_REF)),
    )
    context = fixture.context
    assert fixture.project_id != MATERIAL_SUBJECT_REF, (
        "the fixture's project id must differ from the grant subject, or this "
        "test would pass over the defect it exists to catch"
    )

    backend = model_suggestion_backend(context)
    assert backend is not None
    assert backend.subject_ref == MATERIAL_SUBJECT_REF, (
        "the backend must carry the record's subject, not the caller's project id"
    )

    approval_ids: dict[str, str] = {}
    for event in list_feedback_events(
        context, project_id=fixture.project_id, version_id=fixture.version_id
    ):
        if not event.comment_text.strip():
            continue
        if event.anchor_text is None or not event.anchor_text.strip():
            continue
        result = request_approval(
            context,
            ApprovalRequest(
                use=suggestion_approval_use(
                    context, event, provider=backend.provider, model="pilot-model"
                ),
                expires_at=MOMENT.replace(year=2027),
            ),
        )
        grant_approval(context, result.approval.approval_id, now=MOMENT)
        # The route's body is JSON, and the ledger's id is a UUID: the string
        # form is what crosses the wire, and the route parses it back.
        approval_ids[event.feedback_id] = str(result.approval.approval_id)
    context.store.session.commit()
    assert approval_ids, "the fixture holds locatable opinions to ask about"

    app = service_app(
        context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        response = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "real",
                "approval_ids": approval_ids,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201, response.text
        payload = response.json()

    assert payload["requests_made"] >= 1, (
        "no request was made, so the run never spent an approval: the subject "
        "the gate compared was not the one the grant names"
    )
    assert wired_backend, "the wired transport was never asked"
    refused = [
        entry["detail"] for entry in payload["requests"] if entry["detail"] == "consent_no_grant"
    ]
    assert not refused, (
        f"{len(refused)} opinion(s) were refused consent_no_grant, so the route "
        "passed a subject the grant does not name"
    )


def test_the_wired_service_refuses_no_more_and_the_substitute_still_runs(
    fixture: Any,
    workspace: Path,
    wired_backend: list[ModelRequest],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Over the API: the wired service answers a real run, and substitute runs too.

    The route reads the backend off ``app.state``; a service assembled by
    :func:`labcairn.cli.commands.service_app` carries the one the workspace
    authorised, so ``mode=real`` is no longer refused
    ``model_suggestion_no_provider`` — and ``mode=substitute``, which needs
    no backend, still runs exactly as it did.
    """
    from labcairn.cli.commands import service_app

    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    _write_providers(workspace, _providers_file(_authorisation()))
    context = fixture.context

    app = service_app(
        context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
    )
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        real = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "real",
            },
            headers=headers,
        )
        # No approvals were presented, so the run spends nothing and every
        # opinion is recorded as unauthorised — but the run *happened*: the
        # point is that the refusal for want of a provider is gone.
        assert real.status_code == 201, real.text
        assert real.json()["mode"] == "real"
        assert real.json()["stopped_reason"] is None

        substitute = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "substitute",
            },
            headers=headers,
        )
        assert substitute.status_code == 201, substitute.text
        assert substitute.json()["model_id"] == "substitute-model"


# --------------------------------------------------------------------------- #
# the draft and the unauthorised workspace
# --------------------------------------------------------------------------- #


def _unauthorised_cases() -> Iterator[tuple[str, str, dict[str, object] | None]]:
    """Every way a record fails to authorise, with the body it fails on.

    Each case is a ``providers.json`` body. The assertion is the same for
    all of them — no backend, service up, refusal unchanged — because the
    property is that **only a filled, well-formed record wires anything**.
    """
    yield "no-record", _providers_file(None), {}
    draft = _authorisation()
    draft["granted_by"] = TBD_BY_OWNER
    yield "draft-field", _providers_file(draft), {}
    draft = _authorisation()
    del draft["destination"]
    yield "missing-field", _providers_file(draft), {}
    draft = _authorisation()
    draft["destination"] = ""
    yield "empty-field", _providers_file(draft), {}
    draft = _authorisation()
    draft["unknown_field"] = "surprise"
    yield "unknown-field", _providers_file(draft), {}
    draft = _authorisation()
    draft["granted_at"] = "not a timestamp"
    yield "bad-timestamp", _providers_file(draft), {}
    draft = _authorisation()
    draft["expires_at"] = "also not a timestamp"
    draft["expires_at"] = TBD_BY_OWNER
    yield "bad-expires", _providers_file(draft), {}
    draft = _authorisation()
    draft["provider"] = "another-provider"
    yield "provider-unknown", _providers_file(draft), {}
    yield (
        "credential-missing",
        _providers_file(_authorisation()),
        {CREDENTIAL_ENV: None},
    )


@pytest.mark.parametrize(
    "case,body,environ_overrides",
    [(name, body, env_over) for name, body, env_over in _unauthorised_cases()],
)
def test_an_unauthorised_workspace_wires_nothing_and_the_service_starts(
    fixture: Any,
    workspace: Path,
    case: str,
    body: str,
    environ_overrides: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every unauthorised state resolves to no backend, and the route refuses.

    The refusal is the route's own ``model_suggestion_no_provider`` — the
    same one an empty service gives — and the service itself is up: the
    session answers, and substitute mode still runs. The environment
    variable the provider names is *unset* for these tests, which is also
    the credential-missing case's own point.
    """
    monkeypatch.delenv(CREDENTIAL_ENV, raising=False)
    for name, value in environ_overrides.items():
        if value is None:
            monkeypatch.delenv(str(name), raising=False)
        else:
            monkeypatch.setenv(str(name), str(value))
    _write_providers(workspace, body)
    context = fixture.context

    backend = model_suggestion_backend(context)
    assert backend is None, f"{case} wires no backend"

    app = create_app(context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        real = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "real",
            },
            headers=headers,
        )
        assert real.status_code == 403, real.text
        assert real.json()["reason"] == "model_suggestion_no_provider"
        substitute = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "substitute",
            },
            headers=headers,
        )
        assert substitute.status_code == 201, substitute.text


def test_a_provider_name_the_file_does_not_configure_wires_nothing(
    fixture: Any, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record pointing at a provider the file does not hold authorises nothing.

    Distinct from the parametrised cases in that the file itself is
    well-formed and the credential is present — the only fault is that the
    record names a provider the ``providers`` object does not configure.
    """
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    _write_providers(workspace, _providers_file(_authorisation(provider="no-such-provider")))
    assert model_suggestion_backend(fixture.context) is None


# --------------------------------------------------------------------------- #
# the broken file
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "body",
    [
        "{ this is not json",
        '{"providers": "not an object"}',
        "[]",
        f'{{"{MODEL_SUGGESTIONS_KEY}": "not an object"}}',
    ],
)
def test_a_broken_providers_file_does_not_break_the_service(
    fixture: Any, workspace: Path, body: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file that cannot be read as configuration leaves the service up.

    The service starts, the real-mode route refuses by name, and nothing
    crashes: a file the operator is editing is not a reason the rest of the
    product stops working. No credential is printed anywhere in the run.
    """
    monkeypatch.delenv(CREDENTIAL_ENV, raising=False)
    _write_providers(workspace, body)
    context = fixture.context

    backend = model_suggestion_backend(context)
    assert backend is None, "a broken file wires no backend"

    app = create_app(context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        real = client.post(
            "/review/suggest",
            json={
                "project_id": fixture.project_id,
                "version_id": fixture.version_id,
                "mode": "real",
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert real.status_code == 403, real.text
        assert real.json()["reason"] == "model_suggestion_no_provider"
        assert FAKE_KEY not in real.text, "no credential is echoed in the refusal"


def test_a_missing_providers_file_wires_nothing(fixture: Any, workspace: Path) -> None:
    """No file at all is the ordinary unauthorised state, not an error."""
    assert model_suggestion_backend(fixture.context) is None


# --------------------------------------------------------------------------- #
# the record's own edges
# --------------------------------------------------------------------------- #


def test_a_draft_record_is_distinguished_from_a_filled_one(
    fixture: Any, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the placeholder blocks the wiring; a filled optional field passes.

    ``expires_at``, ``scope`` and ``grant_id`` are the owner's optional
    refinements: absent, they narrow to the defaults; present, they are
    carried onto the grant. A draft is detected by *content* — the
    placeholder value — and not by which fields happen to be present.
    """
    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    record = _authorisation(
        expires_at="2027-01-01T00:00:00+00:00",
        scope=f"{SUBJECT_REF}/**",
        grant_id="grant-pilot-suggestions",
    )
    _write_providers(workspace, _providers_file(record))
    backend = model_suggestion_backend(fixture.context)
    assert backend is not None, "a fully filled record, optional fields included, wires"
    grant = next(iter(backend.grants))
    assert grant.expires_at == datetime(2027, 1, 1, tzinfo=UTC)
    assert grant.scope == f"{SUBJECT_REF}/**"
    assert grant.grant_id == "grant-pilot-suggestions"


def test_an_expired_authorisation_still_wires_and_the_gate_stops_it(
    fixture: Any, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Expiry is the gate's clock fact, not the wiring's.

    The wiring carries what the record says; whether the grant is in force
    is decided when a request is judged, by
    :meth:`labcairn.security.permissions.Grant.is_in_force`. The wiring
    therefore wires an expired record — the honest reading of the record —
    and the transmit gate is the thing that refuses when the window has
    closed.
    """
    from labcairn.security.permissions import Grant

    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    record = _authorisation(
        granted_at="2025-01-01T00:00:00+00:00",
        expires_at="2025-06-01T00:00:00+00:00",
    )
    _write_providers(workspace, _providers_file(record))
    backend = model_suggestion_backend(fixture.context)
    assert backend is not None, "an expired record is still a record"
    grant = next(iter(backend.grants))
    assert not grant.is_in_force(MOMENT), "the expired grant is not in force"
    assert Grant is not None


# --------------------------------------------------------------------------- #
# the read the desk uses to offer the real mode
# --------------------------------------------------------------------------- #


def _get_authorisation(client: TestClient, token: str) -> dict[str, Any]:
    response = client.get(
        "/review/authorisation",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def test_the_route_serves_the_authorisation_and_no_credential(
    fixture: Any, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The desk's real mode is offered only from the record the CLI reads.

    The route answers with the provider, the provider entry's model, the
    material the newest round was made from, and the record's own expiry.
    **The credential is not in the answer**, and neither is the provider
    entry that names where it lives: the response is composed from the
    record and the model name, never from the settings object.
    """
    from labcairn.papers.chain import material_relative_path

    monkeypatch.setenv(CREDENTIAL_ENV, FAKE_KEY)
    record = _authorisation(expires_at="2027-01-01T00:00:00+00:00")
    _write_providers(workspace, _providers_file(record))
    context = fixture.context

    relative = material_relative_path(context.store.session, fixture.version_id)
    assert relative is not None, "the fixture's version names its material"
    expected = context.resource_for(relative)
    # The read above opened a transaction on the fixture's session; the
    # request owns a fork of its own and would otherwise wait on this one.
    context.store.session.commit()

    app = create_app(context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        response = client.get(
            "/review/authorisation",
            headers={"Authorization": f"Bearer {token}"},
        )
        body = dict(response.json())

    assert response.status_code == 200, response.text
    assert body == {
        "authorised": True,
        "provider": PROVIDER,
        "model": "pilot-model",
        "root_id": expected.root_id,
        "resource_key": expected.declared_key,
        "expires_at": "2027-01-01T00:00:00+00:00",
    }
    assert FAKE_KEY not in response.text, "no credential is served"
    assert CREDENTIAL_ENV not in response.text, "not even the credential's variable name is served"


def test_the_route_says_unauthorised_when_no_record_lives(fixture: Any, workspace: Path) -> None:
    """No record is a shape, not a 404 and not an empty object.

    The desk reads one field — ``authorised`` — and every other field is
    null. A caller that had to tell a missing record from a broken route
    would be reading a status code for a fact the answer can state.
    """
    app = create_app(fixture.context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        response = client.get(
            "/review/authorisation",
            headers={"Authorization": f"Bearer {token}"},
        )
        body = dict(response.json())

    assert response.status_code == 200, response.text
    assert body == {
        "authorised": False,
        "provider": None,
        "model": None,
        "root_id": None,
        "resource_key": None,
        "expires_at": None,
    }


def test_the_route_says_unauthorised_for_a_draft_record(fixture: Any, workspace: Path) -> None:
    """A draft names a provider the owner has not answered for.

    ``TBD by owner`` is a field nobody filled; the service starts and the
    real mode is not offered, because there is no provider a real run could
    legally name.
    """
    _write_providers(workspace, _providers_file(_authorisation(provider="TBD by owner")))

    app = create_app(fixture.context)
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        body = _get_authorisation(client, token)

    assert body["authorised"] is False
    assert body["provider"] is None

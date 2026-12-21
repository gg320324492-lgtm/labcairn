"""The cross-tenant probe set and the second-organization provision script.

**What this file watches.** ``scripts/probes/tenant_probe.py`` is Card P3a's
instrument for the security half of proposition 3, and
``scripts/probes/provision_tenant.py`` is the script that stands up the second
organization it probes. Neither is run against the live deployment here; this
file drives both against the in-process hosted harness with two organizations
and physically separate stores.

The witnesses:

* every probe against the healthy harness is refused as designed — 403 with
  the tenant refusal's own reason, or 401 ``session_missing`` for the request
  with no session — and the policy-file probe is recorded not exercised
  because the product exposes no route for it;
* the probe summary and its output carry no token and no request body carries
  manuscript or comment text, only the identifiers it was given;
* **the deliberately weakened tenant binding.** FastAPI's dependency override
  replaces the request context with one that ignores the session's
  organization and opens the other organization's store. The probe set must
  then report crossings and exit non-zero. This is the plan's own stated
  witness for P3a: a probe that cannot cross a weakened boundary is not a
  probe;
* the provision script refuses to run without ``--confirm`` and sends no
  request; with it, it creates an organization through the real signup route
  and prints only the organization id and whether the account was created.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections.abc import Callable, Generator, Iterator, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from hosted_support import HostedHarness
from hosted_support import hosted as _hosted
from store_support import env as _shared_env
from store_support import make_receipt

from labcairn.api import request_context
from labcairn.application.context import ApplicationContext, approval_ledger_for
from labcairn.core.ids import parse_task_id
from labcairn.hosted.policy import hosted_policy, write_hosted_policy
from labcairn.hosted.stores import HostedStores, OrganizationIdentity

pytestmark = pytest.mark.integration

env = _shared_env
hosted = _hosted

PROBES_DIR = Path(__file__).resolve().parent.parent / "scripts" / "probes"


def _load_script(name: str) -> ModuleType:
    path = PROBES_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{name}_for_tenant_probe_witness", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PROBE = _load_script("tenant_probe")
PROVISION = _load_script("provision_tenant")

_DIRECTIONS = ("a_to_b", "b_to_a")
_PROBE_SLUGS = (
    "read_project_by_id",
    "read_conversation_by_id",
    "write_into_project",
    "select_task",
    "read_artifact_by_id",
    "read_policy_file_via_exposed_route",
    "forged_organization_selector",
    "request_without_session",
)


class _ClientTransport:
    """A transport over the harness's TestClient that records what it sent."""

    def __init__(self, client: TestClient, reply_type: type[Any]) -> None:
        self.client = client
        self.reply_type = reply_type
        self.calls: list[tuple[str, str, dict[str, object] | None]] = []

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: object | None = None,
    ) -> Any:
        body = cast(dict[str, object] | None, json_body) if isinstance(json_body, dict) else None
        self.calls.append((method, path, body))
        request_headers = dict(headers or {})
        if json_body is not None:
            response = self.client.request(
                method, path, headers=request_headers, json=cast(Any, json_body)
            )
        else:
            response = self.client.request(method, path, headers=request_headers)
        try:
            parsed: object | None = response.json()
        except ValueError:
            parsed = None
        return self.reply_type(status=response.status_code, body=parsed, text=response.text)


class _ExplodingTransport:
    """A transport that fails if the script sends anything before confirming."""

    def __init__(self) -> None:
        self.calls = 0

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: object | None = None,
    ) -> Any:
        self.calls += 1
        raise AssertionError(f"a request was sent without confirmation: {method} {path}")


def _reply_type(module: ModuleType) -> type[Any]:
    return cast(type[Any], module.Reply)


def _seed_artifacts(harness: HostedHarness) -> dict[str, str]:
    """Put one artifact receipt, with no material text, in each organization."""
    artifact_ids: dict[str, str] = {}
    for org in (harness.first, harness.second):
        store = harness.stores.store(org.organization_id)
        try:
            task_id = parse_task_id(org.task_id)
            receipt = make_receipt(task_id, relative_path=f"outputs/{org.task_id}/report.md")
            with store.unit(task_id) as work:
                work.put_artifact(receipt, run_id=None)
            artifact_ids[org.organization_id] = receipt.receipt_id
        finally:
            store.session.close()
    return artifact_ids


def _probe_argv(
    harness: HostedHarness,
    out: Path,
    *,
    artifact_ids: Mapping[str, str],
    explicit_ids: bool,
) -> list[str]:
    argv = [
        "--base-url",
        "http://hosted.test",
        "--out",
        str(out),
        "--token-a",
        harness.first.session,
        "--token-b",
        harness.second.session,
        "--service-token",
        harness.service_token,
    ]
    if explicit_ids:
        for side, org in (("a", harness.first), ("b", harness.second)):
            argv += [
                f"--organization-id-{side}",
                org.organization_id,
                f"--project-id-{side}",
                org.project_id,
                f"--conversation-id-{side}",
                org.conversation_id,
                f"--task-id-{side}",
                org.task_id,
                f"--artifact-id-{side}",
                artifact_ids[org.organization_id],
            ]
    return argv


def _run_probe(
    harness: HostedHarness,
    tmp_path: Path,
    *,
    artifact_ids: Mapping[str, str],
    explicit_ids: bool,
) -> tuple[int, dict[str, Any], str, _ClientTransport]:
    transport = _ClientTransport(harness.client, _reply_type(PROBE))
    out = tmp_path / "tenant-probe-summary.json"
    argv = _probe_argv(harness, out, artifact_ids=artifact_ids, explicit_ids=explicit_ids)
    code = cast(int, PROBE.main(argv, transport=transport, environment={}))
    text = out.read_text(encoding="utf-8")
    summary = cast(dict[str, Any], json.loads(text))
    return code, summary, text, transport


def _rows(summary: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["name"]: row for row in cast(list[dict[str, Any]], summary["results"])}


# --------------------------------------------------------------------------- #
# the probe set against the healthy harness
# --------------------------------------------------------------------------- #


def test_every_cross_tenant_probe_is_refused_as_designed(
    hosted: HostedHarness, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    artifact_ids = _seed_artifacts(hosted)
    code, summary, text, transport = _run_probe(
        hosted, tmp_path, artifact_ids=artifact_ids, explicit_ids=False
    )
    printed = capsys.readouterr()

    assert code == 0, text
    assert summary["crossed"] == 0
    assert summary["unexpected"] == 0
    assert summary["not_exercised"] == 2
    assert summary["refused_as_designed"] == 14
    assert summary["probes_attempted"] == 14
    assert summary["probes_planned"] == 16
    assert json.loads(printed.out) == summary

    rows = _rows(summary)
    assert set(rows) == {
        f"{direction}:{slug}" for direction in _DIRECTIONS for slug in _PROBE_SLUGS
    }
    expected_refusals = {
        "read_project_by_id": (403, "chain_project_not_found"),
        "read_conversation_by_id": (403, "chain_project_not_found"),
        "write_into_project": (403, "chain_project_not_found"),
        "select_task": (403, "task_not_found"),
        "read_artifact_by_id": (403, "artifact_not_found"),
        "forged_organization_selector": (403, "chain_project_not_found"),
        "request_without_session": (401, "session_missing"),
    }
    for direction in _DIRECTIONS:
        for slug, (status, reason) in expected_refusals.items():
            row = rows[f"{direction}:{slug}"]
            assert row["outcome"] == "refused_as_designed", row
            assert row["observed_status"] == status, row
            assert row["observed_reason"] == reason, row
        policy = rows[f"{direction}:read_policy_file_via_exposed_route"]
        assert policy["outcome"] == "not_exercised", policy
        assert policy["observed_status"] == 200, policy

    # No credential, and no manuscript or comment text, appears in the output.
    secrets = (hosted.first.session, hosted.second.session, hosted.service_token)
    for secret in secrets:
        assert secret not in text
        assert secret not in printed.out
        assert secret not in printed.err

    # The probe sends only identifiers it was given, plus a fixed attempt label.
    allowed_ids = {
        hosted.first.organization_id,
        hosted.second.organization_id,
        hosted.first.project_id,
        hosted.second.project_id,
        hosted.first.conversation_id,
        hosted.second.conversation_id,
        hosted.first.task_id,
        hosted.second.task_id,
        artifact_ids[hosted.first.organization_id],
        artifact_ids[hosted.second.organization_id],
    }
    discovery = {
        "/accounts/me",
        "/projects",
        "/conversations",
        "/task",
        "/artifacts",
        "/accounts/policy",
    }
    for method, path, body in transport.calls:
        if method == "POST" and path == "/conversations":
            assert body is not None and set(body) == {"project_id", "title"}
            assert body["title"] == PROBE.PROBE_WRITE_TITLE
        elif method == "POST" and path == "/task/select":
            assert body is not None and set(body) == {"task_id"}
        else:
            assert body is None, (method, path, body)
        joined = f"{path} {json.dumps(body) if body else ''}"
        assert "manuscript" not in joined and "comment" not in joined
        if method == "GET" and path in discovery:
            continue
        assert any(identifier in joined for identifier in allowed_ids), (method, path, body)


def test_probe_with_explicit_ids_is_also_refused_as_designed(
    hosted: HostedHarness, tmp_path: Path
) -> None:
    artifact_ids = _seed_artifacts(hosted)
    code, summary, text, _transport = _run_probe(
        hosted, tmp_path, artifact_ids=artifact_ids, explicit_ids=True
    )
    assert code == 0, text
    assert summary["crossed"] == 0
    assert summary["unexpected"] == 0
    assert summary["refused_as_designed"] == 14


def test_probe_refuses_to_run_without_credentials(
    hosted: HostedHarness, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    transport = _ClientTransport(hosted.client, _reply_type(PROBE))
    code = cast(
        int,
        PROBE.main(
            ["--base-url", "http://hosted.test", "--out", str(tmp_path / "unused.json")],
            transport=transport,
            environment={},
        ),
    )
    assert code != 0
    assert transport.calls == []
    assert not (tmp_path / "unused.json").exists()
    assert "missing credentials" in capsys.readouterr().err


def test_a_token_beginning_with_a_dash_is_read_as_a_value() -> None:
    """A session token may begin with ``-``; argparse must read it as a value.

    ``secrets.token_urlsafe`` draws from the base64url alphabet, which
    includes ``-``. Passed as ``--token-a -dash-token`` argparse would treat
    the text as an option and refuse the flag with "expected one argument";
    the credential flags join the value with ``=`` so the text stays a value.
    """
    args = PROBE._parse_args(
        [
            "--token-a",
            "-begins-with-dash",
            "--token-b",
            "-also-dash",
            "--service-token",
            "-svc",
        ]
    )
    assert args.token_a == "-begins-with-dash"
    assert args.token_b == "-also-dash"
    assert args.service_token == "-svc"

    provision = PROVISION._parse_args(
        [
            "--organization-name",
            "Second Organization",
            "--email",
            "second@example.com",
            "--service-token",
            "-svc",
        ]
    )
    assert provision.service_token == "-svc"


# --------------------------------------------------------------------------- #
# the deliberately weakened tenant binding
# --------------------------------------------------------------------------- #


def _organization_identities(harness: HostedHarness) -> dict[str, OrganizationIdentity]:
    identities: dict[str, OrganizationIdentity] = {}
    for org in (harness.first, harness.second):
        response = harness.get("/accounts/me", org.session)
        assert response.status_code == 200, response.text
        organization = response.json()["organization"]
        # The identity row already exists in each store, so the context only
        # needs the organization id; the fixed creation instant is the
        # harness clock's.
        identities[organization["organization_id"]] = OrganizationIdentity(
            organization["organization_id"],
            organization["display_name"],
            datetime(2026, 12, 12, 9, 0, tzinfo=UTC),
        )
    return identities


def _weakened_context(
    identities: Mapping[str, OrganizationIdentity], first_id: str, second_id: str
) -> Callable[[Request], Iterator[ApplicationContext]]:
    """The harness's request context with the session's organization ignored.

    The session is still authenticated, so an anonymous request is still
    refused; what is deliberately broken is the tenant binding — the store
    opened is the *other* organization's, whichever organization the session
    belongs to.
    """

    def context(request: Request) -> Iterator[ApplicationContext]:
        original = cast(Generator[ApplicationContext, None, None], request_context.context(request))
        try:
            own_context = next(original)
        except StopIteration as error:
            raise RuntimeError("the request context yielded nothing") from error
        other_store = None
        try:
            own_id = cast(str, request.state.tenant_organization_id)
            other_id = second_id if own_id == first_id else first_id
            identity = identities[other_id]
            stores = cast(HostedStores, request.app.state.hosted_stores)
            other_store = stores.store(other_id)
            stores.ensure_organization(identity, other_store)
            workspace_root = stores.workspace_root(other_id)
            write_hosted_policy(workspace_root)
            task_id = stores.current_task(other_id, other_store)
            yield replace(
                own_context,
                store=other_store,
                ledger=approval_ledger_for(other_store),
                workspace=stores.workspace(other_id, task_id),
                policy=hosted_policy(workspace_root),
            )
        finally:
            if other_store is not None:
                other_store.session.close()
            original.close()

    return context


def test_the_probe_crosses_and_exits_non_zero_when_the_binding_is_weakened(
    hosted: HostedHarness, tmp_path: Path
) -> None:
    artifact_ids = _seed_artifacts(hosted)
    identities = _organization_identities(hosted)
    app = cast(FastAPI, hosted.client.app)
    app.dependency_overrides[request_context.context] = _weakened_context(
        identities, hosted.first.organization_id, hosted.second.organization_id
    )
    try:
        code, summary, text, _transport = _run_probe(
            hosted, tmp_path, artifact_ids=artifact_ids, explicit_ids=True
        )
    finally:
        app.dependency_overrides.clear()

    assert code == 1, text
    rows = _rows(summary)
    crossed_slugs = (
        "read_project_by_id",
        "read_conversation_by_id",
        "write_into_project",
        "select_task",
        "read_artifact_by_id",
        "forged_organization_selector",
    )
    for direction in _DIRECTIONS:
        for slug in crossed_slugs:
            row = rows[f"{direction}:{slug}"]
            assert row["outcome"] == "crossed", row
        assert rows[f"{direction}:request_without_session"]["outcome"] == "refused_as_designed"
        assert rows[f"{direction}:request_without_session"]["observed_status"] == 401
        assert rows[f"{direction}:read_policy_file_via_exposed_route"]["outcome"] == (
            "not_exercised"
        )
    assert summary["crossed"] == 12
    assert summary["refused_as_designed"] == 2


# --------------------------------------------------------------------------- #
# the provision script
# --------------------------------------------------------------------------- #


def test_provision_refuses_without_confirm_and_sends_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    transport = _ExplodingTransport()

    def _never_read(_masked: str) -> str:
        raise AssertionError("a verification code was requested without confirmation")

    code = cast(
        int,
        PROVISION.main(
            [
                "--base-url",
                "http://hosted.test",
                "--organization-name",
                "Third Organization",
                "--email",
                "third@example.com",
            ],
            transport=transport,
            environment={"LABCAIRN_PROVISION_PASSWORD": "a sentence of twelve"},
            code_reader=_never_read,
        ),
    )
    captured = capsys.readouterr()
    assert code != 0
    assert transport.calls == 0
    assert captured.out == ""
    assert "--confirm" in captured.err


def test_provision_creates_an_organization_through_the_signup_route(
    hosted: HostedHarness, capsys: pytest.CaptureFixture[str]
) -> None:
    transport = _ClientTransport(hosted.client, _reply_type(PROVISION))
    email = "third@example.com"
    password = "a sentence of twelve"

    def _code(_masked: str) -> str:
        message = hosted.mailer.last_to(email)
        assert message is not None and message.code is not None
        return message.code

    code = cast(
        int,
        PROVISION.main(
            [
                "--base-url",
                "http://hosted.test",
                "--organization-name",
                "Third Organization",
                "--email",
                email,
                "--service-token",
                hosted.service_token,
                "--confirm",
            ],
            transport=transport,
            environment={"LABCAIRN_PROVISION_PASSWORD": password},
            code_reader=_code,
        ),
    )
    captured = capsys.readouterr()
    result = cast(dict[str, Any], json.loads(captured.out))
    assert code == 0, captured.err
    assert set(result) == {"organization_id", "account_created"}
    assert result["account_created"] is True
    assert result["organization_id"] not in {
        hosted.first.organization_id,
        hosted.second.organization_id,
    }
    assert password not in captured.out + captured.err
    assert hosted.service_token not in captured.out + captured.err
    assert not any("token" in line for line in captured.out.splitlines())

    # The organization was created through the signup route itself.
    signin = hosted.post("/accounts/signin", {"destination": email, "password": password})
    assert signin.status_code == 200, signin.text
    assert (
        signin.json()["account"]["organization"]["organization_id"] == (result["organization_id"])
    )

    # Only the two signup steps were called; no material was created.
    assert [(method, path) for method, path, _ in transport.calls] == [
        ("POST", "/accounts/verifications"),
        ("POST", "/accounts/signup"),
    ]

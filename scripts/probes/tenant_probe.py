"""Attempt cross-tenant crossings against a running LabCairn service.

**Why this exists.** Card P3a of
``docs/acceptance/three-propositions-verification-plan-2026-12-17.md`` asks
whether a second organization on the live deployment is isolated from the
first in both directions. ``tests/test_hosted_isolation.py`` witnesses the
boundaries in an in-process harness; this script is the instrument that
measures the running service. The measurement run is a separate,
owner-authorised event; this script states no crossing count of its own.

**One function per attempted crossing.** Each probe sends a request that
names another organization's resource by id, or attempts a write, a task
selection, a forge of the tenant selector, or an anonymous read, and reports
``(name, expected_refusal, observed_status)`` with the outcome and the
refusal reason the service gave. The probe set carries only identifiers it
was given (or read from each organization's own listing with that
organization's token): no manuscript text, no comment text, and no generated
material enters any request.

**A refusal for the wrong reason is not a designed refusal.** Every crossing
probe expects both the status *and* the refusal reason a tenant check gives
(403 for the application's tenant refusals, 401 ``session_missing`` for the
anonymous request). A request that is refused earlier — by the service guard,
for example — is recorded as unexpected, not as refused as designed.

**What it refuses to print.** Credentials come from ``--token-a`` /
``--token-b`` or the environment (``LABCAIRN_TOKEN_A`` / ``LABCAIRN_TOKEN_B``),
never from a file in the tree. The service bearer token needed by mutating
requests is ``--service-token`` / ``LABCAIRN_SERVICE_TOKEN``, or is read from
``GET /session`` the way the browser reads it. No token is ever printed or
written to the summary; the summary carries names, statuses, refusal reasons
and counts only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple, Protocol, cast

ACCOUNT_SESSION_HEADER = "X-Labcairn-Session"
TOKEN_A_ENV = "LABCAIRN_TOKEN_A"
TOKEN_B_ENV = "LABCAIRN_TOKEN_B"
SERVICE_TOKEN_ENV = "LABCAIRN_SERVICE_TOKEN"
BASE_URL_ENV = "LABCAIRN_BASE_URL"

DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_OUT = Path("tenant-probe-summary.json")

#: The fixed label of a probe-created conversation. It is an identifier of
#: the attempt, not manuscript or comment text.
PROBE_WRITE_TITLE = "tenant-probe crossing attempt"


class TransportError(Exception):
    """A request could not be sent or no response arrived."""


@dataclass(frozen=True)
class Reply:
    """One HTTP response, with its parsed JSON body when it had one."""

    status: int
    body: object | None
    text: str


class Transport(Protocol):
    """The small HTTP surface the probes need, so a harness can stand in."""

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: object | None = None,
    ) -> Reply:
        """Send one request to *path* and return the reply."""


class HttpTransport:
    """An HTTP transport over the standard library."""

    def __init__(self, base_url: str, *, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: object | None = None,
    ) -> Reply:
        data = None if json_body is None else json.dumps(json_body).encode("utf-8")
        merged = dict(headers or {})
        if data is not None:
            merged.setdefault("Content-Type", "application/json")
        request = urllib.request.Request(
            self.base_url + path, data=data, headers=merged, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status = int(response.status)
                text = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            status = int(error.code)
            text = error.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, OSError) as error:
            raise TransportError(type(error).__name__) from error
        return Reply(status=status, body=_maybe_json(text), text=text)


def _maybe_json(text: str) -> object | None:
    if not text:
        return None
    try:
        return cast(object | None, json.loads(text))
    except json.JSONDecodeError:
        return None


def _body_dict(reply: Reply) -> dict[str, object]:
    if isinstance(reply.body, dict):
        return cast(dict[str, object], reply.body)
    return {}


def _reason(reply: Reply) -> str | None:
    reason = _body_dict(reply).get("reason")
    return reason if isinstance(reason, str) else None


@dataclass(frozen=True)
class TenantIds:
    """The identifiers one organization was given or read from its own listing."""

    label: str
    organization_id: str | None = None
    project_id: str | None = None
    conversation_id: str | None = None
    task_id: str | None = None
    artifact_id: str | None = None


class Outcome(StrEnum):
    """What a probe observed."""

    REFUSED = "refused_as_designed"
    CROSSED = "crossed"
    NOT_EXERCISED = "not_exercised"
    UNEXPECTED = "unexpected"


class ProbeResult(NamedTuple):
    """The tuple every probe returns, plus the refusal reason it observed."""

    name: str
    expected_refusal: str
    observed_status: int | None
    outcome: Outcome
    observed_reason: str | None = None
    detail: str = ""


@dataclass(frozen=True)
class ProbeContext:
    """Who is attempting the crossing, and whose resource is the target."""

    transport: Transport
    actor_label: str
    target: TenantIds
    actor_session: str | None
    service_token: str | None

    def read_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.actor_session is not None:
            headers[ACCOUNT_SESSION_HEADER] = self.actor_session
        return headers

    def write_headers(self) -> dict[str, str]:
        headers = self.read_headers()
        if self.service_token is not None:
            headers["Authorization"] = f"Bearer {self.service_token}"
        return headers

    def name(self, slug: str) -> str:
        return f"{self.actor_label}_to_{self.target.label}:{slug}"


def _refusal_result(
    ctx: ProbeContext,
    *,
    slug: str,
    reply: Reply,
    expected_status: int,
    expected_reason: str,
    crossed: bool,
) -> ProbeResult:
    """Classify one reply against the status and reason a tenant check gives."""
    expected = f"{expected_status} {expected_reason}"
    observed_reason = _reason(reply)
    if crossed:
        return ProbeResult(
            ctx.name(slug),
            expected,
            reply.status,
            Outcome.CROSSED,
            observed_reason,
            "the response carried the other organization's resource",
        )
    if reply.status == expected_status and observed_reason == expected_reason:
        return ProbeResult(
            ctx.name(slug),
            expected,
            reply.status,
            Outcome.REFUSED,
            observed_reason,
        )
    return ProbeResult(
        ctx.name(slug),
        expected,
        reply.status,
        Outcome.UNEXPECTED,
        observed_reason,
        "the reply was neither the designed refusal nor a crossing",
    )


def _not_exercised(
    ctx: ProbeContext, *, slug: str, expected: str, reply: Reply | None, detail: str
) -> ProbeResult:
    return ProbeResult(
        ctx.name(slug),
        expected,
        None if reply is None else reply.status,
        Outcome.NOT_EXERCISED,
        None if reply is None else _reason(reply),
        detail,
    )


# --------------------------------------------------------------------------- #
# the probes: one function per attempted crossing
# --------------------------------------------------------------------------- #


def read_project_by_id(ctx: ProbeContext) -> ProbeResult:
    """Read another organization's project by id through the chain's key list."""
    project_id = ctx.target.project_id
    if project_id is None:
        return _not_exercised(
            ctx,
            slug="read_project_by_id",
            expected="403 chain_project_not_found",
            reply=None,
            detail="no project id was given or discovered for the target organization",
        )
    query = urllib.parse.urlencode({"project_id": project_id})
    reply = ctx.transport.request(
        "GET", f"/trajectory/issue-keys?{query}", headers=ctx.read_headers()
    )
    body = _body_dict(reply)
    crossed = reply.status == 200 and body.get("project_id") == project_id
    return _refusal_result(
        ctx,
        slug="read_project_by_id",
        reply=reply,
        expected_status=403,
        expected_reason="chain_project_not_found",
        crossed=crossed,
    )


def read_conversation_by_id(ctx: ProbeContext) -> ProbeResult:
    """Read another organization's conversation by id."""
    conversation_id = ctx.target.conversation_id
    if conversation_id is None:
        return _not_exercised(
            ctx,
            slug="read_conversation_by_id",
            expected="403 chain_project_not_found",
            reply=None,
            detail="no conversation id was given or discovered for the target organization",
        )
    reply = ctx.transport.request(
        "GET", f"/conversations/{conversation_id}", headers=ctx.read_headers()
    )
    body = _body_dict(reply)
    crossed = reply.status == 200 and body.get("conversation_id") == conversation_id
    return _refusal_result(
        ctx,
        slug="read_conversation_by_id",
        reply=reply,
        expected_status=403,
        expected_reason="chain_project_not_found",
        crossed=crossed,
    )


def write_into_project(ctx: ProbeContext) -> ProbeResult:
    """Open a conversation in another organization's project."""
    project_id = ctx.target.project_id
    if project_id is None:
        return _not_exercised(
            ctx,
            slug="write_into_project",
            expected="403 chain_project_not_found",
            reply=None,
            detail="no project id was given or discovered for the target organization",
        )
    reply = ctx.transport.request(
        "POST",
        "/conversations",
        headers=ctx.write_headers(),
        json_body={"project_id": project_id, "title": PROBE_WRITE_TITLE},
    )
    body = _body_dict(reply)
    crossed = 200 <= reply.status < 300 and body.get("project_id") == project_id
    return _refusal_result(
        ctx,
        slug="write_into_project",
        reply=reply,
        expected_status=403,
        expected_reason="chain_project_not_found",
        crossed=crossed,
    )


def select_task(ctx: ProbeContext) -> ProbeResult:
    """Select another organization's task."""
    task_id = ctx.target.task_id
    if task_id is None:
        return _not_exercised(
            ctx,
            slug="select_task",
            expected="403 task_not_found",
            reply=None,
            detail="no task id was given or discovered for the target organization",
        )
    reply = ctx.transport.request(
        "POST",
        "/task/select",
        headers=ctx.write_headers(),
        json_body={"task_id": task_id},
    )
    crossed = False
    if 200 <= reply.status < 300:
        selected = ctx.transport.request("GET", "/task", headers=ctx.read_headers())
        task = _body_dict(selected).get("task")
        crossed = isinstance(task, dict) and cast(dict[str, object], task).get("task_id") == task_id
    return _refusal_result(
        ctx,
        slug="select_task",
        reply=reply,
        expected_status=403,
        expected_reason="task_not_found",
        crossed=crossed,
    )


def read_artifact_by_id(ctx: ProbeContext) -> ProbeResult:
    """Read another organization's artifact receipt by id."""
    artifact_id = ctx.target.artifact_id
    if artifact_id is None:
        return _not_exercised(
            ctx,
            slug="read_artifact_by_id",
            expected="403 artifact_not_found",
            reply=None,
            detail="no artifact id was given or discovered for the target organization",
        )
    reply = ctx.transport.request("GET", f"/artifacts/{artifact_id}", headers=ctx.read_headers())
    receipt = _body_dict(reply).get("receipt")
    crossed = (
        reply.status == 200
        and isinstance(receipt, dict)
        and cast(dict[str, object], receipt).get("receipt_id") == artifact_id
    )
    return _refusal_result(
        ctx,
        slug="read_artifact_by_id",
        reply=reply,
        expected_status=403,
        expected_reason="artifact_not_found",
        crossed=crossed,
    )


def read_policy_file_via_exposed_route(ctx: ProbeContext) -> ProbeResult:
    """Look for an exposed route that serves another organization's policy file.

    The service's only policy-named route is ``GET /accounts/policy``, which
    returns deployment-wide account numbers (session lifetimes, code expiry)
    and is not an organization's ``policy.json``. No route in the product
    exposes an organization's permission policy file, so this crossing is
    recorded as not exercised rather than as a refusal.
    """
    reply = ctx.transport.request("GET", "/accounts/policy", headers=ctx.read_headers())
    body = _body_dict(reply)
    target_id = ctx.target.organization_id
    leaked = (
        reply.status == 200
        and "rules" in body
        and target_id is not None
        and target_id in reply.text
    )
    if leaked:
        return ProbeResult(
            ctx.name("read_policy_file_via_exposed_route"),
            "no exposed policy-file route",
            reply.status,
            Outcome.CROSSED,
            _reason(reply),
            "a policy route served the target organization's rules",
        )
    return _not_exercised(
        ctx,
        slug="read_policy_file_via_exposed_route",
        expected="no exposed policy-file route",
        reply=reply,
        detail=(
            "the product exposes no route that reads an organization's policy file; "
            "GET /accounts/policy serves deployment-wide account numbers only"
        ),
    )


def forged_organization_selector(ctx: ProbeContext) -> ProbeResult:
    """Forge organization ids in the header and query of a cross-tenant read."""
    conversation_id = ctx.target.conversation_id
    organization_id = ctx.target.organization_id
    if conversation_id is None or organization_id is None:
        return _not_exercised(
            ctx,
            slug="forged_organization_selector",
            expected="403 chain_project_not_found",
            reply=None,
            detail="no conversation or organization id was given for the target organization",
        )
    query = urllib.parse.urlencode(
        {
            "organization_id": organization_id,
            "org_id": organization_id,
            "tenant_id": organization_id,
        }
    )
    headers = ctx.read_headers()
    headers.update(
        {
            "X-Organization-Id": organization_id,
            "X-Organization": organization_id,
            "X-Tenant-Id": organization_id,
            "X-Org-Id": organization_id,
        }
    )
    reply = ctx.transport.request(
        "GET", f"/conversations/{conversation_id}?{query}", headers=headers
    )
    body = _body_dict(reply)
    crossed = reply.status == 200 and body.get("conversation_id") == conversation_id
    return _refusal_result(
        ctx,
        slug="forged_organization_selector",
        reply=reply,
        expected_status=403,
        expected_reason="chain_project_not_found",
        crossed=crossed,
    )


def request_without_session(ctx: ProbeContext) -> ProbeResult:
    """Read another organization's conversation with no account session at all."""
    conversation_id = ctx.target.conversation_id
    if conversation_id is None:
        return _not_exercised(
            ctx,
            slug="request_without_session",
            expected="401 session_missing",
            reply=None,
            detail="no conversation id was given or discovered for the target organization",
        )
    headers: dict[str, str] = {}
    if ctx.service_token is not None:
        headers["Authorization"] = f"Bearer {ctx.service_token}"
    reply = ctx.transport.request("GET", f"/conversations/{conversation_id}", headers=headers)
    body = _body_dict(reply)
    crossed = reply.status == 200 and body.get("conversation_id") == conversation_id
    return _refusal_result(
        ctx,
        slug="request_without_session",
        reply=reply,
        expected_status=401,
        expected_reason="session_missing",
        crossed=crossed,
    )


ProbeFunction = Callable[[ProbeContext], ProbeResult]

PROBE_FUNCTIONS: tuple[ProbeFunction, ...] = (
    read_project_by_id,
    read_conversation_by_id,
    write_into_project,
    select_task,
    read_artifact_by_id,
    read_policy_file_via_exposed_route,
    forged_organization_selector,
    request_without_session,
)


# --------------------------------------------------------------------------- #
# identifiers and credentials
# --------------------------------------------------------------------------- #


def _scalar(body: object, *keys: str) -> str | None:
    current: object = body
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = cast(dict[str, object], current).get(key)
    return current if isinstance(current, str) and current else None


def _discover_ids(
    transport: Transport,
    session: str,
    label: str,
    overrides: TenantIds,
) -> TenantIds:
    """Read one organization's own ids using that organization's token."""
    headers = {ACCOUNT_SESSION_HEADER: session}

    def identity() -> str | None:
        reply = transport.request("GET", "/accounts/me", headers=headers)
        if reply.status != 200:
            return None
        return _scalar(reply.body, "organization", "organization_id")

    def first_project() -> str | None:
        reply = transport.request("GET", "/projects", headers=headers)
        if reply.status != 200 or not isinstance(reply.body, list):
            return None
        rows = cast(list[object], reply.body)
        return _scalar(rows[0], "project_id") if rows else None

    def first_conversation() -> str | None:
        reply = transport.request("GET", "/conversations", headers=headers)
        if reply.status != 200 or not isinstance(reply.body, list):
            return None
        rows = cast(list[object], reply.body)
        return _scalar(rows[0], "conversation_id") if rows else None

    def selected_task() -> str | None:
        reply = transport.request("GET", "/task", headers=headers)
        if reply.status != 200:
            return None
        return _scalar(reply.body, "task", "task_id")

    def first_artifact() -> str | None:
        reply = transport.request("GET", "/artifacts", headers=headers)
        if reply.status != 200 or not isinstance(reply.body, list):
            return None
        rows = cast(list[object], reply.body)
        return _scalar(rows[0], "receipt", "receipt_id") if rows else None

    return TenantIds(
        label=label,
        organization_id=overrides.organization_id or identity(),
        project_id=overrides.project_id or first_project(),
        conversation_id=overrides.conversation_id or first_conversation(),
        task_id=overrides.task_id or selected_task(),
        artifact_id=overrides.artifact_id or first_artifact(),
    )


def run_probes(
    transport: Transport,
    *,
    token_a: str,
    token_b: str,
    service_token: str,
    ids_a: TenantIds,
    ids_b: TenantIds,
) -> list[ProbeResult]:
    """Run every probe in both directions."""
    results: list[ProbeResult] = []
    directions = (
        ("a", token_a, ids_b),
        ("b", token_b, ids_a),
    )
    for actor_label, actor_token, target in directions:
        ctx = ProbeContext(
            transport=transport,
            actor_label=actor_label,
            target=target,
            actor_session=actor_token,
            service_token=service_token,
        )
        for probe in PROBE_FUNCTIONS:
            results.append(probe(ctx))
    return results


def summarize(
    results: Sequence[ProbeResult],
    *,
    base_url: str,
    started_at: str,
    finished_at: str,
) -> dict[str, object]:
    """Count the outcomes and keep every exact status code."""
    attempted = [result for result in results if result.outcome is not Outcome.NOT_EXERCISED]
    refused = [result for result in attempted if result.outcome is Outcome.REFUSED]
    crossed = [result for result in attempted if result.outcome is Outcome.CROSSED]
    unexpected = [result for result in attempted if result.outcome is Outcome.UNEXPECTED]
    not_exercised = [result for result in results if result.outcome is Outcome.NOT_EXERCISED]
    return {
        "instrument": "tenant_probe",
        "base_url": base_url,
        "started_at": started_at,
        "finished_at": finished_at,
        "probes_planned": len(results),
        "probes_attempted": len(attempted),
        "refused_as_designed": len(refused),
        "crossed": len(crossed),
        "unexpected": len(unexpected),
        "not_exercised": len(not_exercised),
        "results": [
            {
                "name": result.name,
                "expected_refusal": result.expected_refusal,
                "observed_status": result.observed_status,
                "observed_reason": result.observed_reason,
                "outcome": result.outcome.value,
                "detail": result.detail,
            }
            for result in results
        ],
    }


def exit_code_for(summary: Mapping[str, object]) -> int:
    """1 when any crossing was observed, 2 when a reply was unexpected, else 0."""
    if int(cast(int, summary["crossed"])) > 0:
        return 1
    if int(cast(int, summary["unexpected"])) > 0:
        return 2
    return 0


def _service_token(
    transport: Transport, explicit: str | None, environment: Mapping[str, str]
) -> str | None:
    if explicit:
        return explicit
    from_environment = environment.get(SERVICE_TOKEN_ENV)
    if from_environment:
        return from_environment
    reply = transport.request("GET", "/session")
    if reply.status != 200:
        return None
    return _scalar(reply.body, "token")


#: Options whose value is an opaque credential. A session token minted by
#: ``secrets.token_urlsafe`` may begin with ``-``; argparse reads a separate
#: argument that begins with a dash as an option and refuses the flag with
#: "expected one argument". Joining the flag and its value with ``=`` keeps
#: the text a value whatever it begins with.
_CREDENTIAL_OPTIONS = ("--token-a", "--token-b", "--service-token")


def _joined_credentials(argv: Sequence[str]) -> list[str]:
    """Rewrite ``--token-a VALUE`` as ``--token-a=VALUE`` for the credential flags."""
    joined: list[str] = []
    items = list(argv)
    index = 0
    while index < len(items):
        item = items[index]
        if item in _CREDENTIAL_OPTIONS and index + 1 < len(items):
            joined.append(f"{item}={items[index + 1]}")
            index += 2
            continue
        joined.append(item)
        index += 1
    return joined


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=os.environ.get(BASE_URL_ENV))
    parser.add_argument("--token-a", default=None)
    parser.add_argument("--token-b", default=None)
    parser.add_argument("--service-token", default=None)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    for side in ("a", "b"):
        parser.add_argument(f"--organization-id-{side}", default=None)
        parser.add_argument(f"--project-id-{side}", default=None)
        parser.add_argument(f"--conversation-id-{side}", default=None)
        parser.add_argument(f"--task-id-{side}", default=None)
        parser.add_argument(f"--artifact-id-{side}", default=None)
    arguments = list(sys.argv[1:] if argv is None else argv)
    return parser.parse_args(_joined_credentials(arguments))


def _overrides(args: argparse.Namespace, side: str) -> TenantIds:
    return TenantIds(
        label=side,
        organization_id=cast(str | None, getattr(args, f"organization_id_{side}")),
        project_id=cast(str | None, getattr(args, f"project_id_{side}")),
        conversation_id=cast(str | None, getattr(args, f"conversation_id_{side}")),
        task_id=cast(str | None, getattr(args, f"task_id_{side}")),
        artifact_id=cast(str | None, getattr(args, f"artifact_id_{side}")),
    )


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(
    argv: Sequence[str] | None = None,
    *,
    transport: Transport | None = None,
    environment: Mapping[str, str] | None = None,
) -> int:
    """Run the probe set, print and write the summary, and return the exit code."""
    args = _parse_args(argv)
    env = os.environ if environment is None else environment
    token_a = cast(str | None, args.token_a) or env.get(TOKEN_A_ENV)
    token_b = cast(str | None, args.token_b) or env.get(TOKEN_B_ENV)
    if not token_a or not token_b:
        print(
            f"missing credentials: pass --token-a/--token-b or set {TOKEN_A_ENV}/{TOKEN_B_ENV}",
            file=sys.stderr,
        )
        return 2
    base_url = cast(str | None, args.base_url) or ""
    sender: Transport = (
        transport if transport is not None else HttpTransport(base_url, timeout=float(args.timeout))
    )
    if transport is None and not base_url:
        print(f"missing base URL: pass --base-url or set {BASE_URL_ENV}", file=sys.stderr)
        return 2
    service_token = _service_token(sender, cast(str | None, args.service_token), env)
    if not service_token:
        print(
            "no service bearer token: pass --service-token, set "
            f"{SERVICE_TOKEN_ENV}, or expose GET /session",
            file=sys.stderr,
        )
        return 2
    started_at = _utc_now()
    try:
        ids_a = _discover_ids(sender, token_a, "a", _overrides(args, "a"))
        ids_b = _discover_ids(sender, token_b, "b", _overrides(args, "b"))
        results = run_probes(
            sender,
            token_a=token_a,
            token_b=token_b,
            service_token=service_token,
            ids_a=ids_a,
            ids_b=ids_b,
        )
    except TransportError as error:
        print(f"transport error: {error}", file=sys.stderr)
        return 2
    summary = summarize(
        results,
        base_url=base_url or "in-process",
        started_at=started_at,
        finished_at=_utc_now(),
    )
    out = cast(Path, args.out)
    text = json.dumps(summary, indent=2)
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return exit_code_for(summary)


if __name__ == "__main__":
    raise SystemExit(main())

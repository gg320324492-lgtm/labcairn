"""Create a second organization on a deployment through the signup route.

**Why this exists.** Card P3a of
``docs/acceptance/three-propositions-verification-plan-2026-12-17.md`` needs a
second organization on the live deployment before the cross-tenant probe set
has anything to cross into. The service already mints an organization when a
signup supplies an organization name; this script is the operator's way to
make that call without reaching into the server.

**Two calls, and nothing else.** The script requests a signup verification
code (``POST /accounts/verifications``), reads the code the operator received,
and signs up with the organization name (``POST /accounts/signup``). It does
not create projects, conversations, tasks, artifacts or material; synthetic
material is the measurement run's job.

**It writes to a live deployment, so it refuses without ``--confirm``.**
Without the flag the script exits before sending any request or reading any
credential.

**It prints only two facts: the organization id and whether the account was
created.** The session token the signup route returns is dropped and never
printed. The password and verification code come from the environment or an
interactive prompt, never from a file in the tree and never from the command
line's arguments.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol, cast

BASE_URL_ENV = "LABCAIRN_BASE_URL"
SERVICE_TOKEN_ENV = "LABCAIRN_SERVICE_TOKEN"
PASSWORD_ENV = "LABCAIRN_PROVISION_PASSWORD"
VERIFICATION_CODE_ENV = "LABCAIRN_VERIFICATION_CODE"

DEFAULT_TIMEOUT_SECONDS = 30.0


class TransportError(Exception):
    """A request could not be sent or no response arrived."""


@dataclass(frozen=True)
class Reply:
    status: int
    body: object | None
    text: str


class Transport(Protocol):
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
        try:
            parsed: object | None = json.loads(text) if text else None
        except json.JSONDecodeError:
            parsed = None
        return Reply(status=status, body=parsed, text=text)


def _body_dict(reply: Reply) -> dict[str, object]:
    if isinstance(reply.body, dict):
        return cast(dict[str, object], reply.body)
    return {}


def _scalar(body: object, *keys: str) -> str | None:
    current: object = body
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = cast(dict[str, object], current).get(key)
    return current if isinstance(current, str) and current else None


def _refusal_reason(reply: Reply) -> str:
    reason = _body_dict(reply).get("reason")
    if isinstance(reason, str):
        return reason
    return f"http_{reply.status}"


@dataclass(frozen=True)
class ProvisionOutcome:
    organization_id: str | None
    account_created: bool
    reason: str | None = None


def provision_tenant(
    transport: Transport,
    *,
    organization_name: str,
    email: str,
    display_name: str,
    password: str,
    service_token: str,
    code_reader: Callable[[str], str],
) -> ProvisionOutcome:
    """Request a signup code, read it, and sign up with an organization name."""
    headers = {"Authorization": f"Bearer {service_token}"}
    verification = transport.request(
        "POST",
        "/accounts/verifications",
        headers=headers,
        json_body={"destination": email, "purpose": "signup"},
    )
    if verification.status != 201:
        reason = _refusal_reason(verification)
        return ProvisionOutcome(None, False, f"verification_refused:{reason}")
    challenge_id = _scalar(verification.body, "challenge_id")
    if challenge_id is None:
        return ProvisionOutcome(None, False, "verification_refused:challenge_missing")
    masked = _scalar(verification.body, "destination") or "the destination"
    try:
        code = code_reader(masked)
    except (EOFError, KeyboardInterrupt):
        return ProvisionOutcome(None, False, "verification_code_missing")
    signup = transport.request(
        "POST",
        "/accounts/signup",
        headers=headers,
        json_body={
            "challenge_id": challenge_id,
            "code": code,
            "display_name": display_name,
            "password": password,
            "organization_name": organization_name,
        },
    )
    if signup.status != 201:
        return ProvisionOutcome(None, False, f"signup_refused:{_refusal_reason(signup)}")
    organization_id = _scalar(signup.body, "account", "organization", "organization_id")
    if organization_id is None:
        return ProvisionOutcome(None, False, "signup_refused:organization_missing")
    return ProvisionOutcome(organization_id, True)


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


def _interactive_code_reader(environment: Mapping[str, str]) -> Callable[[str], str]:
    from_environment = environment.get(VERIFICATION_CODE_ENV)

    def read(masked: str) -> str:
        if from_environment:
            return from_environment
        sys.stderr.write(f"verification code sent to {masked}: ")
        sys.stderr.flush()
        line = sys.stdin.readline()
        if not line:
            raise EOFError
        return line.strip()

    return read


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--organization-name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--display-name", default=None)
    parser.add_argument("--service-token", default=None)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="required: creating an organization writes to a live deployment",
    )
    arguments = list(sys.argv[1:] if argv is None else argv)
    return parser.parse_args(_joined_service_token(arguments))


def _joined_service_token(argv: Sequence[str]) -> list[str]:
    """Rewrite ``--service-token VALUE`` as ``--service-token=VALUE``.

    A session token minted by ``secrets.token_urlsafe`` may begin with ``-``,
    which argparse reads as an option when it stands alone; the joined form
    keeps the text a value.
    """
    joined: list[str] = []
    index = 0
    while index < len(argv):
        item = argv[index]
        if item == "--service-token" and index + 1 < len(argv):
            joined.append(f"{item}={argv[index + 1]}")
            index += 2
            continue
        joined.append(item)
        index += 1
    return joined


def _print_outcome(outcome: ProvisionOutcome) -> None:
    print(
        json.dumps(
            {
                "organization_id": outcome.organization_id,
                "account_created": outcome.account_created,
            }
        )
    )


def main(
    argv: Sequence[str] | None = None,
    *,
    transport: Transport | None = None,
    environment: Mapping[str, str] | None = None,
    code_reader: Callable[[str], str] | None = None,
) -> int:
    """Provision one organization, print the two facts, and return the status."""
    args = _parse_args(argv)
    if not args.confirm:
        print(
            "refusing to create an organization without --confirm: "
            "this writes to a live deployment",
            file=sys.stderr,
        )
        return 2
    env = os.environ if environment is None else environment
    base_url = cast(str | None, args.base_url) or env.get(BASE_URL_ENV) or ""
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
    email = cast(str, args.email)
    password = env.get(PASSWORD_ENV)
    if not password:
        password = getpass.getpass("password for the new account: ", stream=sys.stderr)
    display_name = cast(str | None, args.display_name) or email.split("@", 1)[0]
    reader = code_reader if code_reader is not None else _interactive_code_reader(env)
    try:
        outcome = provision_tenant(
            sender,
            organization_name=cast(str, args.organization_name),
            email=email,
            display_name=display_name,
            password=password,
            service_token=service_token,
            code_reader=reader,
        )
    except TransportError as error:
        print(f"transport error: {error}", file=sys.stderr)
        return 2
    _print_outcome(outcome)
    if outcome.account_created:
        return 0
    print(f"provisioning refused: {outcome.reason}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

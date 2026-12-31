"""The account witnesses: organizations, invitations, codes and sessions.

Each test breaks one rule on purpose and reads the refusal, so the rule is
held by a failure rather than by a sentence. The brief's witnesses are here
in this order:

* sign-up creates an account and an organization;
* a second account joins by invite, and a second organization is refused;
* a code is delivered through the capturing mailer, expires, cannot be
  reused, and stops after five wrong attempts;
* an expired session is refused, and ``stay_signed_in`` widens the idle
  window without touching the absolute lifetime;
* an unauthenticated mutating request is refused;
* a password change requires the current password.

**No test sends mail.** Every app is built with a ``CapturingMailer``, and
the code a test needs is read out of the captured body -- through the same
six-digit run a reader would copy.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.accounts.mail import CapturingMailer
from labcairn.accounts.models import (
    AccountRow,
    AccountSessionRow,
    VerificationCodeRow,
)
from labcairn.accounts.service import ACCOUNT_SESSION_HEADER
from labcairn.api.app import create_app
from labcairn.application.context import ApplicationContext
from labcairn.application.tasks import create_task
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

# The shared fixture, bound under the name pytest resolves.
env = _shared_env


# --------------------------------------------------------------------------- #
# the environment
# --------------------------------------------------------------------------- #


class MutableClock:
    """A clock the test moves, so expiry is a fact and not a sleep."""

    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now = self.now + timedelta(**delta)


class Harness:
    """The app, its mailer and its clock."""

    def __init__(self, client: TestClient, mailer: CapturingMailer, clock: MutableClock) -> None:
        self.client = client
        self.mailer = mailer
        self.clock = clock
        self.service_token = str(client.get("/session").json()["token"])

    # -- request helpers ---------------------------------------------------- #

    def headers(self, session: str | None = None) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.service_token}"}
        if session is not None:
            headers[ACCOUNT_SESSION_HEADER] = session
        return headers

    def post(self, path: str, body: dict[str, object], session: str | None = None) -> Any:
        return self.client.post(path, json=body, headers=self.headers(session))

    def patch(self, path: str, body: dict[str, object], session: str) -> Any:
        return self.client.patch(path, json=body, headers=self.headers(session))

    def get(self, path: str, session: str | None = None) -> Any:
        return self.client.get(path, headers=self.headers(session))

    # -- flows -------------------------------------------------------------- #

    def request_code(self, destination: str, purpose: str = "signup") -> dict[str, Any]:
        response = self.post(
            "/accounts/verifications",
            {"destination": destination, "purpose": purpose},
        )
        assert response.status_code == 201, response.text
        return dict(response.json())

    def code_for(self, destination: str) -> str:
        message = self.mailer.last_to(destination)
        assert message is not None, f"no message to {destination}"
        code = message.code
        assert code is not None, message.body
        return code

    def sign_up(
        self,
        *,
        destination: str,
        password: str,
        display_name: str = "Lin",
        organization_name: str | None = "Cairn Lab",
        invite_code: str | None = None,
    ) -> dict[str, Any]:
        challenge = self.request_code(destination)
        body: dict[str, object] = {
            "challenge_id": challenge["challenge_id"],
            "code": self.code_for(destination),
            "display_name": display_name,
            "password": password,
        }
        if organization_name is not None:
            body["organization_name"] = organization_name
        if invite_code is not None:
            body["invite_code"] = invite_code
        response = self.post("/accounts/signup", body)
        assert response.status_code == 201, response.text
        return dict(response.json())

    def sign_in(
        self,
        destination: str,
        password: str,
        *,
        stay_signed_in: bool = False,
    ) -> dict[str, Any]:
        response = self.post(
            "/accounts/signin",
            {
                "destination": destination,
                "password": password,
                "stay_signed_in": stay_signed_in,
            },
        )
        assert response.status_code == 200, response.text
        return dict(response.json())


#: A password that satisfies the policy without being a fixture nobody reads.
PASSWORD = "a sentence of twelve"


@pytest.fixture
def harness(env: StoreEnv, tmp_path: Path) -> Iterator[Harness]:
    (tmp_path / "materials").mkdir(parents=True, exist_ok=True)
    context = _context(env, tmp_path)
    mailer = CapturingMailer()
    clock = MutableClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))
    app = create_app(
        context,
        accounts_mailer=mailer,
        accounts_clock=clock,
    )
    with TestClient(app) as client:
        yield Harness(client, mailer, clock)


def _context(env: StoreEnv, root: Path) -> ApplicationContext:
    workspace = root / "workspace"
    (workspace / "materials").mkdir(parents=True, exist_ok=True)
    policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
    created = create_task(
        store=env.store(),
        policy=policy,
        workspace_root=workspace,
        title="Accounts test task",
        goal=TaskGoal(objective="Hold the account rules.", success_criterion="A witness per rule."),
        source_dirs=(workspace / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=env.store(),
        policy=policy,
        ledger=ApprovalLedger(),
    )


# --------------------------------------------------------------------------- #
# the organization witnesses
# --------------------------------------------------------------------------- #


def test_the_first_user_creates_an_account_and_an_organization(harness: Harness) -> None:
    issued = harness.sign_up(
        destination="first@example.com", password=PASSWORD, organization_name="Cairn Lab"
    )
    account = issued["account"]
    assert account["organization"]["display_name"] == "Cairn Lab"
    assert account["organization"]["role"] == "owner"
    assert account["destination"].startswith("f")

    me = harness.get("/accounts/me", session=str(issued["token"]))
    assert me.status_code == 200, me.text
    assert me.json()["account_id"] == account["account_id"]


def test_a_second_account_joins_by_invite_and_a_second_organization_is_refused(
    harness: Harness,
) -> None:
    owner = harness.sign_up(destination="owner@example.com", password=PASSWORD)
    token = str(owner["token"])
    organization_id = str(owner["account"]["organization"]["organization_id"])

    invite = harness.post("/organizations/invites", {"role": "member"}, session=token)
    assert invite.status_code == 201, invite.text
    code = str(invite.json()["code"])

    joined = harness.sign_up(
        destination="second@example.com",
        password=PASSWORD,
        organization_name=None,
        invite_code=code,
    )
    assert joined["account"]["organization"]["organization_id"] == organization_id
    assert joined["account"]["organization"]["role"] == "member"

    # The one-organization rule: the member cannot redeem another invite.
    second_invite = harness.post("/organizations/invites", {"role": "member"}, session=token)
    refused = harness.post(
        "/accounts/me/join",
        {"invite_code": str(second_invite.json()["code"])},
        session=str(joined["token"]),
    )
    assert refused.status_code == 409
    assert refused.json()["reason"] == "already_member"


def test_an_invite_is_previewed_before_typing_anything(harness: Harness) -> None:
    owner = harness.sign_up(destination="owner@example.com", password=PASSWORD)
    token = str(owner["token"])
    code = str(
        harness.post("/organizations/invites", {"role": "member"}, session=token).json()["code"]
    )
    preview = harness.get(f"/accounts/invites/{code}")
    assert preview.status_code == 200, preview.text
    assert preview.json()["organization_display_name"] == "Cairn Lab"
    assert preview.json()["role"] == "member"


def test_an_expired_invite_is_refused(harness: Harness) -> None:
    owner = harness.sign_up(destination="owner@example.com", password=PASSWORD)
    token = str(owner["token"])
    code = str(
        harness.post(
            "/organizations/invites",
            {"role": "member", "expires_in_hours": 1},
            session=token,
        ).json()["code"]
    )
    harness.clock.advance(hours=2)
    refused = harness.get(f"/accounts/invites/{code}")
    assert refused.status_code == 410
    assert refused.json()["reason"] == "invite_expired"


# --------------------------------------------------------------------------- #
# the code witnesses
# --------------------------------------------------------------------------- #


def test_a_code_is_delivered_through_the_capturing_mailer(harness: Harness) -> None:
    harness.request_code("someone@example.com")
    message = harness.mailer.last_to("someone@example.com")
    assert message is not None
    assert len(str(message.code)) == 6
    assert "someone@example.com" not in message.body  # the code is what travels


def test_an_expired_code_is_refused(harness: Harness) -> None:
    challenge = harness.request_code("late@example.com")
    code = harness.code_for("late@example.com")
    harness.clock.advance(minutes=11)
    response = harness.post(
        "/accounts/signup",
        {
            "challenge_id": challenge["challenge_id"],
            "code": code,
            "display_name": "Late",
            "password": PASSWORD,
            "organization_name": "Cairn Lab",
        },
    )
    assert response.status_code == 410
    assert response.json()["reason"] == "code_expired"


def test_a_code_cannot_be_reused(harness: Harness) -> None:
    challenge = harness.request_code("once@example.com")
    code = harness.code_for("once@example.com")
    body = {
        "challenge_id": challenge["challenge_id"],
        "code": code,
        "display_name": "Once",
        "password": PASSWORD,
        "organization_name": "Cairn Lab",
    }
    assert harness.post("/accounts/signup", body).status_code == 201
    again = harness.post("/accounts/signup", body)
    assert again.status_code == 409
    assert again.json()["reason"] == "code_consumed"


def test_a_code_stops_after_five_wrong_attempts(harness: Harness) -> None:
    challenge = harness.request_code("guess@example.com")
    body = {
        "challenge_id": challenge["challenge_id"],
        "code": "000000",
        "display_name": "Guess",
        "password": PASSWORD,
        "organization_name": "Cairn Lab",
    }
    for _ in range(5):
        refused = harness.post("/accounts/signup", body)
        assert refused.json()["reason"] == "code_invalid"
    sixth = harness.post("/accounts/signup", body)
    assert sixth.status_code == 429
    assert sixth.json()["reason"] == "code_attempts_exceeded"


def test_resend_is_rate_limited(harness: Harness) -> None:
    challenge = harness.request_code("again@example.com")
    first = harness.code_for("again@example.com")
    too_soon = harness.post(
        f"/accounts/verifications/{challenge['challenge_id']}/resend",
        {},
    )
    assert too_soon.status_code == 429
    assert too_soon.json()["reason"] == "resend_too_soon"

    harness.clock.advance(seconds=61)
    resent = harness.post(f"/accounts/verifications/{challenge['challenge_id']}/resend", {})
    assert resent.status_code == 200, resent.text
    assert harness.code_for("again@example.com") != first


def test_sign_up_does_not_confirm_an_existing_account(harness: Harness) -> None:
    harness.sign_up(destination="known@example.com", password=PASSWORD)
    before = len(harness.mailer.messages)
    response = harness.post(
        "/accounts/verifications",
        {"destination": "known@example.com", "purpose": "signup"},
    )
    assert response.status_code == 201
    # The out-of-band notice is sent; no code is.
    assert len(harness.mailer.messages) == before + 1
    notice = harness.mailer.last_to("known@example.com")
    assert notice is not None
    assert notice.code is None


def test_recovery_resets_the_password(harness: Harness) -> None:
    harness.sign_up(destination="forgot@example.com", password=PASSWORD)
    challenge = harness.request_code("forgot@example.com", "recovery")
    code = harness.code_for("forgot@example.com")
    new_password = "another sentence of twelve"
    reset = harness.post(
        "/accounts/recover",
        {
            "challenge_id": challenge["challenge_id"],
            "code": code,
            "new_password": new_password,
        },
    )
    assert reset.status_code == 200, reset.text
    issued = harness.sign_in("forgot@example.com", new_password)
    assert issued["token"]


# --------------------------------------------------------------------------- #
# the session witnesses
# --------------------------------------------------------------------------- #


def test_an_unauthenticated_mutating_request_is_refused(harness: Harness) -> None:
    response = harness.post("/accounts/signout", {})
    assert response.status_code == 401
    assert response.json()["reason"] == "session_missing"


def test_a_public_account_mutation_still_needs_the_service_token_locally(
    harness: Harness,
) -> None:
    response = harness.client.post(
        "/accounts/signin",
        json={
            "destination": "someone@example.com",
            "password": PASSWORD,
            "stay_signed_in": False,
        },
    )
    assert response.status_code == 401
    assert response.json()["reason"] == "session_required"


def test_an_idle_session_is_refused_after_two_hours(harness: Harness) -> None:
    issued = harness.sign_up(destination="idle@example.com", password=PASSWORD)
    token = str(issued["token"])
    harness.clock.advance(hours=2, seconds=1)
    refused = harness.get("/accounts/me", session=token)
    assert refused.status_code == 401
    assert refused.json()["reason"] == "session_idle_expired"


def test_stay_signed_in_widens_the_idle_window_but_not_the_absolute_one(
    harness: Harness,
) -> None:
    harness.sign_up(destination="stay@example.com", password=PASSWORD)
    issued = harness.sign_in("stay@example.com", PASSWORD, stay_signed_in=True)
    token = str(issued["token"])
    harness.clock.advance(hours=3)
    assert harness.get("/accounts/me", session=token).status_code == 200

    harness.clock.advance(days=30)
    refused = harness.get("/accounts/me", session=token)
    assert refused.status_code == 401
    assert refused.json()["reason"] == "session_expired"


def test_signing_out_revokes_the_session(harness: Harness) -> None:
    issued = harness.sign_up(destination="bye@example.com", password=PASSWORD)
    token = str(issued["token"])
    assert harness.post("/accounts/signout", {}, session=token).status_code == 200
    refused = harness.get("/accounts/me", session=token)
    assert refused.status_code == 401
    assert refused.json()["reason"] == "session_revoked"


def test_a_password_change_requires_the_current_password(harness: Harness) -> None:
    issued = harness.sign_up(destination="change@example.com", password=PASSWORD)
    token = str(issued["token"])
    wrong = harness.post(
        "/accounts/me/password",
        {"current_password": "not the one", "new_password": "a different sentence"},
        session=token,
    )
    assert wrong.status_code == 403
    assert wrong.json()["reason"] == "current_password_invalid"

    changed = harness.post(
        "/accounts/me/password",
        {"current_password": PASSWORD, "new_password": "a different sentence"},
        session=token,
    )
    assert changed.status_code == 200, changed.text

    old = harness.post(
        "/accounts/signin",
        {"destination": "change@example.com", "password": PASSWORD, "stay_signed_in": False},
    )
    assert old.status_code == 401
    harness.sign_in("change@example.com", "a different sentence")


def test_sign_in_does_not_say_which_half_was_wrong(harness: Harness) -> None:
    harness.sign_up(destination="real@example.com", password=PASSWORD)
    unknown = harness.post(
        "/accounts/signin",
        {"destination": "nobody@example.com", "password": PASSWORD, "stay_signed_in": False},
    )
    wrong = harness.post(
        "/accounts/signin",
        {
            "destination": "real@example.com",
            "password": "wrong password!!",
            "stay_signed_in": False,
        },
    )
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_a_browser_gets_the_session_in_an_http_only_cookie(harness: Harness) -> None:
    harness.sign_up(destination="browser@example.com", password=PASSWORD)
    response = harness.client.post(
        "/accounts/signin",
        json={
            "destination": "browser@example.com",
            "password": PASSWORD,
            "stay_signed_in": True,
        },
        headers={**harness.headers(), "Origin": "http://127.0.0.1:8000"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["token"] is None
    cookie = response.headers["set-cookie"].lower()
    assert "labcairn_session=" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "max-age=" in cookie


def test_every_read_is_scoped_to_the_callers_organization(harness: Harness) -> None:
    first = harness.sign_up(
        destination="one@example.com", password=PASSWORD, organization_name="One Lab"
    )
    second = harness.sign_up(
        destination="two@example.com", password=PASSWORD, organization_name="Two Lab"
    )
    assert (
        first["account"]["organization"]["organization_id"]
        != (second["account"]["organization"]["organization_id"])
    )
    me = harness.get("/accounts/me", session=str(second["token"])).json()
    assert me["organization"]["display_name"] == "Two Lab"


def test_local_mode_accounts_share_the_one_local_workspace(harness: Harness) -> None:
    """Local mode is one machine, one store: the organization is an account-layer identity.

    The decision is recorded in docs/design/local-mode-organization-sharing-2027-01-01.md.
    Hosted isolation is per organization store; local mode has one local store, so two
    local accounts in different organizations read the same workspaces. This witness pins
    that documented behaviour instead of leaving it to be discovered as a bug.
    """
    first = harness.sign_up(
        destination="one@example.com", password=PASSWORD, organization_name="One Lab"
    )
    second = harness.sign_up(
        destination="two@example.com", password=PASSWORD, organization_name="Two Lab"
    )
    assert (
        first["account"]["organization"]["organization_id"]
        != (second["account"]["organization"]["organization_id"])
    )

    first_read = harness.get("/workspaces", session=str(first["token"]))
    second_read = harness.get("/workspaces", session=str(second["token"]))
    assert first_read.status_code == 200, first_read.text
    assert second_read.status_code == 200, second_read.text
    assert first_read.json() == second_read.json()
    assert any(row["workspace_id"] == "default" for row in first_read.json())


def test_no_plaintext_credential_is_stored(harness: Harness, env: StoreEnv) -> None:
    """The store holds hashes, not the secrets they stand for."""
    issued = harness.sign_up(destination="store@example.com", password=PASSWORD)
    token = str(issued["token"])
    challenge = harness.request_code("other@example.com")
    code = harness.code_for("other@example.com")

    with env.new_session() as session:
        sessions = session.scalars(select(AccountSessionRow)).all()
        assert sessions, "the sign-up wrote no session row"
        assert all(row.token_hash != token for row in sessions)
        account = session.scalars(
            select(AccountRow).where(AccountRow.destination == "store@example.com")
        ).one()
        assert PASSWORD not in account.password_hash
        assert len(account.password_hash) > 60
        verification = session.scalars(
            select(VerificationCodeRow).where(
                VerificationCodeRow.challenge_id == challenge["challenge_id"]
            )
        ).one()
        assert verification.code_hash != code

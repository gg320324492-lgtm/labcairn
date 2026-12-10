"""The account rules: organizations, invitations, codes, sessions.

The rules this module holds, each of which the witnesses in
``tests/test_accounts_api.py`` break on purpose:

* sign-up creates an account **and** an organization, or joins the one an
  invite names, in one transaction;
* an account belongs to **one** organization today -- the check is here, not
  in the schema, so several can arrive later without a migration;
* a verification code is six digits, lives ten minutes, is consumed once,
  refuses after five wrong attempts and cannot be resent inside sixty
  seconds;
* a session is bounded twice: an idle window of two hours that a request
  moves and an absolute lifetime of thirty days that nothing moves. The
  opt-in ``stay_signed_in`` widens the idle window to the absolute lifetime;
* every mutating route authenticates, and every read is scoped through the
  caller's membership.

Nothing here sends mail itself: it hands a code to a ``Mailer``, and the
tests hand it a capturing one.
"""
# ruff: noqa: RUF001 -- the mail bodies are product copy and are Chinese.

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from labcairn.accounts.mail import Mailer
from labcairn.accounts.models import (
    MEMBER_ROLES,
    AccountRow,
    AccountSessionRow,
    InviteCodeRow,
    InviteRedemptionRow,
    OrganizationMemberRow,
    OrganizationRow,
    VerificationCodeRow,
)
from labcairn.accounts.passwords import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    derive_with_work_factor,
    hash_password,
    password_refusal,
    verify_password,
)
from labcairn.db.repository import Clock, utc_now

#: Header the caller presents the account session in. The *service* token is
#: still in ``Authorization``; this header is the person's session and is a
#: different secret with a different lifetime.
ACCOUNT_SESSION_HEADER = "X-Labcairn-Session"

#: The cookie a browser carries the account session in. It is ``HttpOnly``,
#: ``SameSite=Strict`` and same-origin, so no script on the page can read it
#: and no other site can make a request with it. A non-browser caller uses
#: the header instead; the two carry the same secret.
ACCOUNT_SESSION_COOKIE = "labcairn_session"

#: The design's numbers. They are read by the interface from
#: ``GET /accounts/policy`` and never typed into a sentence there.
IDLE_MINUTES = 120
ABSOLUTE_DAYS = 30
CODE_LENGTH = 6
CODE_LIFETIME_MINUTES = 10
RESEND_COOLDOWN_SECONDS = 60
MAX_CODE_ATTEMPTS = 5
INVITE_DAYS = 7

#: Session reasons, each its own sentence so a client can say what happened.
SESSION_REASONS = (
    "session_missing",
    "session_invalid",
    "session_revoked",
    "session_expired",
    "session_idle_expired",
)

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_INVITE_ALPHABET = "".join(c for c in string.ascii_uppercase + string.digits if c not in "O0I1")


class AccountRefusedError(Exception):
    """A rule refused a request, with a reason code a client can render.

    ``status`` is the HTTP status the route will answer with. The reason is
    the stable thing: the sentence beside it may change, and a test asserts
    on the reason.
    """

    def __init__(self, reason: str, detail: str, *, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class ChallengeView:
    """What a caller is told when a code was (or was not) sent."""

    challenge_id: str
    destination: str
    purpose: str
    expires_in_minutes: int
    resend_after_seconds: int
    code_length: int


@dataclass(frozen=True)
class OrganizationView:
    organization_id: str
    display_name: str
    role: str


@dataclass(frozen=True)
class SessionView:
    session_id: str
    stay_signed_in: bool
    created_at: datetime
    idle_expires_at: datetime
    absolute_expires_at: datetime


@dataclass(frozen=True)
class AccountView:
    account_id: str
    display_name: str
    destination: str
    destination_masked: str
    created_at: datetime
    password_changed_at: datetime
    organization: OrganizationView
    session: SessionView


@dataclass(frozen=True)
class SessionIssued:
    """A new session: the token is the only copy, and it is returned once."""

    token: str
    account: AccountView


@dataclass(frozen=True)
class CurrentAccount:
    """Who a request is for: the row, its organization, and its session."""

    account: AccountRow
    organization: OrganizationRow
    membership: OrganizationMemberRow
    session: AccountSessionRow

    @property
    def account_id(self) -> str:
        return self.account.account_id


@dataclass(frozen=True)
class InviteView:
    code: str
    role: str
    organization_id: str
    organization_display_name: str
    expires_at: datetime
    revoked: bool


class AccountsService:
    """The account rules over one SQLAlchemy session.

    The session is the caller's: routes give it the request's forked store
    session, tests give it their own. Write methods commit before they raise,
    because an attempt counter that only exists until the exception unwinds
    is a counter an attacker resets by being wrong.
    """

    def __init__(self, session: Session, mailer: Mailer, *, clock: Clock = utc_now) -> None:
        self._session = session
        self._mailer = mailer
        self._clock = clock

    # -- policy ------------------------------------------------------------- #

    def policy(self) -> dict[str, int]:
        """The numbers the interface reads instead of holding them itself."""
        return {
            "password_min_length": PASSWORD_MIN_LENGTH,
            "password_max_length": PASSWORD_MAX_LENGTH,
            "code_length": CODE_LENGTH,
            "code_lifetime_minutes": CODE_LIFETIME_MINUTES,
            "resend_cooldown_seconds": RESEND_COOLDOWN_SECONDS,
            "max_code_attempts": MAX_CODE_ATTEMPTS,
            "idle_timeout_minutes": IDLE_MINUTES,
            "absolute_lifetime_days": ABSOLUTE_DAYS,
        }

    # -- codes -------------------------------------------------------------- #

    def request_code(self, destination: str, purpose: str) -> ChallengeView:
        """Issue a code for *destination*, or answer with the one in flight.

        The response is the same whether or not an account exists: 5.7 of the
        design says neither sign-up nor recovery confirms one. What differs
        is what is mailed -- a code, or the out-of-band notice that the
        account already exists / does not -- and the mailer is where a test
        can see that difference.
        """
        normalized = _normalize_destination(destination)
        if purpose not in ("signup", "recovery"):
            raise AccountRefusedError("purpose_invalid", "the purpose must be signup or recovery")
        now = self._clock()
        existing = self._session.scalars(
            select(VerificationCodeRow)
            .where(
                VerificationCodeRow.destination == normalized,
                VerificationCodeRow.purpose == purpose,
                VerificationCodeRow.consumed_at.is_(None),
            )
            .order_by(VerificationCodeRow.id.desc())
        ).first()
        if existing is not None:
            seconds = _seconds_between(
                now, existing.last_sent_at + timedelta(seconds=RESEND_COOLDOWN_SECONDS)
            )
            if seconds > 0:
                return self._challenge_view(existing, seconds)
        row = self._issue(normalized, purpose, now)
        account = self._account_for_destination(normalized)
        if purpose == "signup" and account is not None:
            self._mailer.send(
                to=normalized,
                subject="LabCairn 账户已存在",
                body=(
                    "这个地址已经注册了 LabCairn 账户。请直接登录；如果需要重置密码，请使用"
                    "登录页的“忘记密码”。如果不是你本人操作，可以忽略这封邮件。"
                ),
            )
        elif purpose == "recovery" and account is None:
            # Nothing is mailed: telling an unknown address that it has no
            # account is exactly the confirmation 5.7 forbids.
            pass
        else:
            code = _plaintext_code(row)
            self._mailer.send(
                to=normalized,
                subject="LabCairn 验证码",
                body=(
                    f"你的验证码是 {code}。"
                    f"它在 {CODE_LIFETIME_MINUTES} 分钟内有效，只能使用一次。"
                    "如果不是你本人操作，可以忽略这封邮件。"
                ),
            )
        self._session.commit()
        return self._challenge_view(row, RESEND_COOLDOWN_SECONDS)

    def resend_code(self, challenge_id: str) -> ChallengeView:
        """Send a fresh code for the challenge, if the cooldown has elapsed."""
        row = self._challenge(challenge_id)
        now = self._clock()
        if row.consumed_at is not None:
            raise AccountRefusedError("code_consumed", "the code was already used", status=409)
        seconds = _seconds_between(
            now, row.last_sent_at + timedelta(seconds=RESEND_COOLDOWN_SECONDS)
        )
        if seconds > 0:
            raise AccountRefusedError(
                "resend_too_soon",
                f"wait {seconds} more seconds before asking for another code",
                status=429,
            )
        self._reissue(row, now)
        self._session.commit()
        return self._challenge_view(row, RESEND_COOLDOWN_SECONDS)

    def _issue(self, destination: str, purpose: str, now: datetime) -> VerificationCodeRow:
        row = VerificationCodeRow(
            challenge_id=_mint("ch"),
            destination=destination,
            purpose=purpose,
            code_salt=secrets.token_hex(16),
            code_hash="",
            created_at=now,
            expires_at=now + timedelta(minutes=CODE_LIFETIME_MINUTES),
            last_sent_at=now,
            attempts=0,
            resend_count=0,
            consumed_at=None,
        )
        code = _new_code()
        _hold_plaintext_code(row, code)
        row.code_hash = _code_hash(row.code_salt, code)
        self._session.add(row)
        self._session.flush()
        return row

    def _reissue(self, row: VerificationCodeRow, now: datetime) -> None:
        code = _new_code()
        _hold_plaintext_code(row, code)
        row.code_salt = secrets.token_hex(16)
        row.code_hash = _code_hash(row.code_salt, code)
        row.created_at = now
        row.expires_at = now + timedelta(minutes=CODE_LIFETIME_MINUTES)
        row.last_sent_at = now
        row.attempts = 0
        row.resend_count += 1
        self._session.flush()
        account = self._account_for_destination(row.destination)
        if not (row.purpose == "signup" and account is not None) and not (
            row.purpose == "recovery" and account is None
        ):
            self._mailer.send(
                to=row.destination,
                subject="LabCairn 验证码",
                body=(
                    f"你的新验证码是 {code}。"
                    f"它在 {CODE_LIFETIME_MINUTES} 分钟内有效，只能使用一次。"
                ),
            )

    def _challenge(self, challenge_id: str) -> VerificationCodeRow:
        row = self._session.scalars(
            select(VerificationCodeRow).where(VerificationCodeRow.challenge_id == challenge_id)
        ).first()
        if row is None:
            raise AccountRefusedError("challenge_unknown", "no such challenge", status=404)
        return row

    def _consume(self, challenge_id: str, code: str) -> VerificationCodeRow:
        """Check the code once, counting the attempt before the comparison."""
        row = self._challenge(challenge_id)
        now = self._clock()
        if row.consumed_at is not None:
            raise AccountRefusedError("code_consumed", "the code was already used", status=409)
        if now >= row.expires_at:
            raise AccountRefusedError("code_expired", "the code has expired", status=410)
        if row.attempts >= MAX_CODE_ATTEMPTS:
            raise AccountRefusedError(
                "code_attempts_exceeded",
                "too many wrong attempts; ask for a new code",
                status=429,
            )
        row.attempts += 1
        matches = hmac.compare_digest(row.code_hash, _code_hash(row.code_salt, code.strip()))
        if not matches:
            self._session.commit()
            raise AccountRefusedError("code_invalid", "the code is not right")
        row.consumed_at = now
        self._session.flush()
        return row

    # -- sign-up and sign-in ------------------------------------------------ #

    def sign_up(
        self,
        *,
        challenge_id: str,
        code: str,
        display_name: str,
        password: str,
        organization_name: str | None,
        invite_code: str | None,
        stay_signed_in: bool = False,
    ) -> SessionIssued:
        """Create an account, and either an organization or a membership."""
        challenge = self._challenge(challenge_id)
        if challenge.purpose != "signup":
            raise AccountRefusedError(
                "challenge_purpose_mismatch", "this challenge is not a sign-up"
            )
        self._consume(challenge_id, code)
        normalized = challenge.destination
        name = _validated_display_name(display_name)
        refusal = password_refusal(password)
        if refusal is not None:
            raise AccountRefusedError(refusal, _password_message(refusal))
        if self._account_for_destination(normalized) is not None:
            # The out-of-band mail was sent at 5.7; this response must not say
            # anything the unknown-account response did not say.
            self._session.commit()
            raise AccountRefusedError(
                "account_unavailable",
                "an account for this address already exists; sign in instead",
                status=409,
            )
        now = self._clock()
        account = AccountRow(
            account_id=_mint("acct"),
            destination=normalized,
            display_name=name,
            password_hash=hash_password(password),
            password_changed_at=now,
            created_at=now,
        )
        self._session.add(account)
        self._session.flush()

        if invite_code is not None and invite_code.strip():
            invite = self._invite(invite_code.strip().upper(), now)
            self._join(account, invite, now)
        else:
            organization_name_text = (organization_name or "").strip()
            if not 1 <= len(organization_name_text) <= 80:
                raise AccountRefusedError(
                    "organization_name_invalid",
                    "an organization name is 1 to 80 characters",
                )
            organization = OrganizationRow(
                organization_id=_mint("org"),
                display_name=organization_name_text,
                created_at=now,
            )
            self._session.add(organization)
            self._session.flush()
            self._session.add(
                OrganizationMemberRow(
                    organization_id=organization.organization_id,
                    account_id=account.account_id,
                    role="owner",
                    joined_at=now,
                )
            )
        row, token = self._new_session(account, stay_signed_in=stay_signed_in, now=now)
        self._session.commit()
        return SessionIssued(token=token, account=self._view(account, row))

    def sign_in(self, destination: str, password: str, *, stay_signed_in: bool) -> SessionIssued:
        """Issue a session, with one refusal for both halves of the credential."""
        normalized = _normalize_destination(destination)
        account = self._account_for_destination(normalized)
        if account is None:
            derive_with_work_factor(password)
            raise AccountRefusedError(
                "credentials_invalid",
                "the account and password do not match",
                status=401,
            )
        if not verify_password(password, account.password_hash):
            raise AccountRefusedError(
                "credentials_invalid",
                "the account and password do not match",
                status=401,
            )
        now = self._clock()
        row, token = self._new_session(account, stay_signed_in=stay_signed_in, now=now)
        self._session.commit()
        return SessionIssued(token=token, account=self._view(account, row))

    def reset_password(self, *, challenge_id: str, code: str, new_password: str) -> None:
        """Recovery's second step: a code and a new password, no session."""
        challenge = self._challenge(challenge_id)
        if challenge.purpose != "recovery":
            raise AccountRefusedError(
                "challenge_purpose_mismatch", "this challenge is not a recovery"
            )
        self._consume(challenge_id, code)
        account = self._account_for_destination(challenge.destination)
        if account is None:
            self._session.commit()
            raise AccountRefusedError("code_invalid", "the code is not right")
        refusal = password_refusal(new_password)
        if refusal is not None:
            raise AccountRefusedError(refusal, _password_message(refusal))
        if verify_password(new_password, account.password_hash):
            raise AccountRefusedError("password_reused", "the new password must differ")
        now = self._clock()
        account.password_hash = hash_password(new_password)
        account.password_changed_at = now
        self._revoke_all(account.account_id, now, except_session_id=None)
        self._session.commit()

    # -- sessions ----------------------------------------------------------- #

    def authenticate(self, token: str | None) -> CurrentAccount:
        """The account this token is for, or a reason it is not accepted."""
        if not token:
            raise AccountRefusedError(
                "session_missing", "no account session was presented", status=401
            )
        row = self._session.scalars(
            select(AccountSessionRow).where(AccountSessionRow.token_hash == _token_hash(token))
        ).first()
        if row is None:
            raise AccountRefusedError(
                "session_invalid", "the session is not one this service issued", status=401
            )
        now = self._clock()
        if row.revoked_at is not None:
            raise AccountRefusedError("session_revoked", "the session was signed out", status=401)
        if now >= row.absolute_expires_at:
            raise AccountRefusedError(
                "session_expired", "the session reached its absolute lifetime", status=401
            )
        if now >= self._idle_expiry(row):
            raise AccountRefusedError(
                "session_idle_expired", "the session was idle too long", status=401
            )
        account = self._session.scalars(
            select(AccountRow).where(AccountRow.account_id == row.account_id)
        ).first()
        if account is None:
            raise AccountRefusedError("session_invalid", "the account no longer exists", status=401)
        membership = self._membership(account.account_id)
        if membership is None:
            raise AccountRefusedError(
                "session_invalid", "the account has no organization", status=401
            )
        organization = self._organization(membership.organization_id)
        if organization is None:
            raise AccountRefusedError(
                "session_invalid", "the organization no longer exists", status=401
            )
        row.last_seen_at = max(row.last_seen_at, now)
        self._session.flush()
        self._session.commit()
        return CurrentAccount(
            account=account, organization=organization, membership=membership, session=row
        )

    def sign_out(self, current: CurrentAccount) -> None:
        """Revoke exactly this session."""
        current.session.revoked_at = self._clock()
        self._session.commit()

    def extend_session(self, current: CurrentAccount) -> SessionView:
        """Move the idle window forward and answer with the new bound."""
        now = self._clock()
        current.session.last_seen_at = now
        if now >= current.session.absolute_expires_at:
            raise AccountRefusedError(
                "session_expired", "the session reached its absolute lifetime", status=401
            )
        self._session.commit()
        return self._session_view(current.session)

    def me(self, current: CurrentAccount) -> AccountView:
        return self._view(current.account, current.session)

    def update_display_name(self, current: CurrentAccount, display_name: str) -> AccountView:
        current.account.display_name = _validated_display_name(display_name)
        self._session.commit()
        return self._view(current.account, current.session)

    def change_password(
        self,
        current: CurrentAccount,
        *,
        current_password: str,
        new_password: str,
    ) -> None:
        """Change the password, given the old one, and revoke other devices."""
        if not verify_password(current_password, current.account.password_hash):
            raise AccountRefusedError(
                "current_password_invalid",
                "the current password is not right",
                status=403,
            )
        refusal = password_refusal(new_password)
        if refusal is not None:
            raise AccountRefusedError(refusal, _password_message(refusal))
        if verify_password(new_password, current.account.password_hash):
            raise AccountRefusedError("password_reused", "the new password must differ")
        now = self._clock()
        current.account.password_hash = hash_password(new_password)
        current.account.password_changed_at = now
        self._revoke_all(
            current.account_id,
            now,
            except_session_id=current.session.session_id,
        )
        self._session.commit()

    # -- invitations -------------------------------------------------------- #

    def create_invite(
        self, current: CurrentAccount, *, role: str, expires_in_hours: int
    ) -> InviteView:
        if current.membership.role != "owner":
            raise AccountRefusedError("not_owner", "only an owner may invite", status=403)
        if role not in MEMBER_ROLES:
            raise AccountRefusedError("role_invalid", "the role must be owner or member")
        if not 1 <= expires_in_hours <= 24 * INVITE_DAYS:
            raise AccountRefusedError(
                "expiry_invalid", "an invite lives between one hour and seven days"
            )
        now = self._clock()
        code = self._unique_invite_code()
        row = InviteCodeRow(
            code=code,
            organization_id=current.organization.organization_id,
            role=role,
            created_by_account_id=current.account_id,
            created_at=now,
            expires_at=now + timedelta(hours=expires_in_hours),
            revoked_at=None,
        )
        self._session.add(row)
        self._session.flush()
        self._session.commit()
        return InviteView(
            code=row.code,
            role=row.role,
            organization_id=row.organization_id,
            organization_display_name=current.organization.display_name,
            expires_at=row.expires_at,
            revoked=False,
        )

    def revoke_invite(self, current: CurrentAccount, code: str) -> None:
        if current.membership.role != "owner":
            raise AccountRefusedError("not_owner", "only an owner may revoke", status=403)
        row = self._session.scalars(
            select(InviteCodeRow).where(
                InviteCodeRow.code == code.strip().upper(),
                InviteCodeRow.organization_id == current.organization.organization_id,
            )
        ).first()
        if row is None:
            raise AccountRefusedError("invite_unknown", "no such invite", status=404)
        if row.revoked_at is None:
            row.revoked_at = self._clock()
            self._session.commit()

    def list_invites(self, current: CurrentAccount) -> list[InviteView]:
        if current.membership.role != "owner":
            raise AccountRefusedError("not_owner", "only an owner may list invites", status=403)
        rows = self._session.scalars(
            select(InviteCodeRow)
            .where(InviteCodeRow.organization_id == current.organization.organization_id)
            .order_by(InviteCodeRow.id.desc())
        ).all()
        return [
            InviteView(
                code=row.code,
                role=row.role,
                organization_id=row.organization_id,
                organization_display_name=current.organization.display_name,
                expires_at=row.expires_at,
                revoked=row.revoked_at is not None,
            )
            for row in rows
        ]

    def preview_invite(self, code: str) -> InviteView:
        now = self._clock()
        row = self._invite(code.strip().upper(), now)
        organization = self._organization(row.organization_id)
        if organization is None:
            raise AccountRefusedError("invite_unknown", "no such invite", status=404)
        return InviteView(
            code=row.code,
            role=row.role,
            organization_id=row.organization_id,
            organization_display_name=organization.display_name,
            expires_at=row.expires_at,
            revoked=False,
        )

    def join_organization(self, current: CurrentAccount, invite_code: str) -> AccountView:
        """Redeem an invite from an account that is already signed in.

        The one-organization rule refuses it: the account already belongs to
        an organization, and today an account belongs to one. The refusal is
        ``already_member`` and not an invitation error, so the client can say
        what is true without exposing the other organization's name.
        """
        if self._membership(current.account_id) is not None:
            raise AccountRefusedError(
                "already_member",
                "this account already belongs to an organization",
                status=409,
            )
        now = self._clock()
        invite = self._invite(invite_code.strip().upper(), now)
        self._join(current.account, invite, now)
        self._session.commit()
        return self._view(current.account, current.session)

    def _invite(self, code: str, now: datetime) -> InviteCodeRow:
        row = self._session.scalars(select(InviteCodeRow).where(InviteCodeRow.code == code)).first()
        if row is None:
            raise AccountRefusedError("invite_unknown", "no such invite", status=404)
        if row.revoked_at is not None:
            raise AccountRefusedError("invite_revoked", "the invite was revoked", status=410)
        if now >= row.expires_at:
            raise AccountRefusedError("invite_expired", "the invite has expired", status=410)
        return row

    def _join(self, account: AccountRow, invite: InviteCodeRow, now: datetime) -> None:
        if self._membership(account.account_id) is not None:
            raise AccountRefusedError(
                "already_member",
                "this account already belongs to an organization",
                status=409,
            )
        self._session.add(
            OrganizationMemberRow(
                organization_id=invite.organization_id,
                account_id=account.account_id,
                role=invite.role,
                joined_at=now,
            )
        )
        self._session.add(
            InviteRedemptionRow(
                invite_id=invite.id,
                account_id=account.account_id,
                redeemed_at=now,
            )
        )

    def _unique_invite_code(self) -> str:
        for _ in range(20):
            code = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(8))
            if (
                self._session.scalars(
                    select(InviteCodeRow).where(InviteCodeRow.code == code)
                ).first()
                is None
            ):
                return code
        raise AccountRefusedError("invite_unavailable", "could not mint an invite code", status=503)

    # -- session mechanics -------------------------------------------------- #

    def _new_session(
        self,
        account: AccountRow,
        *,
        stay_signed_in: bool,
        now: datetime,
    ) -> tuple[AccountSessionRow, str]:
        token = secrets.token_urlsafe(32)
        row = AccountSessionRow(
            session_id=_mint("sess"),
            account_id=account.account_id,
            token_hash=_token_hash(token),
            created_at=now,
            last_seen_at=now,
            absolute_expires_at=now + timedelta(days=ABSOLUTE_DAYS),
            stay_signed_in=stay_signed_in,
            revoked_at=None,
        )
        self._session.add(row)
        self._session.flush()
        return row, token

    def _idle_expiry(self, row: AccountSessionRow) -> datetime:
        if row.stay_signed_in:
            return row.absolute_expires_at
        return row.last_seen_at + timedelta(minutes=IDLE_MINUTES)

    def _revoke_all(self, account_id: str, now: datetime, *, except_session_id: str | None) -> None:
        rows = self._session.scalars(
            select(AccountSessionRow).where(
                AccountSessionRow.account_id == account_id,
                AccountSessionRow.revoked_at.is_(None),
            )
        ).all()
        for row in rows:
            if row.session_id != except_session_id:
                row.revoked_at = now
        self._session.flush()

    # -- reads -------------------------------------------------------------- #

    def _account_for_destination(self, destination: str) -> AccountRow | None:
        return self._session.scalars(
            select(AccountRow).where(AccountRow.destination == destination)
        ).first()

    def _membership(self, account_id: str) -> OrganizationMemberRow | None:
        rows = self._session.scalars(
            select(OrganizationMemberRow)
            .where(OrganizationMemberRow.account_id == account_id)
            .order_by(OrganizationMemberRow.id)
        ).all()
        return rows[0] if rows else None

    def _organization(self, organization_id: str) -> OrganizationRow | None:
        return self._session.scalars(
            select(OrganizationRow).where(OrganizationRow.organization_id == organization_id)
        ).first()

    def _view(self, account: AccountRow, session: AccountSessionRow) -> AccountView:
        membership = self._membership(account.account_id)
        if membership is None:
            raise AccountRefusedError(
                "account_has_no_organization", "the account has no organization", status=409
            )
        organization = self._organization(membership.organization_id)
        if organization is None:
            raise AccountRefusedError(
                "account_has_no_organization", "the organization is missing", status=409
            )
        return AccountView(
            account_id=account.account_id,
            display_name=account.display_name,
            destination=account.destination,
            destination_masked=mask_destination(account.destination),
            created_at=account.created_at,
            password_changed_at=account.password_changed_at,
            organization=OrganizationView(
                organization_id=organization.organization_id,
                display_name=organization.display_name,
                role=membership.role,
            ),
            session=self._session_view(session),
        )

    def _session_view(self, row: AccountSessionRow) -> SessionView:
        return SessionView(
            session_id=row.session_id,
            stay_signed_in=row.stay_signed_in,
            created_at=row.created_at,
            idle_expires_at=self._idle_expiry(row),
            absolute_expires_at=row.absolute_expires_at,
        )

    def _challenge_view(self, row: VerificationCodeRow, cooldown: int) -> ChallengeView:
        return ChallengeView(
            challenge_id=row.challenge_id,
            destination=mask_destination(row.destination),
            purpose=row.purpose,
            expires_in_minutes=CODE_LIFETIME_MINUTES,
            resend_after_seconds=cooldown,
            code_length=CODE_LENGTH,
        )


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #


def mask_destination(destination: str) -> str:
    """``a***n@example.com``: enough to recognise, not enough to harvest."""
    if "@" not in destination:
        if len(destination) <= 2:
            return "*" * len(destination)
        return destination[0] + "*" * (len(destination) - 2) + destination[-1]
    local, domain = destination.split("@", 1)
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"


def _normalize_destination(destination: str) -> str:
    normalized = destination.strip().lower()
    if len(normalized) > 254 or not _EMAIL.match(normalized):
        raise AccountRefusedError(
            "destination_invalid",
            "an email address is required for this release",
        )
    return normalized


def _validated_display_name(display_name: str) -> str:
    name = display_name.strip()
    if not 1 <= len(name) <= 40:
        raise AccountRefusedError("display_name_invalid", "a display name is 1 to 40 characters")
    return name


def _password_message(reason: str) -> str:
    if reason == "password_too_short":
        return f"a password is at least {PASSWORD_MIN_LENGTH} characters"
    return f"a password is at most {PASSWORD_MAX_LENGTH} characters"


def _mint(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(12)}"


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _code_hash(salt: str, code: str) -> str:
    return hashlib.sha256(f"{salt}:{code.strip()}".encode()).hexdigest()


def _new_code() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(CODE_LENGTH))


def _seconds_between(now: datetime, target: datetime) -> int:
    return max(0, int((target - now).total_seconds() + 0.999))


# The code is hashed at rest, so the only place its plaintext exists is the
# moment it is minted and delivered. It rides on the row object (not the
# database) for the length of that call, so the mail body and the hash cannot
# disagree -- which they did in the first draft of this module, and the
# witness that reads the mail body caught.
_CODE_ATTRIBUTE = "_plaintext_code"


def _hold_plaintext_code(row: VerificationCodeRow, code: str) -> None:
    setattr(row, _CODE_ATTRIBUTE, code)


def _plaintext_code(row: VerificationCodeRow) -> str:
    code = getattr(row, _CODE_ATTRIBUTE, None)
    if not isinstance(code, str):
        raise AccountRefusedError("code_unavailable", "the code was not minted", status=500)
    return code

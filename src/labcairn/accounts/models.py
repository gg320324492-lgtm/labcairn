"""The account tables.

Every table keeps an integer ``id`` for row identity and a text domain id
(``organization_id``, ``account_id``, ``challenge_id``, ``session_id``) for
the identity that crosses a module boundary. That is the store's own
convention, stated in :mod:`labcairn.db.base`.

Integrity that a later release must keep is in the schema: role and purpose
are closed vocabularies, a membership is unique per account and
organization, and a redeemed invite is unique per account. Integrity that is
policy rather than shape -- "an account belongs to one organization today" --
is in the service, so that the day the policy widens no migration has to
undo a constraint.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from labcairn.db.base import Base
from labcairn.db.models import UtcDateTime

#: The vocabulary of a membership. ``owner`` may invite and revoke; ``member``
#: may read and change only their own account.
MEMBER_ROLES = ("owner", "member")

#: The vocabulary of a verification code. Sign-up and recovery are the two
#: flows the design names; a code is always for one of them.
VERIFICATION_PURPOSES = ("signup", "recovery")


class OrganizationRow(Base):
    """One organization. Created with its first account, in one transaction."""

    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)


class AccountRow(Base):
    """One account: a destination, a slow hash, and a display name.

    The destination is stored once, normalized (trimmed and lowercased for an
    email address). ``password_hash`` is the encoded scrypt string from
    :mod:`labcairn.accounts.passwords`; no plaintext and no reversible form is
    stored anywhere.
    """

    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    destination: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(40), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    password_changed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)


class OrganizationMemberRow(Base):
    """An account's membership in an organization.

    Several rows per account are structurally allowed; the one-organization
    rule is the service's check. A unique pair keeps the same account from
    joining one organization twice.
    """

    __tablename__ = "organization_members"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "account_id",
            name="uq_organization_members_organization_id_account_id",
        ),
        CheckConstraint(
            "role IN ('owner', 'member')",
            name="role_is_known",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("organizations.organization_id"),
        nullable=False,
        index=True,
    )
    account_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("accounts.account_id"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)


class InviteCodeRow(Base):
    """An invite code: one organization, one role, an expiry, a revocation.

    A code may be redeemed by more than one person until it expires, which is
    what "invite your team with this code" means. Each redemption is recorded
    once in :class:`InviteRedemptionRow`.
    """

    __tablename__ = "invite_codes"
    __table_args__ = (CheckConstraint("role IN ('owner', 'member')", name="role_is_known"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    organization_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("organizations.organization_id"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    created_by_account_id: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class InviteRedemptionRow(Base):
    """The record that an account joined an organization through a code."""

    __tablename__ = "invite_redemptions"
    __table_args__ = (
        UniqueConstraint(
            "invite_id",
            "account_id",
            name="uq_invite_redemptions_invite_id_account_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invite_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("invite_codes.id"), nullable=False, index=True
    )
    account_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    redeemed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)


class VerificationCodeRow(Base):
    """A one-time code for one challenge.

    The code itself is never stored: ``code_hash`` is a SHA-256 over the
    per-challenge salt and the six digits, so a copy of the database cannot
    be used to verify a guessed code any faster than brute force against the
    attempt counter allows. ``attempts`` is incremented before the comparison,
    so a process that dies mid-check does not refund a guess.
    """

    __tablename__ = "verification_codes"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('signup', 'recovery')",
            name="purpose_is_known",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    destination: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(16), nullable=False)
    code_salt: Mapped[str] = mapped_column(Text, nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    last_sent_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    resend_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    consumed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class AccountSessionRow(Base):
    """One signed-in session.

    ``token_hash`` is a SHA-256 over the bearer token, so the database holds
    nothing that can be replayed. Two clocks bound it: an idle window that
    each authenticated request moves forward, and an absolute lifetime that
    no request moves. ``stay_signed_in`` widens the idle window to the
    absolute lifetime; it does not extend the absolute lifetime beyond 30
    days.
    """

    __tablename__ = "account_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    account_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    absolute_expires_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    stay_signed_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)

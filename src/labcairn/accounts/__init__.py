"""Accounts, organizations and the sessions that carry them.

The hosted LabCairn gives every reader an account, every account one
organization for now, and every request a session. This package is the
storage, the policy and the mail that make those three things true; the
routes that expose it live in :mod:`labcairn.api.accounts_routes`.

The one-organization rule is enforced in :mod:`labcairn.accounts.service`
rather than by a unique index on ``organization_members.account_id``. A
membership row names one organization and one account, so the table already
holds several organizations per account; what makes "one" true today is one
check in the service, and a later release removes that check without a
rewrite.
"""

from labcairn.accounts.mail import CapturingMailer, Mailer, SmtpMailer, mailer_from_environment
from labcairn.accounts.service import (
    AccountRefusedError,
    AccountsService,
    CurrentAccount,
    SessionIssued,
)

__all__ = [
    "AccountRefusedError",
    "AccountsService",
    "CapturingMailer",
    "CurrentAccount",
    "Mailer",
    "SessionIssued",
    "SmtpMailer",
    "mailer_from_environment",
]

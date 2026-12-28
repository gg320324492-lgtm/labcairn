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

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from labcairn.accounts.mail import (
        CapturingMailer,
        Mailer,
        SmtpMailer,
        mailer_from_environment,
    )
    from labcairn.accounts.service import (
        AccountRefusedError,
        AccountsService,
        CurrentAccount,
        SessionIssued,
    )

#: Every name this package exports, and the module that owns it.
#: The account package is a lazy index so importing the mail boundary does not
#: import the account service and its store models.
_EXPORTS: dict[str, str] = {
    "AccountRefusedError": "labcairn.accounts.service",
    "AccountsService": "labcairn.accounts.service",
    "CapturingMailer": "labcairn.accounts.mail",
    "CurrentAccount": "labcairn.accounts.service",
    "Mailer": "labcairn.accounts.mail",
    "SessionIssued": "labcairn.accounts.service",
    "SmtpMailer": "labcairn.accounts.mail",
    "mailer_from_environment": "labcairn.accounts.mail",
}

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


def __getattr__(name: str) -> Any:
    """Resolve one exported name from the module that owns it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """The exported names and the loaded globals, so ``dir()`` is not a lie."""
    return sorted(set(globals()) | set(__all__))

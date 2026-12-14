"""The service-side list of accounts that hold the operator's Skill curation.

The owner's decision of 2026-12-13 closes user-facing distillation for the
initial trial: the Skills are curated by the operator and served from the
server, and a member's part is to select one and download it. The service
therefore has to know who the operator is, and this module is that
configuration -- a list of sign-in addresses read from the environment before
the service starts, the same way :mod:`labcairn.networking` reads the
deployment's public origin.

**No role confers the capability.** An organization has an ``owner`` member,
and that role says who may invite and revoke; it does not say who curates the
Skills, because the decision gives curation to the service's operator rather
than to whichever account administers one organization. The list is the
deployment's configuration and nothing else.

**An empty list closes the door.** A deployment that sets no variable refuses
every creation, which is the trial's closed state; a deployment that names a
malformed address is refused at start-up rather than silently running with no
operator at all. A capability that quietly went missing while every request
still answered would be the green report nobody questions.

**The addresses are account destinations.** An account's destination is its
sign-in address; it is normalized at sign-up and does not change afterwards,
so it is a stable name for an account that exists before the service does.
The variable names no person anywhere in this repository, and the refusal
that names the list never echoes an entry.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

#: The variable that lists the deployment's Skill-curation operators, as
#: comma-separated sign-in addresses. Unset or empty means no operator.
SKILL_OPERATORS_ENV = "LABCAIRN_SKILL_OPERATORS"

#: The same shape an account destination has, because the capability is
#: matched against a destination and an entry that cannot be one can never
#: match. Kept here rather than imported from the accounts service: this
#: module validates configuration at start-up and has no session to refuse
#: through, and an import would tie the library's configuration to the
#: account service's private helper.
_ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_MAX_ADDRESS_LENGTH = 254


class SkillOperatorConfigurationError(RuntimeError):
    """The operator configuration is invalid, so the service must not start."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True, slots=True)
class SkillOperatorConfiguration:
    """The sign-in addresses that may create a Skill on this deployment."""

    accounts: frozenset[str]

    @classmethod
    def from_environment(
        cls, environ: Mapping[str, str] | None = None
    ) -> SkillOperatorConfiguration:
        """Read the variable as one configuration.

        No variable and a blank variable are the same answer -- an empty
        list -- because both mean no operator was configured. A *malformed*
        entry is refused instead: it is a deployment that meant to name an
        operator and typed something that can never match an account.
        """
        values = os.environ if environ is None else environ
        return cls.from_addresses(values.get(SKILL_OPERATORS_ENV, "").split(","))

    @classmethod
    def from_addresses(cls, addresses: Iterable[str]) -> SkillOperatorConfiguration:
        """Normalize the entries and refuse one that is not an address.

        Normalizing here rather than at the comparison means a deployment may
        spell an address in any case, and the route's check is one set
        membership over values that already have one spelling. Blank entries
        are separators, not errors: ``a@example.com,,b@example.com`` lists two.
        """
        accounts: set[str] = set()
        for raw in addresses:
            address = raw.strip().lower()
            if not address:
                continue
            if len(address) > _MAX_ADDRESS_LENGTH or _ADDRESS.match(address) is None:
                raise SkillOperatorConfigurationError(
                    "skill_operator_not_an_address",
                    f"{SKILL_OPERATORS_ENV} names an entry that is not a sign-in address",
                )
            accounts.add(address)
        return cls(frozenset(accounts))

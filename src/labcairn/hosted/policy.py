"""The permission policy a hosted organization workspace starts with.

A hosted organization has no local ``policy.json`` to copy. Its workspace uses
the same initial rules as ``labcairn init`` and keeps them inside the
organization's directory, so a missing file cannot widen permissions and an
operator can edit the organization's policy without reaching another tenant.
"""

from __future__ import annotations

import json
from pathlib import Path

from labcairn.cli.workspace import (
    DEFAULT_POLICY_RULES,
    WorkspaceSetupError,
    _rule_from_mapping,
    _rule_to_mapping,
)
from labcairn.hosted.errors import HostedStoreError
from labcairn.security.policy import PermissionPolicy


def _policy_path(workspace_root: Path) -> Path:
    """The organization's own policy file, beside its workspace directory.

    **One directory up, not two.** ``workspace_root`` is
    ``<hosted_root>/<organization>/workspace``, so ``parent`` is the
    organization's directory and the policy belongs at
    ``<hosted_root>/<organization>/.labcairn/policy.json``. The earlier
    ``parent.parent`` resolved to ``<hosted_root>/.labcairn/policy.json`` —
    **one file shared by every organization** — so an operator editing one
    tenant's policy edited every tenant's, which is the opposite of what this
    module's docstring promises and a tenancy boundary crossed by
    configuration rather than by a request.
    """
    return workspace_root.parent / ".labcairn" / "policy.json"


def hosted_policy(workspace_root: Path) -> PermissionPolicy:
    """The organization's policy, or the ordinary workspace defaults."""
    path = _policy_path(workspace_root)
    if not path.is_file():
        return PermissionPolicy.from_rules(DEFAULT_POLICY_RULES)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not isinstance(raw.get("rules"), list):
            raise ValueError('a policy file must hold a JSON object with a "rules" list')
        return PermissionPolicy.from_rules(tuple(_rule_from_mapping(item) for item in raw["rules"]))
    except (OSError, ValueError, WorkspaceSetupError) as error:
        raise HostedStoreError(
            "hosted_policy_invalid", f"the organization's policy at {path} is invalid: {error}"
        ) from error


def write_hosted_policy(workspace_root: Path) -> None:
    """Write the initial policy beside the organization's other hosted files."""
    path = _policy_path(workspace_root)
    if path.exists():
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"rules": [_rule_to_mapping(rule) for rule in DEFAULT_POLICY_RULES]}
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except OSError as error:
        raise HostedStoreError(
            "hosted_policy_unwritable",
            f"the organization's initial policy at {path} could not be written: {error}",
        ) from error


__all__ = ["hosted_policy", "write_hosted_policy"]

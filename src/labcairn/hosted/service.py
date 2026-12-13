"""The deployment-wide context a hosted service authenticates against."""

from __future__ import annotations

from labcairn.application.context import ApplicationContext
from labcairn.cli.workspace import DEFAULT_POLICY_RULES
from labcairn.core.ids import parse_task_id
from labcairn.db.migrations import upgrade_to_head
from labcairn.db.repository import StoredApprovalLedger, TaskStore
from labcairn.db.session import create_db_engine, create_session_factory
from labcairn.networking import NetworkingConfiguration
from labcairn.security.policy import PermissionPolicy
from labcairn.workspace.roots import Workspace


def hosted_context(configuration: NetworkingConfiguration) -> ApplicationContext:
    """Open the accounts authority beneath the hosted root.

    This database belongs to the deployment, not to an organization. It holds
    accounts, memberships and sessions; tenant rows live only in the per-org
    files. The workspace exists so the service has somewhere to write its own
    token, and carries no task binding.
    """
    if not configuration.hosted or configuration.hosted_root is None:
        raise ValueError("a hosted context requires a hosted root")
    root = configuration.hosted_root
    root.mkdir(parents=True, exist_ok=True)
    (root / "accounts-workspace").mkdir(parents=True, exist_ok=True)
    engine = create_db_engine(root / "accounts.db")
    upgrade_to_head(root / "accounts.db")
    session = create_session_factory(engine)()
    workspace = Workspace.bind(
        root / "accounts-workspace",
        task_id=parse_task_id("00000000-0000-7000-8000-000000000000"),
    )
    store = TaskStore(session)
    return ApplicationContext(
        workspace=workspace,
        store=store,
        policy=PermissionPolicy.from_rules(DEFAULT_POLICY_RULES),
        ledger=StoredApprovalLedger(session),
        # The base context *is* the accounts authority. The request layer
        # hands each organization's context a session of its own on it.
        accounts=store,
    )


__all__ = ["hosted_context"]

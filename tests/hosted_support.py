"""A hosted app with two real organizations and physically separate stores."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from store_support import StoreEnv, ensure_workspace

from labcairn.accounts.mail import CapturingMailer
from labcairn.accounts.service import ACCOUNT_SESSION_HEADER
from labcairn.api.app import create_app
from labcairn.application.context import ApplicationContext
from labcairn.application.events import StoreEventSource
from labcairn.application.home import start_conversation
from labcairn.application.papers import ProjectRequest, record_project
from labcairn.application.tasks import create_task
from labcairn.db.repository import StoredApprovalLedger
from labcairn.hosted.stores import HostedStores, OrganizationIdentity
from labcairn.networking import NetworkingConfiguration
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.skill_library.models import SkillRow


@dataclass
class Organization:
    organization_id: str
    session: str
    project_id: str
    conversation_id: str
    task_id: str
    skill_id: str
    account_id: str


class HostedHarness:
    def __init__(
        self, client: TestClient, accounts: StoreEnv, stores: HostedStores, mailer: CapturingMailer
    ) -> None:
        self.client = client
        self.accounts = accounts
        self.stores = stores
        self.mailer = mailer
        self.first: Organization
        self.second: Organization
        self.service_token = ""

    def headers(self, session: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.service_token:
            headers["Authorization"] = f"Bearer {self.service_token}"
        if session is not None:
            headers[ACCOUNT_SESSION_HEADER] = session
        return headers

    def get(self, path: str, session: str | None = None) -> Any:
        return self.client.get(path, headers=self.headers(session))

    def post(self, path: str, body: object, session: str | None = None) -> Any:
        return self.client.post(path, json=body, headers=self.headers(session))

    def sign_up(self, destination: str, organization_name: str) -> tuple[str, str]:
        """The session token and the organization id, as a caller used them."""
        token, account = self.sign_up_account(destination, organization_name)
        return token, account["organization"]["organization_id"]

    def sign_up_account(
        self, destination: str, organization_name: str
    ) -> tuple[str, dict[str, Any]]:
        """The session token and the account the sign-up created."""
        response = self.post(
            "/accounts/verifications", {"destination": destination, "purpose": "signup"}
        )
        assert response.status_code == 201, response.text
        challenge_id = response.json()["challenge_id"]
        message = self.mailer.last_to(destination)
        assert message is not None and message.code is not None
        response = self.post(
            "/accounts/signup",
            {
                "challenge_id": challenge_id,
                "code": message.code,
                "display_name": destination.split("@")[0],
                "password": "a sentence of twelve",
                "organization_name": organization_name,
            },
        )
        assert response.status_code == 201, response.text
        token = str(response.json()["token"])
        account = response.json()["account"]
        if not self.service_token:
            # /session requires the account session in hosted mode; sign-up
            # runs without the service token (the public auth mutation), then
            # the signed-in account reads the service token for the harness.
            session_response = self.client.get("/session", headers={ACCOUNT_SESSION_HEADER: token})
            assert session_response.status_code == 200, session_response.text
            self.service_token = str(session_response.json()["token"])
        return token, account

    def seed(
        self, organization_id: str, label: str, *, session: str = "", author_id: str
    ) -> Organization:
        store = self.stores.store(organization_id)
        try:
            self.stores.ensure_organization(
                OrganizationIdentity(
                    organization_id,
                    f"{label} organization",
                    datetime(2026, 12, 12, 9, 0, tzinfo=UTC),
                ),
                store,
            )
            policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
            root = self.stores.workspace_root(organization_id)
            created = create_task(
                store=store,
                policy=policy,
                workspace_root=root,
                title=f"{label} task",
                goal=TaskGoal(objective=f"Hold {label}.", success_criterion="Isolation."),
            )
            context = ApplicationContext(
                workspace=created.workspace,
                store=store,
                policy=policy,
                ledger=StoredApprovalLedger(store.session),
            )
            # The label is a later workspace, not the store's default: it
            # records a managed directory the way ``create_workspace`` does,
            # so the default row is the one the migration made.
            ensure_workspace(
                store.session,
                f"{label}-workspace",
                root_dir=f"workspaces/{label}-workspace",
            )
            project = record_project(
                context,
                ProjectRequest(
                    project_id=f"{label}-project",
                    workspace_id=f"{label}-workspace",
                    subject_pseudonym=f"{label}-subject",
                ),
            )
            conversation = start_conversation(
                context, project_id=project.project.project_id, title=f"{label} thread"
            )
            skill_id = f"{label}-skill"
            moment = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
            store.session.add(
                SkillRow(
                    skill_id=skill_id,
                    organization_id=organization_id,
                    display_name="advisor-2",
                    version=1,
                    status="active",
                    distilled_by=author_id,
                    source_project_count=1,
                    source_version_count=1,
                    feedback_event_count=0,
                    revision_event_count=1,
                    decision_count=0,
                    edit_action_count=0,
                    unplaced_change_count=0,
                    created_at=moment,
                )
            )
            store.session.commit()
        finally:
            store.session.close()
        reopened = self.stores.store(organization_id)
        try:
            self.stores.select_task(organization_id, reopened, created.task.task_id)
        finally:
            reopened.session.close()
        return Organization(
            organization_id,
            session,
            project.project.project_id,
            conversation.conversation_id,
            str(created.task.task_id),
            skill_id,
            author_id,
        )


@contextmanager
def build_hosted(root: Path, env: StoreEnv) -> Iterator[HostedHarness]:
    """Build one hosted harness over *root* and *env*, and close it on exit."""
    stores = HostedStores(root)
    configuration = NetworkingConfiguration(
        True, root, "labcairn.example.com", "proxy", ("https://labcairn.example.com",)
    )
    context = _accounts_context(env, root / "accounts")
    mailer = CapturingMailer()
    app = create_app(
        context,
        accounts_mailer=mailer,
        accounts_clock=lambda: datetime(2026, 12, 12, 9, 0, tzinfo=UTC),
        networking=configuration,
        hosted_stores=stores,
        event_source=StoreEventSource(),
    )
    with TestClient(app) as client:
        harness = HostedHarness(client, env, stores, mailer)
        first_token, first_account = harness.sign_up_account(
            "first@example.com", "First Organization"
        )
        second_token, second_account = harness.sign_up_account(
            "second@example.com", "Second Organization"
        )
        first = harness.seed(
            first_account["organization"]["organization_id"],
            "first",
            session=first_token,
            author_id=first_account["account_id"],
        )
        second = harness.seed(
            second_account["organization"]["organization_id"],
            "second",
            session=second_token,
            author_id=second_account["account_id"],
        )
        harness.first = first
        harness.second = second
        yield harness
    stores.close()


@pytest.fixture
def hosted(tmp_path: Path, env: StoreEnv) -> Iterator[HostedHarness]:
    with build_hosted(tmp_path / "hosted", env) as harness:
        yield harness


def _accounts_context(env: StoreEnv, root: Path) -> ApplicationContext:
    workspace = root / "workspace"
    (workspace / "materials").mkdir(parents=True)
    policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
    created = create_task(
        store=env.store(),
        policy=policy,
        workspace_root=workspace,
        title="Accounts authority",
        goal=TaskGoal(objective="Authenticate requests.", success_criterion="One organization."),
    )
    env.session.commit()
    return ApplicationContext(
        workspace=created.workspace,
        store=env.store(),
        policy=policy,
        ledger=StoredApprovalLedger(env.store().session),
    )

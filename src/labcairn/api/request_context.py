"""The application context one request is about.

Local-first mode keeps the startup workspace and forks only the SQL session.
Hosted mode authenticates the account against the deployment-wide accounts
store, takes the organization id from its membership, and opens that
organization's physical store. Neither the organization nor the store path is
read from a request parameter.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import datetime
from typing import cast

from fastapi import Request

from labcairn.accounts.mail import Mailer
from labcairn.accounts.service import (
    ACCOUNT_SESSION_COOKIE,
    ACCOUNT_SESSION_HEADER,
    AccountsService,
)
from labcairn.application.context import ApplicationContext, approval_ledger_for
from labcairn.hosted.policy import hosted_policy, write_hosted_policy
from labcairn.hosted.stores import HostedStores, OrganizationIdentity
from labcairn.networking import NetworkingConfiguration


def _session_token(request: Request) -> str | None:
    return request.headers.get(ACCOUNT_SESSION_HEADER) or request.cookies.get(
        ACCOUNT_SESSION_COOKIE
    )


def _accounts(request: Request, store: ApplicationContext) -> AccountsService:
    mailer = cast(Mailer, request.app.state.accounts_mailer)
    clock = cast(Callable[[], datetime] | None, getattr(request.app.state, "accounts_clock", None))
    if clock is None:
        return AccountsService(store.store.session, mailer)
    return AccountsService(store.store.session, mailer, clock=clock)


def account_context(request: Request) -> Iterator[ApplicationContext]:
    """The deployment-wide accounts context, never an organization store."""
    base = cast(ApplicationContext, request.app.state.context)
    forked = base.store.fork()
    resolved = replace(
        base,
        store=forked,
        ledger=approval_ledger_for(forked),
        accounts=forked,
    )
    try:
        yield resolved
    finally:
        resolved.store.session.close()


def context(request: Request) -> Iterator[ApplicationContext]:
    """The context this request is about, on a session the request owns."""
    base = cast(ApplicationContext, request.app.state.context)
    configuration = cast(NetworkingConfiguration, getattr(request.app.state, "networking", None))
    if configuration is None or not configuration.hosted:
        yield from _forked(base)
        return

    # The tenant store is a different file from the accounts authority, and
    # the Skills library sends each row's author name: the organization's
    # context carries a read session on the accounts store beside its own.
    # Authentication gets a session of its own, closed before the tenant
    # store opens; both are closed in the ``finally`` below, a refused
    # request included.
    accounts = base.store.fork()
    account_store = base.store.fork()
    try:
        try:
            account = _accounts(request, replace(base, store=account_store)).authenticate(
                _session_token(request)
            )
        finally:
            account_store.session.close()
        organization = account.organization
        identity = OrganizationIdentity(
            organization_id=organization.organization_id,
            display_name=organization.display_name,
            created_at=organization.created_at,
        )
        request.state.tenant_organization_id = identity.organization_id

        stores = cast(HostedStores, request.app.state.hosted_stores)
        forked = stores.store(identity.organization_id)
        try:
            stores.ensure_organization(identity, forked)
            workspace_root = stores.workspace_root(identity.organization_id)
            write_hosted_policy(workspace_root)
            task_id = stores.current_task(identity.organization_id, forked)
            resolved = replace(
                base,
                store=forked,
                ledger=approval_ledger_for(forked),
                workspace=stores.workspace(identity.organization_id, task_id),
                policy=hosted_policy(workspace_root),
                accounts=accounts,
            )
            yield resolved
        finally:
            forked.session.close()
    finally:
        accounts.session.close()


def _forked(base: ApplicationContext) -> Iterator[ApplicationContext]:
    # Local-first mode keeps accounts and tenant rows in one file, so the
    # accounts store is the tenant store: **the same session**, because every
    # transaction on this engine is BEGIN IMMEDIATE (reads included) and a
    # second connection would wait on the first one's lock.
    forked = base.store.fork()
    resolved = replace(base, store=forked, ledger=approval_ledger_for(forked), accounts=forked)
    try:
        yield resolved
    finally:
        resolved.store.session.close()


__all__ = ["account_context", "context"]

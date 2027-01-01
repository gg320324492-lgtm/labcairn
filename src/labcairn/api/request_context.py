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
    CurrentAccount,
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


def hosted_account(request: Request) -> CurrentAccount | None:
    """The signed-in account in hosted mode, or ``None`` in local-first mode.

    **The same authentication the hosted tenant routes use.** In hosted mode
    this reads the account session from ``X-Labcairn-Session`` or the
    ``labcairn_session`` cookie and calls ``AccountsService.authenticate`` on a
    request-owned fork of the deployment-wide accounts store. A missing or
    invalid session raises :class:`AccountRefusedError`, which the application
    renders as its structured 401 refusal. In local-first mode it returns
    ``None`` without touching the accounts store, so the local session endpoint
    keeps its existing behaviour.
    """
    configuration = cast(
        NetworkingConfiguration | None, getattr(request.app.state, "networking", None)
    )
    if configuration is None or not configuration.hosted:
        return None
    base = cast(ApplicationContext, request.app.state.context)
    forked = base.store.fork()
    try:
        resolved = replace(
            base,
            store=forked,
            ledger=approval_ledger_for(forked),
            accounts=forked,
        )
        return _accounts(request, resolved).authenticate(_session_token(request))
    finally:
        forked.session.close()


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


#: GET routes that record a stage as part of their action. They are mutations
#: wearing GET's method — ``GET /review/deliverables`` and its download route
#: record the export stage row the plan reads — so they keep the write engine;
#: every other GET/HEAD is read-only.
_WRITING_GET_PATHS = frozenset({"/review/deliverables", "/review/deliverables/download"})


def context(request: Request) -> Iterator[ApplicationContext]:
    """The context this request is about, on a session the request owns.

    A read (``GET`` or ``HEAD``) gets a read-only store: its engine begins
    deferred transactions and carries ``PRAGMA query_only=ON``, so the read
    takes a snapshot instead of SQLite's write lock and a write on the read
    path is refused by SQLite rather than silently becoming a writer. A
    mutating request keeps the write engine and its ``BEGIN IMMEDIATE``.
    """
    base = cast(ApplicationContext, request.app.state.context)
    configuration = cast(NetworkingConfiguration, getattr(request.app.state, "networking", None))
    readonly = request.method in ("GET", "HEAD") and request.url.path not in _WRITING_GET_PATHS
    if configuration is None or not configuration.hosted:
        yield from _forked(base, readonly=readonly)
        return

    # The tenant store is a different file from the accounts authority, and
    # the Skills library sends each row's author name: the organization's
    # context carries a read session on the accounts store beside its own.
    # Authentication gets a session of its own, closed before the tenant
    # store opens; both are closed in the ``finally`` below, a refused
    # request included. Authentication records the session's last-seen time,
    # so it keeps the write engine even on a read request; the accounts
    # session the layer reads through is read-only on a read request.
    accounts = base.store.fork_readonly() if readonly else base.store.fork()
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
        if readonly and stores.has_organization(identity.organization_id):
            forked = stores.read_store(identity.organization_id)
        else:
            forked = stores.store(identity.organization_id)
            stores.ensure_organization(identity, forked)
        try:
            workspace_root = stores.workspace_root(identity.organization_id)
            write_hosted_policy(workspace_root)
            task_id = stores.current_task(identity.organization_id, forked)
            # **The context's own read is finished before the response is
            # handed over.** A write transaction on this engine opens with
            # ``BEGIN IMMEDIATE`` (ADR-0003 C3), so a session left inside one
            # holds SQLite's *write* lock. This dependency lives until the
            # response ends — and for ``GET /events/stream`` that is the life
            # of the client's connection, not a few milliseconds. The stream's
            # own poller is a second connection on the same organization file
            # and would then wait on the write lock its own request holds, give
            # up after the busy timeout, and leave the 200 it already sent
            # followed by no frame at all; a concurrent request's
            # ``ensure_organization`` would fail the same way. ``ensure_organization``
            # commits when it inserts, and ``current_task`` only reads, so
            # ending the transaction here keeps the write and only releases
            # the lock. A read-only store's deferred transaction is ended the
            # same way, releasing its snapshot.
            forked.session.rollback()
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


def _forked(base: ApplicationContext, *, readonly: bool = False) -> Iterator[ApplicationContext]:
    # Local-first mode keeps accounts and tenant rows in one file, so the
    # accounts store is the tenant store: **the same session**, because a
    # second connection on the write engine would wait on the first one's
    # lock. A read request gets the read-only engine instead, whose deferred
    # transaction takes a snapshot and does not wait on a writer.
    forked = base.store.fork_readonly() if readonly else base.store.fork()
    resolved = replace(base, store=forked, ledger=approval_ledger_for(forked), accounts=forked)
    try:
        yield resolved
    finally:
        resolved.store.session.close()


__all__ = ["account_context", "context", "hosted_account"]

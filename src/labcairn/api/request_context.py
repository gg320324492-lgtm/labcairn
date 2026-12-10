"""The application context one request is about.

**Why this is its own module.** Three routers depend on it — the local API's,
the accounts' and the Skills library's — and a router that imported it from
another router would make the second depend on the first. It lived in
:mod:`labcairn.api.routes` while the accounts router was the only other
caller, because that router already imported the module; a router the other
way round would have closed a cycle. The dependency is the request's, not a
router's, so it lives here, and :mod:`labcairn.api.routes` still exposes it
under its old name.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from typing import cast

from fastapi import Request

from labcairn.application.context import ApplicationContext, approval_ledger_for


def context(request: Request) -> Iterator[ApplicationContext]:
    """The application context this request is about.

    Read from the app's state rather than closed over, so that the same
    router serves the running service and the contract document.

    **A request owns its session, and this is where that ownership starts and
    ends.** The context the app holds is the request-independent part — the
    workspace, the policy, the ledger and the task id — and the store it
    carries is one session, which is exactly what must not be shared: a
    SQLAlchemy ``Session`` is not thread-safe, every handler here is a plain
    ``def``, and so FastAPI runs them in a threadpool, at the same time, on
    the same session. One thread's rollback then discards another thread's
    reads — a request is answered "no such task" for a task that is there —
    and the SQLite driver, called from two threads at once, can take the
    whole process down.

    So the request forks the store onto a session of its own and closes it
    when the request is over. Closing and not committing: a unit of work that
    was not committed is one ADR-0003 C3 says rolls back, and a commit would
    write anything left pending. Every write commits inside
    :meth:`~labcairn.db.repository.TaskStore.unit`, so by the time the
    request is over there is nothing pending and the close discards nothing.

    The teardown runs **after the response has been sent** — FastAPI closes a
    dependency's generator once the response is done, not when the handler
    returns — so a streamed body holds its session for as long as it streams.
    """
    base = cast(ApplicationContext, request.app.state.context)
    forked = base.store.fork()
    context = replace(base, store=forked, ledger=approval_ledger_for(forked))
    try:
        yield context
    finally:
        context.store.session.close()


__all__ = ["context"]

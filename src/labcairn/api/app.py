"""The service: what it is, what it refuses, and how it is reached.

Three guards, in the order the plan puts them
----------------------------------------------

``docs/plans/LC-P1-11-12-task-breakdown.md`` §2.6 lists them, and the order
is the order of the failure they prevent:

1. **the bind address** — :func:`labcairn.api.bind.ensure_loopback` refuses a
   non-loopback address before the service exists, so there is nothing to
   warn about afterwards;
2. **the origin** — every request whose ``Origin`` is not the service's own is
   refused, whatever it asks for. This is the real defence, because the
   browser sets the header and a page on another site cannot;
3. **the session** — a token minted at start-up, required on every request
   that changes something.

How a browser reaches this service
-----------------------------------

**The API serves the built web app**, so there is exactly one origin and the
origin check means what it says. ``create_app`` takes a ``static_dir`` and
mounts it; the workbench is then served from ``http://127.0.0.1:8000`` and
talks to the API on that same origin, which is what §1.4.4's *"the UI obtains
the token through a same-origin request"* describes.

**The development server is the exception, and it is explicit.** While the
web app is being developed it is served by Vite on another port, and a fetch
from there carries that port's origin. The service is therefore started with
the development origin in ``extra_origins``::

    create_app(context, extra_origins=["http://localhost:5173"])

Two things are deliberately *not* done here. The development server does
**not** rewrite the ``Origin`` header on the way through: a rewritten origin
would make the check vacuous in exactly the path where the check is being
relied on, and it would leave the hole open to any other origin too. And the
allow-list is empty by default, so a service that was not told about the
development origin refuses it.

The session, stated exactly
---------------------------

* **Where the token lives.** In the service's memory, and in a file at
  ``<workspace>/.labcairn/session-token`` written with the narrowest
  permissions the platform allows. The CLI prints the path.
* **How a client presents it.** In the ``Authorization`` header, as
  ``Bearer <token>``. **A header and nothing else** — no cookie, no query
  parameter. A URL is pasted and a header is not, and §1.4.4 did not take the
  cookie session.
* **How a client obtains it.** ``GET /session``, which the origin guard
  confines to the service's own origin. In hosted mode the route also
  requires the authenticated account session, so an unauthenticated client
  cannot read the token; local-first mode keeps the open local behaviour.
* **Which requests require it.** Every request whose method is not ``GET``,
  ``HEAD`` or ``OPTIONS``. A read needs no token, so the workbench can draw
  the task before it has one. In hosted mode the public account-auth
  mutations (sign-in, sign-up, verification code and recovery) are exempt so
  a signed-out browser can sign in before it can fetch ``/session``; the
  origin and fetch-metadata guards still run in front of them.

Where the contract lives
------------------------

The response models are the application layer's, so the contract is read from
:func:`contract_app` — the same routes with none of the state — and exported
as an OpenAPI document. The TypeScript types are generated from that document
by :mod:`labcairn.api.typescript` into **``web/src/api/generated.ts``**, and
the checked-in file is compared with the generated one by a test, so a Python
model that changes without the TypeScript being regenerated is a **test
failure** rather than a note.

Regenerating them::

    uv run python -m labcairn.api.typescript web/src/api/generated.ts

and checking them::

    uv run pytest -q tests/test_api.py

The web app imports that file rather than writing its own types, and the
check is re-runnable by whoever changes either side.

The service lets go of the store between requests
--------------------------------------------------

**The store's session belongs to the request, and the write lock must not.**

:mod:`labcairn.db.session` opens *every* transaction with ``BEGIN
IMMEDIATE`` — ADR-0003 C3's clause, and the right one for a write: two
writers must not interleave. A read is a transaction too, so a read takes
SQLite's **write** lock rather than a read lock. Without a boundary, the
service would hold the write lock from its first read until its next commit,
and every other process — the CLI above all — would be refused with
*"database is locked"*. That was measured, not inferred: a read through the
store's session issues ``BEGIN IMMEDIATE``, a second connection is refused,
and the reader blocks another process's **write**, not only its read.

So a request ends its transaction when the request is over. A local research
workspace whose service holds the database hostage while it runs is not a
workspace two surfaces can be used in, and G4's exit clause compares what the
CLI and the web say about the same task — so they have to be usable against
one workspace at the same time.

**A session is not thread-safe, so a request gets one of its own.** Every
handler in :mod:`labcairn.api.routes` is a plain ``def``, so FastAPI runs
them in a threadpool — at the same time, on the same session, when the
session is the service's. One thread's rollback then discards another
thread's reads, and the SQLite driver, called from two threads at once, can
take the whole process down. Both were measured, not inferred.

The session therefore belongs to the request: the app holds the
request-independent facts — the workspace, the policy, the ledger and the
task id — and each request forks a session of its own from the store's
engine, and closes it when the request is over. The closing is in
:func:`labcairn.api.routes._context`, which is where the request's session
is opened; it runs after the response has been sent, so a streamed body
holds its session for as long as it streams.
"""

from __future__ import annotations

import gzip
import logging
import os
import threading
import uuid
from collections import OrderedDict
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Sequence
from contextlib import asynccontextmanager
from datetime import datetime
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, Final, Protocol, cast

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers
from starlette.responses import FileResponse
from starlette.staticfiles import NotModifiedResponse
from starlette.types import Scope

from labcairn.accounts.errors import AccountRefusedError
from labcairn.api.bind import (
    DEFAULT_BIND_HOST,
    DEFAULT_BIND_PORT,
    BindRefusedError,
    ensure_loopback,
    own_origin,
)
from labcairn.api.contracts import Health, RefusalBody
from labcairn.api.events import EventSource, UnwiredEventSource
from labcairn.api.guards import (
    GUARD_STATUS_CODES,
    FetchMetadata,
    GuardRefusal,
    GuardRefusedError,
    OriginPolicy,
    SessionGuard,
)
from labcairn.api.session import (
    SESSION_DIR_NAME,
    SESSION_FILE_NAME,
    SessionToken,
    mint_token,
    write_token_file,
)
from labcairn.application.refusal import ApplicationRefusedError
from labcairn.hosted.errors import HostedStoreError
from labcairn.networking import NetworkingConfiguration, NetworkingRefusedError
from labcairn.skill_library.operators import SkillOperatorConfiguration

if TYPE_CHECKING:
    from labcairn.accounts.mail import Mailer
    from labcairn.api.selection import TaskSelector
    from labcairn.application import ApplicationContext, ClaimExtractionBackend
    from labcairn.application.conversation_reply import ConversationReplyBackend
    from labcairn.application.model_suggestions import ModelSuggestionBackend
    from labcairn.application.roles_run import RoleRunBackend
    from labcairn.application.stages import StageWork
    from labcairn.hosted.backends import HostedBackendFactories
    from labcairn.hosted.stores import HostedStores
    from labcairn.providers.registry import ModelRegistry

#: The logger the service records its requests in.
logger = logging.getLogger("labcairn.api")

#: The OpenAPI document's title and version. Both apps that carry the routes
#: use these, so the contract read from one is the contract read from the
#: other.
API_TITLE = "LabCairn local API"
API_VERSION = "0.1.0"

#: The status a refusal from the application layer is answered with.
#:
#: One status for every refusal, because the reason is what a caller branches
#: on and the status is what a proxy and a log read. 403 is the status that
#: means "refused": the request was understood and the service declined to
#: carry it out.
LAYER_REFUSAL_STATUS = 403


class _Refusal(Protocol):
    """Anything that can render itself as a refusal's two fields."""

    def to_payload(self) -> dict[str, str]:
        """The refusal as data."""
        ...


def refusal_response(refusal: _Refusal, status_code: int) -> JSONResponse:
    """A refusal as a response, in the shape every refusal has.

    The body is the refusal's own payload, validated into
    :class:`~labcairn.api.contracts.RefusalBody` and rendered from *that*, so
    the wire form is described by the OpenAPI document rather than by
    whatever a handler happened to put in a dictionary.
    """
    body = RefusalBody.model_validate(refusal.to_payload())
    return JSONResponse(status_code=status_code, content=body.model_dump(mode="json"))


def _internal_error_response(error: Exception) -> JSONResponse:
    """A 500 that names what went wrong, with a diagnostic id to quote.

    An unhandled exception used to leave the service's own server-error page
    with no reason, and the workbench could only say the service answered 500
    and named no reason. The body is the same two fields every refusal uses,
    so a caller reads one shape; the message carries the exception's type and
    its first line, bounded, so the reader can act on it without a traceback.
    **The diagnostic id is the third field and the response header**, so a
    person can quote one value that ties the screen to the service log.
    """
    detail = " ".join(str(error).split())
    if len(detail) > 400:
        detail = detail[:400] + "…"
    diagnostic_id = f"diag-{uuid.uuid4().hex[:12]}"
    return JSONResponse(
        status_code=500,
        content={
            "reason": "internal_error",
            "message": (
                f"the service could not answer this request: {type(error).__name__}: {detail}"
            ),
            "diagnostic_id": diagnostic_id,
        },
        headers={"X-LabCairn-Diagnostic-Id": diagnostic_id},
    )


#: The public account-auth mutations a signed-out hosted browser must reach
#: without the service token: ``GET /session`` requires an account session,
#: so the login page cannot fetch the service token before signing in. The
#: origin and fetch-metadata guards still run in front of them, and
#: local-first mode keeps requiring the service token on every mutation.
_HOSTED_PUBLIC_ACCOUNT_PATHS: Final[frozenset[str]] = frozenset(
    {
        "/accounts/verifications",
        "/accounts/signup",
        "/accounts/signin",
        "/accounts/recover",
    }
)


def _is_hosted_public_account_mutation(request: Request) -> bool:
    configuration = cast(
        NetworkingConfiguration | None, getattr(request.app.state, "networking", None)
    )
    if configuration is None or not configuration.hosted or request.method.upper() != "POST":
        return False
    path = request.url.path
    return path in _HOSTED_PUBLIC_ACCOUNT_PATHS or (
        path.startswith("/accounts/verifications/") and path.endswith("/resend")
    )


def _enforce_guards(request: Request) -> None:
    """Apply the origin guard, the fetch-metadata rule, and then the session guard.

    The order matters and is the order of the plan: a request from a foreign
    origin is refused *before* the session is looked at, so a request with a
    valid token and a foreign origin is still refused. A token is not a pass
    to a page on another site.

    The fetch-metadata rule sits between the two because it answers a
    question the origin check cannot: the request carries **no** origin, so
    there is nothing there to judge, and the browser's own metadata says
    where it came from instead.

    In hosted mode the public account-auth mutations are exempt from the
    service token so a signed-out browser can sign in before it can fetch
    ``/session``; the origin and fetch-metadata checks above still apply.
    """
    origins = cast(OriginPolicy, request.app.state.origins)
    origin = request.headers.get("origin")
    if not origins.permits(origin):
        raise GuardRefusedError(
            GuardRefusal.ORIGIN_REFUSED,
            f"the request's origin {origin!r} is not one of this service's own "
            f"({', '.join(sorted(origins.allowed))}). A page on another site cannot "
            "drive a local service, and the browser sends the origin whether the "
            "page means to or not.",
        )
    if origin is None:
        fetch = FetchMetadata.from_headers(request.headers)
        if fetch.is_cross_site_subresource():
            raise GuardRefusedError(
                GuardRefusal.CROSS_SITE_REFUSED,
                "the request carries no origin, and the browser says it came from "
                "another site and was not a navigation. A page on another site can "
                "load a resource from a local service without an origin, and this "
                "is the request that is: a link the user clicks is a navigation and "
                "is still served.",
            )
    if _is_hosted_public_account_mutation(request):
        return
    guard = cast(SessionGuard, request.app.state.session_guard)
    presented = SessionGuard.read(request.headers)
    if not guard.permits(request.method, presented):
        raise GuardRefusedError(
            GuardRefusal.SESSION_REQUIRED,
            "the request changes something and did not present the session token. "
            "The token is in the Authorization header as 'Bearer <token>'; it is "
            "never in a URL, and a URL is pasted.",
        )


def create_app(
    context: ApplicationContext,
    *,
    host: str = DEFAULT_BIND_HOST,
    port: int = DEFAULT_BIND_PORT,
    extra_origins: Sequence[str] = (),
    session_file: Path | None = None,
    event_source: EventSource | None = None,
    select_task: TaskSelector | None = None,
    claim_extraction: ClaimExtractionBackend | None = None,
    model_suggestions: ModelSuggestionBackend | None = None,
    model_registry: ModelRegistry | None = None,
    conversation_reply: ConversationReplyBackend | None = None,
    role_runs: RoleRunBackend | None = None,
    stage_work: StageWork | None = None,
    static_dir: Path | None = None,
    accounts_mailer: Mailer | None = None,
    accounts_clock: Callable[[], datetime] | None = None,
    networking: NetworkingConfiguration | None = None,
    hosted_stores: HostedStores | None = None,
    hosted_backends: HostedBackendFactories | None = None,
    skill_operators: Collection[str] = (),
) -> FastAPI:
    """The service, bound to a task.

    :param context: the application context every route calls through.
    :param host: the address to bind. Refused unless it is a loopback address.
    :param port: the port to bind, and the port that is part of the service's
        own origin.
    :param extra_origins: origins to answer to besides the service's own. The
        development web server is the only reason this exists, and it is empty
        unless somebody asks for it.
    :param session_file: where the token is written. Defaults to
        ``<workspace>/.labcairn/session-token``.
    :param event_source: where the event stream reads from. Without one the
        stream refuses in the layer's vocabulary rather than pretending to be
        empty.
    :param select_task: how the service moves its binding to another task.
        Without one ``POST /task/select`` refuses in the layer's vocabulary,
        because a service that answered it without persisting the workspace's
        selection would be a service that said it had switched and had not.
    :param claim_extraction: the provider invocation and grants an extraction
        may spend. Without one ``POST /claims/extract`` refuses with
        ``claim_extraction_no_provider`` and writes nothing, because an
        extraction this service cannot ask for is not one it may simulate.
    :param model_registry: the service's chooseable models. Without one the
        registry read answers an empty list and a request naming a model is
        refused in the layer's vocabulary.
    :param conversation_reply: the transport and grants a home conversation's
        reply may spend. Without one ``POST /conversations/{id}/messages``
        records the reader's turn and answers ``reply_deferred`` true with
        ``model_suggestion_no_provider``, because a reply this service cannot
        ask for is not one it may simulate.
    :param model_suggestions: the real-model transport and grants a
        suggestion run may spend. Without one ``POST /review/suggest`` in
        ``real`` mode refuses with ``model_suggestion_no_provider`` and
        writes nothing; ``substitute`` mode runs regardless, because the
        substitute sends nothing out of the machine.
    :param role_runs: the real-model transport and grants a role-loop run
        may spend. Without one ``POST /roles/run`` refuses with
        ``role_run_no_provider`` when it needs a model judgement and writes
        nothing; a run whose judgements are all supplied runs regardless,
        because it reaches no wire.
    :param stage_work: the effect a stage run performs.
    :param static_dir: the built web app to serve, so that the browser and the
        API share one origin.
    :param skill_operators: the sign-in addresses that may create a Skill.
        Empty -- the default -- refuses every creation, which is the trial's
        closed state; the deployment reads the list from
        ``LABCAIRN_SKILL_OPERATORS`` and passes it here.
        :class:`~labcairn.skill_library.operators.SkillOperatorConfigurationError`
        if an entry cannot be an account destination.
    :raises BindRefusedError: *host* is not a loopback address.
    """
    from labcairn.accounts.mail import mailer_from_environment
    from labcairn.api.selection import UnwiredTaskSelector
    from labcairn.application.conversation_jobs import ConversationJobManager

    ensure_loopback(host)
    origin = own_origin(host, port)
    origins = OriginPolicy.for_service(origin, extra_origins)

    token_file = (
        session_file
        if session_file is not None
        else context.workspace.selected_root / SESSION_DIR_NAME / SESSION_FILE_NAME
    )
    value = mint_token()
    token = SessionToken(value=value, path=write_token_file(token_file, value))

    configuration = networking or NetworkingConfiguration(False, None, None, None, ())
    owns_hosted_stores = False
    if configuration.hosted:
        from labcairn.hosted.stores import HostedStores

        if hosted_stores is None:
            assert configuration.hosted_root is not None
            hosted_stores = HostedStores(configuration.hosted_root)
            owns_hosted_stores = True
        origins = OriginPolicy.for_service(own_origin(host, port), configuration.allowed_origins)
    app = _base_app()
    app.state.context = context
    app.state.host = host
    app.state.port = port
    app.state.origins = origins
    app.state.session = token
    app.state.session_guard = SessionGuard(token=token)
    app.state.event_source = event_source if event_source is not None else UnwiredEventSource()
    app.state.select_task = select_task if select_task is not None else UnwiredTaskSelector()
    app.state.claim_extraction = claim_extraction
    app.state.model_suggestions = model_suggestions
    app.state.model_registry = model_registry
    app.state.conversation_reply = conversation_reply
    app.state.conversation_jobs = ConversationJobManager()
    app.state.role_runs = role_runs
    app.state.stage_work = stage_work
    #: The account mailer. Without configuration this is a capturing mailer:
    #: a service that was not told how to send mail sends none, and a
    #: development run exercises the same path a test does.
    app.state.accounts_mailer = (
        accounts_mailer if accounts_mailer is not None else mailer_from_environment()
    )
    app.state.accounts_clock = accounts_clock
    #: The Skill-curation operators, normalized once so the route's check is
    #: one set membership. Empty means creation is closed.
    app.state.skill_operators = SkillOperatorConfiguration.from_addresses(skill_operators).accounts
    app.state.networking = configuration
    app.state.hosted_stores = hosted_stores
    app.state.owns_hosted_stores = owns_hosted_stores
    app.state.hosted_backends = hosted_backends
    app.state.model_registry_source = model_registry
    routes_lock = threading.Lock()
    routes_loaded = threading.Event()

    def _ensure_routes() -> None:
        if routes_loaded.is_set():
            return
        with routes_lock:
            if routes_loaded.is_set():
                return
            from labcairn.api.accounts_routes import router as accounts_router
            from labcairn.api.routes import router
            from labcairn.api.skill_routes import router as skills_router

            app.include_router(router)
            app.include_router(accounts_router)
            app.include_router(skills_router)
            _mount_workbench(app, static_dir)
            routes_loaded.set()

    @app.middleware("http")
    async def _lazy_routes(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path == "/health" and request.method in ("GET", "HEAD"):
            state = request.app.state
            context = state.context
            origins = state.origins
            networking = state.networking
            hosted = networking.hosted
            payload = Health(
                status="ok",
                host="" if hosted else state.host,
                port=0 if hosted else state.port,
                origins=() if hosted else tuple(sorted(origins.allowed)),
                task_id="" if hosted else str(context.task_id),
            )
            return JSONResponse(content=payload.model_dump(mode="json"))
        _ensure_routes()
        return await call_next(request)

    _install_refusal_handlers(app)
    _install_guards(app)
    original_openapi = app.openapi

    def _openapi() -> dict[str, object]:
        _ensure_routes()
        return original_openapi()

    app.openapi = _openapi  # type: ignore[method-assign]
    return app


def contract_app() -> FastAPI:
    """The app the contract is read from.

    The same routes and the same models, with none of the state and no
    service behind them. It exists so that the OpenAPI document can be read
    without a store, a workspace or a task: the contract is a property of the
    models, and asking for a database to learn a schema would be a bad
    bargain.
    """
    from labcairn.api.accounts_routes import router as accounts_router
    from labcairn.api.routes import router
    from labcairn.api.skill_routes import router as skills_router

    app = _base_app()
    app.include_router(router)
    app.include_router(accounts_router)
    app.include_router(skills_router)
    return app


def serve(app: FastAPI, *, host: str, port: int) -> None:
    """Run the service until it is stopped.

    The bind address is checked again here, at the point where the socket is
    about to be opened, so that a service assembled by hand and handed to
    :func:`serve` cannot skip the check the factory made.

    Uvicorn's access log is switched off. It records the request line, and
    the request line carries the query string — which is where a token
    would be if a client had put one there. The service's own structured log
    records the method, the path and the outcome instead, and leaves the
    query string out on purpose.
    """
    ensure_loopback(host)
    import uvicorn

    uvicorn.run(app, host=host, port=port, log_level="warning", access_log=False)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Release the read-only engines and tenant stores when the service stops.

    The write engine's pool belongs to whoever built the context; the
    read-only engine the service builds lazily for GET requests is the
    service's own, and on Windows a temporary database file stays open until
    it is disposed. Hosted tenant stores are closed here when this factory
    built them; a caller that passed its own closes them itself.
    """
    try:
        yield
    finally:
        context = cast("ApplicationContext | None", getattr(app.state, "context", None))
        if context is not None:
            context.store.dispose_readonly()
        if cast(bool, getattr(app.state, "owns_hosted_stores", False)):
            hosted = cast("HostedStores | None", getattr(app.state, "hosted_stores", None))
            if hosted is not None:
                hosted.close()


def _base_app() -> FastAPI:
    """The app both factories share.

    The interactive documentation is switched off. FastAPI's ``/docs`` page
    loads its assets from a content delivery network, and a local-first tool
    that reaches out to one when a human opens a page is a tool with an
    outbound request it did not say it had. The contract itself — the OpenAPI
    document at ``/openapi.json`` — is generated locally and is served.

    The two refusal statuses are declared for every route, because every
    route can be refused: the origin guard refuses any of them, and the
    application layer refuses any of them for its own reasons. Declaring them
    here rather than on each route is what puts the refusal body in the
    contract, so the workbench knows the shape of an error without having to
    read one to find out.
    """
    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=_lifespan,
        responses={
            401: {
                "model": RefusalBody,
                "description": "The request changes something and did not present the "
                "session token.",
            },
            403: {
                "model": RefusalBody,
                "description": "The request was refused: a foreign origin, or the "
                "application layer declined to carry it out.",
            },
        },
    )

    @app.api_route("/favicon.ico", methods=["GET", "HEAD"], include_in_schema=False)
    def favicon() -> Response:
        """Answer the browser's automatic favicon request without a 404.

        **A missing icon is not an error the page should report.** The
        workbench draws its own mark in the page; the browser's default
        request for ``/favicon.ico`` is answered with no content so it
        leaves the console clean and needs neither the service token nor a
        built workbench to be mounted.
        """
        return Response(status_code=204, headers={"cache-control": "public, max-age=86400"})

    return app


def _install_guards(app: FastAPI) -> None:
    """Put the two request guards in front of every route.

    Middleware rather than a dependency, so that a route added later is
    covered without anyone remembering to add the guard to it. The guard is
    the thing that has to be impossible to forget.
    """

    @app.middleware("http")
    async def _guards(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        try:
            try:
                _enforce_guards(request)
            except GuardRefusedError as refusal:
                logger.warning(
                    "request refused",
                    extra={
                        "event": "request_refused",
                        "reason": refusal.reason.value,
                        "method": request.method,
                        "path": request.url.path,
                    },
                )
                return refusal_response(refusal, GUARD_STATUS_CODES[refusal.reason])
            response = await call_next(request)
        except Exception as error:
            logger.exception(
                "request failed",
                extra={
                    "event": "request_failed",
                    "method": request.method,
                    "path": request.url.path,
                },
            )
            return _internal_error_response(error)
        # The path and the method only. The query string is left out on
        # purpose: it is the one place a client could put a secret, and a log
        # that records it would be a log holding a credential.
        logger.info(
            "request served",
            extra={
                "event": "request",
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
            },
        )
        return response


def _install_refusal_handlers(app: FastAPI) -> None:
    """Turn the layer's refusal into a response.

    A refusal is a response and not a crash: the layer raises
    :class:`~labcairn.application.refusal.ApplicationRefusedError` with a
    machine-readable reason, and the surface renders it. Every route's
    refusal is rendered by this one handler, so they are all the same status
    code and the same two fields.
    """

    @app.exception_handler(ApplicationRefusedError)
    async def _refused(request: Request, error: ApplicationRefusedError) -> JSONResponse:
        del request
        return refusal_response(error, LAYER_REFUSAL_STATUS)

    @app.exception_handler(AccountRefusedError)
    async def _account_refused(request: Request, error: AccountRefusedError) -> JSONResponse:
        """An account rule's refusal, in the same two fields as every other."""
        del request
        return JSONResponse(
            status_code=error.status,
            content={"reason": error.reason, "detail": error.detail},
        )

    @app.exception_handler(HostedStoreError)
    async def _hosted_refused(request: Request, error: HostedStoreError) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=403,
            content={"reason": error.reason, "detail": error.detail},
        )

    @app.exception_handler(NetworkingRefusedError)
    async def _networking_refused(request: Request, error: NetworkingRefusedError) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=503,
            content={"reason": error.reason, "detail": error.detail},
        )


#: Suffixes worth compressing. Images, fonts and archives are already
#: compressed; compressing them again spends CPU to make them larger.
_COMPRESSIBLE_SUFFIXES: Final[frozenset[str]] = frozenset(
    {".html", ".htm", ".js", ".mjs", ".css", ".json", ".svg", ".txt", ".xml", ".map"}
)

#: Below this size gzip's header costs more than it saves.
_GZIP_MIN_BYTES: Final[int] = 256

#: How many compressed files one process keeps in memory.
_GZIP_CACHE_SIZE: Final[int] = 32

_GZIP_CACHE_LOCK = threading.Lock()
_GZIP_CACHE: OrderedDict[tuple[str, int, int], bytes] = OrderedDict()


def _gzip_bytes(path: Path, stat_result: os.stat_result) -> bytes:
    """The gzipped bytes of *path*, cached by path, mtime and size."""
    key = (str(path), stat_result.st_mtime_ns, stat_result.st_size)
    with _GZIP_CACHE_LOCK:
        cached = _GZIP_CACHE.get(key)
        if cached is not None:
            _GZIP_CACHE.move_to_end(key)
            return cached
    compressed = gzip.compress(path.read_bytes(), compresslevel=6, mtime=0)
    with _GZIP_CACHE_LOCK:
        _GZIP_CACHE[key] = compressed
        _GZIP_CACHE.move_to_end(key)
        while len(_GZIP_CACHE) > _GZIP_CACHE_SIZE:
            _GZIP_CACHE.popitem(last=False)
    return compressed


def _gzip_etag(etag: str) -> str:
    """A validator for the gzip variant, distinct from the identity one."""
    if etag.startswith('W/"') and etag.endswith('"'):
        return f'W/"{etag[3:-1]}-gzip"'
    if etag.startswith('"') and etag.endswith('"'):
        return f'"{etag[1:-1]}-gzip"'
    return f'"{etag}-gzip"'


def _accepts_gzip(header: str | None) -> bool:
    """Whether an ``Accept-Encoding`` header admits gzip."""
    if not header:
        return False
    gzip_q: float | None = None
    wildcard_q: float | None = None
    for part in header.split(","):
        token, _, params = part.strip().partition(";")
        name = token.strip().lower()
        if name not in ("gzip", "*"):
            continue
        q = 1.0
        for param in params.split(";"):
            key, _, raw = param.strip().partition("=")
            if key.strip().lower() == "q":
                try:
                    q = float(raw)
                except ValueError:
                    q = 0.0
        if name == "gzip":
            gzip_q = q
        else:
            wildcard_q = q
    chosen = gzip_q if gzip_q is not None else wildcard_q
    return chosen is not None and chosen > 0


def _cache_control_for(full_path: Path, directory: Path) -> str:
    """Hashed assets are immutable; HTML and everything else revalidates."""
    try:
        relative = full_path.resolve().relative_to(directory.resolve())
    except ValueError:
        return "no-cache"
    if relative.parts and relative.parts[0] == "assets":
        return "public, max-age=31536000, immutable"
    return "no-cache"


class _CompressedStaticFiles(StaticFiles):
    """Static files with gzip and cache headers for the built workbench.

    Hashed assets under ``assets/`` are immutable for a year; ``index.html``
    and every other file are ``no-cache`` so a deploy is seen on the next
    load. Compressible files are gzipped for clients that accept it, with a
    gzip-specific ETag so the two variants never share a validator; the
    compressed bytes are cached in memory by path, mtime and size.
    """

    def file_response(
        self,
        full_path: str | PathLike[str],
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        request_headers = Headers(scope=scope)
        response = FileResponse(full_path, status_code=status_code, stat_result=stat_result)
        path = Path(full_path)
        directory = Path(self.directory) if self.directory is not None else None
        cache_control = _cache_control_for(path, directory) if directory is not None else "no-cache"
        response.headers["cache-control"] = cache_control
        compressible = path.suffix.lower() in _COMPRESSIBLE_SUFFIXES
        if compressible:
            response.headers["vary"] = "Accept-Encoding"
        method = str(scope.get("method", "GET")).upper()
        if (
            compressible
            and method in ("GET", "HEAD")
            and "range" not in request_headers
            and stat_result.st_size >= _GZIP_MIN_BYTES
            and _accepts_gzip(request_headers.get("accept-encoding"))
        ):
            compressed = _gzip_bytes(path, stat_result)
            if len(compressed) < stat_result.st_size:
                headers = {
                    "content-type": response.headers["content-type"],
                    "content-encoding": "gzip",
                    "vary": "Accept-Encoding",
                    "etag": _gzip_etag(response.headers["etag"]),
                    "last-modified": response.headers["last-modified"],
                    "cache-control": cache_control,
                    "content-length": str(len(compressed)),
                }
                gzip_response = (
                    Response(status_code=status_code, headers=headers)
                    if method == "HEAD"
                    else Response(content=compressed, status_code=status_code, headers=headers)
                )
                if self.is_not_modified(gzip_response.headers, request_headers):
                    return NotModifiedResponse(gzip_response.headers)
                return gzip_response
        if self.is_not_modified(response.headers, request_headers):
            return NotModifiedResponse(response.headers)
        return response


def _mount_workbench(app: FastAPI, static_dir: Path | None) -> None:
    """Serve the built web app, so that the browser and the API share an origin.

    Mounted at the root, after the API's own routes, so a request for
    ``/task`` reaches the API and a request for ``/`` reaches the workbench.
    The mount is skipped when there is no build to serve, which is the case
    while the workbench is being developed.
    """
    if static_dir is None or not static_dir.is_dir():
        return
    app.mount("/", _CompressedStaticFiles(directory=static_dir, html=True), name="workbench")


__all__ = [
    "API_TITLE",
    "API_VERSION",
    "LAYER_REFUSAL_STATUS",
    "BindRefusedError",
    "contract_app",
    "create_app",
    "refusal_response",
    "serve",
]

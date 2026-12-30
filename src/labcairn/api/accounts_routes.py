"""The account routes: sign-up, sign-in, recovery, the account screen.

The route layer is thin on purpose, exactly like :mod:`labcairn.api.routes`:
it parses a body, calls one method of :class:`AccountsService`, and renders
the result. The rules are in the service, where a test can call them without
an HTTP client and where the CLI could reach them later.

**Two tokens, two headers.** The *service* token stays where it was -- the
``Authorization`` header, checked by the guard on every mutating request.
The *person's* session is a separate secret with a separate lifetime, and it
travels in ``X-Labcairn-Session``. Keeping them apart means the local
service's start-up token cannot be mistaken for a signed-in account, and
signing out cannot stop the page from talking to the service at all.

**Every mutating route here authenticates or is explicitly public.** The
public ones are the four no account can be signed in for: asking for a code,
signing up with it, signing in, and resetting a forgotten password. In
local-first mode each of them sits behind the service token the guard
requires of every POST; in hosted mode the guard exempts these public
mutations from the service token because ``GET /session`` now requires the
account session, so a signed-out browser cannot fetch the service token
before signing in. The origin and fetch-metadata guards still apply.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from labcairn.accounts.mail import Mailer
from labcairn.accounts.service import (
    ABSOLUTE_DAYS,
    ACCOUNT_SESSION_COOKIE,
    ACCOUNT_SESSION_HEADER,
    AccountsService,
    AccountView,
    ChallengeView,
    CurrentAccount,
    InviteView,
    SessionIssued,
)
from labcairn.api.request_context import account_context as _context
from labcairn.application.context import ApplicationContext

router = APIRouter(tags=["accounts"])


# --------------------------------------------------------------------------- #
# the service per request
# --------------------------------------------------------------------------- #


def _service(request: Request, context: ApplicationContext) -> AccountsService:
    """Build the service over the request's own session.

    The mailer and clock live on the app's state so a test can inject a
    capturing mailer and a frozen clock without reaching into this module.
    """
    mailer = cast(Mailer, getattr(request.app.state, "accounts_mailer", None))
    clock = cast(
        Callable[[], datetime] | None,
        getattr(request.app.state, "accounts_clock", None),
    )
    if clock is None:
        return AccountsService(context.store.session, mailer)
    return AccountsService(context.store.session, mailer, clock=clock)


class _Context:
    """A dependency that also carries the service built over its session."""

    def __init__(self, context: ApplicationContext, service: AccountsService) -> None:
        self.context = context
        self.service = service


def _wired(
    request: Request,
    context: Annotated[ApplicationContext, Depends(_context)],
) -> Iterator[_Context]:
    yield _Context(context=context, service=_service(request, context))


def _current(
    request: Request,
    wired: Annotated[_Context, Depends(_wired)],
) -> CurrentAccount:
    """The signed-in account, or the reason the request is refused.

    AccountRefusedError is answered by the application's handler with the same
    ``{reason, detail}`` shape as every other refusal, so a client reads one
    vocabulary.
    """
    token = request.headers.get(ACCOUNT_SESSION_HEADER) or request.cookies.get(
        ACCOUNT_SESSION_COOKIE
    )
    return wired.service.authenticate(token)


def optional_account(
    request: Request,
    wired: Annotated[_Context, Depends(_wired)],
) -> CurrentAccount | None:
    """The signed-in account if one was presented, and ``None`` if none was.

    **A session that is presented is a session that must be good.** A
    request carrying no session is the local workspace's own -- no account
    is signed in and nothing is asked of one. A request carrying a session
    that is expired, revoked or invented is refused exactly as
    :func:`_current` refuses it: silently treating a bad session as no
    session would turn a signed-out person's request into an anonymous one
    and answer it.
    """
    token = request.headers.get(ACCOUNT_SESSION_HEADER) or request.cookies.get(
        ACCOUNT_SESSION_COOKIE
    )
    if not token:
        return None
    return wired.service.authenticate(token)


#: The dependency a router outside this module uses for a route that acts
#: for a signed-in person. Named publicly so another router does not reach
#: for a private one.
signed_in = _current


def _issued(
    request: Request,
    response: Response,
    issued: SessionIssued,
) -> SessionIssuedResponse:
    """The body, and the cookie, for a new session.

    A browser gets the session in an ``HttpOnly`` cookie and **no token in
    the body**, so no script on the page can read it. A caller with no
    ``Origin`` header -- a test, a CLI -- is not a browser and gets the token
    in the body; that is how the witnesses drive the routes, and the token
    is the same secret either way.
    """
    browser = request.headers.get("origin") is not None
    if browser:
        from labcairn.networking import NetworkingConfiguration

        max_age = ABSOLUTE_DAYS * 24 * 60 * 60 if issued.account.session.stay_signed_in else None
        configuration = cast(
            NetworkingConfiguration, getattr(request.app.state, "networking", None)
        )
        response.set_cookie(
            key=ACCOUNT_SESSION_COOKIE,
            value=issued.token,
            max_age=max_age,
            httponly=True,
            samesite="strict",
            secure=configuration is not None and configuration.hosted,
            path="/",
        )
    return SessionIssuedResponse(
        token=None if browser else issued.token,
        account=_account(issued.account),
    )


# --------------------------------------------------------------------------- #
# bodies and views
# --------------------------------------------------------------------------- #


class PolicyResponse(BaseModel):
    password_min_length: int
    password_max_length: int
    code_length: int
    code_lifetime_minutes: int
    resend_cooldown_seconds: int
    max_code_attempts: int
    idle_timeout_minutes: int
    absolute_lifetime_days: int


class VerificationBody(BaseModel):
    destination: str = Field(min_length=1, max_length=254)
    purpose: Literal["signup", "recovery"]


class ChallengeResponse(BaseModel):
    challenge_id: str
    destination: str
    purpose: str
    expires_in_minutes: int
    resend_after_seconds: int
    code_length: int


class SignUpBody(BaseModel):
    challenge_id: str
    code: str
    display_name: str
    password: str
    organization_name: str | None = None
    invite_code: str | None = None
    stay_signed_in: bool = False


class SignInBody(BaseModel):
    destination: str
    password: str
    stay_signed_in: bool = False


class RecoveryBody(BaseModel):
    challenge_id: str
    code: str
    new_password: str


class DisplayNameBody(BaseModel):
    display_name: str


class PasswordChangeBody(BaseModel):
    current_password: str
    new_password: str


class InviteBody(BaseModel):
    role: Literal["owner", "member"] = "member"
    expires_in_hours: int = 24 * 7


class JoinBody(BaseModel):
    invite_code: str


class SessionResponse(BaseModel):
    session_id: str
    stay_signed_in: bool
    created_at: datetime
    idle_expires_at: datetime
    absolute_expires_at: datetime


class OrganizationResponse(BaseModel):
    organization_id: str
    display_name: str
    role: str


class AccountResponse(BaseModel):
    account_id: str
    display_name: str
    destination: str
    created_at: datetime
    password_changed_at: datetime
    organization: OrganizationResponse
    session: SessionResponse


class SessionIssuedResponse(BaseModel):
    token: str | None
    account: AccountResponse


class InviteResponse(BaseModel):
    code: str
    role: str
    organization_id: str
    organization_display_name: str
    expires_at: datetime
    revoked: bool


class OkResponse(BaseModel):
    ok: bool = True


def _challenge(view: ChallengeView) -> ChallengeResponse:
    return ChallengeResponse(
        challenge_id=view.challenge_id,
        destination=view.destination,
        purpose=view.purpose,
        expires_in_minutes=view.expires_in_minutes,
        resend_after_seconds=view.resend_after_seconds,
        code_length=view.code_length,
    )


def _account(view: AccountView) -> AccountResponse:
    return AccountResponse(
        account_id=view.account_id,
        display_name=view.display_name,
        destination=view.destination_masked,
        created_at=view.created_at,
        password_changed_at=view.password_changed_at,
        organization=OrganizationResponse(
            organization_id=view.organization.organization_id,
            display_name=view.organization.display_name,
            role=view.organization.role,
        ),
        session=SessionResponse(
            session_id=view.session.session_id,
            stay_signed_in=view.session.stay_signed_in,
            created_at=view.session.created_at,
            idle_expires_at=view.session.idle_expires_at,
            absolute_expires_at=view.session.absolute_expires_at,
        ),
    )


def _invite(view: InviteView) -> InviteResponse:
    return InviteResponse(
        code=view.code,
        role=view.role,
        organization_id=view.organization_id,
        organization_display_name=view.organization_display_name,
        expires_at=view.expires_at,
        revoked=view.revoked,
    )


# --------------------------------------------------------------------------- #
# the routes
# --------------------------------------------------------------------------- #


@router.get("/accounts/policy", response_model=PolicyResponse, tags=["accounts"])
def get_policy(wired: Annotated[_Context, Depends(_wired)]) -> PolicyResponse:
    """The numbers the interface reads instead of holding its own."""
    return PolicyResponse(**wired.service.policy())


@router.post(
    "/accounts/verifications",
    response_model=ChallengeResponse,
    status_code=201,
    tags=["accounts"],
)
def request_verification(
    body: VerificationBody,
    wired: Annotated[_Context, Depends(_wired)],
) -> ChallengeResponse:
    """Ask for a code. The answer does not say whether an account exists."""
    return _challenge(wired.service.request_code(body.destination, body.purpose))


@router.post(
    "/accounts/verifications/{challenge_id}/resend",
    response_model=ChallengeResponse,
    tags=["accounts"],
)
def resend_verification(
    challenge_id: str,
    wired: Annotated[_Context, Depends(_wired)],
) -> ChallengeResponse:
    return _challenge(wired.service.resend_code(challenge_id))


@router.post(
    "/accounts/signup",
    response_model=SessionIssuedResponse,
    status_code=201,
    tags=["accounts"],
)
def sign_up(
    body: SignUpBody,
    request: Request,
    response: Response,
    wired: Annotated[_Context, Depends(_wired)],
) -> SessionIssuedResponse:
    """Create an account and an organization, or join the invited one."""
    issued = wired.service.sign_up(
        challenge_id=body.challenge_id,
        code=body.code,
        display_name=body.display_name,
        password=body.password,
        organization_name=body.organization_name,
        invite_code=body.invite_code,
        stay_signed_in=body.stay_signed_in,
    )
    return _issued(request, response, issued)


@router.post("/accounts/signin", response_model=SessionIssuedResponse, tags=["accounts"])
def sign_in(
    body: SignInBody,
    request: Request,
    response: Response,
    wired: Annotated[_Context, Depends(_wired)],
) -> SessionIssuedResponse:
    issued = wired.service.sign_in(
        body.destination,
        body.password,
        stay_signed_in=body.stay_signed_in,
    )
    return _issued(request, response, issued)


@router.post("/accounts/recover", response_model=OkResponse, tags=["accounts"])
def recover(
    body: RecoveryBody,
    wired: Annotated[_Context, Depends(_wired)],
) -> OkResponse:
    """Reset a forgotten password with a code. No session is issued."""
    wired.service.reset_password(
        challenge_id=body.challenge_id,
        code=body.code,
        new_password=body.new_password,
    )
    return OkResponse()


@router.get("/accounts/invites/{code}", response_model=InviteResponse, tags=["accounts"])
def preview_invite(
    code: str,
    wired: Annotated[_Context, Depends(_wired)],
) -> InviteResponse:
    """What a join link shows before the reader types anything."""
    return _invite(wired.service.preview_invite(code))


@router.get("/accounts/me", response_model=AccountResponse, tags=["accounts"])
def get_me(
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> AccountResponse:
    return _account(wired.service.me(current))


@router.patch("/accounts/me", response_model=AccountResponse, tags=["accounts"])
def patch_me(
    body: DisplayNameBody,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> AccountResponse:
    return _account(wired.service.update_display_name(current, body.display_name))


@router.post("/accounts/me/password", response_model=OkResponse, tags=["accounts"])
def change_password(
    body: PasswordChangeBody,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> OkResponse:
    wired.service.change_password(
        current,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return OkResponse()


@router.post("/accounts/me/session/extend", response_model=SessionResponse, tags=["accounts"])
def extend_session(
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> SessionResponse:
    view = wired.service.extend_session(current)
    return SessionResponse(
        session_id=view.session_id,
        stay_signed_in=view.stay_signed_in,
        created_at=view.created_at,
        idle_expires_at=view.idle_expires_at,
        absolute_expires_at=view.absolute_expires_at,
    )


@router.post("/accounts/signout", response_model=OkResponse, tags=["accounts"])
def sign_out(
    response: Response,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> OkResponse:
    wired.service.sign_out(current)
    response.delete_cookie(ACCOUNT_SESSION_COOKIE, path="/")
    return OkResponse()


@router.post("/accounts/me/join", response_model=AccountResponse, tags=["accounts"])
def join_organization(
    body: JoinBody,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> AccountResponse:
    """Redeem an invite as a signed-in account; today it is refused."""
    return _account(wired.service.join_organization(current, body.invite_code))


@router.get("/organizations/invites", response_model=list[InviteResponse], tags=["accounts"])
def list_invites(
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> list[InviteResponse]:
    return [_invite(view) for view in wired.service.list_invites(current)]


@router.post(
    "/organizations/invites",
    response_model=InviteResponse,
    status_code=201,
    tags=["accounts"],
)
def create_invite(
    body: InviteBody,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> InviteResponse:
    return _invite(
        wired.service.create_invite(
            current,
            role=body.role,
            expires_in_hours=body.expires_in_hours,
        )
    )


@router.delete("/organizations/invites/{code}", response_model=OkResponse, tags=["accounts"])
def revoke_invite(
    code: str,
    current: Annotated[CurrentAccount, Depends(_current)],
    wired: Annotated[_Context, Depends(_wired)],
) -> OkResponse:
    wired.service.revoke_invite(current, code)
    return OkResponse()

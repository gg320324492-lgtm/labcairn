"""The account rules' refusal type, kept light for the service's handlers."""

from __future__ import annotations

__all__ = ["AccountRefusedError"]


class AccountRefusedError(Exception):
    """A rule refused a request, with a reason code a client can render.

    ``status`` is the HTTP status the route will answer with. The reason is
    the stable thing: the sentence beside it may change, and a test asserts
    on the reason.
    """

    def __init__(self, reason: str, detail: str, *, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status

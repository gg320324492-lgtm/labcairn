"""The CLI's model for the service ``serve`` is about to run.

Kept apart from :mod:`labcairn.cli.models` so ``serve`` does not import the
whole CLI model catalogue — and the skill-library models behind it — before
the service can answer its first request.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ServiceStarting(BaseModel):
    """The service ``serve`` is about to run.

    **The token is not here.** The service mints one at start-up and writes
    it to the workspace; this names the *path* it was written to, which is
    what a client needs in order to read it, and never the value. A secret
    in a machine-readable form is a secret in whatever the form was pasted
    into, which is the same reason ``doctor`` withholds the token unless the
    operator asks for it.

    ``origins`` is the allow-list the service will answer to, so the
    decision about the development web server is visible in the command's own
    output rather than only in a reading of its source. It is the service's
    own list, read from the service, and not a list the command composed
    twice.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    host: str
    port: int
    origin: str
    origins: tuple[str, ...]
    task_id: str
    token_path: str
    static_dir: str | None = None
    hosted: bool = False
    domain: str | None = None
    tls_mode: str | None = None
    hosted_root: str | None = None


__all__ = ["ServiceStarting"]

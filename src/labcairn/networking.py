"""Environment-driven hosted networking, validated before the service starts.

TLS terminates at the owner's reverse proxy. This package never reads a
certificate or a private key: it validates the public origin and the proxy's
HTTP contract and leaves certificate deployment to the owner.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

_HOSTED_ROOT_ENV = "LABCAIRN_HOSTED_ROOT"
_DOMAIN_ENV = "LABCAIRN_DOMAIN"
_TLS_MODE_ENV = "LABCAIRN_TLS_MODE"
_ALLOWED_ORIGINS_ENV = "LABCAIRN_ALLOWED_ORIGINS"
_TLS_MODE = "proxy"
_DOMAIN_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


class NetworkingRefusedError(RuntimeError):
    """A hosted networking configuration is invalid or incomplete."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True, slots=True)
class NetworkingConfiguration:
    """The validated public-facing configuration of one deployment."""

    hosted: bool
    hosted_root: Path | None
    domain: str | None
    tls_mode: str | None
    allowed_origins: tuple[str, ...]

    @property
    def public_origin(self) -> str | None:
        return f"https://{self.domain}" if self.domain is not None else None

    @classmethod
    def from_environment(cls, environ: dict[str, str] | None = None) -> NetworkingConfiguration:
        """Read and validate the four hosted variables as one configuration.

        No variables means local-first mode. A partial hosted configuration is
        refused rather than silently downgraded, because a deployment that
        intended TLS and an origin allow-list must not start without them.
        """
        values = os.environ if environ is None else environ
        names = (_HOSTED_ROOT_ENV, _DOMAIN_ENV, _TLS_MODE_ENV, _ALLOWED_ORIGINS_ENV)
        present = {name: values.get(name, "").strip() for name in names}
        if not any(name in values for name in names):
            return cls(False, None, None, None, ())

        root_text = present[_HOSTED_ROOT_ENV]
        domain = present[_DOMAIN_ENV].lower().rstrip(".")
        tls_mode = present[_TLS_MODE_ENV]
        origins_text = present[_ALLOWED_ORIGINS_ENV]
        if not root_text:
            raise NetworkingRefusedError(
                "hosted_root_required",
                f"{_HOSTED_ROOT_ENV} is required when hosted networking is configured",
            )
        if not domain:
            raise NetworkingRefusedError(
                "hosted_domain_required",
                f"{_DOMAIN_ENV} is required when hosted networking is configured",
            )
        _validate_domain(domain)
        if not tls_mode:
            raise NetworkingRefusedError(
                "hosted_tls_mode_required",
                f"{_TLS_MODE_ENV} must be {_TLS_MODE!r} when hosted networking is configured",
            )
        if tls_mode != _TLS_MODE:
            raise NetworkingRefusedError(
                "hosted_tls_mode_invalid",
                f"{_TLS_MODE_ENV} must be {_TLS_MODE!r}; this service does not terminate TLS",
            )
        if not origins_text:
            raise NetworkingRefusedError(
                "hosted_allowed_origins_required",
                f"{_ALLOWED_ORIGINS_ENV} must name the public origin when hosted "
                "networking is configured",
            )
        origins = tuple(part.strip() for part in origins_text.split(",") if part.strip())
        if len(origins) != len(set(origins)):
            raise NetworkingRefusedError(
                "hosted_allowed_origins_duplicate", f"{_ALLOWED_ORIGINS_ENV} repeats an origin"
            )
        for origin in origins:
            _validate_origin(origin, domain)
        public_origin = f"https://{domain}"
        if public_origin not in origins:
            raise NetworkingRefusedError(
                "hosted_public_origin_required",
                f"{_ALLOWED_ORIGINS_ENV} must include {public_origin!r}",
            )
        try:
            root = Path(root_text).expanduser().resolve()
        except OSError as error:
            raise NetworkingRefusedError(
                "hosted_root_invalid", f"{_HOSTED_ROOT_ENV} could not be resolved: {error}"
            ) from error
        return cls(True, root, domain, tls_mode, origins)


def _validate_domain(domain: str) -> None:
    if len(domain) > 253 or "." not in domain:
        raise NetworkingRefusedError(
            "hosted_domain_invalid", f"{_DOMAIN_ENV} must be a DNS name without a scheme or path"
        )
    for label in domain.split("."):
        if not _DOMAIN_LABEL.fullmatch(label):
            raise NetworkingRefusedError(
                "hosted_domain_invalid",
                f"{_DOMAIN_ENV} must be a DNS name without a scheme or path",
            )


def _validate_origin(origin: str, domain: str) -> None:
    try:
        parsed = urlsplit(origin)
        port = parsed.port
    except ValueError as error:
        raise NetworkingRefusedError(
            "hosted_allowed_origin_invalid", f"allowed origin {origin!r} is not a valid origin"
        ) from error
    hostname = (parsed.hostname or "").lower().rstrip(".")
    valid = (
        parsed.scheme == "https"
        and parsed.username is None
        and parsed.password is None
        and parsed.path == ""
        and not parsed.query
        and not parsed.fragment
        and (port is None or port == 443)
        and (hostname == domain or hostname.endswith(f".{domain}"))
    )
    if not valid:
        raise NetworkingRefusedError(
            "hosted_allowed_origin_invalid",
            f"allowed origin {origin!r} must be an HTTPS origin on {domain} or its "
            "subdomains, without a path",
        )


__all__ = [
    "NetworkingConfiguration",
    "NetworkingRefusedError",
]

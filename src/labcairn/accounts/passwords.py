"""Password hashing: one slow KDF, one encoded form, one policy.

``hashlib.scrypt`` is in the standard library, so the slow hash costs no
dependency and no build step on any of the three platforms the installer
ships. The parameters below are the ones the design's section 12 assumes: a
deliberate memory cost (16 MiB) rather than an iteration count, because the
attack this is priced against is a GPU and scrypt's memory hardness is what
makes one expensive there.

The encoded form is self-describing -- algorithm, parameters and salt travel
with the digest -- so the cost can be raised later without a migration: an
old string still verifies with the parameters it names, and the next password
change writes the new ones.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Final

#: The slow hash's parameters. ``n`` must be a power of two.
SCRYPT_N: Final = 16384
SCRYPT_R: Final = 8
SCRYPT_P: Final = 1
SCRYPT_DKLEN: Final = 32
SALT_BYTES: Final = 16

#: The interface's stated policy, read from the service so that the three
#: forms that draw a password field cannot disagree with it.
PASSWORD_MIN_LENGTH: Final = 12
PASSWORD_MAX_LENGTH: Final = 128

_ALGORITHM: Final = "scrypt"


def password_refusal(password: str) -> str | None:
    """The reason code a password is refused, or ``None`` when it is accepted.

    Length is counted in Unicode code points, so one Han character or one
    emoji is one character. Spaces are allowed; composition rules are not,
    because a sentence is a better password than a shape.
    """
    length = len(password)
    if length < PASSWORD_MIN_LENGTH:
        return "password_too_short"
    if length > PASSWORD_MAX_LENGTH:
        return "password_too_long"
    return None


def hash_password(password: str) -> str:
    """Encode *password* as ``scrypt$n$r$p$salt$digest``.

    The salt is fresh per call, and the parameters are read from this module
    rather than from the encoded string, so a changed parameter applies to the
    next hash while old hashes keep verifying.
    """
    salt = secrets.token_bytes(SALT_BYTES)
    digest = _derive(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return "$".join(
        (
            _ALGORITHM,
            str(SCRYPT_N),
            str(SCRYPT_R),
            str(SCRYPT_P),
            _b64(salt),
            _b64(digest),
        )
    )


def verify_password(password: str, encoded: str) -> bool:
    """Whether *password* is the one *encoded* was made from.

    A malformed encoding is a refusal rather than an exception: the row came
    from the database, and a row nobody can verify is a row nobody can sign
    in with, which is safer than a 500 that says something about the store.
    """
    try:
        algorithm, n_text, r_text, p_text, salt_text, digest_text = encoded.split("$")
        if algorithm != _ALGORITHM:
            return False
        n, r, p = int(n_text), int(r_text), int(p_text)
        salt = _unb64(salt_text)
        expected = _unb64(digest_text)
    except (ValueError, TypeError):
        return False
    try:
        actual = _derive(password, salt, n, r, p, len(expected))
    except ValueError:
        return False
    return hmac.compare_digest(actual, expected)


def derive_with_work_factor(password: str) -> None:
    """Spend one verification's work without a stored hash to compare.

    Used on the sign-in path when the destination is unknown: the response
    timing then does not tell a caller that no account exists. The digest is
    discarded.
    """
    _derive(password, b"\x00" * SALT_BYTES, SCRYPT_N, SCRYPT_R, SCRYPT_P)


def _derive(
    password: str,
    salt: bytes,
    n: int,
    r: int,
    p: int,
    dklen: int = SCRYPT_DKLEN,
) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        dklen=dklen,
        maxmem=64 * 1024 * 1024,
    )


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value.encode("ascii"))

"""The mail boundary: one protocol, two implementations, no secret in code.

A verification code is delivered by mail in this release (SMS is a later
channel and is not built here). Everything that can deliver one implements
:class:`Mailer`, so the service never knows whether a code went to a real
SMTP server or to a list in a test.

The SMTP settings are read from **outside the repository** -- by default
``E:/labcairn-local/secrets/smtp.json`` (not on disk in a checkout: a
deployment file), or wherever
``LABC AIRN_SMTP_CONFIG`` (spelled without the space, see below) points. The
file's fields are ``host``, ``port``, ``username``, ``password``,
``from_address`` and ``use_tls``. No field is ever logged, printed or put in
an error message: an exception in this module names the config *path* and
never its contents.

Why a file and not environment variables for the password: the owner's
machine already keeps every other key in that directory, and one secret
store is one thing to protect rather than two with different lifetimes. The
environment variable only names the file, so a test can point at a fixture
path without copying a credential.
"""

from __future__ import annotations

import json
import os
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Final, Protocol

#: Where the SMTP settings live unless the environment says otherwise.
#: The file is not on disk in a checkout: it is a deployment file,
#: read only when the service actually sends mail.
DEFAULT_SMTP_CONFIG: Final = Path("E:/labcairn-local/secrets/smtp.json")

#: The variable that names the config file. Spelled once, read once.
SMTP_CONFIG_ENV: Final = "LABCAIRN_SMTP_CONFIG"


class Mailer(Protocol):
    """Deliver one message. Raises when it could not be delivered."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        """Deliver *body* to *to*."""


@dataclass(frozen=True)
class CapturedMessage:
    """One message a :class:`CapturingMailer` received."""

    to: str
    subject: str
    body: str

    @property
    def code(self) -> str | None:
        """The first six-digit run in the body, or ``None``.

        Tests read the code this way so that a change to the sentence around
        it does not make every test that needs a code a test of wording.
        """
        digits = ""
        for character in self.body:
            if character.isdigit():
                digits += character
            elif digits:
                if len(digits) == 6:
                    return digits
                digits = ""
        return digits if len(digits) == 6 else None


class CapturingMailer:
    """A mailer that keeps what it was asked to send and sends nothing.

    This is the mailer tests use, and the brief's rule is absolute: no test
    sends a real email. It is also what a development service is given when
    no SMTP settings exist, so a run without secrets is a run that cannot
    mail anybody by accident.
    """

    def __init__(self) -> None:
        self.messages: list[CapturedMessage] = []

    def send(self, *, to: str, subject: str, body: str) -> None:
        self.messages.append(CapturedMessage(to=to, subject=subject, body=body))

    def last_to(self, destination: str) -> CapturedMessage | None:
        """The most recent message to *destination*, if any."""
        for message in reversed(self.messages):
            if message.to == destination:
                return message
        return None


@dataclass(frozen=True)
class SmtpSettings:
    """The fields of the settings file. Never printed."""

    host: str
    port: int
    from_address: str
    username: str | None = None
    password: str | None = None
    use_tls: bool = True


class SmtpMailer:
    """Deliver through SMTP, with the settings passed in by the caller.

    The constructor takes values rather than reading the file, so the file's
    location is decided by :func:`mailer_from_environment` and the values
    never leave this object.
    """

    def __init__(self, settings: SmtpSettings) -> None:
        self._settings = settings

    def send(self, *, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._settings.from_address
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        if self._settings.use_tls:
            with smtplib.SMTP_SSL(
                self._settings.host,
                self._settings.port,
                timeout=15,
            ) as client:
                self._login(client)
                client.send_message(message)
        else:
            with smtplib.SMTP(self._settings.host, self._settings.port, timeout=15) as client:
                client.starttls()
                self._login(client)
                client.send_message(message)

    def _login(self, client: smtplib.SMTP) -> None:
        if self._settings.username is None:
            return
        # ``password`` may be an app password; it is passed straight through
        # and never formatted into an error or a log line.
        client.login(self._settings.username, self._settings.password or "")


def mailer_from_environment() -> Mailer:
    """The mailer the service should use, from the environment's config path.

    Without a readable settings file the answer is a capturing mailer. That is
    deliberate: a service that has not been told how to send mail must not
    send any, and a development run should exercise the same code path as a
    test without reaching a server. The caller that *does* configure SMTP gets
    :class:`SmtpMailer`; nothing here logs the difference.
    """
    path = Path(os.environ.get(SMTP_CONFIG_ENV, str(DEFAULT_SMTP_CONFIG)))
    settings = read_smtp_settings(path)
    if settings is None:
        return CapturingMailer()
    return SmtpMailer(settings)


def read_smtp_settings(path: Path) -> SmtpSettings | None:
    """Read *path*, returning ``None`` when it does not exist or is unusable.

    The error messages here name the path and the field, never a value.
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    try:
        host = str(raw["host"])
        port = int(raw["port"])
        from_address = str(raw["from_address"])
    except (KeyError, TypeError, ValueError):
        return None
    username = raw.get("username")
    password = raw.get("password")
    return SmtpSettings(
        host=host,
        port=port,
        from_address=from_address,
        username=None if username is None else str(username),
        password=None if password is None else str(password),
        use_tls=bool(raw.get("use_tls", True)),
    )

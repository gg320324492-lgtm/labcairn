"""The launch path: the command that starts the local service.

What is asserted here, and why each assertion is written the way it is
-----------------------------------------------------------------------

**The service is really bound.** A command that prints an address is not a
service. One test starts the command as a process, asks the service itself
over a socket where it is, and stops it; the port is one the operating
system chose as free, so the test neither depends on 8000 being free nor
leaves a port bound.

**A refusal is a refusal, and it starts nothing.** A bind address that is
not loopback, a workspace with no current task, a directory that is not a
workspace: each ends with the exit code a script branches on, and none of
them leaves a service running or a token written.

**A parameter that is accepted must change what happened.** The port, the
host, the origins and the workbench are each exercised with a value that is
not the default, and the consequence is asserted against the service's own
answer rather than against the command's claim about itself. The port is
checked at the two points where it is used — the socket the command opens
and the service it starts — because a port that was accepted and thrown
away would be a parameter that lies.

**The token is never printed.** The service mints one at start-up and writes
it to the workspace; the command reports where and not what, and the test
compares the file, the service's own answer and the command's output with
each other.

**Nothing is bound in a test that does not need it.** Most of these run the
command in this process with the socket-opening stopped, so the wiring can
be looked at without a port being taken and given back.
"""

from __future__ import annotations

import http.client
import inspect
import json
import os
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import pytest
from cli_workspace_templates import (
    copy_workspace,
    task_template,
)
from cli_workspace_templates import (
    task_id as _task_id_fixture,
)
from cli_workspace_templates import (
    workspace as _workspace_fixture,
)
from fastapi import FastAPI
from test_cli_support import (
    _console_script,
    run_cli,
)
from typer.testing import CliRunner

from labcairn.cli.commands import EXIT_REFUSED, app
from labcairn.cli.workspace import locate, read_config

pytestmark = pytest.mark.integration

#: The workspace fixtures come from ``cli_workspace_templates``: the CLI runs
#: ``init`` once for the run and each test is handed a copy. The rig's own
#: ``run_cli`` is used — it is the same runner, with the same environment —
#: and the port and service fixtures below are this file's own, because they
#: are about the service and not about the workspace.
task_id = _task_id_fixture
workspace = _workspace_fixture

#: The origin the service answers to when it binds the default port.
DEFAULT_ORIGIN = "http://127.0.0.1:8000"

#: The origin the workbench's development server is served from.
DEVELOPMENT_ORIGIN = "http://127.0.0.1:5173"

#: An origin that is not the service's own. A page on another site sends
#: exactly this.
FOREIGN_ORIGIN = "https://evil.example"


# --------------------------------------------------------------------------- #
# a port the operating system says is free
# --------------------------------------------------------------------------- #


@pytest.fixture
def port() -> int:
    """A port the operating system says is free.

    **Never the default port.** 8000 is the port the workbench's proxy
    points at, so it is the port a developer will have something on, and a
    test that failed because the machine's 8000 was busy would be a test
    that fails at random.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


# --------------------------------------------------------------------------- #
# the command, without the socket
# --------------------------------------------------------------------------- #


@pytest.fixture
def served(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """The address the service was started on, with the socket left unopened.

    The command does everything — the workspace, the task, the origins, the
    token — before the socket is opened, and this stops it there so that
    the wiring can be looked at without a port being taken and given back.
    """
    started: list[tuple[str, int]] = []

    def _record(app: FastAPI, *, host: str, port: int) -> None:
        del app
        started.append((host, port))

    monkeypatch.setattr("labcairn.cli.commands.run_service", _record)
    return started


@pytest.fixture
def binds(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """The addresses the command binds, as it binds them."""
    recorded: list[Any] = []

    class _RecordingSocket(socket.socket):
        def bind(self, address: Any, /) -> None:
            recorded.append(address)
            super().bind(address)

    monkeypatch.setattr(socket, "socket", _RecordingSocket)
    return recorded


def _invoke(*args: str) -> Any:
    """The command, run in this process.

    The runner is used rather than the console script because the point of
    these tests is the wiring *inside* the command, and the socket-opening
    is stopped by the ``served`` fixture.
    """
    return CliRunner().invoke(app, list(args))


def _serve_command() -> Any:
    """The command's own function, as the CLI registered it."""
    for info in app.registered_commands:
        callback = info.callback
        if callback is not None and callback.__name__ == "serve":
            return callback
    raise AssertionError("the CLI has no serve command")


# --------------------------------------------------------------------------- #
# the refusals
# --------------------------------------------------------------------------- #


def test_the_command_refuses_a_bind_address_that_is_not_loopback(
    workspace: Path, task_id: str
) -> None:
    """A service that would be reachable from the network does not start.

    The refusal is the service's own words, it is a refusal rather than a
    crash, and **nothing was written**: a service that refused to start
    has no session, so no token was minted and no file was made.
    """
    result = run_cli("--workspace", str(workspace), "serve", "--host", "0.0.0.0")
    assert result.returncode == EXIT_REFUSED
    assert result.stdout == ""
    assert "loopback" in result.stderr
    assert not (workspace / ".labcairn" / "session-token").exists()


def test_the_refusal_is_machine_readable(workspace: Path, task_id: str) -> None:
    """The refusal has the same two fields every other refusal has.

    The reason is the CLI's own vocabulary — an argument the command will
    not act on — so a script reads one refusal format whichever surface
    produced it.
    """
    result = run_cli("--workspace", str(workspace), "serve", "--host", "0.0.0.0", "--json")
    assert result.returncode == EXIT_REFUSED
    payload = result.json()
    assert payload["reason"] == "invalid_arguments"
    assert "loopback" in payload["message"]


def test_the_command_refuses_a_workspace_with_no_current_task(workspace: Path) -> None:
    """The API is task-scoped, and the service will not guess which task.

    A workspace with no current task is refused with the reason every other
    task-scoped command uses, so a script reads one refusal vocabulary.
    """
    result = run_cli("--workspace", str(workspace), "serve", "--json")
    assert result.returncode == EXIT_REFUSED
    assert result.json()["reason"] == "task_not_selected"


def test_the_command_refuses_a_directory_that_is_not_a_workspace(tmp_path: Path) -> None:
    """A directory that holds no workspace is not a workspace."""
    result = run_cli("--workspace", str(tmp_path), "serve", "--json")
    assert result.returncode == EXIT_REFUSED
    assert result.json()["reason"] == "workspace_not_initialised"


def test_the_command_refuses_a_port_that_is_not_a_port(workspace: Path, task_id: str) -> None:
    """Port zero would let the operating system choose, and the origin would lie.

    The service's own origin is computed from the port it is given, so a
    port that names no port would make the origin name an address nothing
    is listening on.
    """
    result = run_cli("--workspace", str(workspace), "serve", "--port", "0", "--json")
    assert result.returncode == EXIT_REFUSED
    assert result.json()["reason"] == "invalid_arguments"


def test_the_command_refuses_an_origin_that_is_not_an_origin(workspace: Path, task_id: str) -> None:
    """An origin with a path would never match a header the browser sends.

    The browser sends a scheme, a host and a port and nothing else, so an
    origin with a path is an origin that would never be permitted — and
    accepting it would be accepting a parameter that does nothing.
    """
    result = run_cli(
        "--workspace",
        str(workspace),
        "serve",
        "--origin",
        "http://localhost:5173/elsewhere",
        "--json",
    )
    assert result.returncode == EXIT_REFUSED
    assert result.json()["reason"] == "invalid_arguments"


def test_the_command_refuses_a_workbench_that_is_not_there(
    workspace: Path, task_id: str, tmp_path: Path
) -> None:
    """A directory that is not there is refused rather than ignored.

    The service would answer to the same origin with no workbench on it,
    and the developer would be left with a service that serves nothing and
    no reason why.
    """
    result = run_cli(
        "--workspace",
        str(workspace),
        "serve",
        "--static-dir",
        str(tmp_path / "not-built"),
        "--json",
    )
    assert result.returncode == EXIT_REFUSED
    assert result.json()["reason"] == "invalid_arguments"


def test_the_command_refuses_an_address_that_is_already_taken(
    workspace: Path, task_id: str
) -> None:
    """An address that cannot be bound is refused before the service is claimed.

    The command's output would otherwise say that a service was starting on
    an address another process already holds, and a script reading that
    output would believe it.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen(1)
        address = int(taken.getsockname()[1])
        result = run_cli("--workspace", str(workspace), "serve", "--port", str(address), "--json")
    assert result.returncode == EXIT_REFUSED
    payload = result.json()
    assert payload["reason"] == "invalid_arguments"
    assert "could not bind" in payload["message"]


def _port_left_in_time_wait() -> int:
    """A loopback port nothing listens on, with its old side in TIME_WAIT.

    The listener sets ``SO_REUSEADDR`` the way the service's own listener
    does (uvicorn sets it before binding), and the accepted socket inherits
    the option. The accepted connection is closed first, so the server side
    initiates the close and its socket enters TIME_WAIT on the port; the
    listening socket is closed afterwards. On POSIX a plain bind without
    ``SO_REUSEADDR`` is then refused with ``Address already in use`` until
    the TIME_WAIT entry expires, and a bind with the option succeeds, which
    is the state a stopped service leaves its closed upstream connections
    in.
    """
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    address = int(listener.getsockname()[1])
    client = socket.create_connection(("127.0.0.1", address), timeout=5)
    connection, _ = listener.accept()
    connection.close()
    client.settimeout(5)
    assert client.recv(1) == b""
    client.close()
    listener.close()
    return address


def test_the_command_accepts_a_port_a_previous_process_left_in_time_wait(
    workspace: Path,
    task_id: str,
    served: list[tuple[str, int]],
) -> None:
    """A restart right after a stop can bind the port the stopped service used.

    The stopped service's closed connections stay in TIME_WAIT on its port
    for about a minute. The service's own bind sets ``SO_REUSEADDR`` and
    binds such a port; the command's pre-bind probe must ask the same
    question, or a restart under load is refused here while the service
    itself would start. Measured in the 2026-12-22 restart drill: nine
    refusals of ``127.0.0.1:8100`` with ``Address already in use`` for
    63.6 seconds after the stop.
    """
    address = _port_left_in_time_wait()
    result = _invoke("--workspace", str(workspace), "serve", "--port", str(address))
    assert result.exit_code == 0, result.output
    assert served == [("127.0.0.1", address)]


# --------------------------------------------------------------------------- #
# the wiring
# --------------------------------------------------------------------------- #


def test_the_defaults_are_the_ones_the_workbench_expects() -> None:
    """The port defaults to 8000 and the address to 127.0.0.1.

    Read from the command rather than by binding the port: 8000 is a port a
    developer will have something on, and a test that failed because the
    machine's 8000 was busy would be a test that fails at random.
    """
    signature = inspect.signature(_serve_command())
    assert signature.parameters["port"].default == 8000
    assert signature.parameters["host"].default == "127.0.0.1"


def test_the_command_binds_the_address_it_was_given(
    workspace: Path,
    task_id: str,
    port: int,
    served: list[tuple[str, int]],
    binds: list[Any],
) -> None:
    """The port the command is given is the port the service binds.

    Checked at the two points where the address is used: the socket the
    command opens to find out whether it can bind, and the service it
    starts. A port that was accepted and thrown away would be a parameter
    that lies, and this is where that would show.

    The address is **not** the default one: 127.0.0.2 is a loopback
    address like 127.0.0.1 is, and a command that ignored the address it
    was given and always bound the default would be caught here.
    """
    result = _invoke(
        "--workspace", str(workspace), "serve", "--host", "127.0.0.2", "--port", str(port)
    )
    assert result.exit_code == 0, result.output
    assert binds == [("127.0.0.2", port)]
    assert served == [("127.0.0.2", port)]


def test_the_command_binds_nothing_that_is_not_loopback(
    workspace: Path,
    task_id: str,
    port: int,
    served: list[tuple[str, int]],
    binds: list[Any],
) -> None:
    """Every address the command binds is a loopback address.

    The guard the service applies to its own bind address is asked by the
    command before the address is bound, so a service that would be
    reachable from the network never gets as far as a socket.
    """
    result = _invoke(
        "--workspace", str(workspace), "serve", "--host", "0.0.0.0", "--port", str(port)
    )
    assert result.exit_code == EXIT_REFUSED
    assert binds == []
    assert served == []


def test_the_command_reports_the_service_it_started(
    workspace: Path, task_id: str, port: int, served: list[tuple[str, int]]
) -> None:
    """The report names the service, and never the token.

    The origins are in it because the decision about the development server
    is one the operator should be able to see, and the token's *path* is in
    it because that is what a client needs in order to read the token.
    """
    result = _invoke("--workspace", str(workspace), "serve", "--port", str(port), "--json")
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["host"] == "127.0.0.1"
    assert report["port"] == port
    assert report["origin"] == f"http://127.0.0.1:{port}"
    assert report["task_id"] == task_id
    assert DEVELOPMENT_ORIGIN in report["origins"]
    assert report["token_path"].endswith("session-token")
    token = (workspace / ".labcairn" / "session-token").read_text(encoding="utf-8").strip()
    assert token
    assert token not in result.stdout


def test_serve_upgrades_an_old_workspace_store_before_opening_it(
    workspace: Path, task_id: str, port: int, served: list[tuple[str, int]]
) -> None:
    """A store stamped at an older revision is brought to head before the service opens it.

    The desktop shell starts the service against a workspace the user already
    has. A build that carries newer migrations than the store was stamped at
    used to open the store and answer every read with a 500 naming no reason;
    the command now upgrades the store first, and the service it builds sees
    the schema this build expects.
    """
    from alembic import command as alembic_command

    from labcairn.db.migrations import alembic_config, current_revision, head_revision

    database_path = workspace / "labcairn.db"
    alembic_command.downgrade(alembic_config(database_path), "0042")
    assert current_revision(database_path) == "0042"

    result = _invoke("--workspace", str(workspace), "serve", "--port", str(port), "--json")

    assert result.exit_code == 0, result.output
    assert current_revision(database_path) == head_revision()
    assert served == [("127.0.0.1", port)]


def test_serve_refuses_a_store_it_cannot_upgrade_and_says_why(
    workspace: Path, task_id: str, port: int, served: list[tuple[str, int]]
) -> None:
    """A store that cannot be upgraded is refused with the path, the revisions and the fault.

    The refusal is the CLI's own shape, not a traceback: the reader is told
    which database could not be upgraded, from which revision to which, what
    the failure was, and that the workspace's material was not changed.
    """
    from labcairn.db.migrations import head_revision

    database_path = workspace / "labcairn.db"
    for suffix in ("-wal", "-shm"):
        sidecar = database_path.with_name(database_path.name + suffix)
        if sidecar.exists():
            sidecar.unlink()
    database_path.write_bytes(b"this is not a database")

    result = _invoke("--workspace", str(workspace), "serve", "--port", str(port), "--json")

    assert result.exit_code == EXIT_REFUSED
    payload = json.loads(result.stdout)
    assert payload["reason"] == "workspace_migration_failed"
    assert f"{database_path} could not be upgraded" in payload["message"]
    assert f"to {head_revision()}" in payload["message"]
    assert "The workspace's material was not changed." in payload["message"]
    assert served == []


def test_hosted_serve_uses_the_environment_without_a_local_workspace(
    tmp_path: Path,
    port: int,
    served: list[tuple[str, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hosted_root = tmp_path / "hosted"
    monkeypatch.setenv("LABCAIRN_HOSTED_ROOT", str(hosted_root))
    monkeypatch.setenv("LABCAIRN_DOMAIN", "labcairn.example.com")
    monkeypatch.setenv("LABCAIRN_TLS_MODE", "proxy")
    monkeypatch.setenv("LABCAIRN_ALLOWED_ORIGINS", "https://labcairn.example.com")
    result = _invoke(
        "--workspace", str(tmp_path / "no-local-workspace"), "serve", "--port", str(port), "--json"
    )
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["hosted"] is True
    assert report["domain"] == "labcairn.example.com"
    assert report["tls_mode"] == "proxy"
    assert report["hosted_root"] == str(hosted_root)
    assert "https://labcairn.example.com" in report["origins"]
    assert DEVELOPMENT_ORIGIN not in report["origins"]
    assert report["task_id"] == "00000000-0000-7000-8000-000000000000"
    assert served == [("127.0.0.1", port)]


def test_a_partial_hosted_environment_is_refused_before_binding(
    tmp_path: Path,
    port: int,
    served: list[tuple[str, int]],
    binds: list[Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LABCAIRN_HOSTED_ROOT", str(tmp_path / "hosted"))
    result = _invoke("serve", "--port", str(port), "--json")
    assert result.exit_code == EXIT_REFUSED
    assert json.loads(result.stdout)["reason"] == "hosted_domain_required"
    assert binds == []
    assert served == []


def test_the_command_answers_to_the_origin_it_is_given(
    workspace: Path, task_id: str, port: int, served: list[tuple[str, int]]
) -> None:
    """An origin named on the command line is one the service answers to.

    The development server's origins are there whatever was asked for, and
    an origin nobody named is not there at all.
    """
    result = _invoke(
        "--workspace",
        str(workspace),
        "serve",
        "--port",
        str(port),
        "--origin",
        "http://localhost:4173",
        "--json",
    )
    assert result.exit_code == 0, result.output
    origins = json.loads(result.stdout)["origins"]
    assert "http://localhost:4173" in origins
    assert DEVELOPMENT_ORIGIN in origins
    assert FOREIGN_ORIGIN not in origins


def test_the_command_serves_the_workbench_it_is_given(
    workspace: Path, task_id: str, tmp_path: Path
) -> None:
    """The built workbench is served from the service's own origin.

    The browser and the API then share one origin, which is what the
    service's origin check means when it says the workbench's own origin.
    Asked of the running service rather than of the command's report: a
    report that named a workbench the service did not serve would be a
    report that lies.
    """
    build = tmp_path / "dist"
    build.mkdir()
    (build / "index.html").write_text("<!doctype html><title>workbench</title>", encoding="utf-8")
    running = _start(workspace, extra=("--static-dir", str(build)))
    try:
        assert running.report["static_dir"] == str(build.resolve())
        status, body = running.get("/")
    finally:
        running.stop()
    assert status == 200
    assert "workbench" in body


# --------------------------------------------------------------------------- #
# the service, really running
# --------------------------------------------------------------------------- #


@dataclass(slots=True)
class RunningService:
    """A service that is really running, and the way to stop it."""

    host: str
    port: int
    process: subprocess.Popen[str]
    report: dict[str, Any]
    out_lines: list[str]
    err_lines: list[str]
    readers: list[threading.Thread]
    printed: tuple[str, str] | None = None

    def get(self, path: str, headers: Mapping[str, str] | None = None) -> tuple[int, str]:
        """One request to the running service."""
        return _request(self.host, self.port, path, headers)

    def stop(self) -> tuple[str, str]:
        """Stop the service, and return what it printed.

        Idempotent, so a test may stop the service to look at its output
        and the fixture may stop it again on the way out.
        """
        if self.printed is None:
            _stop(self.process)
            for reader in self.readers:
                reader.join(10)
            self.printed = ("".join(self.out_lines), "".join(self.err_lines))
        return self.printed


def _free_port() -> int:
    """A port the operating system says is free."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _request(
    host: str, port: int, path: str, headers: Mapping[str, str] | None = None
) -> tuple[int, str]:
    """One request to the service, and its status and body.

    ``http.client`` rather than ``urllib``, because urllib consults the
    environment's proxy settings and a proxied request to the loopback
    address would not reach the service at all.
    """
    connection = http.client.HTTPConnection(host, port, timeout=10)
    try:
        connection.request("GET", path, headers=dict(headers or {}))
        response = connection.getresponse()
        return response.status, response.read().decode("utf-8")
    finally:
        connection.close()


def _collect(stream: IO[str] | None, lines: list[str]) -> None:
    """Read a stream as it arrives, until it ends."""
    if stream is None:  # pragma: no cover - the pipes are always there
        return
    try:
        for line in stream:
            lines.append(line)
    except (OSError, ValueError):  # pragma: no cover - the pipe was closed
        return


def _stop(process: subprocess.Popen[str]) -> None:
    """Stop the service."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=15)


class _ServiceDidNotStartError(RuntimeError):
    """The command did not become a service."""


def _start(
    workspace: Path, *, host: str = "127.0.0.1", extra: Sequence[str] = ()
) -> RunningService:
    """The service, really running, on a port the operating system had free.

    **The command is run through the interpreter, not through the console
    script's launcher.** On Windows that launcher is a program which runs
    the script in a child process, so stopping the launcher leaves the
    child running — and a service still running after the test that started
    it is a service that holds a port for the rest of the run. The
    interpreter runs the very same script.

    Retried, because the port is chosen by asking the operating system for a
    free one and letting go of it, and something else may take it in
    between. A test that failed because a port was busy would be a test that
    fails at random.
    """
    failures: list[str] = []
    for _ in range(3):
        port = _free_port()
        process = subprocess.Popen(
            [
                sys.executable,
                str(_console_script()),
                "--workspace",
                str(workspace),
                "serve",
                "--host",
                host,
                "--port",
                str(port),
                "--json",
                *extra,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "COLUMNS": "200"},
        )
        out_lines: list[str] = []
        err_lines: list[str] = []
        readers = [
            threading.Thread(target=_collect, args=(process.stdout, out_lines), daemon=True),
            threading.Thread(target=_collect, args=(process.stderr, err_lines), daemon=True),
        ]
        for reader in readers:
            reader.start()
        try:
            _wait_for_the_service(process, host, port)
        except _ServiceDidNotStartError as error:
            failures.append(str(error))
            _stop(process)
            continue
        return RunningService(
            host=host,
            port=port,
            process=process,
            report=_await_report(out_lines),
            out_lines=out_lines,
            err_lines=err_lines,
            readers=readers,
        )
    raise AssertionError("the service did not start: " + "; ".join(failures))


def _await_report(lines: list[str], timeout: float = 15.0) -> dict[str, Any]:
    """The command's own report, out of what it printed.

    The command prints the report before it serves, so the report is in the
    output by the time the service has answered — and it is the first line
    of the output that is a JSON object.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for line in lines:
            stripped = line.strip()
            if not stripped.startswith("{"):
                continue
            report: dict[str, Any] = json.loads(stripped)
            return report
        time.sleep(0.05)
    raise AssertionError(f"the command printed no report: {lines!r}")


def _wait_for_the_service(
    process: subprocess.Popen[str], host: str, port: int, timeout: float = 60.0
) -> None:
    """Wait until the service answers, or the command gives up."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise _ServiceDidNotStartError(f"the command exited with {process.returncode}")
        try:
            status, _ = _request(host, port, "/health")
        except OSError:
            status = 0
        if status == 200:
            return
        time.sleep(0.2)
    raise _ServiceDidNotStartError("the service did not answer /health in time")


@pytest.fixture
def service(workspace: Path, task_id: str) -> Iterator[RunningService]:
    """The service, really running, on a port the machine had free.

    **One service per test, and that is the point.** This is the fixture for
    the tests whose subject is the starting: the service that serves a
    particular workbench, the one bound to a particular address, the one that
    is asked for its output once it has stopped. Sharing a service would make
    those tests assert against a service some earlier test configured.
    """
    running = _start(workspace)
    try:
        yield running
    finally:
        running.stop()


# --------------------------------------------------------------------------- #
# one service for every test that only asks it something
# --------------------------------------------------------------------------- #

#: How many services the module's shared fixture started. One, or the sharing
#: is not happening; the witness at the foot of this file reads it.
_SHARED_STARTS = 0


def shared_starts() -> int:
    """How many services the module's shared fixture started."""
    return _SHARED_STARTS


@pytest.fixture(scope="module")
def shared_workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The module's own workspace, copied once from the task template.

    **Not the function-scoped ``workspace`` fixture.** That one is built per
    test, and a module-scoped fixture may not ask for it — pytest refuses the
    scope mismatch before a line of the body runs. So the copy is made here,
    from the same template the other tests use, at a path of the module's own.
    """
    return copy_workspace(
        task_template(tmp_path_factory), tmp_path_factory.getbasetemp() / "shared-workspace"
    )


@pytest.fixture(scope="module")
def shared_task_id(shared_workspace: Path) -> str:
    """The task the module's workspace holds, read from its configuration."""
    current = read_config(locate(shared_workspace)).current_task
    assert current is not None, "the shared workspace holds no current task"
    return current


@pytest.fixture(scope="module")
def shared_service(shared_workspace: Path, shared_task_id: str) -> Iterator[RunningService]:
    """One service for the whole module, started once and stopped at the end.

    **Why this exists.** A service costs about 2.8 seconds to start on this
    machine — the interpreter, the CLI's imports, the store, the socket — and
    it was being paid once per test. Measured locally on 2026-12-03 over this
    file: nine starts, 30.5 of the file's 56.3 seconds, all of it in setup.
    The tests that use this fixture ask the *same* service different
    questions; none of them is about what happens while it starts.

    **Which tests may not use it.** A test that is about the starting is not
    one of them: the refusals start nothing, and the tests that bind a
    particular address, a particular workbench or no port at all each start
    their own, because the thing they assert is the start itself. Nor may the
    test that reads the service's output: the output is what it printed *by
    the time it stopped*, and stopping the shared service would leave the
    tests after it talking to nothing.

    **Nothing here writes to the workspace.** The service holds the store's
    write transaction for as long as it is running, which is why the one test
    that needs the CLI's own answer asks the CLI *before* it starts a service
    of its own.
    """
    global _SHARED_STARTS
    running = _start(shared_workspace)
    _SHARED_STARTS += 1
    try:
        yield running
    finally:
        running.stop()


def test_the_service_really_binds_the_port_the_command_was_given(
    shared_service: RunningService,
) -> None:
    """The service answers on the port the command was given.

    Asked of the service over a socket, not of the command: a command that
    printed an address it never bound would be a command that lies.
    """
    status, body = shared_service.get("/health")
    assert status == 200
    health = json.loads(body)
    assert health["port"] == shared_service.port
    assert health["host"] == "127.0.0.1"
    assert f"http://127.0.0.1:{shared_service.port}" in health["origins"]
    assert shared_service.report["port"] == shared_service.port
    assert shared_service.report["origin"] == f"http://127.0.0.1:{shared_service.port}"


def test_the_service_binds_the_address_it_reports(workspace: Path, task_id: str) -> None:
    """The address the service reports is the address it is bound to.

    Asked of the running service: a command that built the service with one
    address and started it on another would report the first and be
    reachable on the second, and the origin the guard compares against
    would be the address the service is not on.

    The address is **not** the default one, for the reason the other test
    gives: a command that always used the default would be caught here.
    """
    running = _start(workspace, host="127.0.0.2")
    try:
        status, body = running.get("/health")
    finally:
        running.stop()
    assert status == 200
    health = json.loads(body)
    assert health["host"] == "127.0.0.2"
    assert f"http://127.0.0.2:{running.port}" in health["origins"]


def test_the_running_service_refuses_a_foreign_origin(
    shared_service: RunningService,
) -> None:
    """A page on another site cannot drive the service.

    The same request without the foreign origin is served, so the test
    would fail for a service that refused everything.
    """
    status, body = shared_service.get("/health", {"Origin": FOREIGN_ORIGIN})
    assert status == 403
    assert json.loads(body)["reason"] == "origin_refused"
    own = f"http://127.0.0.1:{shared_service.port}"
    assert shared_service.get("/health", {"Origin": own})[0] == 200


def test_the_running_service_serves_the_development_origin(
    shared_service: RunningService,
) -> None:
    """The workbench's development server may talk to the service.

    The origin the development server is served from is in the allow-list
    the command reports, and a request carrying it is served rather than
    refused — which is the whole point of the development default.
    """
    assert DEVELOPMENT_ORIGIN in shared_service.report["origins"]
    assert shared_service.get("/health", {"Origin": DEVELOPMENT_ORIGIN})[0] == 200


def test_the_session_token_is_written_to_the_workspace_and_never_printed(
    service: RunningService, workspace: Path
) -> None:
    """The token is on disk and in the service's memory, and in neither output.

    The file's contents are the service's own token, so the two are one
    secret; and the command's output names the path and never the value, so
    a transcript of the command carries no secret.

    **This test has a service of its own, and must.** It stops the service in
    order to read what it printed, and the shared service has to stay up for
    the tests after it — so sharing here would leave them talking to nothing.
    The stop is the assertion, not a teardown.
    """
    status, body = service.get("/session")
    assert status == 200
    token = json.loads(body)["token"]
    written = (workspace / ".labcairn" / "session-token").read_text(encoding="utf-8")
    assert written.strip() == token
    stdout, stderr = service.stop()
    assert token not in stdout
    assert token not in stderr


def test_the_command_leaves_no_port_bound(workspace: Path, task_id: str) -> None:
    """The service is stopped, and the address it held is free again.

    A test that leaves a port bound makes the next test fail at random,
    and a service that is still running after the command was stopped would
    be a service nobody stopped.
    """
    running = _start(workspace)
    port = running.port
    assert running.get("/health")[0] == 200
    running.stop()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if _nothing_is_listening(port):
            return
        time.sleep(0.2)
    raise AssertionError(f"something is still listening on {port}")


def _nothing_is_listening(port: int) -> bool:
    """Whether the address is free."""
    try:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        connection.request("GET", "/health")
        connection.getresponse().read()
    except (OSError, http.client.HTTPException):
        return True
    finally:
        connection.close()
    return False


def test_the_service_serves_the_task_the_workspace_selected(
    shared_service: RunningService, task_id: str
) -> None:
    """The service answers about the task the workspace made current.

    The API is task-scoped, and the task it is about is the workspace's
    current one, so this is the whole of the launch path in one request.
    """
    status, body = shared_service.get("/task")
    assert status == 200
    assert json.loads(body)["task"]["task_id"] == task_id


def test_the_service_and_the_cli_say_the_same_thing_about_the_task(
    workspace: Path, task_id: str
) -> None:
    """The API's task document and the CLI's are the layer's own model.

    §1.4.2's clause, over the wire: the CLI's ``task status --json`` and
    the service's ``/task`` are equal, because both are the same model read
    from the same store.

    **The CLI is asked first, and the service is stopped afterwards.** The
    running service holds the store's write transaction open for as long as
    it is running, and the CLI cannot open its own while that is true — so
    the two are compared over the same store without overlapping.
    """
    reported = run_cli("--workspace", str(workspace), "task", "status", "--json")
    assert reported.returncode == 0, reported.stderr
    running = _start(workspace)
    try:
        status, body = running.get("/task")
    finally:
        running.stop()
    assert status == 200
    assert json.loads(body) == reported.json()


# --------------------------------------------------------------------------- #
# the sharing itself
# --------------------------------------------------------------------------- #


def test_the_module_shares_one_service_across_its_tests(
    shared_service: RunningService,
) -> None:
    """One service was started for every test in this module that asks one.

    **This is the witness of the sharing, not a test of the service.** The
    property is that the expensive preparation — a real process, a real
    socket, a real store — is paid once per module rather than once per test.
    A fixture that went back to ``function`` scope, or a test that went back
    to calling ``_start`` itself, makes the count grow and this assertion
    red.

    The count is read from the module's own counter rather than from the
    fixture's scope, because a scope is a declaration and a declaration is
    not a measurement: what is measured is how many services the shared
    fixture really started. The number is **one** and not a bound, so a
    second start is a failure rather than a number that happened to stay
    under a limit.
    """
    assert shared_starts() == 1
    assert shared_service.process.poll() is None

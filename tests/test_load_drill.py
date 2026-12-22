"""The load drill reports a window's outcome and refuses to hide an outage.

**What this file watches.** ``scripts/probes/load_drill.py`` is Card P3b's
concurrent load driver for the stability half of proposition 3. Its claims
are:

* a healthy window reports success rate 1.0 with p50/p95 latency, exercises
  ``/health`` and each organization's authenticated reads with that
  organization's own session token, and records no token anywhere;
* a window with a deliberate gap reports the gap's start, end and duration
  and a success rate strictly below 1.0, with the failures broken down by
  status;
* a window in which every request failed exits non-zero and says so;
* a request that never got a response records the transport error's class
  name and counts as a failure;
* ``--duration`` runs until the window ends and reports the window length;
  the window opens once the workers are ready, so a slow start does not eat
  it.

The driver is run as a subprocess against a local HTTP server this file
controls, so the outcome is decided by the statuses the server returns rather
than by any real service. Each assertion is mutation-checked in its own
course: breaking the session headers, dropping failure intervals, letting an
all-failed run exit zero, dropping the transport error class, or dropping the
duration field each turns its witness red.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast

PROBE = Path(__file__).resolve().parent.parent / "scripts" / "probes" / "load_drill.py"
TOKEN_A = "load-drill-token-a-not-a-real-secret"
TOKEN_B = "load-drill-token-b-not-a-real-secret"
SESSION_HEADER = "X-Labcairn-Session"


class _ControlledServer(ThreadingHTTPServer):
    """A local server that answers each request with the next status in a list."""

    def __init__(self, statuses: list[int]) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.statuses: list[int] = statuses
        self.requests = 0
        self.paths: list[str] = []
        self.sessions: list[str | None] = []
        self.lock = threading.Lock()


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        server = cast(_ControlledServer, self.server)
        with server.lock:
            server.paths.append(self.path)
            server.sessions.append(self.headers.get(SESSION_HEADER))
            index = server.requests
            server.requests += 1
        status = server.statuses[index] if index < len(server.statuses) else server.statuses[-1]
        body = b"{}" if status == 200 else b"unavailable"
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


@contextmanager
def _serve(statuses: list[int]) -> Iterator[tuple[str, _ControlledServer]]:
    server = _ControlledServer(statuses)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        address = cast(tuple[str, int], server.server_address)
        yield f"http://127.0.0.1:{address[1]}", server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _closed_port_url() -> str:
    """A localhost URL whose port listens to nothing, so every request fails."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = cast(tuple[str, int], sock.getsockname())[1]
    return f"http://127.0.0.1:{port}"


def _run_drill(url: str, out: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(PROBE),
            "--base-url",
            url,
            f"--token-a={TOKEN_A}",
            f"--token-b={TOKEN_B}",
            "--timeout",
            "2",
            "--out",
            str(out),
            *args,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


def _records(out: Path) -> list[dict[str, Any]]:
    lines = out.read_text(encoding="utf-8").splitlines()
    return [cast(dict[str, Any], json.loads(line)) for line in lines if line.strip()]


def _summary(out: Path) -> dict[str, Any]:
    summary_path = out.with_suffix(".summary.json")
    return cast(dict[str, Any], json.loads(summary_path.read_text(encoding="utf-8")))


def test_a_healthy_window_reports_success_rate_one_with_latencies(tmp_path: Path) -> None:
    """Every request answered 200: success rate 1.0, latency present, no gaps."""
    out = tmp_path / "healthy.jsonl"
    with _serve([200]) as (url, server):
        finished = _run_drill(url, out, "--concurrency", "3", "--requests", "14")

    assert finished.returncode == 0, finished.stderr
    records = _records(out)
    assert len(records) == 14
    assert all(record["ok"] is True and record["status"] == 200 for record in records)
    assert all(record["error"] is None for record in records)
    assert all(record["elapsed_ms"] >= 0 for record in records)
    assert all(record["ts"].endswith("Z") for record in records)

    expected_pairs = {
        ("/health", None),
        ("/accounts/me", TOKEN_A),
        ("/projects", TOKEN_A),
        ("/review/rounds", TOKEN_A),
        ("/accounts/me", TOKEN_B),
        ("/projects", TOKEN_B),
        ("/review/rounds", TOKEN_B),
    }
    assert set(zip(server.paths, server.sessions, strict=True)) == expected_pairs
    assert {record["path"] for record in records} == {
        "/health",
        "/accounts/me",
        "/projects",
        "/review/rounds",
    }
    assert record_orgs(records) == {
        "/health": {"none"},
        "/accounts/me": {"a", "b"},
        "/projects": {"a", "b"},
        "/review/rounds": {"a", "b"},
    }

    summary = _summary(out)
    assert summary["attempts"] == 14
    assert summary["successes"] == 14
    assert summary["success_rate"] == 1.0
    assert summary["concurrency"] == 3
    assert summary["requests_requested"] == 14
    assert summary["error_breakdown"] == {}
    assert summary["failure_intervals"] == []
    assert summary["latency_ms"]["samples"] == 14
    assert summary["latency_ms"]["p50"] is not None
    assert summary["latency_ms"]["p95"] is not None

    summary_text = out.with_suffix(".summary.json").read_text(encoding="utf-8")
    log_text = out.read_text(encoding="utf-8")
    for surface in (summary_text, log_text, finished.stdout, finished.stderr):
        assert TOKEN_A not in surface
        assert TOKEN_B not in surface


def record_orgs(records: list[dict[str, Any]]) -> dict[str, set[str]]:
    """Map each path to the organization labels recorded for it."""
    orgs: dict[str, set[str]] = {}
    for record in records:
        orgs.setdefault(str(record["path"]), set()).add(str(record["org"]))
    return orgs


def test_a_gap_is_reported_with_start_end_duration_and_success_rate_below_one(
    tmp_path: Path,
) -> None:
    """A run with two failing requests in the middle names the gap and loses rate."""
    out = tmp_path / "gap.jsonl"
    with _serve([200, 503, 503, 200]) as (url, _server):
        finished = _run_drill(
            url, out, "--concurrency", "1", "--requests", "4", "--interval", "0.02"
        )

    assert finished.returncode == 0, finished.stderr
    records = _records(out)
    assert len(records) == 4
    assert [record["ok"] for record in records] == [True, False, False, True]
    assert [record["status"] for record in records] == [200, 503, 503, 200]

    summary = _summary(out)
    assert summary["attempts"] == 4
    assert summary["successes"] == 2
    assert 0.0 < summary["success_rate"] < 1.0
    assert summary["success_rate"] == 0.5
    assert summary["error_breakdown"] == {"status:503": 2}
    assert len(summary["failure_intervals"]) == 1
    gap = summary["failure_intervals"][0]
    assert gap["start"] == records[1]["ts"]
    assert gap["end"] == records[2]["ts"]
    assert gap["failures"] == 2
    assert gap["duration_s"] > 0
    # Latency is measured over the requests that answered 200.
    assert summary["latency_ms"]["samples"] == 2


def test_a_window_where_every_request_fails_exits_non_zero(tmp_path: Path) -> None:
    """0% success is an outage, not a successful run."""
    out = tmp_path / "down.jsonl"
    with _serve([503]) as (url, _server):
        finished = _run_drill(
            url, out, "--concurrency", "2", "--requests", "4", "--interval", "0.01"
        )

    assert finished.returncode != 0
    assert "every request failed" in finished.stderr.lower()
    records = _records(out)
    assert len(records) == 4
    assert all(record["ok"] is False and record["status"] == 503 for record in records)
    summary = _summary(out)
    assert summary["attempts"] == 4
    assert summary["successes"] == 0
    assert summary["success_rate"] == 0.0
    assert summary["error_breakdown"] == {"status:503": 4}
    assert len(summary["failure_intervals"]) == 1
    assert summary["failure_intervals"][0]["failures"] == 4
    assert summary["latency_ms"]["samples"] == 0
    assert summary["latency_ms"]["p50"] is None


def test_a_transport_error_records_its_class_and_exits_non_zero(tmp_path: Path) -> None:
    """No response is recorded as its exception class, not as a quiet success."""
    out = tmp_path / "refused.jsonl"
    finished = _run_drill(_closed_port_url(), out, "--concurrency", "1", "--requests", "2")

    assert finished.returncode != 0
    records = _records(out)
    assert len(records) == 2
    assert all(record["ok"] is False for record in records)
    assert all(record["status"] is None for record in records)
    assert all(isinstance(record["error"], str) and record["error"] for record in records)
    summary = _summary(out)
    assert summary["attempts"] == 2
    assert summary["successes"] == 0
    assert summary["success_rate"] == 0.0
    assert len(summary["error_breakdown"]) == 1
    key = next(iter(summary["error_breakdown"]))
    assert key.startswith("error:")
    assert summary["error_breakdown"][key] == 2


def test_duration_mode_runs_until_the_window_ends(tmp_path: Path) -> None:
    """``--duration`` keeps workers going for the window and records its length."""
    out = tmp_path / "window.jsonl"
    with _serve([200]) as (url, _server):
        finished = _run_drill(
            url, out, "--concurrency", "2", "--duration", "0.3", "--interval", "0.05"
        )

    assert finished.returncode == 0, finished.stderr
    summary = _summary(out)
    assert summary["duration_s"] == 0.3
    assert summary["requests_requested"] is None
    assert summary["elapsed_s"] >= 0.25
    assert summary["attempts"] >= 2
    assert summary["successes"] == summary["attempts"]
    assert summary["success_rate"] == 1.0


def test_a_slow_worker_start_does_not_eat_the_window(tmp_path: Path) -> None:
    """Setup time is not load: the window opens once the workers are ready.

    Witness for the windows-latest shard 3 failure of 2026-12-22: the clock
    was started before the workers had built their opener, so a slow start
    could spend a whole ``--duration 0.3`` window and the run exited 1 with
    "no request was attempted". The wrapper below makes the opener take
    0.5 s — longer than the window — before the probe runs; the run must
    still attempt requests inside the window.
    """
    out = tmp_path / "slow-start.jsonl"
    wrapper = tmp_path / "slow_load_drill.py"
    wrapper.write_text(
        "import sys, time\n"
        f"sys.path.insert(0, {str(PROBE.parent)!r})\n"
        "import load_drill\n"
        "_real = load_drill._open_no_proxy\n"
        "def _slow():\n"
        "    time.sleep(0.5)\n"
        "    return _real()\n"
        "load_drill._open_no_proxy = _slow\n"
        "raise SystemExit(load_drill.main())\n",
        encoding="utf-8",
    )
    with _serve([200]) as (url, _server):
        finished = subprocess.run(
            [
                sys.executable,
                str(wrapper),
                "--base-url",
                url,
                f"--token-a={TOKEN_A}",
                f"--token-b={TOKEN_B}",
                "--timeout",
                "2",
                "--out",
                str(out),
                "--concurrency",
                "2",
                "--duration",
                "0.3",
                "--interval",
                "0.05",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    assert finished.returncode == 0, finished.stderr
    summary = _summary(out)
    assert summary["attempts"] >= 2
    assert summary["successes"] == summary["attempts"]
    assert summary["success_rate"] == 1.0

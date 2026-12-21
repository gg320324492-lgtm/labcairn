"""The uptime probe measures what it says, and refuses to hide an outage.

**What this file watches.** ``scripts/probes/uptime_probe.py`` is Card P3c's
instrument for the stability half of proposition 3. Its claims are:

* a fully healthy window reports availability 1.0, with every tick recorded
  and p50/p95 latency present;
* a window with a deliberate gap reports the gap's first and last tick and an
  availability strictly below 1.0;
* a window in which every tick failed exits non-zero and says so.

The probe is driven as a subprocess against a local HTTP server this file
controls, so the outcome is decided by the statuses the server returns rather
than by any real service. Each assertion is mutation-checked: counting a
failure as a success turns the gap and all-failed witnesses red, dropping the
failure-interval computation turns the gap witness red, and letting an
all-failed run exit zero turns the all-failed witness red.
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

PROBE = Path(__file__).resolve().parent.parent / "scripts" / "probes" / "uptime_probe.py"


class _ControlledServer(ThreadingHTTPServer):
    """A local server that answers each request with the next status in a list."""

    def __init__(self, statuses: list[int]) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.statuses: list[int] = statuses
        self.requests = 0
        self.paths: list[str] = []


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        server = cast(_ControlledServer, self.server)
        server.paths.append(self.path)
        index = server.requests
        server.requests += 1
        status = server.statuses[index] if index < len(server.statuses) else server.statuses[-1]
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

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


def _run_probe(url: str, out: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(PROBE),
            "--url",
            url,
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


def _ticks(out: Path) -> list[dict[str, Any]]:
    lines = out.read_text(encoding="utf-8").splitlines()
    return [cast(dict[str, Any], json.loads(line)) for line in lines if line.strip()]


def _summary(out: Path) -> dict[str, Any]:
    summary_path = out.with_suffix(".summary.json")
    return cast(dict[str, Any], json.loads(summary_path.read_text(encoding="utf-8")))


def test_a_healthy_window_reports_full_availability(tmp_path: Path) -> None:
    """Every tick answered 200: availability is 1.0, latency present, no gaps."""
    out = tmp_path / "healthy.jsonl"
    with _serve([200]) as (url, server):
        finished = _run_probe(url, out, "--interval", "0.05", "--count", "3")

    assert finished.returncode == 0, finished.stderr
    ticks = _ticks(out)
    assert len(ticks) == 3
    assert all(tick["ok"] is True and tick["status"] == 200 for tick in ticks)
    assert all(tick["error"] is None for tick in ticks)
    assert all(tick["elapsed_ms"] >= 0 for tick in ticks)
    assert server.paths == ["/health", "/health", "/health"]

    summary = _summary(out)
    assert summary["ticks_attempted"] == 3
    assert summary["ticks_succeeded"] == 3
    assert summary["availability"] == 1.0
    assert summary["interval_s"] == 0.05
    assert summary["count"] == 3
    assert summary["failure_intervals"] == []
    assert summary["latency_ms"]["samples"] == 3
    assert summary["latency_ms"]["p50"] is not None
    assert summary["latency_ms"]["p95"] is not None


def test_a_gap_is_reported_with_start_end_and_availability_below_one(tmp_path: Path) -> None:
    """A run with two failing ticks in the middle names the gap and loses availability."""
    out = tmp_path / "gap.jsonl"
    with _serve([200, 503, 503, 200]) as (url, _server):
        finished = _run_probe(url, out, "--interval", "0.05", "--count", "4")

    assert finished.returncode == 0, finished.stderr
    ticks = _ticks(out)
    assert len(ticks) == 4
    assert [tick["ok"] for tick in ticks] == [True, False, False, True]
    assert [tick["status"] for tick in ticks] == [200, 503, 503, 200]

    summary = _summary(out)
    assert summary["ticks_attempted"] == 4
    assert summary["ticks_succeeded"] == 2
    assert 0.0 < summary["availability"] < 1.0
    assert summary["availability"] == 0.5
    assert len(summary["failure_intervals"]) == 1
    gap = summary["failure_intervals"][0]
    assert gap["start"] == ticks[1]["ts"]
    assert gap["end"] == ticks[2]["ts"]
    assert gap["ticks"] == 2
    # Latency is measured over the ticks that answered.
    assert summary["latency_ms"]["samples"] == 2


def test_a_window_where_every_tick_fails_exits_non_zero(tmp_path: Path) -> None:
    """0% availability is an outage, not a successful run."""
    out = tmp_path / "down.jsonl"
    with _serve([503]) as (url, _server):
        finished = _run_probe(url, out, "--interval", "0.05", "--count", "3")

    assert finished.returncode != 0
    assert "every tick failed" in finished.stderr.lower()
    ticks = _ticks(out)
    assert len(ticks) == 3
    assert all(tick["ok"] is False for tick in ticks)

    summary = _summary(out)
    assert summary["ticks_attempted"] == 3
    assert summary["ticks_succeeded"] == 0
    assert summary["availability"] == 0.0
    assert summary["latency_ms"]["p50"] is None
    assert summary["latency_ms"]["p95"] is None
    assert len(summary["failure_intervals"]) == 1
    outage = summary["failure_intervals"][0]
    assert outage["start"] == ticks[0]["ts"]
    assert outage["end"] == ticks[2]["ts"]
    assert outage["ticks"] == 3


def test_a_transport_error_records_its_class_name_and_exits_non_zero(tmp_path: Path) -> None:
    """A refused connection is recorded by exception class, not dropped or counted ok."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe_socket:
        probe_socket.bind(("127.0.0.1", 0))
        port = cast(tuple[str, int], probe_socket.getsockname())[1]
    out = tmp_path / "refused.jsonl"
    finished = _run_probe(f"http://127.0.0.1:{port}", out, "--interval", "0.05", "--count", "1")

    assert finished.returncode != 0
    ticks = _ticks(out)
    assert len(ticks) == 1
    assert ticks[0]["status"] is None
    assert ticks[0]["ok"] is False
    assert isinstance(ticks[0]["error"], str) and ticks[0]["error"].endswith("Error")
    assert _summary(out)["availability"] == 0.0


def test_window_mode_takes_ceil_of_window_over_interval_ticks(tmp_path: Path) -> None:
    """``--window`` turns into the tick count covering that window."""
    out = tmp_path / "window.jsonl"
    with _serve([200]) as (url, _server):
        finished = _run_probe(url, out, "--interval", "0.05", "--window", "0.12")

    assert finished.returncode == 0, finished.stderr
    assert len(_ticks(out)) == 3  # ceil(0.12 / 0.05)
    summary = _summary(out)
    assert summary["window_s"] == 0.12
    assert summary["count"] is None
    assert summary["availability"] == 1.0

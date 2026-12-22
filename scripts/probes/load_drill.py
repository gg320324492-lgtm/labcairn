"""Drive a fixed multi-user read-only load window against a running service.

**Why this exists.** Card P3b of
``docs/acceptance/three-propositions-verification-plan-2026-12-17.md`` asks for
a measured concurrent load window across two organizations, with a service
restart or backup restore inside it. This script is the load driver for that
window: a fixed number of workers each issue read-only requests, append one
JSON object per request to a JSONL log, and on exit write a summary with the
success rate, error breakdown by status or transport error class, p50/p95
latency, and every contiguous failure interval. The drill itself -- restarting
the service or restoring a backup -- is a separate, owner-authorised event;
this script only generates load and observes what comes back.

**Reads only, and only the identifiers it was given.** The request schedule is
``GET /health`` plus three authenticated reads for each organization --
``GET /accounts/me``, ``GET /projects`` and ``GET /review/rounds`` -- sent with
that organization's own session token in the ``X-Labcairn-Session`` header.
No request writes anything, carries a body, or carries manuscript or comment
text. A token is never printed, logged or written to the summary; the log
records the organization's short label (``a``, ``b`` or ``none``), the path,
the UTC timestamp, the status or transport error class, and elapsed
milliseconds.

**Append-only and crash-readable.** Each request's line is flushed immediately,
so a killed run leaves every observation it did make readable in the log. The
log is opened in append mode and never truncated.

**A missing service is not a quiet success.** If requests were attempted and
none succeeded, the run exits non-zero and says so on stderr -- a load window
that reports a zero success rate with exit code 0 would hide an outage.

Usage::

    python scripts/probes/load_drill.py \\
        --base-url https://labcairn.mnb-lab.cn \\
        --token-a "$LABCAIRN_TOKEN_A" --token-b "$LABCAIRN_TOKEN_B" \\
        --concurrency 8 --duration 600 --interval 0.25 \\
        --out load-drill-2026-12-22.jsonl

Exit codes:

    0  at least one request succeeded (failures are in the summary)
    2  requests were attempted and every one failed, or arguments are missing
    1  no request was attempted
"""

from __future__ import annotations

import argparse
import http.client
import json
import math
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final, cast

BASE_URL_ENV = "LABCAIRN_BASE_URL"
TOKEN_A_ENV = "LABCAIRN_TOKEN_A"
TOKEN_B_ENV = "LABCAIRN_TOKEN_B"
ACCOUNT_SESSION_HEADER = "X-Labcairn-Session"

#: Per-request timeout in seconds.
DEFAULT_TIMEOUT: Final = 10.0


@dataclass(frozen=True)
class RequestSpec:
    """One read-only request in the fixed schedule."""

    path: str
    org: str


def request_specs() -> tuple[RequestSpec, ...]:
    """The fixed read-only schedule, rotated by every worker.

    Every organization's authenticated reads use that organization's own
    session token; ``/health`` is unauthenticated.
    """
    return (
        RequestSpec("/health", "none"),
        RequestSpec("/accounts/me", "a"),
        RequestSpec("/projects", "a"),
        RequestSpec("/review/rounds", "a"),
        RequestSpec("/accounts/me", "b"),
        RequestSpec("/projects", "b"),
        RequestSpec("/review/rounds", "b"),
    )


def _utc_now() -> str:
    """The current UTC instant as a fixed-width ISO-8601 string ending in ``Z``.

    Fixed width matters: failure intervals sort the log by this string, and an
    unpadded timestamp would sort lexicographically out of order.
    """
    return datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _parse_utc(timestamp: str) -> datetime:
    """Parse a timestamp written by :func:`_utc_now`."""
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def _percentile(values: Sequence[float], fraction: float) -> float | None:
    """Nearest-rank percentile, or ``None`` when there are no samples."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(fraction * len(ordered)))
    return round(ordered[rank - 1], 3)


def _open_no_proxy() -> urllib.request.OpenerDirector:
    """An opener that ignores environment proxies, so a local target is local."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _headers_for(org: str, token_a: str, token_b: str) -> dict[str, str]:
    """The headers for one organization's read; never recorded anywhere."""
    if org == "a":
        return {ACCOUNT_SESSION_HEADER: token_a}
    if org == "b":
        return {ACCOUNT_SESSION_HEADER: token_b}
    return {}


def perform_request(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    spec: RequestSpec,
    headers: Mapping[str, str],
    timeout: float,
) -> dict[str, Any]:
    """Issue one ``GET`` and return the record describing what happened."""
    timestamp = _utc_now()
    started = time.perf_counter()
    status: int | None = None
    error: str | None = None
    url = base_url.rstrip("/") + spec.path
    try:
        request = urllib.request.Request(url, headers=dict(headers), method="GET")
        with opener.open(request, timeout=timeout) as response:
            status = int(response.status)
            # Drain the body without keeping it: the record carries no text.
            response.read()
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        exc.close()
    except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
        error = type(exc).__name__
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
    return {
        "ts": timestamp,
        "path": spec.path,
        "org": spec.org,
        "status": status,
        "error": error,
        "elapsed_ms": elapsed_ms,
        "ok": status == 200,
    }


def _failure_intervals(records: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every contiguous run of failed requests, with start, end and duration."""
    intervals: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for record in records:
        if not record["ok"]:
            if current is None:
                current = {
                    "start": record["ts"],
                    "end": record["ts"],
                    "duration_s": 0.0,
                    "failures": 1,
                }
            else:
                current["end"] = record["ts"]
                current["duration_s"] = round(
                    (_parse_utc(record["ts"]) - _parse_utc(current["start"])).total_seconds(), 3
                )
                current["failures"] += 1
        elif current is not None:
            intervals.append(current)
            current = None
    if current is not None:
        intervals.append(current)
    return intervals


def summarize(
    records: Sequence[dict[str, Any]],
    *,
    base_url: str,
    concurrency: int,
    interval_s: float,
    duration_s: float | None,
    requests_requested: int | None,
    started_at: str,
    finished_at: str,
) -> dict[str, Any]:
    """Build the summary of a load window from its per-request records."""
    ordered = sorted(records, key=lambda record: str(record["ts"]))
    attempted = len(ordered)
    successes = sum(1 for record in ordered if record["ok"])
    success_rate = (successes / attempted) if attempted else 0.0
    latencies = [float(record["elapsed_ms"]) for record in ordered if record["ok"]]

    error_breakdown: dict[str, int] = {}
    for record in ordered:
        if record["ok"]:
            continue
        if record["status"] is not None:
            key = f"status:{record['status']}"
        else:
            key = f"error:{record['error']}"
        error_breakdown[key] = error_breakdown.get(key, 0) + 1

    elapsed_s = round(
        (_parse_utc(finished_at) - _parse_utc(started_at)).total_seconds(),
        3,
    )
    return {
        "instrument": "load_drill",
        "base_url": base_url,
        "concurrency": concurrency,
        "interval_s": interval_s,
        "duration_s": duration_s,
        "requests_requested": requests_requested,
        "elapsed_s": elapsed_s,
        "started_at": started_at,
        "finished_at": finished_at,
        "attempts": attempted,
        "successes": successes,
        "success_rate": success_rate,
        "error_breakdown": dict(sorted(error_breakdown.items())),
        "latency_ms": {
            "p50": _percentile(latencies, 0.50),
            "p95": _percentile(latencies, 0.95),
            "samples": len(latencies),
        },
        "failure_intervals": _failure_intervals(ordered),
    }


def _summary_path(out: Path, explicit: Path | None) -> Path:
    """Where the JSON summary is written: the explicit path or beside the log."""
    if explicit is not None:
        return explicit
    return out.with_suffix(".summary.json")


#: Options whose value is an opaque credential. A session token minted by
#: ``secrets.token_urlsafe`` may begin with ``-``; argparse reads a separate
#: argument that begins with a dash as an option and refuses the flag with
#: "expected one argument". Joining the flag and its value with ``=`` keeps
#: the text a value whatever it begins with.
_CREDENTIAL_OPTIONS = ("--token-a", "--token-b")


def _joined_credentials(argv: Sequence[str]) -> list[str]:
    """Rewrite ``--token-a VALUE`` as ``--token-a=VALUE`` for the credential flags."""
    joined: list[str] = []
    items = list(argv)
    index = 0
    while index < len(items):
        item = items[index]
        if item in _CREDENTIAL_OPTIONS and index + 1 < len(items):
            joined.append(f"{item}={items[index + 1]}")
            index += 2
            continue
        joined.append(item)
        index += 1
    return joined


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Drive a fixed read-only load window and report what it observed.",
    )
    parser.add_argument("--base-url", default=os.environ.get(BASE_URL_ENV))
    parser.add_argument("--token-a", default=None)
    parser.add_argument("--token-b", default=None)
    parser.add_argument(
        "--concurrency", type=int, default=4, help="number of worker threads (default: %(default)s)"
    )
    schedule = parser.add_mutually_exclusive_group(required=True)
    schedule.add_argument("--duration", type=float, help="load window length in seconds")
    schedule.add_argument("--requests", type=int, help="total number of requests across workers")
    parser.add_argument(
        "--interval",
        type=float,
        default=0.0,
        help="seconds between one worker's requests (default: %(default)s)",
    )
    parser.add_argument(
        "--timeout", type=float, default=DEFAULT_TIMEOUT, help="per-request timeout"
    )
    parser.add_argument(
        "--out", type=Path, default=Path("load_drill.jsonl"), help="append-only JSONL log"
    )
    parser.add_argument("--summary", type=Path, default=None, help="summary JSON path")
    arguments = list(sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(_joined_credentials(arguments))
    if args.concurrency <= 0:
        parser.error("--concurrency must be positive")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration must be positive")
    if args.requests is not None and args.requests <= 0:
        parser.error("--requests must be positive")
    if args.interval < 0:
        parser.error("--interval must not be negative")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    token_a = cast(str | None, args.token_a) or os.environ.get(TOKEN_A_ENV)
    token_b = cast(str | None, args.token_b) or os.environ.get(TOKEN_B_ENV)
    if not token_a or not token_b:
        print(
            f"missing credentials: pass --token-a/--token-b or set {TOKEN_A_ENV}/{TOKEN_B_ENV}",
            file=sys.stderr,
        )
        return 2
    base_url = cast(str | None, args.base_url) or ""
    if not base_url:
        print(f"missing base URL: pass --base-url or set {BASE_URL_ENV}", file=sys.stderr)
        return 2

    specs = request_specs()
    concurrency = int(args.concurrency)
    interval_s = float(args.interval)
    timeout = float(args.timeout)
    duration_s = cast(float | None, args.duration)
    requests_requested = cast(int | None, args.requests)
    out = cast(Path, args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    lock = threading.Lock()
    records: list[dict[str, Any]] = []
    next_job = 0
    ready_count = 0
    ready = threading.Condition()
    start_gate = threading.Event()
    #: The window clock starts once every worker has built its opener and is
    #: waiting at the gate. Building the opener and starting the threads can
    #: take long enough on a loaded runner to spend a short ``--duration``
    #: window before the first request is claimed; the window is the load,
    #: not the setup.
    deadline: float | None = None
    started_at = ""

    with out.open("a", encoding="utf-8") as log:

        def claim_job() -> int | None:
            nonlocal next_job
            with lock:
                if requests_requested is not None and next_job >= requests_requested:
                    return None
                # The first job is always granted: a duration window that has
                # opened must attempt at least one request however late the
                # scheduler runs the worker.
                if deadline is not None and next_job > 0 and time.monotonic() >= deadline:
                    return None
                job = next_job
                next_job += 1
                return job

        def signal_ready() -> None:
            nonlocal ready_count
            with ready:
                ready_count += 1
                if ready_count == concurrency:
                    ready.notify_all()

        def worker() -> None:
            try:
                opener = _open_no_proxy()
            finally:
                signal_ready()
            start_gate.wait()
            while True:
                job = claim_job()
                if job is None:
                    return
                spec = specs[job % len(specs)]
                headers = _headers_for(spec.org, token_a, token_b)
                record = perform_request(opener, base_url, spec, headers, timeout)
                with lock:
                    records.append(record)
                    log.write(json.dumps(record, sort_keys=True) + "\n")
                    log.flush()
                if interval_s > 0:
                    wait = interval_s
                    if deadline is not None:
                        wait = min(wait, max(0.0, deadline - time.monotonic()))
                    if wait > 0:
                        time.sleep(wait)

        threads = [
            threading.Thread(target=worker, name=f"load-drill-{index}")
            for index in range(concurrency)
        ]
        for thread in threads:
            thread.start()
        with ready:
            while ready_count < concurrency:
                ready.wait()
        deadline = time.monotonic() + duration_s if duration_s is not None else None
        started_at = _utc_now()
        start_gate.set()
        for thread in threads:
            thread.join()

    finished_at = _utc_now()
    summary = summarize(
        records,
        base_url=base_url,
        concurrency=concurrency,
        interval_s=interval_s,
        duration_s=duration_s,
        requests_requested=requests_requested,
        started_at=started_at,
        finished_at=finished_at,
    )
    summary_path = _summary_path(out, args.summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"requests attempted={summary['attempts']} succeeded={summary['successes']} "
        f"success_rate={summary['success_rate']:.4f} "
        f"p50_ms={summary['latency_ms']['p50']} p95_ms={summary['latency_ms']['p95']} "
        f"failure_intervals={len(summary['failure_intervals'])}"
    )
    print(f"log: {out}")
    print(f"summary: {summary_path}")

    if summary["attempts"] == 0:
        print("load_drill: no request was attempted", file=sys.stderr)
        return 1
    if summary["successes"] == 0:
        print(
            f"load_drill: every request failed ({summary['attempts']} attempted): "
            f"success_rate {summary['success_rate']:.4f} over {base_url}",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

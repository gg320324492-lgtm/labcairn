"""Measure availability and latency of a running service's ``/health`` endpoint.

**Why this exists.** Card P3c of
``docs/acceptance/three-propositions-verification-plan-2026-12-17.md`` asks for
a measured uptime window rather than an operator's recollection. This script
is the instrument for that window: every tick issues one unauthenticated
``GET`` against ``/health``, appends one JSON object to a JSONL log, and on
exit prints and writes a summary (ticks attempted and succeeded, availability,
p50/p95 latency, and every contiguous failure interval). The window run is a
separate, owner-started event; this script carries no availability figure of
its own.

**Append-only and crash-readable.** Each tick's line is flushed immediately,
so a killed run leaves every tick it did observe readable in the log. The log
is opened in append mode and never truncated.

**A missing service is not a quiet success.** If every tick failed, the run
exits non-zero and says so on stderr — a probe that reports 0% availability
with exit code 0 is a probe that hides an outage.

**What it records, and what it refuses to record.** Per tick: a UTC timestamp,
the HTTP status code (or, when no response arrived, the transport error's
class name), and elapsed milliseconds. No credentials, no request bodies, no
response text. The probe works against any host whose ``/health`` answers
without authentication.

Usage::

    python scripts/probes/uptime_probe.py \\
        --url https://labcairn.mnb-lab.cn \\
        --interval 60 --window 86400 --out uptime-2026-12-21.jsonl

Exit codes:

    0  at least one tick succeeded (degradation is reported in the summary)
    2  ticks ran and every one failed
    1  no tick was attempted
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

#: The deployed origin this probe is pointed at unless ``--url`` says otherwise.
DEFAULT_URL: Final = "https://labcairn.mnb-lab.cn"

#: The health path; appended to the base URL when the URL does not name it.
HEALTH_PATH: Final = "/health"

#: Default per-request timeout in seconds.
DEFAULT_TIMEOUT: Final = 10.0


def _utc_now() -> str:
    """The current UTC instant as an ISO-8601 string ending in ``Z``."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _health_url(base: str) -> str:
    """The ``/health`` URL for ``base``, without doubling an explicit path."""
    parsed = urllib.parse.urlsplit(base)
    if parsed.path.rstrip("/").endswith(HEALTH_PATH):
        return base
    return base.rstrip("/") + HEALTH_PATH


def _percentile(values: Sequence[float], fraction: float) -> float | None:
    """Nearest-rank percentile, or ``None`` when there are no samples."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(fraction * len(ordered)))
    return round(ordered[rank - 1], 3)


def _open_no_proxy() -> urllib.request.OpenerDirector:
    """An opener that ignores environment proxies, so a local probe is local."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def probe_once(opener: urllib.request.OpenerDirector, url: str, timeout: float) -> dict[str, Any]:
    """Issue one ``GET`` and return the tick record describing what happened."""
    timestamp = _utc_now()
    started = time.perf_counter()
    status: int | None = None
    error: str | None = None
    try:
        request = urllib.request.Request(url, method="GET")
        with opener.open(request, timeout=timeout) as response:
            status = int(response.status)
            # Drain the body without keeping it: the record carries no text.
            response.read()
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        exc.close()
    except OSError as exc:
        error = type(exc).__name__
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
    return {
        "ts": timestamp,
        "status": status,
        "error": error,
        "elapsed_ms": elapsed_ms,
        "ok": status == 200,
    }


def summarize(
    ticks: Sequence[dict[str, Any]],
    *,
    url: str,
    interval_s: float,
    window_s: float | None,
    count: int | None,
    started_at: str,
    finished_at: str,
) -> dict[str, Any]:
    """Build the summary of a run from its tick records."""
    attempted = len(ticks)
    succeeded = sum(1 for tick in ticks if tick["ok"])
    availability = (succeeded / attempted) if attempted else 0.0
    latencies = [float(tick["elapsed_ms"]) for tick in ticks if tick["ok"]]

    intervals: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for tick in ticks:
        if not tick["ok"]:
            if current is None:
                current = {"start": tick["ts"], "end": tick["ts"], "ticks": 1}
            else:
                current["end"] = tick["ts"]
                current["ticks"] += 1
        elif current is not None:
            intervals.append(current)
            current = None
    if current is not None:
        intervals.append(current)

    return {
        "instrument": "uptime_probe",
        "url": url,
        "interval_s": interval_s,
        "window_s": window_s,
        "count": count,
        "started_at": started_at,
        "finished_at": finished_at,
        "ticks_attempted": attempted,
        "ticks_succeeded": succeeded,
        "availability": availability,
        "latency_ms": {
            "p50": _percentile(latencies, 0.50),
            "p95": _percentile(latencies, 0.95),
            "samples": len(latencies),
        },
        "failure_intervals": intervals,
    }


def _summary_path(out: Path, explicit: Path | None) -> Path:
    """Where the JSON summary is written: the explicit path or beside the log."""
    if explicit is not None:
        return explicit
    return out.with_suffix(".summary.json")


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Probe a service's /health on a schedule and report measured availability.",
    )
    parser.add_argument("--url", default=DEFAULT_URL, help="service origin (default: %(default)s)")
    parser.add_argument(
        "--interval", type=float, default=60.0, help="seconds between ticks (default: %(default)s)"
    )
    schedule = parser.add_mutually_exclusive_group(required=True)
    schedule.add_argument("--window", type=float, help="observation window in seconds")
    schedule.add_argument("--count", type=int, help="number of ticks to take")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="per-tick timeout")
    parser.add_argument(
        "--out", type=Path, default=Path("uptime_probe.jsonl"), help="append-only JSONL log"
    )
    parser.add_argument("--summary", type=Path, default=None, help="summary JSON path")
    args = parser.parse_args(argv)
    if args.interval <= 0:
        parser.error("--interval must be positive")
    if args.window is not None and args.window <= 0:
        parser.error("--window must be positive")
    if args.count is not None and args.count <= 0:
        parser.error("--count must be positive")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    url = _health_url(args.url)
    if args.count is not None:
        target = int(args.count)
    else:
        assert args.window is not None
        target = max(1, math.ceil(args.window / args.interval))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    opener = _open_no_proxy()
    ticks: list[dict[str, Any]] = []
    started_at = _utc_now()
    schedule_start = time.monotonic()

    with args.out.open("a", encoding="utf-8") as log:
        for index in range(target):
            due = schedule_start + index * args.interval
            wait = due - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            tick = probe_once(opener, url, args.timeout)
            ticks.append(tick)
            log.write(json.dumps(tick, sort_keys=True) + "\n")
            log.flush()

    finished_at = _utc_now()
    summary = summarize(
        ticks,
        url=url,
        interval_s=args.interval,
        window_s=args.window,
        count=args.count,
        started_at=started_at,
        finished_at=finished_at,
    )
    summary_path = _summary_path(args.out, args.summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"ticks attempted={summary['ticks_attempted']} succeeded={summary['ticks_succeeded']} "
        f"availability={summary['availability']:.4f} "
        f"p50_ms={summary['latency_ms']['p50']} p95_ms={summary['latency_ms']['p95']} "
        f"failure_intervals={len(summary['failure_intervals'])}"
    )
    print(f"log: {args.out}")
    print(f"summary: {summary_path}")

    if summary["ticks_attempted"] == 0:
        print("uptime_probe: no tick was attempted", file=sys.stderr)
        return 1
    if summary["ticks_succeeded"] == 0:
        print(
            f"uptime_probe: every tick failed ({summary['ticks_attempted']} attempted): "
            f"availability {summary['availability']:.4f} over {url}",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

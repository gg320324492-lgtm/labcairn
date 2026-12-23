# Uptime probe instrument (Card P3c)

**Date:** 2026-12-21.
**Type:** an instrument record for Card P3c of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Uptime and failure observation window").
**Status:** the instrument and its witness are in the tree; no observation
window has been run and **no availability figure is stated here**. A measured
availability reading belongs to the window's own dated record, produced from
the probe log.

## 1. What the instrument is

`scripts/probes/uptime_probe.py` is a scheduled health and error probe. Every
tick it issues one unauthenticated `GET` to the service's `/health` endpoint
(`src/labcairn/api/routes.py`) and appends one JSON object per line to an
append-only JSONL log. Each tick records:

- a UTC timestamp (ISO-8601, `Z`),
- the HTTP status code, or, when no response arrived, the transport error's
  exception class name,
- elapsed milliseconds for the request.

The probe sends no credentials, no request bodies and keeps no response text
beyond the status code. It is designed for the deployed origin
`https://labcairn.mnb-lab.cn` by default and accepts any origin through
`--url`.

On exit the probe prints and writes a JSON summary beside its log (or to
`--summary`): ticks attempted, ticks succeeded, measured availability as
succeeded divided by attempted together with the interval and window it was
measured over, nearest-rank p50 and p95 latency over the ticks that
succeeded, and every contiguous failure interval with the timestamp of its
first and last failed tick and its tick count.

**An all-failed run is not a quiet success.** If ticks were attempted and none
succeeded, the probe exits with status 2 and says so on stderr, because a
probe that reports 0% availability as a successful run would hide an outage.

## 2. What it measures

- Availability of `GET /health` sampled at a fixed interval across a named
  window: succeeded ticks over attempted ticks, with the interval and window
  recorded in the summary.
- Latency of successful health responses (p50 and p95, milliseconds).
- The transport error class (for example `URLError` or `TimeoutError`) and
  HTTP status of failed ticks, grouped into contiguous failure intervals with
  start and end timestamps.

## 3. What it deliberately does not measure

- **It is not a load test.** It sends one request per tick from one client; it
  does not exercise concurrent users, suggestion or extraction requests, or
  p50/p95 latency under load. Those belong to Card P3b's fixed load window.
- **It is not a substitute for P3b.** A green probe window says `/health`
  answered on schedule; it does not say the product worked for concurrent
  signed-in users across two organizations.
- **It is not the security measurement.** Card P3a's cross-tenant probe set is
  separate; this probe crosses no boundary and tests no authorization.
- **It does not record response content or authenticate.** It reports the
  status code only and is not a functional check of what `/health` returns.
- **It is not a restart or restore drill.** Restart downtime and backup
  restore time are measured by their own cards and records.
- **It does not state an availability figure by itself.** The figure belongs
  to the window's record, anchored to the commit and date of the run.

## 4. Command for a later window run

A window is an owner-started run; this card did not start one. The command
for a later window run is:

```
python scripts/probes/uptime_probe.py --url https://labcairn.mnb-lab.cn --interval 60 --window 86400 --out uptime-2026-12-21.jsonl
```

The probe appends to the JSONL log and writes the summary to
`uptime-2026-12-21.summary.json` (or the path passed to `--summary`). Use
`--count N` instead of `--window` for a fixed number of ticks. Exit status 0
means at least one tick succeeded (degradation is in the summary), status 2
means every tick failed, and status 1 means no tick was attempted.

## 5. Witness

`tests/test_uptime_probe.py` drives the probe as a subprocess against a local
HTTP server it controls and asserts:

- `test_a_healthy_window_reports_full_availability` — a fully healthy window
  reports availability 1.0 with latency present and no failure intervals;
- `test_a_gap_is_reported_with_start_end_and_availability_below_one` — a
  window with a deliberate gap reports the gap's start and end and an
  availability strictly below 1.0;
- `test_a_window_where_every_tick_fails_exits_non_zero` — a window where every
  tick fails exits non-zero and says so;
- `test_a_transport_error_records_its_class_name_and_exits_non_zero` — a
  refused connection is recorded by exception class and exits non-zero;
- `test_window_mode_takes_ceil_of_window_over_interval_ticks` — `--window`
  maps to the tick count covering that window.

Each assertion was mutation-checked: making the probe count a failure as a
success turned the gap and all-failed witnesses red, dropping the
failure-interval computation turned the gap witness red, and letting an
all-failed run exit zero turned the all-failed witness red. The probe's shard
cost entry was recorded as 0.0 until a CI runner measured it: run 50851140333
re-measured it at 2.72 s on Ubuntu and 5.37 s on Windows (anchored at
`0c586e27a484e229ee19ec8fc18b67e646c40730`), and run 50864705383 again at
2.76 s and 5.23 s (anchored at `876178f5416b844fd95cf36e7a4c41758d12bbd7`).

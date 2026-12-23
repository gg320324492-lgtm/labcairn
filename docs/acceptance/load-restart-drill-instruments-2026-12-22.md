# Load-and-recovery drill instruments (Card P3b)

**Date:** 2026-12-22.
**Type:** an instrument record for Card P3b of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Concurrent load and restart drill").
**Status:** the two instruments and their witnesses are in the tree. Neither
has been run against the deployed service; no service restart, backup restore
or load window was performed for this card, and **no drill result, success
rate, latency, downtime or restore time is stated here**. Those numbers
belong to the drill run's own dated record, produced from its logs and
snapshots.

## 1. What the instruments are

### 1.1 `scripts/probes/load_drill.py`

A read-only concurrent load driver for a fixed multi-user window across two
organizations. Its flags are:

- `--base-url` (or `LABCAIRN_BASE_URL`): the service origin;
- `--token-a` / `--token-b` (or `LABCAIRN_TOKEN_A` / `LABCAIRN_TOKEN_B`): the
  session tokens of the two organizations;
- `--concurrency`: number of worker threads;
- `--duration SECONDS` or `--requests N`: a time-bounded window or a fixed
  total request count across all workers;
- `--interval SECONDS`: pause between one worker's consecutive requests;
- `--timeout SECONDS`: per-request timeout;
- `--out FILE`: append-only JSONL request log, with the summary written beside
  it as `*.summary.json` (or to `--summary`).

Each worker rotates through a fixed read-only schedule: `GET /health`
(unauthenticated), then `GET /accounts/me`, `GET /projects` and
`GET /review/rounds` with organization A's session token in the
`X-Labcairn-Session` header, and the same three reads with organization B's
session token. Every request is a `GET` with no request body. No write route,
no task selection and no request carrying manuscript or comment text is
issued. All four routes answer `200` on a healthy service; the three
authenticated routes are the existing read surfaces in
`src/labcairn/api/accounts_routes.py` and `src/labcairn/api/routes.py`, and
no route the driver wanted was missing.

Each log line records the UTC timestamp with microseconds, the path, the
organization's short label (`a`, `b` or `none`), the HTTP status or the
transport error's exception class name, elapsed milliseconds, and whether the
request succeeded (`status == 200`). The log is opened in append mode and each
line is flushed immediately. A token is never printed, logged or included in
the summary.

On exit the summary reports: requests attempted and succeeded, success rate
(succeeded divided by attempted), error breakdown keyed by `status:<code>` or
`error:<class>`, nearest-rank p50 and p95 latency over the successful
requests, elapsed seconds, and every contiguous failure interval with its
first and last failed timestamp, duration in seconds and failed-request count.
A restart or outage during the window appears as one such contiguous interval.
Exit codes: `0` at least one request succeeded (failures remain in the
summary), `2` every request failed or required arguments were missing, `1` no
request was attempted.

### 1.2 `scripts/probes/store_integrity.py`

A snapshot and comparison helper for the SQLite stores:

```
python scripts/probes/store_integrity.py snapshot --db PATH --out FILE
python scripts/probes/store_integrity.py compare --before FILE --after FILE
```

`snapshot` opens each store through a read-only URI (`mode=ro`) and writes a
JSON document carrying, per store, the rows returned by
`PRAGMA integrity_check` and the row count of every table (`SELECT COUNT(*)`).
Table names and counts only are recorded; no row contents are read into or
written to the snapshot. SQLite's internal `sqlite_%` tables are excluded so
that automatic sequence bookkeeping is not mistaken for user data changing. A
corrupt or unreadable file is recorded as a non-ok integrity result rather
than aborting the snapshot, so `compare` can report it.

`--db` accepts one SQLite file or a hosted-root directory. For a directory, the
snapshot covers every `*.db` file directly under it -- the hosted layout's
`accounts.db` and `<organization_id>.db` stores -- keyed by its name. Snapshot
exits `0` when written and `2` when the path is missing or a directory holds
no `*.db` store.

`compare` matches stores by name and reports every table whose count changed
(with both counts, including a table present on only one side), every store
present on only one side, and any integrity result that is not exactly the
single row `ok` on either side. It prints the report as JSON and exits `0`
when the snapshots agree and every integrity result is `ok`, `1` when any
difference is found, and `2` when an input snapshot cannot be read.

## 2. What the witnesses establish

`tests/test_load_drill.py` runs the driver as a subprocess against a local
HTTP server it controls and asserts: a healthy window reports success rate
`1.0` with p50/p95 latency, covers both organizations' session headers, and
leaks neither token; a window with a deliberate failure gap reports that gap's
start, end, duration and failed count with success rate below `1.0` and the
status breakdown; an all-failed window exits non-zero; a request with no
response records its transport error class and exits non-zero; and
`--duration` runs until the window ends and reports its length.

**Update, 2026-12-22 — the window clock opens once the workers are ready.**
CI's `python-quality (windows-latest, shard 3)` leg failed
`test_duration_mode_runs_until_the_window_ends` with "load_drill: no request
was attempted": the duration deadline was taken before the worker threads had
built their opener, so on a loaded runner the setup could spend a 0.3 s
window before the first claim. `load_drill.py` now starts the clock after all
workers signal ready and release them through a gate, and the first job of a
duration window is always granted. The witness
`test_a_slow_worker_start_does_not_eat_the_window` makes the opener sleep
0.5 s (longer than the window) and fails on the previous ordering with the
same message (mutation measured locally).

`tests/test_store_integrity.py` runs the helper as a subprocess against
temporary SQLite files and asserts: identical stores compare clean and the
snapshot contains no row contents; one added row is reported with its table
name, before/after counts and a non-zero exit; a corrupt store produces a
non-ok integrity result that `compare` reports; a hosted-root directory
snapshots every `*.db` store and attributes a change to the right store; and
an empty root is refused.

Both witness files are mutation-checked: breaking the session headers, dropping
the failure-interval computation, letting an all-failed run exit zero,
dropping the transport error class, counting failures as successes, ignoring a
non-ok integrity result, dropping the table-count comparison, or snapshotting
only part of a root each turns its corresponding witness red.

Both files are registered in `.github/ci-shards.json` for both platforms in
the shard that holds `tests/test_uptime_probe.py`, and in
`tests/evaluation/manifest.py` as repository-gate witnesses. They landed with
a `0.0` placeholder cost; run 50864705383 then measured them: `test_load_drill.py`
at 4.01 s on Ubuntu and 9.99 s on Windows, `test_store_integrity.py` at 0.51 s
and 1.13 s (anchored at `876178f5416b844fd95cf36e7a4c41758d12bbd7`).

## 3. Commands a later drill run would use

These commands are for the owner-authorised drill run, not for this card.
No command below was executed against the deployment.

```bash
python scripts/probes/load_drill.py \
    --base-url https://<origin> \
    --token-a=<session-token-a> --token-b=<session-token-b> \
    --concurrency 8 --duration 600 --interval 0.25 \
    --out load-drill-<date>.jsonl

python scripts/probes/store_integrity.py snapshot \
    --db /srv/labcairn/hosted --out store-before-<date>.json
```

The tokens may instead be supplied through `LABCAIRN_TOKEN_A`,
`LABCAIRN_TOKEN_B` and `LABCAIRN_BASE_URL` in the environment. During the
drill the operator restarts the service and restores the backup by its own
procedure; after recovery the operator takes the second snapshot and compares:

```bash
python scripts/probes/store_integrity.py snapshot \
    --db /srv/labcairn/hosted --out store-after-<date>.json

python scripts/probes/store_integrity.py compare \
    --before store-before-<date>.json --after store-after-<date>.json
```

A `0` from `compare` means every snapshot table count is unchanged and every
integrity result is `ok`; `1` means the report names the changed table(s) or
integrity failure(s). The drill record would also join the load log's failure
intervals with the restart time window and quote the separate P3c uptime probe
log for measured availability; none of that is stated here.

## 4. What these instruments do NOT measure

- **No drill result.** No load window, service restart, backup restore or
  restore-time measurement has been performed for this card, and no success
  rate, latency, downtime, availability or restore time is claimed.
- **No service control.** `load_drill.py` only issues read requests. It does
  not stop, start or restart the service, does not restore a backup, and does
  not decide when the restart happens.
- **No cause attribution.** A failure interval shows that requests failed
  between two timestamps; it does not by itself distinguish a restart from a
  network fault or an upstream refusal. The drill record must correlate the
  interval with the operator's restart log.
- **No write-path or in-flight write check.** The load is read-only, so it
  does not exercise writes, does not measure lost writes, and does not prove
  that a write accepted before a restart survived it. Post-restart row counts
  and integrity are compared, not whether each individual request's effect
  persisted.
- **No content comparison.** `store_integrity.py` records `integrity_check`
  plus table row counts. Equal counts do not prove row contents are identical:
  a row changed or replaced in place leaves the count unchanged. It also does
  not validate backup completeness across files or measure restore time.
- **No server-side resource metrics.** CPU, memory, disk I/O, open
  connections and database lock waits are not collected. Latency is measured
  from the client at the request boundary only.
- **No uptime series.** `scripts/probes/uptime_probe.py` (Card P3c) measures
  scheduled availability over a window; `load_drill.py` measures the
  concurrent load window's own client-observed outcomes and does not replace
  the uptime series.
- **No credentials in output.** The instruments accept session tokens but do
  not print, log or persist them; token rotation and transport security are
  outside these instruments.

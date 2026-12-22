# Concurrent load and restart drill (Card P3b)

**Date:** 2026-12-22.
**Type:** a dated acceptance record for Card P3b of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Concurrent load and restart drill").
**Status:** the drill was run once against the deployed service on 2026-12-22
at release `70d1a47a`: a 300-second two-organization read-only load window, one
`systemctl restart labcairn.service` in the middle of it, before/after store
integrity snapshots, and a backup restore drill into a temporary directory.
One observation falls short of the design expectation: the restart caused
**66.28 seconds** of unavailability, not seconds, because the restarted
service refused to bind the port nine times (`Address already in use`) after
the stop. The numbers below are readings from the drill's own logs, systemd
journal timestamps and store snapshots. No credential value, server address
or material prose is recorded here.

## 1. Scope, authorization and method

The owner approved the drill before any live action: a 300-second window with
8 workers and a 0.5-second interval, one `systemctl restart labcairn.service`
mid-window, a backup restore drill into a temporary directory that does not
overwrite the live stores, and the use of the two organizations.

| item | value |
|---|---|
| service | `https://labcairn.mnb-lab.cn` (ECS `MNBS`) |
| release | `70d1a47a` (`/srv/labcairn/current`) |
| unit | `labcairn.service` (systemd), `labcairn serve --host 127.0.0.1 --port 8100` |
| hosted root | `/srv/labcairn/hosted` |
| organization A | `org_33b81fc37be7034a0d3478b3` |
| organization B | `org_23710b05a6ee105b821f364e` (created 2026-12-22 12:36 CST by the P3a card's signup route, before this drill began) |
| instruments | `scripts/probes/load_drill.py`, `scripts/probes/store_integrity.py` (`docs/acceptance/load-restart-drill-instruments-2026-12-22.md`) |

The driver issued only `GET /health` (unauthenticated) and, with each
organization's session token in `X-Labcairn-Session`, `GET /accounts/me`,
`GET /projects` and `GET /review/rounds`. No write route was called. This
drill created no project, conversation, task, artifact or material in either
organization. Raw logs and snapshots are kept outside the repository; this
record states counts, status codes, durations and digests only.

## 2. Load window

Window parameters: base URL `https://labcairn.mnb-lab.cn`, concurrency 8,
duration 300 s, interval 0.5 s, per-request timeout 10 s. Window start
`2026-12-22T04:50:37.766Z`, finish `2026-12-22T04:55:37.865Z`, elapsed
`300.099 s`.

| reading | value |
|---|---|
| requests attempted | 4,057 |
| requests succeeded | 3,098 |
| success rate | 0.7636 |
| error breakdown | `status:502` 959 |
| latency p50 / p95 (successful requests) | 67.253 ms / 253.833 ms (3,098 samples) |
| failure intervals | 1: `04:52:40.372Z` to `04:53:46.653Z`, 66.28 s, 959 failed requests |

Every failure in the window was an HTTP `502` inside that single contiguous
interval, which is the restart outage (section 3). Outside the interval every
request answered `200`:

| segment | attempts | successes | success rate | p50 ms | p95 ms |
|---|---|---|---|---|---|
| before the outage (`04:50:37.766Z`–`04:52:40.372Z`) | 1,595 | 1,595 | 1.0 | 74.667 | 273.254 |
| after recovery (`04:53:46.653Z`–`04:55:37.865Z`) | 1,503 | 1,503 | 1.0 | 61.147 | 227.217 |

Per route over the whole window:

| route | org | attempts | successes | success rate | p50 ms | p95 ms |
|---|---|---|---|---|---|---|
| `/health` | none | 580 | 443 | 0.7638 | 55.763 | 131.27 |
| `/accounts/me` | A and B | 1,159 | 885 | 0.7636 | 62.497 | 151.73 |
| `/projects` | A and B | 1,159 | 885 | 0.7636 | 65.168 | 249.681 |
| `/review/rounds` | A and B | 1,159 | 885 | 0.7636 | 175.021 | 294.81 |

Per organization over the whole window:

| org | attempts | successes | success rate | p50 ms | p95 ms |
|---|---|---|---|---|---|
| A | 1,740 | 1,329 | 0.7638 | 82.131 | 285.52 |
| B | 1,737 | 1,326 | 0.7634 | 64.729 | 164.192 |
| none (`/health`) | 580 | 443 | 0.7638 | 55.763 | 131.27 |

## 3. Restart under load: downtime and recovery

The restart was issued 122.4 s after the window started (120 s planned).

| event (UTC) | timestamp |
|---|---|
| load window start | `04:50:37.766Z` |
| systemd `Stopping LabCairn hosted service...` | `04:52:40.164Z` |
| first failed load request | `04:52:40.372Z` |
| `systemctl restart` returned (rc 0) | `04:52:40.531Z` |
| systemd `Stopped` / first `Started` | `04:52:40.296Z` / `04:52:40.299Z` |
| first bind refusal (`Address already in use`) | `04:52:42.059Z` |
| ninth and final `Started` | `04:53:43.900Z` |
| service starting banner | `04:53:46.413Z` |
| first successful load request | `04:53:46.653Z` |
| health poll first `502` | `04:52:40.395Z` |
| health poll last `502` | `04:53:46.667Z` |
| health poll first `200` after the outage | `04:53:46.813Z` |

Measured:

- **Unavailability**, from the load log's failure interval: **66.28 s**
  (`04:52:40.372Z` to `04:53:46.653Z`, 959 failed requests).
- **Health poll** (0.1 s interval, 460 polls over the restart window):
  21 `200` before, 439 `502` during, first `200` again at `04:53:46.813Z`;
  first failed poll to first healthy poll **66.418 s**.
- **Recovery time**: from systemd `Stopping` to the first successful request
  **66.489 s**; from the `systemctl restart` return to the first successful
  request **66.122 s**.
- **Before restart**: `MainPID=4070466`, `ActiveEnterTimestamp` 2026-12-22
  09:09:38 CST, `NRestarts=0`, `SubState=running`.
- **After restart**: `MainPID=4189438`, `ActiveEnterTimestamp` 2026-12-22
  12:53:43 CST, `NRestarts=9`, `ExecMainStatus=0`, `SubState=running`.

What the journal shows (`journalctl -u labcairn.service`):

- The stop was immediate: `Stopping` at 12:52:40.164 CST, `Deactivated
  successfully` at 12:52:40.296 CST, first `Started` at 12:52:40.299 CST.
- The new process then refused to start nine times, each with
  `refused (invalid_arguments): the service could not bind 127.0.0.1:8100:
  [Errno 98] Address already in use`, exiting with status `3`. systemd's
  `Restart=on-failure` with `RestartSec=5` retried (restart counter 1 through
  9, about 7 s apart) until the ninth start at 12:53:43.900 CST.
- The refusal comes from the pre-bind check `_check_port_free` in
  `src/labcairn/cli/commands.py:3682`, called before the service starts
  (`src/labcairn/cli/commands.py:2992`); it binds the address with a plain
  socket without `SO_REUSEADDR`.

**Observation (short of design):** the restart under load did not return in
seconds; it produced 66.28 s of HTTP `502` responses. The sequence is
consistent with sockets left in `TIME_WAIT` on `127.0.0.1:8100` by the
stopped process's closed upstream connections, while the pre-bind check
cannot bind until the roughly 60-second `TIME_WAIT` period expires (63.6 s
passed between the stop and the successful start). The socket table was not
captured during the outage, so that cause is an inference from the journal
sequence, not a direct measurement. No fix was made during the drill; a fix
followed the same day (section 8).

## 4. Store integrity before and after

`store_integrity.py snapshot --db /srv/labcairn/hosted` was taken at
`2026-12-22T04:50:06Z` (before the window) and `2026-12-22T04:56:47Z` (after
the window and recovery).

| store | before: integrity / tables / rows | after: integrity / tables / rows |
|---|---|---|
| `accounts.db` | `ok` / 88 / 46 | `ok` / 88 / 49 |
| `org_23710b05a6ee105b821f364e.db` (B) | `ok` / 88 / 21 | `ok` / 88 / 21 |
| `org_33b81fc37be7034a0d3478b3.db` (A) | `ok` / 88 / 116,172 | `ok` / 88 / 116,172 |

`store_integrity.py compare --before ... --after ...` exited **1**: one
changed table, `accounts.db` `account_sessions` 21 → 24; `integrity_failures`
empty; `store_differences` empty. The three added rows are sessions, not
content: two were created by the drill's own sign-ins at `04:50:37Z` (one per
organization), and one was created at `04:55:25Z` by an independent browser
sign-in (a `HeadlessChrome` user agent in the service access log) that the
drill did not initiate. No other table count changed across the window and
restart; both organization stores have unchanged table counts.

## 5. Backup restore drill

The latest daily backup, `/srv/labcairn/backups/daily/2026-12-22` (files dated
00:02 CST), was restored to a temporary directory under
`/srv/labcairn/drill-2026-12-22/restore/restored` (mode `0700`):

- `cp -a` of the backup tree (1,876,496,837 bytes including workspaces)
  exited 0; **restore time 20.541 s** (`04:57:11.492Z` to `04:57:32.032Z`).
- The restored copy holds two stores, `accounts.db` and
  `org_33b81fc37be7034a0d3478b3.db`; the backup predates organization B
  (created at 12:36 CST), so no organization B store is in it.
- `store_integrity.py snapshot` of the restored directory
  (`2026-12-22T04:57:39Z`): 2 stores, both `integrity: ["ok"]`;
  `accounts.db` 88 tables / 29 rows; `org_33b81fc37be7034a0d3478b3.db`
  88 tables / 116,055 rows.
- `PRAGMA foreign_key_check` on each restored store returned 0 rows.
- `store_integrity.py compare` between the live pre-drill snapshot and the
  restored snapshot exited **1**: 17 changed tables, 1 store difference
  (organization B's store is present only on the live side), no integrity
  failures. Every restored count is at or below the live count; for example
  `accounts.db`: `accounts` 1 vs 2, `organizations` 1 vs 2,
  `organization_members` 1 vs 2, `account_sessions` 9 vs 21,
  `verification_codes` 3 vs 5; organization A: `events` 10,660 vs 10,734,
  `artifacts` 24 vs 30, `conversations` 0 vs 1, `approvals` 1,250 vs 1,254,
  `operations` 1,251 vs 1,255. The differences are consistent with writes
  made after the 00:02 backup, not with a restore fault: the backup's
  integrity check is `ok` and the restored counts do not exceed the live
  counts.

The restored copy was deleted after the reading. `/srv/labcairn/hosted` and
`/srv/labcairn/backups` were not modified.

## 6. Limitations and observations

- One window and one restart were run; no repeated trials.
- The 66.28 s restart outage is the main observation short of design; the
  `TIME_WAIT` explanation above is inferred from the journal sequence and was
  not confirmed by capturing the socket table during the outage.
- The health poll and the load driver ran from outside the ECS over the
  public HTTPS origin, so their latencies include the network path; the
  load driver's per-request timeout was 10 s.
- A separate uptime probe (`scripts/probes/uptime_probe.py`) was running on
  the server during the window; its readings are not part of this record.
- The restored backup is a point-in-time copy taken at 00:02 CST, before
  organization B existed; its count differences from live are listed in
  section 5.

## 7. Raw evidence

The raw evidence files are kept outside the repository. Their SHA-256
digests are:

| file | sha256 |
|---|---|
| `load-drill.jsonl` | `f656cc77e03d199d2cc9558b152e3f0b4e04740e921a59ae9682222946083ead` |
| `load-drill.summary.json` | `d60034cf728e0f136cfbaf402dced69cd8f0f7d0990a5889b5d0ac70ce10bfd3` |
| `health-poll.jsonl` | `461e1ad4fc5a5ff12716fb6316bed431610dabf2b856a93837c1c3ca41d78c3e` |
| `snapshot-before.json` | `352d0d098ad4f3112e81ea4ba0fa4b92b5da6aa13f79025f1b257cc6e367d43a` |
| `snapshot-after.json` | `26a2e9770d22f6e7d57296fdb8308f0d085596ae7fe67ce3b579e097fbf36441` |
| `restored-snapshot.json` | `1276e1dd58ab1b37133f8de69bdb131f9cde51bb7168bcd6c0837f32971ae533` |
| `journal-restart.txt` | `a54dab67d8ac65f2ec4a2221cd4f12b5a99fb330d7a71d67a046a61137f6430d` |
| `compare-before-after.json` | `948033a3f2bc24f7cd100e2cb149217c6676f0248096f504749e6c776aefa7ed` |
| `compare-before-restored.json` | `cc374a7e7a7b977a690be62182a19c9c8b317203bca6908ecf62c93b90459496` |

## 8. Dated pointer: the restart bind fix (2026-12-22)

After the drill, `_check_port_free` in `src/labcairn/cli/commands.py` was
changed to set `SO_REUSEADDR` on its probe socket on POSIX (the option is not
set on Windows, where it lets a second socket share a port that is in use),
matching the option the server's own bind sets. The witness is
`test_the_command_accepts_a_port_a_previous_process_left_in_time_wait` in
`tests/test_service_launch.py`: it leaves a connection in `TIME_WAIT` on a
port the way the stopped service does and asserts that the `serve` command
accepts the port. The existing taken-address refusal witness is unchanged and
still passes. With the option removed, the new witness fails on Linux with the
same `could not bind ... Address already in use` refusal while the
taken-address witness still passes; with the fix both pass on Linux and
Windows.

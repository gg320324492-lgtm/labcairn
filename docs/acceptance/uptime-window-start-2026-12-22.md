# Uptime observation window start (Card P3c)

**Date:** 2026-12-22.
**Type:** a window-start record for Card P3c of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Uptime and failure observation window").
**Status:** the probe is running in a transient systemd unit on the hosted ECS
and the observation window is open. **No availability figure, error rate,
latency percentile or incident count is stated here**; those are closing
readings and belong to the window's closing record, produced from the probe
log and its summary.

## 1. Owner's window decision

On 2026-12-22 the owner chose:

- **Window:** 7 days (`--window 604800` seconds), the length the plan names as
  its example.
- **Interval:** 60 seconds (`--interval 60`), the probe's default, which
  schedules `ceil(604800 / 60) = 10080` ticks.
- **Where it runs:** on the hosted ECS `MNBS` as `root`, in a transient
  systemd unit, so the probe outlives the session that started it and is not
  tied to a developer machine staying on. No change to the deployed service
  was made; the probe only issues unauthenticated `GET` requests to `/health`.

## 2. What was started, and where

| item | reading |
|---|---|
| window start (UTC) | `2026-12-22T01:33:26Z` — unit `ActiveEnterTimestamp` 09:33:26 CST; first tick at `2026-12-22T01:33:26.697470Z` |
| planned window end (UTC) | `2026-12-29T01:33:26Z`; the last of the 10080 ticks falls at about `2026-12-29T01:32:26Z` and the summary is written just after it |
| target origin | `https://labcairn.mnb-lab.cn`, `GET /health`, unauthenticated |
| probe host | hosted ECS `MNBS` (`60.205.93.8`), ssh user `root` |
| unit | `labcairn-uptime-2026-12-22.service` (transient), `MainPID=4086384`, `ActiveState=active` |
| probe command | `/usr/bin/python3 /srv/labcairn/uptime/uptime_probe.py --url https://labcairn.mnb-lab.cn --interval 60 --window 604800 --out /srv/labcairn/uptime/uptime-2026-12-22.jsonl --summary /srv/labcairn/uptime/uptime-2026-12-22.summary.json` |
| probe script | `/srv/labcairn/uptime/uptime_probe.py`, a copy of the release's `scripts/probes/uptime_probe.py`; SHA-256 `0d2cf4ce350d21cffe7a256ca9f60341a2e531eb3f9d6b426c4611f5842b3245`, equal to the script at `70d1a47a` |
| log (outside the repository) | `/srv/labcairn/uptime/uptime-2026-12-22.jsonl` — append-only JSONL, one object per tick, flushed per line |
| summary (outside the repository) | `/srv/labcairn/uptime/uptime-2026-12-22.summary.json` — written when the probe exits |
| deployed release | `70d1a47a`; `/srv/labcairn/current -> /srv/labcairn/releases/70d1a47a`; `labcairn.service` active |

The probe is `scripts/probes/uptime_probe.py` as witnessed by
`tests/test_uptime_probe.py` and recorded in
`docs/acceptance/uptime-probe-instrument-2026-12-21.md`. The copy under
`/srv/labcairn/uptime/` is taken from the release tree so that a later
release does not change the instrument mid-window.

## 3. Initial ticks read at start

At `2026-12-22T01:35:07Z` the log held **2 lines**, both parsing as JSON
objects with the probe's tick shape (`ts`, `status`, `ok`, `elapsed_ms`,
`error`). The **initial tick count read at start is 2**.

| tick | `ts` | `status` | `ok` | `error` |
|---|---|---|---|---|
| 1 | `2026-12-22T01:33:26.697470Z` | 200 | true | null |
| 2 | `2026-12-22T01:34:26.754257Z` | 200 | true | null |

These are raw tick observations read to confirm the probe is alive and its
log is valid JSONL. A count of ticks is not an availability figure and no
derived availability, error rate, latency percentile or incident summary is
stated here.

## 4. How the window closes

The probe is scheduled for a fixed number of ticks and exits on its own when
they are taken (about `2026-12-29T01:33:26Z`). The window is longer than this
card's lifetime, so this card does not wait for it. **Closing the window is a
follow-up measurement card** ("Measurement & record: P3c availability window close"), to be opened
when the window ends.

At closing, the readings to take from the server, all read-only:

```bash
systemctl show -p ActiveState,SubState,Result,ExecMainStatus,ActiveEnterTimestamp labcairn-uptime-2026-12-22.service
cat /srv/labcairn/uptime/uptime-2026-12-22.summary.json
wc -l /srv/labcairn/uptime/uptime-2026-12-22.jsonl
journalctl -u labcairn-uptime-2026-12-22.service --no-pager | tail -20
```

The summary JSON (`summarize` in `scripts/probes/uptime_probe.py`) carries:
`instrument`, `url`, `interval_s`, `window_s`, `count`, `started_at`,
`finished_at`, `ticks_attempted`, `ticks_succeeded`, `availability`
(`ticks_succeeded / ticks_attempted`), `latency_ms` (`p50`, `p95`,
`samples`, nearest-rank over the ticks that succeeded), and
`failure_intervals` (each entry with `start`, `end` and `ticks` for a
contiguous run of failed ticks).

The closing record should also state, from the measurement itself:

- the probe's exit status: **0** if at least one tick succeeded, **2** if
  every tick failed (the probe writes its summary first, then exits 2 and
  says so on stderr; record that outcome honestly rather than treating it as
  a quiet run), **1** if no tick was attempted;
- whether the log line count matches `ticks_attempted` and whether the
  summary's `finished_at` lands at the planned window end;
- if the probe stopped early (for example the host rebooted, since a
  transient unit is not restarted across reboots), what the log and journal
  show: ticks observed before the stop, and that no summary was written — in
  that case the closing record must say so and state any figures computed
  from the log as log-derived, not summary-derived;
- the release(s) serving during the window (`/srv/labcairn/current` and any
  redeploy seen in the window) so the availability reading names the release
  it covers.

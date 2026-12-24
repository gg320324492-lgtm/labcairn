# Uptime observation window - early closeout (Card P3c)

**Date:** 2026-12-24.
**Type:** the closing record for Card P3c of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Uptime and failure observation window").
**Status:** **closed early by the owner's decision**, not at the planned seven-day
end. On 2026-12-24 the owner chose to stop the window so the hosted service
could be declared a formal version for personal use. The unit was stopped
cleanly with `systemctl stop` at `2026-12-24T08:26:35Z`; it did not reach its
10080th tick and did not write a summary on exit. Every figure below is
**log-derived**: the probe's own `summarize` function was run over the complete
3294-line JSONL log and its output was written to
`/srv/labcairn/uptime/uptime-2026-12-22.summary.json`. This is not a
seven-day availability figure and nothing here is extrapolated to the
unobserved 6786 ticks.
**Predecessors:** `docs/acceptance/uptime-window-start-2026-12-22.md` (window
start and closing procedure) and `docs/acceptance/uptime-window-2026-12-29.md`
(mid-window observation, explicitly not carrying its partial figures forward).

## 1. What was measured, and how

All readings were taken read-only on the hosted ECS `MNBS` over `ssh root`,
except `systemctl stop` which the owner's closeout decision authorised.

```bash
systemctl show -p ActiveState,SubState,Result,ExecMainStatus,ActiveEnterTimestamp,ExecMainExitTimestamp labcairn-uptime-2026-12-22.service
systemctl stop labcairn-uptime-2026-12-22.service
wc -l /srv/labcairn/uptime/uptime-2026-12-22.jsonl
tail -1 /srv/labcairn/uptime/uptime-2026-12-22.jsonl
journalctl -u labcairn-uptime-2026-12-22.service --no-pager | tail -5
python3 - <<'PY'
import json, sys
sys.path.insert(0, "/srv/labcairn/uptime")
import uptime_probe
ticks = [json.loads(line) for line in open("/srv/labcairn/uptime/uptime-2026-12-22.jsonl")]
s = uptime_probe.summarize(ticks, url="https://labcairn.mnb-lab.cn/health",
                           interval_s=60.0, window_s=604800.0, count=None,
                           started_at=ticks[0]["ts"], finished_at=ticks[-1]["ts"])
open("/srv/labcairn/uptime/uptime-2026-12-22.summary.json", "w").write(json.dumps(s, indent=2) + "\n")
PY
```

| item | reading |
|---|---|
| window start (UTC) | `2026-12-22T01:33:26Z` (unit `ActiveEnterTimestamp` 09:33:26 CST; first tick `2026-12-22T01:33:26.697470Z`) |
| planned window end (UTC) | `2026-12-29T01:33:26Z`; 10080 ticks at a 60 s interval |
| actual last tick (UTC) | `2026-12-24T08:26:26.756349Z` |
| unit stop (UTC) | `2026-12-24T08:26:35Z` (`systemctl stop`); journal shows `Deactivated successfully`, `Result=success`, `ExecMainStatus=0`, `ActiveState=inactive`, `SubState=dead`; `ExecMainExitTimestamp=n/a` because the unit was transient |
| probe exit status | **not applicable** - the probe was stopped externally, so it never exited its own loop and never wrote the summary itself; the summary was computed from the complete log with the probe's own `summarize` function |
| target origin | `https://labcairn.mnb-lab.cn/health`, unauthenticated `GET` |
| log line count | **3294**, equal to `ticks_attempted` in the computed summary |
| elapsed coverage | 3294 of 10080 scheduled ticks (**32.7%**); 54 h 53 m of the planned 168 h |
| summary file | `/srv/labcairn/uptime/uptime-2026-12-22.summary.json`, written from the full log at `2026-12-24T08:27Z` |

## 2. Closing figures (log-derived, over the observed 3294 ticks)

| quantity | measured value |
|---|---|
| `ticks_attempted` | **3294** |
| `ticks_succeeded` | **3293** |
| failed ticks | **1** |
| availability (`ticks_succeeded / ticks_attempted`) | **0.999696** (**99.970%**) |
| latency p50 (nearest-rank, successful ticks) | **26.231 ms** |
| latency p95 (nearest-rank, successful ticks) | **40.339 ms** |
| latency samples | **3293** |
| `failure_intervals` | **1** interval, 1 tick: `2026-12-22T04:53:26.754282Z` to `2026-12-22T04:53:26.754282Z`, HTTP **502**, elapsed 17.856 ms |
| other transport errors | **0** |

The single failed tick falls inside the Card P3b restart drill's outage
(`2026-12-22T04:52:40.372Z` to `2026-12-22T04:53:46.653Z`, 66.28 s). The
60-second sampling cadence put exactly one tick inside that interval; the
outage itself lasted 66.28 s. This is one failed probe, not a minute of
downtime.

## 3. Releases served during the observed span

| deployed release | period in the window |
|---|---|
| `70d1a47a` | window start `2026-12-22T01:33:26Z` to `2026-12-23T10:23 CST` |
| `7f214d2d` | `2026-12-23T10:23 CST` to `2026-12-23T22:21 CST` |
| `e2426184` | `2026-12-23T22:21 CST` to the closeout stop `2026-12-24T08:26:35Z`; `/srv/labcairn/current` still points at `/srv/labcairn/releases/e2426184` |

Each deployment restarted `labcairn.service`; **no failed tick is recorded at
either deployment**. A restart shorter than the 60-second interval can fall
between ticks and be invisible to this probe, so the log does not rule out
sub-minute interruption at those restarts. The probe unit itself never
restarted during the window (journal shows only the original `Started` line
and the final `Stopping` / `Stopped` lines).

## 4. What this record does not claim

- It is **not** a seven-day availability measurement: 6786 scheduled ticks
  were never observed because the owner closed the window early. The planned
  end `2026-12-29T01:33:26Z` and the partial reading of
  `uptime-window-2026-12-29.md` are superseded by this early closeout; neither
  figure is carried forward as a full-window number.
- The 99.970% availability and p50/p95 are readings over the 3294 observed
  ticks on the three named releases, log-derived after an external stop, not
  summary figures produced by a probe that exited on its own.
- A 60-second `/health` sampler cannot detect sub-minute outages or errors on
  authenticated routes. It is one component of the proposition 3 evidence,
  alongside the cross-tenant probe (`tenant-probe-live-run-2026-12-22.md`),
  the load and restart drill (`load-restart-drill-2026-12-22.md`) and the
  restore drill recorded in the deployment acceptance records.

# Hosted backup read-only re-check (2026-12-31)

**Date:** 2026-12-31.
**Type:** a dated acceptance record. It records a read-only re-check of the
hosted backup state on ECS `MNBS`, following
`docs/acceptance/hosted-backup-restore-drill-2026-12-16.md` and
`docs/acceptance/hosted-backup-dedicated-partition-2026-12-24.md`.
**Status:** read-only re-check complete. No write was made to
`/srv/labcairn/hosted`, `/srv/labcairn/secrets` or any live database; the
temporary restore copy under `/tmp` (mode `0700`) was removed afterwards.
No server address, hostname, instance identifier, credential value, token or
key is recorded here.

## 1. Result in one line

The backup timer is enabled and active, the latest daily run finished
`Result=success` at `2026-12-31 00:02:42 CST`, the three dated snapshots on
disk are `2026-12-29`, `2026-12-30` and `2026-12-31` (1.8G each), the
restore drill of the newest snapshot passed `PRAGMA integrity_check` and
`PRAGMA foreign_key_check` on all three databases with the workspace trees
present, and no offsite copy exists. The current backup script differs from
the 2026-12-16 record by hash and now keeps `KEEP=3` snapshots rather than
the 30-day retention described in that earlier record.

## 2. Scope and safety

The check ran over read-only SSH with the operator's existing key
(`BatchMode=yes`). No file under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets` was edited and no live database was opened for
writing. A copy of the newest backup was made under `/tmp` with mode `0700`
for the restore drill and removed afterwards. No cleanup, deletion or backup
script change was performed.

## 3. Timer, service and journal readings

| Reading | Result |
|---|---|
| `systemctl is-enabled labcairn-backup.timer` | `enabled` |
| `systemctl is-active labcairn-backup.timer` | `active` |
| `systemctl list-timers labcairn-backup.timer --no-pager` | NEXT `Fri 2027-01-01 00:00:53 CST`; LAST `Thu 2026-12-31 00:02:20 CST` |
| `systemctl show labcairn-backup.service -p Result -p ExecMainStatus -p ExecMainExitTimestamp` | `Result=success`, `ExecMainStatus=0`, `ExecMainExitTimestamp=Thu 2026-12-31 00:02:42 CST` |
| Latest `backup.log` line | `2026-12-31T00:02:42+08:00 backup complete: /srv/labcairn/backups/daily/2026-12-31` |
| Error lines in `backup.log` since 2026-12-16 | **0** |

The last journal run started at `2026-12-31 00:02:20 CST` and finished at
`2026-12-31 00:02:42 CST`. One earlier failure is present in the journal:
the `2026-12-29 00:05:06 CST` run failed in staging with rsync
`No space left on device (28)`, the main process exited with status `11`,
and the unit recorded `Failed with result 'exit-code'`. The script exited
before writing a `backup.log` error line. A rerun on
`2026-12-29 16:16:54-16:17:16 CST` succeeded, and the `2026-12-30` and
`2026-12-31` runs also succeeded.

## 4. Backup script change and retention

| Reading | Value |
|---|---|
| Current `/usr/local/sbin/labcairn-backup` sha256 | `536f9f90fdbbf999433df143173d2935e90500059dcccc2560b6bb2156c98fba` |
| Current size / mtime | `2,838` bytes / `2026-12-29 16:16:43 CST` |
| Recorded 2026-12-16 sha256 | `8aabcc4529c75ed14ebc842c54ca20aa73b058147dbde0d049c1841b2d93c8d0` |
| File matching the recorded sha256 | `/root/labcairn-backup.bak-20261229161642` |

The current script writes only to the local destinations
`/srv/labcairn/backups/daily` and `/srv/labcairn/backups/backup.log`, uses
`sqlite3 .backup` and local `rsync`, and sets `KEEP=3` with pruning both
before and after the daily snapshot. It contains no offsite command or
target. **Retention is therefore three snapshots, not the 30 days described
in the 2026-12-16 record; this record does not edit that earlier record.**
The 2026-12-29 script change is observed by hash and mtime and is not
attributed here.

## 5. Daily backup inventory

`/srv/labcairn/backups/daily` holds three dated directories,
`2026-12-29`, `2026-12-30` and `2026-12-31` (oldest `2026-12-29`, newest
`2026-12-31`), each `1.8G`, `5.3G` total. No directory older than 30 days
is present.

Newest snapshot `/srv/labcairn/backups/daily/2026-12-31`:

| Entry | Mode and owner | Size |
|---|---|---:|
| `accounts.db` | `0640 labcairn:labcairn` | 1,097,728 B |
| `org_23710b05a6ee105b821f364e.db` | `0640 labcairn:labcairn` | 1,085,440 B |
| `org_33b81fc37be7034a0d3478b3.db` | `0640 labcairn:labcairn` | 151,248,896 B |
| `.labcairn/policy.json` | `0640 labcairn:labcairn` | 2,593 B |
| `accounts-workspace/` | `0750 labcairn:labcairn` | 20K |
| `org_23710b05a6ee105b821f364e-workspace/` | `0750 labcairn:labcairn` | 20K |
| `org_33b81fc37be7034a0d3478b3-workspace/` | `0750 labcairn:labcairn` | 1.7G |

The pre-existing directory
`org_23710b05a6ee105b821f364e-workspace/output/01a29c0a-36ea-7bc6-8865-f6f42cbff95f`
is `root:root 0755` from 2026-12-22 and was not changed. The file
`accounts-workspace/.labcairn/session-token` is present as `0600
labcairn:labcairn`, 43 B; its content was not read.

## 6. Restore drill of the 2026-12-31 snapshot

The newest snapshot was copied to a temporary directory under `/tmp` with
mode `0700`, opened read-only, and removed afterwards (confirmed absent).

| Database | `PRAGMA integrity_check` | `PRAGMA foreign_key_check` rows | Tables |
|---|---|---|---:|
| `accounts.db` | `ok` | 0 | 89 |
| `org_23710b05a6ee105b821f364e.db` | `ok` | 0 | 89 |
| `org_33b81fc37be7034a0d3478b3.db` | `ok` | 0 | 89 |

The 89 tables include `sqlite_sequence`; the application-table count is 88.
The 2026-12-16 drill reported 89 tables for the accounts and organization
databases; the current reading is 89 total / 88 application tables on all
three databases.

Workspace trees in the restored copy:

| Tree | Entries | Size |
|---|---|---:|
| `accounts-workspace/` | 1 file, 4 dirs: `.labcairn/session-token` (`0600`, 43 B), `output/00000000-0000-7000-8000-000000000000` | 20K |
| `org_23710b05a6ee105b821f364e-workspace/` | 0 files, 5 dirs: `materials`, `output` with two UUID directories | 20K |
| `org_33b81fc37be7034a0d3478b3-workspace/` | 223 files, 27 dirs: `materials` including `pilot`, `.labcairn/imports`, `providers.json` (`0640`, 1,022 B), `output` with four UUID directories | 1.7G |

`.labcairn/policy.json` is present in the restored copy at `0640`, 2,593 B.
The content of `.labcairn/session-token` was not read.

## 7. Offsite status

No offsite copy exists anywhere observed. No offsite endpoint, credential,
tooling or remote mount is configured: `rclone`, `ossutil`, `aliyun`,
`restic`, `s3cmd` and `sshfs` are absent, no remote mount or remote
`/etc/fstab` entry exists, only `labcairn-backup.service` and
`labcairn-backup.timer` exist for backup, the root crontab contains only
the ACME client job, and the backup service has no extra environment. The
backups exist only on the local `/dev/vda4` partition on the same ECS host.

## 8. ECS storage readings

| Filesystem | Size | Used | Available | Use% |
|---|---:|---:|---:|---:|
| `/` (`/dev/vda3`) | 40G | 31G | 7.1G | 82% |
| `/srv/labcairn/backups` (`/dev/vda4`) | 9.8G | 5.5G | 3.8G | 59% |

`/srv/labcairn` totals 21G:

| Entry | Size | Notes |
|---|---:|---|
| `releases/` | 13G | 22 releases, 550-646M each; current `03da0c1d` 641M, rollbacks `51d28ad1` 646M and `04de74ea` 641M, 19 older releases about 12.1G |
| `backups/` | 5.5G | daily 5.3G; `pre-workspace-rename-20261217T065824Z` 145M; `pre-adopt-20261217T065457Z` 1.1M; log and policy small |
| `hosted/` | 1.8G | `org_33b81fc37be7034a0d3478b3` workspace 1.7G including `materials` 1.6G; `org_33b81fc37be7034a0d3478b3.db` 145M; `accounts.db` 1.1M; `org_23710b05a6ee105b821f364e.db` 1.1M |
| `ops-backups/` | 409M | contents not inspected |
| `python/` | 109M | |
| `secrets/` | 16K | size only |
| `backups.new/` | 4K | |

Other relevant sizes: `/tmp` 1.6G (`materials.tar.gz` 1.3G), `/root` 825M
(`.cache` 677M including `uv` 508M, `.local` 145M), `/var/log` 158M
(`journal` 119M).

Cleanup candidates are listed as observations only; nothing was deleted:
the 19 older releases about 12.1G, `/tmp/materials.tar.gz` 1.3G,
`/root/.cache` 677M, `/var/log/journal` 119M, old pre-rename backups about
146M, and `ops-backups` 409M (contents not inspected).

## 9. What is not claimed

- No cleanup was performed and no file was deleted.
- No restore from offsite was performed; no offsite copy exists.
- No change was made to the backup script; the 2026-12-29 script change is
  observed by hash and mtime and is not attributed.
- No server address, hostname or instance identifier is recorded here.
- No credential value, token or key was read or recorded; the workspace
  session-token entry was observed by name, mode and size only.

## 10. Repository checks

The re-check record is the only file added by this branch.
`docs/ci/external-paths.json` was not changed because no new external path
was named. The branch was verified with the targeted documentation tests,
`scripts/preflight.py` (10 steps OK), the witness ledger from `837b7dc3`
to the branch commit (`LOST -- none`), and `git diff --check`.

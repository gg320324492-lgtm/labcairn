# Hosted backup: a dedicated partition on the same ECS instance

**Date:** 2026-12-24.
**Type:** a dated acceptance record and G3 follow-up to
`docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md` and
`docs/acceptance/hosted-deployment-g3-offsite-consultation-2026-12-24.md`.
**Status:** measured and in place on the production ECS instance. This is
**partition isolation on the same host and the same disk**, not an offsite
copy; the offsite leg of G3 remains blocked as recorded on 2026-12-24. No
credential value and no material content appears here.

## 1. The decision

On 2026-12-24 the owner decided to stop searching for a second host and to
keep the backups on the same Alibaba Cloud lightweight/ECS server, isolating
them in a separate partition. A Chinese decision dialog confirmed creating
the partition from the disk's unallocated tail and mounting it at
`/srv/labcairn/backups`.

## 2. What was done on ECS `MNBS`

| step | reading |
|---|---|
| disk | `/dev/vda`, 50 GiB GPT; `vda3` 39.8 GiB ext4 mounted at `/`; 10.0 GiB unallocated tail |
| GPT repair | `sgdisk -e /dev/vda` moved the backup GPT header to the end of the 50 GiB disk (`sgdisk -v`: no problems; 10.0 GiB free in one segment) |
| partition | `parted -s /dev/vda mkpart primary ext4 40GiB 100%` → `/dev/vda4`, 10 GiB |
| filesystem | `mkfs.ext4 -F -L labcairn-backups /dev/vda4`; UUID `84d7d133-2dfe-47b7-b382-9aeb66fa9811` |
| fstab | `UUID=84d7d133-2dfe-47b7-b382-9aeb66fa9811 /srv/labcairn/backups ext4 defaults,nofail 0 2` |
| mount | `/dev/vda4` at `/srv/labcairn/backups` (`findmnt`: `/dev/vda4 ext4`) |
| migration | daily backups and the one-off backups (`policy-pre-fsfix-20261218.json`, `pre-adopt-20261217T065457Z`, `pre-workspace-rename-20261217T065824Z`) copied to the new partition; ownership `labcairn:labcairn` |
| service | `labcairn.service` active throughout; `labcairn-backup.timer` active; `labcairn-uptime-2026-12-22.service` active |

## 3. The capacity problem and its resolution

The nine daily backups already on `/srv/labcairn/backups/daily` totalled
about 13 GB, so a straight copy into the 10 GiB partition failed with
`No space left on device` during the first attempt. The six oldest daily
directories (`2026-12-16` through `2026-12-21`) were removed before the
migration; the three most recent (`2026-12-22`, `2026-12-23`, `2026-12-24`)
and all one-off backups were kept.

The mount was then swapped, `/etc/fstab` written, `mount -a` run, and
`/usr/local/sbin/labcairn-backup` was run immediately to replace the
2026-12-24 daily directory from live data. The old directory
`/srv/labcairn/backups.old` was removed after verification.

**Retention consequence.** The backup script prunes date directories older
than 30 days, but a 10 GiB partition holds roughly five daily copies at
about 1.8 GB each. The effective retention on this host is therefore
capacity-bound at about five days rather than the script's 30-day rule;
because the backup and the primary hosted root share one disk, this is
same-host redundancy only.

## 4. Measured readings after the change

`df -h` read on 2026-12-24 after the immediate backup run:

| mount | size | used | available | use% |
|---|---:|---:|---:|---:|
| `/` (`/dev/vda3`) | 40G | 21G | 17G | 55% |
| `/srv/labcairn/backups` (`/dev/vda4`) | 9.8G | 2.0G | 7.4G | 21% |

Before the change `/` was 40G with 33G used and 4.6G available (88%), and
`/srv/labcairn/backups/daily` held 13 GB across nine days. Immediately after
the change `/srv/labcairn/backups/daily` held one directory,
`2026-12-24` at 1.8G; `/srv/labcairn/backups/backup.log` recorded the
immediate run at `2026-12-24T02:18:08+08:00`.

Integrity of the fresh `2026-12-24` backup:

| store | `integrity_check` | revision |
|---|---|---|
| `accounts.db` | `ok` | `0047` |
| `org_33b81fc37be7034a0d3478b3.db` | `ok` | `0047` |
| `org_23710b05a6ee105b821f364e.db` | `ok` | `0047` |

Restore drill: `accounts.db` from the fresh backup was copied to a temporary
path under the backup partition and opened read-only with SQLite —
`integrity_check ok`, revision `0047`, 2 account rows. The temporary copy
was deleted immediately after the reading.

Live service readings at the end of the change: `labcairn.service` active,
`labcairn-backup.timer` active, `labcairn-uptime-2026-12-22.service` active,
`https://labcairn.mnb-lab.cn/health` 200. The deployed release remains
`e2426184`.

## 5. What this does not establish

- **No offsite copy.** Both `/srv/labcairn/hosted` and `/srv/labcairn/backups`
  are on `/dev/vda` of the same ECS instance. Loss of the disk, the instance
  or the account loses both; the partition only stops backup growth from
  filling the root filesystem and separates the backup ext4 filesystem from
  the system one.
- No second daily backup has yet been written on the new partition; the
  30-day pruning path and the ~5-day capacity limit are reasoned from the
  script and the measured 1.8 GB/day size, not yet observed over multiple
  days.
- No test of restoring the hosted service directly from the new partition
  was made; the drill checked SQLite readability of one copied store.

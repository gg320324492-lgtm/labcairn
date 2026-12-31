# Hosted ECS safe cleanup (2026-12-31)

**Date:** 2026-12-31.
**Type:** a dated acceptance record. It records the owner-approved safe
cleanup of old release directories, temporary upload residue, the root
cache and archived systemd journals on the hosted ECS server.
**Status:** cleanup completed with the operator's existing read-only SSH key.
No write was made to `/srv/labcairn/hosted`, `/srv/labcairn/secrets` or
`/srv/labcairn/backups`; no server address, hostname, instance identifier,
credential value, token or key is recorded here.

## 1. Approved scope

The owner approved the cleanup on 2026-12-31. The executed scope was:

1. Remove old release directories under `/srv/labcairn/releases` except
   `03da0c1d`, `51d28ad1` and `04de74ea` (19 directories).
2. Remove `/tmp/materials.tar.gz` only; leave every other `/tmp` entry.
3. Clear the contents of `/root/.cache`; keep `/root/.local` and everything
   else under `/root`.
4. Vacuum the systemd journal with `journalctl --vacuum-size=20M` and report
   the before/after `/var/log/journal` size.

The following were explicitly out of scope and not touched:
`/srv/labcairn/backups` (daily snapshots, pre-workspace-rename, pre-adopt,
ops-backups, log and policy), `/srv/labcairn/hosted`,
`/srv/labcairn/secrets`, `/srv/labcairn/python`, `/srv/labcairn/current`,
the three kept releases, `/srv/labcairn/backups.new`, and `/var/log` other
than the journal vacuum.

## 2. Before and after readings

### 2.1 Filesystem usage

| Filesystem | Before | After |
|---|---|---|
| `/` (`/dev/vda3`) | 40G size, 31G used, 7.1G available, 82% | 40G size, 18G used, 20G available, 48% |
| `/srv/labcairn/backups` (`/dev/vda4`) | 9.8G size, 5.5G used, 3.8G available, 59% | 9.8G size, 5.5G used, 3.8G available, 59% |

### 2.2 Directory sizes

| Path | Before | After |
|---|---:|---:|
| `/srv/labcairn` | 21G | 11G |
| `/srv/labcairn/releases` | 13G | 1.9G |
| `/srv/labcairn/backups` | 5.5G | 5.5G |
| `/srv/labcairn/hosted` | 1.8G | 1.8G |
| `/root/.cache` | 677M | 4.0K |
| `/tmp` | 1.6G | 213M |
| `/var/log/journal` | 119M | 37M |

Exact byte readings after cleanup: `/srv/labcairn` `10,577,354,897` B,
`/srv/labcairn/releases` `1,848,376,377` B, `/srv/labcairn/backups`
`5,838,759,096` B, `/srv/labcairn/hosted` `1,895,614,660` B,
`/root/.cache` `4,096` B, `/tmp` `222,848,781` B, `/var/log/journal`
`38,301,696` B.

### 2.3 Freed totals

| Target | Freed |
|---|---:|
| 19 old release directories | 11,221,943,795 B (10.45 GiB; 11.22 GB) |
| `/tmp/materials.tar.gz` | 1,393,521,013 B (1.30 GiB; 1.39 GB) |
| `/root/.cache` contents | 654,750,691 B (0.61 GiB; 0.65 GB) |
| Archived systemd journals | 85,983,232 B (0.08 GiB; 0.09 GB) |
| **Total deleted-target bytes** | **13,356,198,731 B (12.44 GiB; 13.36 GB)** |

The journal vacuum reported `freed 82.0M of archived journals from
/var/log/journal` (119M to 37M by `du -sh`; 124,284,928 B to 38,301,696 B
by `du -sb`).

## 3. Deleted release directories

The following 19 directories were removed from `/srv/labcairn/releases`:

| Release | Size (du) | Bytes (du -sb) |
|---|---:|---:|
| `16e00fd7` | 551M | 520,090,570 |
| `28fa02b7` | 641M | 614,658,531 |
| `3625a7e3` | 641M | 614,673,104 |
| `478de6fb` | 641M | 614,967,305 |
| `4b41aae1` | 641M | 614,746,692 |
| `6a98990e` | 550M | 519,908,017 |
| `70d1a47a` | 555M | 524,688,514 |
| `7f214d2d` | 645M | 618,971,153 |
| `8e5b3bf1` | 641M | 614,562,253 |
| `9935caa5` | 641M | 614,580,446 |
| `b8076ba9` | 641M | 614,634,148 |
| `bcdd9f60` | 641M | 614,562,031 |
| `c111a716` | 641M | 614,917,332 |
| `e2426184` | 646M | 619,006,024 |
| `e985a8d7` | 550M | 519,957,332 |
| `ed346264` | 554M | 523,474,119 |
| `ef31f925` | 640M | 614,032,246 |
| `f1fe749e` | 641M | 614,805,910 |
| `fcb187e4` | 641M | 614,708,068 |

`/srv/labcairn/releases` now contains exactly three directories:
`03da0c1d` (641M; current), `51d28ad1` (646M; rollback) and `04de74ea`
(641M; rollback).

## 4. Other cleanup targets

- `/tmp/materials.tar.gz` (1,393,521,013 B) was removed. No other `/tmp`
  entry was removed; `/tmp` retains its other files and directories.
- `/root/.cache` contents were cleared: the removed top-level entries were
  `ffmpeg-static-nodejs`, `motd.legal-displayed`, `node-gyp`, `pip` and
  `uv`; the cache is now empty (4.0K directory). `/root/.local` and all
  other `/root` entries were kept.
- The systemd journal was vacuumed with `journalctl --vacuum-size=20M`;
  the archived journal files were reduced from 119M to 37M as recorded in
  section 2.

## 5. Kept items and verification

Before and after cleanup, `readlink -f /srv/labcairn/current` was
`/srv/labcairn/releases/03da0c1d`. After cleanup:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/03da0c1d` |
| `systemctl is-active labcairn.service` | `active` |
| HTTPS `GET /health` | HTTP `200` |
| Kept releases `03da0c1d`, `51d28ad1`, `04de74ea` | present |
| `/srv/labcairn/backups` | present, 5.5G, unchanged |
| `/srv/labcairn/hosted` | present, 1.8G, unchanged |
| `/srv/labcairn/secrets` | present |
| `/srv/labcairn/python`, `/srv/labcairn/backups.new`, `/root/.local` | present |

## 6. What is not claimed

- No backup, hosted data or secret was touched. The backup partition usage
  remained 5.5G (59%), and the hosted directory remained 1.8G.
- No restore, offsite check, service restart or configuration change was
  performed.
- No server address, hostname or instance identifier is recorded here.
- No credential value, token or key was read or recorded.

## 7. Repository checks

The cleanup record is the only file added by this commit.
`docs/ci/external-paths.json` was not changed because no new external path
was named. `scripts/check_external_paths.py` reported `every check passed`.
`scripts/preflight.py` passed all 10 steps: ruff check, ruff format check,
mypy --strict, Python witnesses, web lint, web format:check, web typecheck,
web test, web build and shell npm test. `git diff --check` was clean.

# Hosted backup completion and restore drill (G3 follow-up)

**Date:** 2026-12-16.
**Type:** a dated acceptance record and G3 follow-up to
`docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md`. Every reading
and exit status below was measured on 2026-12-16 on the shared production ECS
instance named `MNBS`.
**Status:** local backup completed, corrected and restore-drilled; the offsite
copy remains blocked on an owner-supplied target and credential.

## 1. Scope and safety

The follow-up performed a restore drill into a separate temporary directory,
compared the restored state with read-only snapshots of the live store, and
corrected the server-side backup script so the local copy is complete and
private. It did not change product code, did not restart the LabCairn service,
and did not overwrite `/srv/labcairn/hosted` or either live SQLite database.
No secret value, credential path, server address or instance identifier is
recorded here.

## 2. Baseline drill of the first snapshot

The first snapshot, `/srv/labcairn/backups/daily/2026-12-16`, had been written
at 21:21 local time. Restoring a copy to
`/tmp/labcairn-restore-drill-2026-12-16/restored-existing` and comparing it
with a read-only `.backup` snapshot of the live store showed:

- `PRAGMA integrity_check` on the restored `accounts.db`: `ok`.
- `accounts.db` table counts differed from live in two tables because the
  G7 sign-in activity happened after 21:21: `account_sessions` 7 versus 8 and
  `verification_codes` 2 versus 3. The dump digests differed accordingly
  (`91b7f02aa06cdb08fbcd58de557bcf109f41c80e57d8c99c4dc15d0c62ab6d16` for the
  restored snapshot against
  `e898da760dea5c9718479609435bcc0de5cdaa02af2a16f652e571f721df1d6d` for the
  live snapshot; the file digests were
  `c589f3d5ee387bfafe25e6305a01dc10d13ce7e131264a42765a37aa4262e468` and
  `78d12772c8579966d2f7c1a70c9111bc2620140027e2752d57170ca45caeae52`).
- The organization database was absent from the snapshot because the
  organization was created at 21:36, after the backup.
- The hosted policy file `.labcairn/policy.json` was absent from the snapshot.
- The backed-up accounts workspace was nested one directory level too deep
  (`accounts-workspace/accounts-workspace/...`), diverging from the live
  layout.
- The backed-up database was mode `0644 root:root`, readable by every local
  account, and the workspace parent was mode `0755 root:root`.

## 3. Local backup completion

The server script `/usr/local/sbin/labcairn-backup` was found to have four
defects: `rsync` was invoked without a trailing slash on the source, which
nested each workspace under a directory of the same name; the hosted policy
file was never copied; copied databases and workspace parents inherited root
ownership and world-readable modes; and a same-day rerun wrote into the
existing dated directory instead of replacing it. The original script was
kept at `/root/labcairn-backup.orig-2026-12-16` (SHA-256
`a1c9caed1cd9a7777343896a11f5d4224f2a34543f455d26cb4be802a8cf8768`).

The replacement script was syntax-checked, exercised against a temporary
destination, re-run the same day to confirm idempotence, and then installed:

```
bash -n /root/labcairn-backup.new                                  # exit 0
BACKUP_DEST=/tmp/labcairn-backup-test \
  BACKUP_LOG=/tmp/labcairn-backup-test.log \
  bash /root/labcairn-backup.new                                  # exit 0
BACKUP_DEST=/tmp/labcairn-backup-test \
  BACKUP_LOG=/tmp/labcairn-backup-test.log \
  bash /root/labcairn-backup.new                                  # exit 0
install -o root -g root -m 0755 /root/labcairn-backup.new \
  /usr/local/sbin/labcairn-backup                                 # exit 0
sha256sum /usr/local/sbin/labcairn-backup
# 8aabcc4529c75ed14ebc842c54ca20aa73b058147dbde0d049c1841b2d93c8d0
```

The corrected script builds each day in a private staging directory and swaps
it into place, copies both databases with SQLite `.backup` at mode `0640
labcairn:labcairn`, copies each workspace tree flat with `rsync -a --delete`
at mode `0750 labcairn:labcairn` (preserving file modes inside, including
hidden workspace credentials at `0600`), copies `.labcairn/policy.json` at
mode `0640 labcairn:labcairn`, and prunes only dated directories older than
30 days. The same-day rerun produced the same flat top-level entries with no
nested workspace directory.

The production backup was then run through the installed unit:

```
systemctl start labcairn-backup.service                           # exit 0
systemctl show labcairn-backup.service -p Result -p ExecMainStatus
# Result=success
# ExecMainStatus=0
systemctl is-enabled labcairn-backup.timer                        # enabled
systemctl list-timers labcairn-backup.timer --no-pager
# NEXT: Thu 2026-12-17 00:04:25 CST
```

The resulting `/srv/labcairn/backups/daily/2026-12-16` contains:

| Entry | Mode and owner | Size (bytes) |
|---|---|---|
| `accounts.db` | `0640 labcairn:labcairn` | 1,081,344 |
| `org_33b81fc37be7034a0d3478b3.db` | `0640 labcairn:labcairn` | 1,081,344 |
| `.labcairn/policy.json` | `0640 labcairn:labcairn` | 2,293 |
| `accounts-workspace/` | `0750 labcairn:labcairn` | flat tree |
| `org_33b81fc37be7034a0d3478b3-workspace/` | `0750 labcairn:labcairn` | flat tree |

`backup.log` gained the line `2026-12-16T23:21:01+08:00 backup complete:
/srv/labcairn/backups/daily/2026-12-16`.

## 4. Restore drill of the completed backup

A copy of the production backup was restored to
`/tmp/labcairn-restore-drill-2026-12-16-final/restored` (mode `0700`), and
read-only `.backup` snapshots of the live databases were written to a separate
directory under the same temporary root:

```
D=/tmp/labcairn-restore-drill-2026-12-16-final
mkdir -m 0700 "$D"                                                # exit 0
cp -a /srv/labcairn/backups/daily/2026-12-16 "$D/restored"       # exit 0
sqlite3 "file:/srv/labcairn/hosted/accounts.db?mode=ro" \
  ".backup \"$D/live/accounts.db\""                               # exit 0
sqlite3 "file:/srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3.db?mode=ro" \
  ".backup \"$D/live/org_33b81fc37be7034a0d3478b3.db\""           # exit 0
sqlite3 "file:$D/restored/accounts.db?mode=ro" "PRAGMA integrity_check;" # ok
sqlite3 "file:$D/restored/accounts.db?mode=ro" "PRAGMA foreign_key_check;" # 0 rows
diff <(cd /srv/labcairn/hosted/accounts-workspace && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) \
     <(cd "$D/restored/accounts-workspace" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) # exit 0
diff <(cd /srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3/workspace && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) \
     <(cd "$D/restored/org_33b81fc37be7034a0d3478b3-workspace" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) # exit 0
```

The restored copy and the live snapshot were compared:

| Check | `accounts.db` | `org_33b81fc37be7034a0d3478b3.db` |
|---|---|---|
| Restored `PRAGMA integrity_check` | `ok` | `ok` |
| Restored `PRAGMA foreign_key_check` rows | 0 | 0 |
| Tables compared | 89 | 89 |
| Per-table count differences | 0 | 0 |
| Restored `.dump` SHA-256 | `e898da760dea5c9718479609435bcc0de5cdaa02af2a16f652e571f721df1d6d` | `0a2ec1536ec177b78944d7f5c13797a331cc78e68faa4e73d888848848100f80` |
| Live snapshot `.dump` SHA-256 | `e898da760dea5c9718479609435bcc0de5cdaa02af2a16f652e571f721df1d6d` | `0a2ec1536ec177b78944d7f5c13797a331cc78e68faa4e73d888848848100f80` |
| Backup file SHA-256 | `78d12772c8579966d2f7c1a70c9111bc2620140027e2752d57170ca45caeae52` | `d9ebc4f63ae5c828e91fd192243796508b8566670a24cad4833ecf7bcb160970` |

The restored workspaces matched the live trees file-for-file by SHA-256, and
the restored `.labcairn/policy.json` matched the live file at
`56b21bf8d6786bdb99e170ac0d50513b16999e465ff6ea6461c99b9fe761ce8b`. The live
database file modification times were unchanged after the drill, the
LabCairn service read `active`, and `GET http://127.0.0.1:8100/health`
returned `{"status":"ok",...}`.

The temporary drill directories and the script staging file were removed
afterward (`rm -rf ...`, exit 0); the original script copy under `/root` was
retained for rollback.

## 5. Offsite / OSS status and blocker

No offsite target was supplied for this follow-up. On the server,
`rclone`, `aliyun`, `ossutil`, `restic` and `s3cmd` are absent, no
corresponding credential configuration file exists, and the LabCairn service
environment names no OSS or remote-backup target. `gpg` and `zstd` are
present. The local backup therefore remains a single copy on the same host
and disk, which does not satisfy an offsite durability requirement.

To unblock, the owner must supply an offsite target (for example an OSS
endpoint, bucket and key prefix, or an equivalent remote host) together with
a least-privilege write credential installed outside the repository. The
offsite upload, retention and restore-from-offsite test have not been
configured or performed and are recorded as open until that target is
supplied.

**Pointer, 2026-12-17:** the owner accepted the same-host arrangement for the
initial small trial and asked that its risk be recorded explicitly; see
`docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md`. This is
same-host redundancy, not offsite backup, and a true offsite target remains
deferred until the conditions stated in that record hold.

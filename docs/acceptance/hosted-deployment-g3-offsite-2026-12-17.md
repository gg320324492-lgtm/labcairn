# Hosted deployment G3: offsite backup target, credential and authorization not supplied

**Date:** 2026-12-17.
**Type:** a dated acceptance record and G3 follow-up to
`docs/acceptance/hosted-backup-restore-drill-2026-12-16.md`. Nothing was
installed, configured, uploaded or changed on any server; what this record
measures is the state of the offsite half of gate G3 and lists the inputs the
owner must supply before an offsite copy can be configured.
**Tree:** branch `claude/blissful-snyder-9c0b90`, a worktree over `c94354dc`
(`main`). This record is the only repository change. The backup record it
follows lives on local branch `claude/fervent-kilby-900caf`, whose head is not
yet on `main`; it was read from that branch and not modified.
**Status:** blocked at G3 for the offsite copy. The local daily backup timer
and its restore drill stand as recorded on 2026-12-16; the offsite copy is not
configured. No SSH session was opened by this card, no server file was read or
changed, no tool was installed, and no credential was read, printed, copied or
invented. No secret value appears in this record.

## 1. What G3 requires for the offsite copy

`docs/plans/hosted-deployment-execution-plan-2026-12-15.md` §3 names G3
(*"hosted root and backup destination chosen"*) as the gate for Stage 12,
which `docs/plans/hosted-deployment-checklist-2026-12-13.md` and plan §16
describe as daily backups with 30-day retention, a destination outside the
hosted root and, if the owner chooses, off the host.

The owner-supplied inputs it depends on are §2 item 16 (*"Backup destination,
retention confirmation (30 days), off-site copy and encryption decisions"*)
and §19 item 13 (*"The backup destination, the 30-day retention confirmation,
and any off-site copy and encryption decisions"*). The execution plan of
2026-12-15, in its own gate table, records the off-site copy as not supplied.

The 2026-12-16 drill record (§5, *Offsite / OSS status and blocker*) records
the server side of the blocker at that date: no offsite target was supplied;
`rclone`, `aliyun`, `ossutil`, `restic` and `s3cmd` are absent on the server;
no corresponding credential configuration file exists; the LabCairn service
environment names no OSS or remote-backup target; `gpg` and `zstd` are
present; and the local backup is a single copy on the same host and disk,
which does not satisfy an offsite durability requirement.

## 2. What was measured on 2026-12-17

- The plan at `c94354dc`: §2 item 16, §3's gate table, §16, and §19 item 13.
- The checklist at `c94354dc`, including its backup and off-site lines.
- The drill record at local branch `claude/fervent-kilby-900caf` §5 and the
  dated follow-up pointer in
  `docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md` §6.
- This card's brief, the shared notes folder (including the G5 and G6 blocked
  handovers of 2026-12-17) and the repository records: none contains an
  owner-supplied offsite target type, bucket or path, credential path,
  encryption or retention policy, or dated production authorization.
- On the development machine, a name-only listing of the local secrets
  directory and of the deployment staging directory: the secrets directory
  holds only the five entries already recorded for other purposes and no
  remote-backup credential; the staging directory holds only two release
  archives and `webdist/`. No file content was opened and no path is added to
  the external-path ledger because this record names none.
- The server state is the 2026-12-16 reading quoted above; this card did not
  open an SSH session and did not re-measure it.

Nothing was supplied and no input was inferred or invented.

## 3. What is missing, exactly

1. **Target type and endpoint.** Which remote store the offsite copy goes to
   — for example Alibaba Cloud OSS, an S3-compatible bucket, or another remote
   host — and its endpoint/region. The drill record names the example
   (`OSS endpoint, bucket and key prefix, or an equivalent remote host`) and
   leaves the choice to the owner.
2. **Bucket and path prefix** that the copy lands under on the remote store,
   including whether each dated snapshot keeps its own directory.
3. **Credential path and scope.** A least-privilege write credential
   installed outside the repository and named by path only (never by value),
   with the access scope the owner grants — for example write-only to the
   chosen bucket/prefix, or read/write if restore-from-offsite is to run
   under the same credential. The owner must also state whether the credential
   file is installed on the server by the owner or by an authorized session,
   and where it lives.
4. **Encryption and key custody.** Whether the offsite copy is encrypted
   before upload (the server has `gpg` and `zstd`), the algorithm or tool, and
   where the key lives and who holds a copy. If unencrypted, an explicit dated
   decision saying so.
5. **Retention and versioning policy for the offsite copy.** The local
   retention is confirmed at 30 days; the owner must state the offsite
   retention, whether the remote bucket has versioning or lifecycle rules,
   and whether pruning on the remote side is done by the backup job or by a
   bucket lifecycle rule.
6. **Upload cadence and failure handling.** Whether the offsite upload runs
   inside the existing daily backup script/timer or as a separate unit, and
   whether a failed upload leaves the local backup intact and is logged and
   surfaced.
7. **Dated explicit production authorization.** Written authorization naming
   the shared ECS instance `MNBS`, whatever tool installation the chosen
   target needs (none of `rclone`, `aliyun`, `ossutil`, `restic`, `s3cmd` is
   installed), any edit to the backup script or a new systemd unit/timer, the
   test upload, and a restore-from-offsite verification into a temporary
   directory without touching live data.
8. **Tool choice or permission to choose it.** The owner may name the tool or
   authorize choosing one for the supplied target type.

## 4. What this card did not do

No tool was installed on any machine. No server file, unit, timer, environment
file or backup script was edited. No test upload, download or restore was run,
because there is no target or credential to run it against. No file on the
`claude/fervent-kilby-900caf` branch was modified; this record is the dated
G3 follow-up pointer for the batch. No push, pull request, CI run or merge was
performed; the commit is local on `claude/blissful-snyder-9c0b90`.

## 5. State of gate G3

The local daily backup (`/srv/labcairn/backups/daily/2026-12-16`), its 30-day
pruning and its restore drill are complete as recorded on 2026-12-16. The
offsite copy remains open until the inputs in §3 are supplied; until then the
backup remains a single copy on the same host and disk.

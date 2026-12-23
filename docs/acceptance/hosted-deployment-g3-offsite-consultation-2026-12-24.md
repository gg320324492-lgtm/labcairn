# Hosted deployment G3 offsite: owner consultation held, the endpoint is still not supplied

**Date:** 2026-12-24.
**Type:** a dated acceptance record and G3 follow-up to
`docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md` and
`docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md`. This record
logs the owner consultation of 2026-12-24, what it supplied, what it did not,
and why the offsite leg of G3 remains blocked. Nothing was installed, no
SSH session was opened, no server file was read or changed, no credential
was read or printed, and no parameter was inferred. No secret value and no
material content appears in this record.

## 1. What was asked on 2026-12-24

In two rounds, in Chinese, through the decision dialog, the card asked for
every input the 2026-12-17 record lists in its §3:

1. The offsite target type and endpoint — Alibaba Cloud OSS, an
   S3-compatible store, or a second remote host — together with bucket and
   path prefix and the credential path (path only, outside the repository).
2. The tool: `rclone`, `rsync` over SSH, authorization to choose, or none.
3. Encryption and key custody (the server has `gpg` and `zstd`), and the
   offsite retention, versioning, upload cadence and failure handling.
4. Dated explicit production authorization for the shared ECS instance
   `MNBS` (`60.205.93.8`): read-only connectivity check, a full drill
   including tool installation and one upload, or none.

## 2. What the owner supplied

- **Tool: `rsync` over SSH.** Chosen in the first round.
- **Production authorization: the full drill.** The owner approved tool
  installation, script or unit edits, one dated upload, and integrity
  verification of the offsite copy, in the first round.

## 3. What is still missing

- **The target endpoint, which round two asked to clarify.** The first round
  answered the target question with "the current Alibaba Cloud lightweight
  server". The production host *is* the current Alibaba Cloud lightweight
  server (`MNBS`, `60.205.93.8`), so that answer names the machine the copy
  would already be on, which is the same-host arrangement recorded on
  2026-12-17 as redundancy and not offsite. Round two asked whether the
  intended target is a *second* lightweight server and requested its
  address, SSH user and destination path; the owner answered "not supplied
  for now".
- **Encryption specifics.** Whether the copy is encrypted at rest, with
  `gpg` or `zstd`, and where the key lives — round two answered "not
  supplied for now".
- **Retention and cadence values.** Offsite retention days or versions,
  upload frequency and failure handling — round two answered "not supplied
  for now".
- **Credential path and scope.** Named by path only, outside the
  repository; not supplied, and none read.

Without an endpoint there is no target to configure, and the approved
authorization has no object to act on. The card therefore stopped at
**waiting for the owner to supply the G3 inputs**, as its brief requires, and
did not install a tool, open an SSH session, contact any external service,
or guess any parameter.

## 4. What was measured

- The 2026-12-17 record's §3 list, re-read in full on 2026-12-24.
- The same-host decision record of 2026-12-17, which states that G3's offsite
  leg remains deferred for want of a second host or an object-storage target.
- The handoff's G3 entry (`docs/handoff/CURRENT.md`, 2026-12-22 section),
  which records the same block.
- The two decision-dialog rounds themselves: first-round answers (tool,
  authorization) and second-round answers ("not supplied for now" for
  endpoint, encryption and retention).
- No server state was re-measured: no SSH session was opened by this card.

## 5. State of the gate

G3's offsite copy remains **blocked, awaiting owner-supplied inputs**. The
local daily backup, its 30-day retention and the 2026-12-16 restore drill
stand as recorded; the same-host risk stands as recorded on 2026-12-17. The
two inputs the owner did give — `rsync` over SSH as the tool and a full
drill authorization — are recorded here so the next card does not re-ask
them; everything else in §3 of the 2026-12-17 record is still missing,
unchanged by this consultation.

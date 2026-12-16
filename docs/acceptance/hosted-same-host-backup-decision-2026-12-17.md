# Hosted backup decision: same-host redundancy accepted for the initial trial

**Date:** 2026-12-17.
**Type:** a dated owner decision record and G3 follow-up to
`docs/acceptance/hosted-backup-restore-drill-2026-12-16.md` and
`docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md`.
**Status:** decision recorded; no server was contacted or changed by this
record, no tool was installed, and no secret value appears here.

## 1. The decision

On 2026-12-17 the owner clarified that the backup destination proposed for the
initial small trial is **the same current lightweight/ECS server**, not a
second machine. The owner accepts this same-host arrangement for the initial
small trial and asks that the risk be recorded explicitly here.

The arrangement in place on the production ECS instance is:

- primary hosted root: `/srv/labcairn/hosted`;
- daily local backups: `/srv/labcairn/backups/daily/<date>`, written by the
  server backup script and timer, pruned after 30 days;
- a restore drill of the completed backup that passed on 2026-12-16, as
  recorded in `docs/acceptance/hosted-backup-restore-drill-2026-12-16.md`.

**This is same-host redundancy, not an offsite backup.** The primary data and
its only backup copies live on one server and one disk. Nothing is copied to a
second host, a different region, or an object store. Gate G3's offsite copy
remains deferred until a second host or an object-storage target is available;
the missing owner-supplied inputs are listed in
`docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md` §3.

## 2. What the same-host backup protects against

- Accidental deletion or overwrite of hosted files, workspaces or SQLite
  databases by a bad release, an operator mistake or application error, within
  the 30-day retention window.
- Database corruption or a bad write, recovered from the daily SQLite `.backup`
  snapshot (verified by the 2026-12-16 restore drill).
- A failed upgrade or migration, rolled back to the previous day's copy.
- A single lost or damaged file inside the hosted root, restored from the
  dated copy.

## 3. What the same-host backup does NOT protect against

The backup shares the host, the disk and the cloud account with the primary
data. It therefore does **not** protect against:

- **host failure** — the instance stopping, crashing or being rebuilt loses
  both the primary data and every backup;
- **disk failure** — a failed or corrupted root volume takes the backups with
  it;
- **account-level deletion or compromise** — loss of the cloud account,
  release of the instance, or an account-level action removes both copies;
- **ransomware or destructive malware** — code running with sufficient
  privilege on the host can encrypt or delete the backup directory as well as
  the primary data;
- **availability-zone or regional failure** — an outage of the zone or region
  holding the instance takes the host and its backups together.

It is also a single copy on a single medium: failure of the 30-day retention,
the timer, or the disk's integrity is not caught by this arrangement alone.
The restore drill of 2026-12-16 shows the local backup is restorable; it does
not turn this into offsite durability.

## 4. When a true offsite target becomes mandatory

A true offsite target (a second host, another region, or object storage with
its own credentials, encryption and retention) becomes mandatory when any of
the following holds:

- **trial expansion** — the pilot moves beyond the initial small trial to
  broader use or more users;
- **real user data volume** — the hosted instance holds real user data whose
  loss would be unacceptable to the owner or to the users;
- **owner policy** — the owner decides that the risk is no longer acceptable
  for the current use;
- any change that would make the single-host loss a business or contractual
  failure.

Until one of these conditions holds, the owner accepts the same-host risk
explicitly and the offsite item stays deferred rather than silently dropped.

## 5. Relationship to the G3 records

- `docs/acceptance/hosted-backup-restore-drill-2026-12-16.md` §5 records the
  offsite blocker; its dated pointer names this decision.
- `docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md` records the
  missing offsite inputs; it was not modified here because it is not yet on
  `main`, and this note is its companion owner decision.
- `docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md` §6 carries a
  dated pointer to this decision.

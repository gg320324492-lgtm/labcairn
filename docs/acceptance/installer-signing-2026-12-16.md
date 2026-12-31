# Installer signing: certificate not supplied, the four open items restated as blocked

**Date:** 2026-12-16.
**Type:** a dated acceptance record. Nothing new was installed, signed or
measured against a certificate on this date; what this record measures is
the state of the ask and of the machine's readiness to answer it.
**Tree:** branch `claude/angry-bose-e5dbff`, a worktree over `667fd1ea`
(`origin/main`). The record is the only repository change.
**Status:** measured in one respect only — the absence of a supplied
certificate. No push, no pull request, no CI run started by this card, no
external model request. No certificate material and no secret ever entered
the repository, and none was read.

## 1. What question this answers

`docs/acceptance/packaged-ui-2026-12-12.md` §6 and
`docs/acceptance/real-window-2026-12-14.md` §7 both leave four items
unverified: code signing, SmartScreen, an elevated per-machine install, and
a fresh-machine install. A measurement card was opened on 2026-12-16 to
close them when the owner supplies a code-signing certificate by local
path, with the password or secret also supplied by path and never read into
the record. This record states where that ask stands and what remains true.

## 2. What was measured

Two things, both on 2026-12-16 on this machine.

**The certificate was not supplied.** The places a supplied path could
reach a session were checked, and none carried one:

- the card's own hand-off, which names the two records and the rule but
  supplies no path;
- the machine's Desktop directory (`C:/Users/pc/Desktop`), listed and
  filtered for certificate-file names (`*.pfx`, `*.p12`, `cert`, `sign`,
  `key`, `secret`) — no certificate file, and no note naming a path;
- `E:/labcairn-local/secrets/`, the project's standing directory for
  material that stays outside the repository — it holds five files (an
  approval record and four API-key files), none a code-signing certificate
  and none naming a certificate path;
- the repository's records (`docs/acceptance/`, `docs/plans/`,
  `docs/audit/`, `docs/adr/`, searched for `certificate`, `signtool`,
  `pfx`): every mention is a statement that the installer is *unsigned* or
  that signing was skipped — none names a certificate path the owner holds;
- the side-session notes folder for this group of sessions, including the
  2026-11-25 signature-prep note and the 2026-12-14 hand-over — no
  certificate path in any of them.

Asked directly, the owner answered on 2026-12-16 that no certificate is
available: **the signing items are restated as blocked, not measured.**

**The current unsigned state was re-read, not re-derived.** The last
installer this project built is the one
`docs/acceptance/real-window-2026-12-14.md` §4 describes: per-user NSIS,
version `0.1.0`, unsigned, built from that tree. The signature status of a
file on disk can be read without any certificate:

```
# <dist> is E:/labcairn-local/dist/packaged-ui-20261214
Get-AuthenticodeSignature '<dist>/LabCairn Setup 0.1.0.exe'
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The 2026-11-25 drill (`docs/acceptance/LC-P3-05-v010-install-drill-2026-11-25.md`)
already measured the answer on an installer of the same build chain:
`NotSigned`, with no signer certificate. Nothing in the tree since then
adds signing to the build, so the state carries forward — and the drill's
Mark-of-the-Web observation carries with it: installers built on this
machine carry no `Zone.Identifier` stream, so **no SmartScreen prompt was
raised and none was observed** in any walk to date; the behaviour of a
*downloaded* installer is what signing and SmartScreen measurement will
need.

## 3. What each of the four items now says

| item | state as of 2026-12-16 | what unblocks it |
|---|---|---|
| Code signing | **blocked — no certificate.** Every installer to date is `NotSigned` (measured 2026-11-25, W28; build chain unchanged since). | The owner supplies the certificate's local path and the password/secret's local path. `signtool sign /fd SHA256 /tr <RFC3161 TSA> /td SHA256` or electron-builder's `win.certificateFile`/`certificatePassword` read them by path; neither the password nor the certificate bytes are ever printed or recorded. |
| SmartScreen | **blocked with signing** — an unknown-publisher installer is the whole question. The one observation on file (no Mark-of-the-Web on locally-built installers, so no prompt raised) does not reach the downloaded-file case. | A signed installer, then a download of it over a browser, then the reputation state read after first run. Reputation accrues with install volume and time even under a valid signature; a single-machine reading is a point sample and the record will say so. |
| Elevated per-machine install | **blocked — not attempted, and the package is per-user NSIS.** `docs/acceptance/real-window-2026-12-14.md` §7 states this. | The owner's explicit authorization to run an elevated install on this machine, plus a decision (if signing is still blocked) to measure it over the unsigned installer anyway — elevation and signing are separable, and one does not need the other. |
| Fresh-machine install | **blocked — no second machine reachable from this session.** The 2026-11-25 drill's baseline had the owner's userData present; no arm was a genuinely empty machine. | A second Windows machine or a clean VM whose credentials the owner supplies, with the installer transferred to it (which, on any transfer path that marks the file, is itself the SmartScreen measurement). |

## 4. What this record does not claim

- It does not claim the installer is signed or that Windows treats it as
  trusted — the opposite is on file, measured.
- It does not claim SmartScreen shows any particular prompt — the
  downloaded-file case has never been observed on this project's installer.
- It does not claim an elevated install works or fails — none was run.
- It does not claim a fresh-machine install works or fails — none was run.
- It does not claim the certificate exists in any particular place, only
  that the places a supplied path reaches were checked and none carried it.

## 5. External paths named here

`E:/labcairn-local/secrets/` and
`E:/labcairn-local/dist/packaged-ui-20261214/` — both already carried in
`docs/ci/external-paths.json`; no new path is named, so no ledger rebuild
was needed. Confirmed by a build with `--read-at` left at this date: the
two records' sites stay resolved.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

# Phase 4 baseline record — every installer identity this machine holds

**Date:** 2026-12-06.
**Type:** the tagged baseline record `LC-P4-G0-baseline-freeze.md` §3 asks
for — one record carrying, per Phase 4 §10, each version's installer
identity: version and source commit, installer sha256 and size, data and
API compatibility, new capabilities, fixes, open limits and rollback.
**Scope:** the installers that actually exist under `E:\labcairn-local\`
on this machine. Nothing here is a plan and nothing here is a guess:
every digest and byte count was measured on 2026-12-06 with the commands
quoted beside it, and every identity that no record names is written
"not recorded".

**Why this record exists.** `LC-P4-G0-baseline-freeze.md` §3 froze the
code baseline, the baseline installer lineage, the reference hosts and
the suite baseline, and left one completion condition open: the tagged
baseline record. This file closes it. The ticket's closure basis is in
§5 below.

**The repository carries no installer.** Every artifact lives outside
the tree, under `E:\labcairn-local\`, and this record cites the paths
so a reader can re-measure them. Re-measuring is the check: the
measurements in §1 agree with the records that named these installers
before, and §3 lists each agreement.

---

## 1. The identities, measured

Every row was produced on 2026-12-06 by `sha256sum` and `stat -c '%n %s'`
over the file named. The commands, verbatim:

```
cd E:/labcairn-local/dist
sha256sum "v0.1.0/LabCairn Setup 0.0.3.exe" \
          "v0.1.0-aligned/LabCairn Setup 0.1.0.exe" \
          "native-surface-20261205/LabCairn Setup 0.1.0.exe"
stat -c '%n %s' "v0.1.0/LabCairn Setup 0.0.3.exe" \
          "v0.1.0-aligned/LabCairn Setup 0.1.0.exe" \
          "native-surface-20261205/LabCairn Setup 0.1.0.exe"
```

```
cd E:/labcairn-local
sha256sum "p308-trial-run/installer-0.0.3/LabCairn Setup 0.0.3.exe" \
          "p307-nsis-arms/dist-0.0.2/LabCairn Setup 0.0.2.exe"
stat -c '%n %s' "p308-trial-run/installer-0.0.3/LabCairn Setup 0.0.3.exe" \
          "p307-nsis-arms/dist-0.0.2/LabCairn Setup 0.0.2.exe"
sha256sum "p307-nsis-arms/dist/LabCairn Setup 0.0.1.exe" \
          "p308-trial-run/installer/LabCairn Setup 0.0.2.exe" \
          "p308-trial-run/installer/LabCairn Setup 0.0.1.exe" \
          "phase3-g1-evidence/installer-build-2026-11-11/dist/LabCairn Setup 0.0.0.exe"
stat -c '%n %s' "p307-nsis-arms/dist/LabCairn Setup 0.0.1.exe" \
          "p308-trial-run/installer/LabCairn Setup 0.0.2.exe" \
          "phase3-g1-evidence/installer-build-2026-11-11/dist/LabCairn Setup 0.0.0.exe"
```

| version | installer | sha256 (measured 2026-12-06) | bytes (measured) | on disk |
|---|---|---|---|---|
| 0.0.0 | `LabCairn Setup 0.0.0.exe` | `da483fd949efba5e603bd8b47d0f57dfedd26f61b6469c69a59dac3e6e1241ea` | 124,536,512 | `E:\labcairn-local\phase3-g1-evidence\installer-build-2026-11-11\dist\` |
| 0.0.1 | `LabCairn Setup 0.0.1.exe` | `79b7f0bd21b741243dfd59f86419ccacabd279a0c943b0ac55213c1654764ed3` | 234,466,054 | `E:\labcairn-local\p308-trial-run\installer\` (byte-identical copy in `build-dist\`, same digest re-measured) |
| 0.0.2 | `LabCairn Setup 0.0.2.exe` | `8d38177b5638e7b85f7b505438ab3321586c4320f21258f0b3da5275785cbda1` | 354,088,311 | `E:\labcairn-local\p307-nsis-arms\dist-0.0.2\` and `E:\labcairn-local\p308-trial-run\installer\` (same digest at both paths) |
| 0.0.3 (baseline lineage) | `LabCairn Setup 0.0.3.exe` | `681607c7de0a2963016ff461e8999cef4fda369fa27b896475b70f6466874588` | 354,088,228 | `E:\labcairn-local\p308-trial-run\installer-0.0.3\` |
| 0.0.3 (v0.1.0 tree, name not aligned) | `LabCairn Setup 0.0.3.exe` | `32bca39169e5c21b90c982edd7ad38a7c9be1a68b5961e8383e46ec14ec4a85c` | 354,229,356 | `E:\labcairn-local\dist\v0.1.0\` (removed in the owner-approved 2026-12-31 cleanup) |
| 0.1.0 (version-aligned) | `LabCairn Setup 0.1.0.exe` | `dc29e794e40c06cfe3b41acf16696699bcf1c6d69de86941b0b15fd31e284a7c` | 354,236,364 | `E:\labcairn-local\dist\v0.1.0-aligned\` (removed in the owner-approved 2026-12-31 cleanup) |
| 0.1.0 (native-surface, 2026-12-05) | `LabCairn Setup 0.1.0.exe` | `a021ca3957828af24191ab3f94e14cd05f029feb071a1ff47d8438a550e0a6a6` | 233,658,482 | `E:\labcairn-local\dist\native-surface-20261205\` (removed in the owner-approved 2026-12-31 cleanup) |

All seven are unsigned NSIS per-user installers; none carries a code
signing certificate. The two 0.0.3 rows and the two 0.1.0 rows are
**different bytes under the same file name** — the file name is not an
identity, the digest is.

---

## 2. Per version, the §10 fields

### 2.1 0.0.0 — the first packaging run (built 2026-11-11)

- **Version and source commit:** version `0.0.0`; source commit **not
  recorded** — `docs/acceptance/LC-P3-05-shell-skeleton-2026-11-10.md`
  measures the artifact (its sha256 and byte count match §1) but names no
  commit it was built from.
- **Installer identity:** sha256 `da483fd9…`, 124,536,512 B (measured
  2026-12-06, §1). Unsigned; the build printed "default Electron icon
  is used", and the signature read `NotSigned` on both the installer and
  the unpacked executable (per the shell-skeleton record, measured
  2026-11-11).
- **Data and API compatibility:** **not recorded.** The migration chain
  this tree family carries ends at `0023_position_anchors.py` (measured
  in the tree at `7a44f569` and `da433d5a` on 2026-12-06:
  `git ls-tree --name-only <commit>:migrations/versions | tail -1` →
  `0023_position_anchors.py`), but which tree 0.0.0 itself packaged is not
  recorded.
- **New capabilities:** the first packaging of the shell skeleton — the
  Electron main process, supervisor, window, preload and config, with
  `resources/web-dist` carrying the three bundle files byte for byte
  (per the shell-skeleton record, measured 2026-11-11).
- **Fixes:** none recorded.
- **Open limits:** not recorded for this version.
- **Rollback:** not recorded as a statement; the artifact is a
  per-user NSIS installer whose uninstaller removes the install (the
  uninstall path is exercised in later drills, §2.2 onward).

### 2.2 0.0.1 — the drill installer (drilled 2026-11-20)

- **Version and source commit:** version `0.0.1`; source commit
  `da433d5a3f497ed9b64e3cce978289cee72a55c1` — as recorded in
  `docs/acceptance/LC-P3-08-review-2026-11-22-readerB.md` ("the
  protocol's row-8 output file still carries the 0.0.1 identity
  (`79b7f0bd…`, 234 466 054 B, `da433d5…`"). The digest and byte count
  re-measure to §1.
- **Installer identity:** sha256 `79b7f0bd…`, 234,466,054 B (measured
  2026-12-06, §1). Unsigned.
- **Data and API compatibility:** migration chain head
  `0023_position_anchors.py` at the recorded source commit (measured
  2026-12-06); **58-route-era API not yet** — 31 route decorators in
  `src/labcairn/api/routes.py` at `da433d5a` (`git show
  da433d5a:src/labcairn/api/routes.py | grep -c '^@router'` →
  `31`, measured 2026-12-06).
- **New capabilities:** not recorded as a list for this version.
- **Fixes:** none recorded.
- **Open limits:** not recorded for this version.
- **Rollback:** the clean Windows drill of 2026-11-20
  (`docs/acceptance/LC-P3-05-clean-windows-drill-2026-11-20.md`) ran
  this installer's install and removal; the record is the evidence the
  uninstall path works.

### 2.3 0.0.2 — the trial package (trial arms 2026-11-21/22)

- **Version and source commit:** version `0.0.2`; source commit
  `b90e2b53d4aab79f4ec36a3e15a17537b8c7bbeb` — as recorded in
  `docs/acceptance/LC-P3-08-exit-decision-2026-11-22.md` ("built from
  main b90e2b53…", matching `installer/SHA256SUMS.txt` and
  `BUILD-SOURCE.txt`).
- **Installer identity:** sha256 `8d38177b…`, 354,088,311 B (measured
  2026-12-06, §1, at both on-disk paths).
- **Data and API compatibility:** migration chain head
  `0023_position_anchors.py` at the recorded source commit (measured
  2026-12-06); 31 API routes at that commit (measured 2026-12-06).
- **New capabilities:** the trial package the T0 precondition arms
  measured — four arms PASS
  (`T0-PRECONDITION-RECORD-0.0.2-20261121.md`, sha256 `466f3cd0…`).
- **Fixes:** none recorded for this version.
- **Open limits:** the trial-distribution record still carried the
  0.0.1 identity with result fields unfilled — recorded as finding C-09
  in `docs/acceptance/LC-P3-08-review-2026-11-22-1.md`.
- **Rollback:** no version-record statement; the 0.0.2→0.1.0 in-place
  upgrade over a 0.0.2 install is arm 3 of the 2026-11-25 drill
  (`docs/acceptance/LC-P3-05-v010-install-drill-2026-11-25.md` §3).

### 2.4 0.0.3 — the baseline installer lineage (smoked 2026-11-22)

This is the lineage `LC-P4-G0-baseline-freeze.md` §3 freezes as
**baseline installer lineage: 0.0.3**.

- **Version and source commit:** version `0.0.3`; source commit
  `ce1f2f086421ceeea50b66cf6eb687cdc13ce595` — as recorded in
  `docs/acceptance/LC-P3-08-exit-decision-2026-11-22.md` and the G0
  ticket itself ("built from `ce1f2f0…`").
- **Installer identity:** sha256 `681607c7de0a2963016ff461e8999cef4fda369fa27b896475b70f6466874588`,
  354,088,228 B (measured 2026-12-06, §1). Unsigned.
- **Data and API compatibility:** migration chain head
  `0023_position_anchors.py` — verified in the artifact itself, not
  only the tree: `ls
  E:/labcairn-local/p308-trial-run/installer-0.0.3/win-unpacked/resources/backend/labcairn/migrations/versions/`
  → last `.py` entry `0023_position_anchors.py` (measured 2026-12-06).
  31 API routes at the source commit (measured 2026-12-06).
- **New capabilities:** carries the tree-walking strip stage
  (`ce1f2f0`, `src/labcairn/editing/strip.py`) — the product fix for the
  strip-stage OOXML malformation Word 2019 refused, witnessed by seven
  tests in `tests/test_editing_strip.py` and dual-host reopen without a
  repair prompt (per the exit decision and the review record).
- **Fixes:** the strip-stage malformation (finding C-01 of
  `docs/acceptance/LC-P3-08-review-2026-11-22-1.md`).
- **Open limits:** none recorded against this installer beyond the
  trial's own findings; the trial's exit statement is in the exit
  decision.
- **Rollback:** install / HKCU registration / `shell-env`
  materialisation / uninstall smoke passed 2026-11-22 (per the exit
  decision, Field 8). The uninstaller is the rollback.

### 2.5 0.0.3 (v0.1.0 tree, name not aligned) — drilled 2026-11-25

- **Version and source commit:** file name and product version line
  read `0.0.3`; the bytes are the **Phase 4 merged tree's**, packaged
  before the shell's manifest was aligned to the workbench's version.
  **Source commit: not recorded** — no record names the commit this
  artifact was built from. The tree evidence is recorded: the packaged
  migration chain ends at `0030_rule_sharing.py` (`ls
  E:/labcairn-local/dist/v0.1.0/win-unpacked/resources/backend/labcairn/migrations/versions/`
  → `0030_rule_sharing.py`, measured 2026-12-06), which is the Phase 4
  merged-tree family (`bc249433`, `fc73386` both carry that head), and
  `docs/handoff/CURRENT.md` describes it as "a real Windows installer
  built and measured from the merged tree … with the frozen backend and
  the copy the installer carries measuring the same tree digest". No
  commit is named, so the field stays open. This path was removed in the owner-approved 2026-12-31 cleanup.
- **Installer identity:** sha256 `32bca39169e5c21b90c982edd7ad38a7c9be1a68b5961e8383e46ec14ec4a85c`,
  354,229,356 B (measured 2026-12-06, §1). Unsigned.
- **Data and API compatibility:** packaged migration chain head
  `0030_rule_sharing.py` (measured in the artifact, 2026-12-06); the
  API surface of the Phase 4 merged tree — 58 endpoints at `bc249433`
  and `fc73386` (`grep -c '^@router'` → `58`, measured 2026-12-06).
- **New capabilities:** the Phase 4 batch merge tree, packaged and
  frozen — the delivery loop, multi-source index and rule sharing
  described in `docs/releases/v0.1.0.json` §added, at the tree the
  release record re-anchored to.
- **Fixes:** the version-line finding of the drill this bytes ran in:
  an operator could not tell a v0.1.0 installation from a 0.0.3 one,
  because the registry, the file name, the executable's version
  resource and the uninstall row all said 0.0.3
  (`docs/acceptance/LC-P3-05-v010-install-drill-2026-11-25.md` §3.1).
  The bytes of §2.6 close it; these bytes do not.
- **Open limits:** its own file name and product version line read
  `0.0.3` although the bytes carry the 0.1.0 tree — the alignment closed
  by §2.6, not by this artifact. It is drilled (install, launch,
  removal, machine-wide diff, 2026-11-25); §2.6 is not.
- **Rollback:** the drill's arms script ran the install over a 0.0.2
  baseline and removed it; the record is the evidence.

### 2.6 0.1.0 (version-aligned) — the release record's artifact

The structured record is `docs/releases/v0.1.0.json`; the artifact
measurement companion is `docs/releases/v0.1.0-artifact.json`. This
section cites them and adds only what was re-measured on 2026-12-06.

- **Version and source commit:** version `0.1.0`; the record carries
  commit `bc249433acf9d915cde1e36542d994d75b543dc9`, and its
  known-limits note states the record was re-anchored to the merged
  Phase 4 tree on main (`fc73386d8b25e4eb64f75c3b76534e4732ec480a`, the
  merge of pull request #223) with every number measured at that
  commit.
- **Installer identity:** sha256 `dc29e794e40c06cfe3b41acf16696699bcf1c6d69de86941b0b15fd31e284a7c`,
  354,236,364 B — re-measured 2026-12-06 (§1) and matching the release
  record's `artifact_sha256` and the artifact record's
  `artifact_bytes`. Unsigned (`artifact_signed: false`).
- **Data and API compatibility:** SQLite store schema of migrations
  0001–0030, linear chain, head `0030_rule_sharing`; 0025–0030 add
  indexes, tables and columns and leave earlier rows readable. 58 API
  endpoints at the recorded commit — re-measured 2026-12-06
  (`grep -c '^@router'` at `bc249433` and `fc73386` → `58`), agreeing
  with the record's API column after the hand-edited "60" was corrected
  (per `docs/handoff/CURRENT.md`).
- **New capabilities:** per the record's `added`: the delivery loop
  closed end to end; the multi-source index (revision trajectory 0025,
  slide decks 0026, meeting text 0028); rule sharing under a per-rule
  scope (0030); and the pilot preparation set (runbook,
  desensitisation checklist, model-authorisation record signed
  2026-11-24, feedback-form template).
- **Fixes:** per the record's `fixed`: the dual-head migration hazard
  (0024–0030 linear); the layer-boundary leaks; anchor drift through the
  revision/apply cycle; type fidelity across the merge seams; and the
  crash-recovery matrix.
- **Open limits:** per the record's `known_limits`: the
  desensitisation checklist and feedback-form template remain DRAFT; the
  trial exit gate is PENDING — no real trial has run; the web workbench
  ships as a development build; the installer is unsigned, so
  SmartScreen prompts on first launch.
- **Rollback:** per the record's `rollback`: check out the pre-release
  commit on main (`26fa844cfbad6c1a3f54eb1f1c35b2b2462d25cf`) and
  reinstall from that tree; the SQLite workspace needs no downgrade
  because 0025–0030 only add what an older application ignores. If a
  downgrade is required anyway, run alembic downgrade on a copy first.
- **Not drilled.** `docs/acceptance/LC-P3-05-v010-install-drill-2026-11-25.md`
  is explicit that the drill ran on §2.5's bytes, not these: "that
  build has not been drilled".

### 2.7 0.1.0 (native-surface, built and drilled 2026-12-05)

- **Version and source commit:** version `0.1.0`; source commit
  `3cb2b5e4cdd3da6d5873f00d70f05a1d78b4db69` — the commit the
  acceptance record `docs/acceptance/electron-install-drill-2026-12-05.md`
  travels with (§10 of that record: "The case-floor anchor in
  `tests/test_shell_ci.py` names this record's commit"), and the anchor
  `CASE_FLOORS_MEASURED_AT` in that test file names the same commit.
  It is an ancestor of main, carried by the merge `e92ea0d8` ("Merge
  the desktop shell's native surface and the install drill").
- **Installer identity:** sha256 `a021ca3957828af24191ab3f94e14cd05f029feb071a1ff47d8438a550e0a6a6`,
  233,658,482 B — measured 2026-12-06 (§1) and matching the drill
  record's own measurement table ("installer sha256
  `a021ca3957828af24191ab3f94e14cd05f029feb071a1ff47d8438a550e0a6a6`",
  "installer bytes 233,658,482"). Unsigned — the build printed "no code
  signing certificate configured" (W28).
- **Data and API compatibility:** packaged migration chain head
  `0036_review_suggestion_evidence.py` — measured in the artifact itself
  (`ls …/native-surface-20261205/win-unpacked/resources/backend/labcairn/migrations/versions/`
  → `0036_review_suggestion_evidence.py`, 2026-12-06), agreeing with the
  tree at `3cb2b5e4` (`git ls-tree --name-only 3cb2b5e4:migrations/versions
  | tail -1` → `0036_review_suggestion_evidence.py`). 62 API routes at
  that commit (`git show 3cb2b5e4:src/labcairn/api/routes.py | grep -c
  '^@router'` → `62`, measured 2026-12-06) — four more than the 58 the
  release record measured, because the tree moved on.
- **New capabilities:** the desktop shell's native surface — application
  menu with Chinese labels, About dialog, theme sync, window-state
  memory and the preload theme marker (`shell/src/menu.mjs`,
  `about.mjs` and companions), plus the packaging chain the audit's §4
  lists. Witnessed by `node --test` over `shell/test/`: 171 tests, 0
  failures (the drill record's §6).
- **Fixes:** the audit's finding that of ten native capabilities one was
  present — five modules now witness the rest
  (`docs/audit/electron-readiness-2026-12-05.md` §2, as cited by the
  drill record's header).
- **Open limits:** tray icon absent (not in this batch); DPI handling
  implicit — Electron's own, not exercised per-display; minimize /
  maximize / restore window-state is configuration-only, not exercised
  interactively (the drill record's §9 table, each row labelled
  "configuration only" or "absent" or "implicit").
- **Rollback:** the five-step install drill ran the full install and
  removal on this machine on 2026-12-05 (the drill record's §5); the
  uninstaller is the rollback, and the drill measured the machine-wide
  diff the install leaves behind.

---

## 3. Cross-checks — what re-measuring confirmed

Every identity above that a record had named before was re-measured on
2026-12-06, and every one agreed:

| identity | record that named it | re-measured |
|---|---|---|
| 0.0.0 `da483fd9…` / 124,536,512 B | `LC-P3-05-shell-skeleton-2026-11-10.md` | agrees |
| 0.0.1 `79b7f0bd…` / 234,466,054 B | `LC-P3-05-clean-windows-drill-2026-11-20.md`, `LC-P3-08-review-2026-11-22-readerB.md` | agrees |
| 0.0.2 `8d38177b…` / 354,088,311 B | `LC-P3-08-exit-decision-2026-11-22.md`, `installer/SHA256SUMS.txt` + `BUILD-SOURCE.txt` | agrees |
| 0.0.3 lineage `681607c7…` / 354,088,228 B | `LC-P3-08-exit-decision-2026-11-22.md`, `LC-P4-G0-baseline-freeze.md` §3 | agrees |
| 0.0.3 tree `32bca391…` / 354,229,356 B | `LC-P3-05-v010-install-drill-2026-11-25.md`, `docs/handoff/CURRENT.md`, `v0.1.0-artifact.json` | agrees |
| 0.1.0 aligned `dc29e794…` / 354,236,364 B | `docs/releases/v0.1.0.json`, `v0.1.0-artifact.json` | agrees |
| 0.1.0 native-surface `a021ca39…` / 233,658,482 B | `electron-install-drill-2026-12-05.md` | agrees |

The G0 ticket's §3 baseline installer lineage — 0.0.3
(`681607c7…`, 354,088,228 B, built from `ce1f2f0…`) — re-measures
exactly, which is the check the ticket's own words ask for: the plan
said the identities above are the first entries, and they are.

---

## 4. What is not recorded

Stated rather than left for the next reader to find:

- **0.0.0's source commit** — no record names it (§2.1).
- **§2.5's (32bca391) source commit** — no record names it; only the
  tree evidence (packaged migration head 0030) and the handoff note's
  description (§2.5).
- **Per-version capability and fix lists for 0.0.0–0.0.2** — the
  records of those versions measure the installers and the drills, but
  do not carry §10-shaped lists (§2.1–§2.3).
- **A §10 record per version as JSON** — only 0.1.0 has one
  (`docs/releases/v0.1.0.json`, built by `scripts/release_record.py`).
  The historical versions predate the record tool; this document is
  their baseline record, and the tool's seven-element check applies to
  the JSON records, not to this one.
- **The aligned 0.1.0 installer's drill** — not drilled (§2.6).

---

## 5. Closure basis for LC-P4-G0

`LC-P4-G0-baseline-freeze.md` §3's distribution-record refill asked for
each Phase 4 version's identity per plan §10. This record carries every
installer the machine holds — seven artifacts, seven measured digests,
seven measured byte counts, each traced to the record or the tree that
named it (§3) — and states plainly which fields no record carries
(§4). The ticket's remaining completion condition, "the tagged baseline
record", is met by this file, and the ticket is closed with it.

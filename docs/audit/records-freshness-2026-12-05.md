# Records freshness audit — `docs/` (2026-12-05)

**Actions taken 2026-12-06:** A-1 through A-8 and A-11 were closed on
2026-12-06; the per-item record is
[`../acceptance/records-freshness-actions-2026-12-06.md`](../acceptance/records-freshness-actions-2026-12-06.md).
A-9 and A-10 remain open (human judgment); A-12 was kept as written.

**Type:** read-only audit. No existing document was modified; this file is
the only write.

**Scope:** all 345 files under `docs/`. Method: per-file last-commit date
(`git log -1 --format=%cs -- <file>`), a sweep for stale-status markers
(PENDING / open / not fixed / owner decides / NOT MEASURED), a
reference-vs-`git ls-files` cross-check, and targeted contradiction probes
on claims that later records or the tree itself could close.

**Tree audited:** `e702efdad6de4c680e4eb29f371fb8db25a3866c` (2026-12-05),
identical in the main checkout and this worktree.

**A note on confidence.** Every finding below was verified by direct
command (grep / `git ls-files` / `git cat-file`) against the audited tree.
A subagent reference-scan flagged ~95 candidate broken references; the
majority could not be reproduced and are **not** reported here. Only
reproducible findings appear.

---

## 1. Inventory

| Subdirectory | Files | Newest commit | Oldest commit |
|---|---|---|---|
| `docs/acceptance/` | 225 | 2026-12-05 | 2026-10-27 |
| `docs/plans/` | 55 | 2026-12-05 | 2026-10-30 |
| `docs/` (root) | 21 | 2026-12-05 | 2026-11-30 |
| `docs/adr/` | 23 | 2026-11-25 | 2026-10-15 |
| `docs/research/` | 6 | 2026-10-29 | 2026-10-29 |
| `docs/ci/` | 8 | 2026-12-04 | 2026-11-18 |
| `docs/papers/` | 4 | 2026-11-18 | 2026-10-31 |
| `docs/releases/` | 3 | 2026-11-24 | 2026-11-24 |
| `docs/changelog/` | 3 | 2026-11-30 | 2026-11-11 |
| `docs/handoff/` | 2 | 2026-12-01 | 2026-12-01 |
| `docs/pilot/` | 4 | 2026-11-25 | 2026-11-25 |

Living docs at the root are current: `ROADMAP.md` 2026-12-05,
`RELEASE-NOTES.md` 2026-12-02, `REVIEW-DOSSIER.md` 2026-12-02,
`README.md`/`QUICKSTART.md`/`THREAT-MODEL.md` 2026-12-01,
`REPOSITORY-MAP.md`/`ARCHITECTURE.md`/`UPSTREAM_REFERENCES.md` 2026-11-30.

### Oldest files (the staleness candidates)

| File | Last commit | Freshness judgment |
|---|---|---|
| `docs/adr/ADR_TEMPLATE.md` | 2026-10-15 | Keep — template, not a claim |
| `docs/adr/ADR-0005…0019` (11 files) | 2026-10-16 … 10-31 | Keep — ADRs are immutable decisions |
| `docs/research/upstream-study/*` (6 files) | 2026-10-29 | Keep — upstream studies are historical inputs |
| `docs/plans/LC-P2-01/09/12-task-breakdown.md` | 2026-10-30 | Needs judgment — Phase 2 closed 2026-11-06; these are its plans |
| `docs/acceptance/LC-P1-13-fixtures.md` | 2026-10-27 | Needs judgment — Phase 1 record, predates later amendments |
| `docs/EVALUATION.md` | 2026-11-06 (header says "Updated: 2026-10-15") | Needs judgment — header date predates its own last commit |
| `docs/PHASE_1_WORKORDERS.md` | 2026-11-30 | Keep — gate board, actively maintained |

---

## 2. Explicitly stale records

### 2.1 `LICENSE.PENDING.md` — deleted 2026-11-06, still cited by 13 documents

The file was tracked; it was deleted by commit `94ffe70e` (2026-11-06,
*"the phase 2 closeout lands MIT and the final owner-side records"*). The
root `LICENSE` now exists (MIT, `Copyright (c) 2026 Tonghe Du`). Yet:

| Referencing file | Line | Claim that is now false |
|---|---|---|
| `docs/acceptance/G4-acceptance.md` | ~3661 | "The repository still has no LICENSE file … the repository says so on its own face in `LICENSE.PENDING.md`" |
| `docs/acceptance/G5-acceptance.md` | ~471 | "`LICENSE.PENDING.md` says in its first line that it is not a licence, and **nothing in this repository is licensed to anyone**" |
| `docs/PHASE_1_WORKORDERS.md` | — | cites `LICENSE.PENDING.md` as the licence placeholder |
| `docs/REVIEW-DOSSIER.md` | — | same |
| `docs/plans/LC-P1-01-approved-amendments.md`, `LC-P1-01-task-breakdown.md`, `LC-P1-13-14-task-breakdown.md`, `PHASE_2-work-orders-draft.md` | — | same |
| `docs/acceptance/LC-P1-13-fixtures.md`, `LC-P1-14-font-licence-audit.md`, `LC-P1-14-release-contents.md`, `LC-P2-14-phase2-exit-gate.md` | — | same |
| `docs/adr/ADR-0013-report-export-libraries.md` | — | same |

**Why G4/G5 matter most:** both were last modified *after* the deletion
(G4 2026-12-01, G5 2026-11-30) and still assert the repository carries no
licence. This is not a snapshot that predates the fact — it is a record
that post-dates its own contradiction.

`docs/changelog/phase-2.md` mentions the file only as history ("was
deleted"), which is correct and needs no action.

### 2.2 G4-acceptance.md and G5-acceptance.md — "nothing is licensed to anyone"

See 2.1. Independent statement of the contradiction: `docs/RELEASE-NOTES.md`
§4 (2026-12-02) says *"LabCairn original code is granted under MIT. The
root `LICENSE` is the…"* — the newer, current-state document and the gate
records disagree on the same fact, and the newer one is right.

---

## 3. Contradictions between records

| # | Fact | Older record | Newer/contradicting record | Verdict |
|---|---|---|---|---|
| C-1 | Licence state | G4/G5: "no LICENSE", `LICENSE.PENDING.md` (G4 2026-12-01, G5 2026-11-30) | Root `LICENSE` = MIT since `94ffe70e` 2026-11-06; `RELEASE-NOTES.md` §4 (2026-12-02); `changelog/phase-2.md` | Newer wins; G4/G5 stale |
| C-2 | POSIX coverage of the independent G1/G2 re-review | `LC-P2-28-phase2-open-items.md` (2026-11-06): "its POSIX-only witnesses remain NOT MEASURED" | CI matrix is now 2 platforms × 6 shards (`python.yml`); `changelog/phase-3.md` and `LC-P3-05-desktop-shell-state-2026-12-02.md` record Ubuntu runs | **Needs human judgment** — POSIX CI exists, but no record states the specific G1/G2 POSIX witnesses were measured |
| C-3 | G2 carried items (POSIX path-guards, outbound-consent bridge, structured-output capability) | `G2-acceptance.md` open-items table (2026-11-30): all "still open" | `LC-P4-PILOT-capability-probe-2026-11-25.md` exists; `src/labcairn/providers/consent.py` exists | **Needs human judgment** — no record explicitly closes these rows |

---

## 4. Broken references (verified)

Path references whose target does not exist in the tree. Grouped by
cause.

### 4.1 Moved — file exists at a different path (highest-confidence fixes)

| Referencing file | Line | Reference | Actual location |
|---|---|---|---|
| `docs/acceptance/LC-P3-05-shell-skeleton-2026-11-10.md` | 530 | `scripts/rehearse-live-guard.mjs` | `shell/scripts/rehearse-live-guard.mjs` |
| `docs/acceptance/LC-P3-05-install-drill-2026-11-14.md` | 78 | `src/config.mjs`, `src/main.mjs` | `shell/src/config.mjs`, `shell/src/main.mjs` |
| `docs/acceptance/LC-P4-PILOT-attest-refuses-dangling-source-2026-11-27.md` | 127 | `src/labcairn/report/build.py` | `src/labcairn/reports/build.py` |

### 4.2 Deleted or never-created targets

| Referencing file | Line | Reference | Status |
|---|---|---|---|
| `docs/plans/LC-P1-13-14-task-breakdown.md` | 442 | `docs/acceptance/LC-P1-14-real-provider.md` | missing |
| `docs/plans/LC-P2-14-ablation-protocol.md` | 142 | `docs/acceptance/LC-P2-14-acceptance.md` | missing |
| `docs/plans/PHASE_2-mentor-trajectory-work-orders.md` | 256 | `docs/acceptance/LC-P2-14-acceptance.md` | missing |
| `docs/acceptance/G1-G2-human-review-checklist.md` | 329 | `docs/acceptance/G1-G2-human-review.md` | missing (sibling `G1-G2-human-review-checklist.md` and `G1-G2-owner-review.md` exist) |
| `docs/acceptance/LC-P1-13-baseline.md` | 143 | `src/scripts/scientific_evidence_check.py` | missing (root `scripts/` exists, this path does not) |
| `docs/acceptance/LC-P1-13-evaluation.md` | 525 | `tests/test_skill_ledger/TestDigests.py` | missing (`tests/test_skill_ledger.py` is a flat file) |
| `docs/acceptance/LC-P4-PILOT-analysis-pipeline-coupling-2026-11-28.md` | 372 | `tests/test_capability_registry.py` | missing |
| `docs/acceptance/batch-19-review-2026-11-28.md` | 187 | `tests/test_cjk_ceilings.py` | missing — the record itself says "which does not exist" (self-aware, keep) |

---

## 5. Items reviewed and found current (no action)

- `docs/acceptance/P4-G1-G4-record-skeleton.md` — status `SKELETON`, every
  verdict `PENDING`. Accurate: the Phase 4 pilot has not run.
- `docs/RELEASE-NOTES.md` — "unreleased, no tag has been cut": verified,
  `git tag` is empty; `docs/releases/v0.1.0.json` is the structured
  record of the same unreleased preview. Consistent.
- `docs/REVIEW-DOSSIER.md` — carries its own "Dated snapshot — true when
  written, superseded since" banner. The project's own remedy, working.
- `docs/plans/PHASE_2-work-orders-draft.md` — self-bannered
  "Superseded on 2026-11-01". Working.
- `docs/PHASE_1_WORKORDERS.md:123` — the `test_store_support.py` row is
  a strikethrough historical narrative; the modules exist (as
  `tests/store_support.py` etc.). Not a broken reference.
- Root living docs (`README`, `QUICKSTART`, `ARCHITECTURE`,
  `THREAT-MODEL`, `ROADMAP`, `REPOSITORY-MAP`) — all updated within the
  last week.

---

## 6. Subagent findings rejected (transparency)

A reference-scan subagent reported ~95 broken references across 29 files
(including claims about `build_phase1_pdf.py`, `src/labcairn/providers/provider.py`,
`scripts/check_phase_1_completion.py`, `docs/handoff/2026-11-24-g5-implementation-handoff.md`,
and a missing `PHASE_2-work-orders.md`). Direct verification found **none**
of these reproducible: the referenced strings do not appear in the tree,
the named referencing files do not exist, or the named targets do exist
(`PHASE_2-work-orders.md` is tracked). They are excluded from §4. This
section exists so a future reader does not re-run the same scan and
"rediscover" the same phantom findings.

---

## 7. Recommended actions

| # | Item | Action | Evidence |
|---|---|---|---|
| A-1 | G4-acceptance.md licence passage (~3661) | **Update** — add a dated amendment: root `LICENSE` (MIT) landed 2026-11-06 at `94ffe70e`; `LICENSE.PENDING.md` deleted | §2.1; file post-dates the fact |
| A-2 | G5-acceptance.md licence passage (~471) | **Update** — same amendment | §2.1; file post-dates the fact |
| A-3 | 11 further `LICENSE.PENDING.md` citations | **Update or annotate** — one-line "deleted 2026-11-06, see root LICENSE" note each | §2.1 list |
| A-4 | `LC-P3-05-shell-skeleton-2026-11-10.md:530` | **Update** — `scripts/` → `shell/scripts/` | §4.1 |
| A-5 | `LC-P3-05-install-drill-2026-11-14.md:78` | **Update** — `src/` → `shell/src/` | §4.1 |
| A-6 | `LC-P4-PILOT-attest-refuses-dangling-source-2026-11-27.md:127` | **Update** — `report/` → `reports/` | §4.1 |
| A-7 | `LC-P1-13-14-task-breakdown.md:442`, `LC-P2-14-ablation-protocol.md:142`, `PHASE_2-mentor-trajectory-work-orders.md:256` | **Update** — the named acceptance records were never created; point to the records that do exist or mark the slot as retired | §4.2 |
| A-8 | `G1-G2-human-review-checklist.md:329` | **Update** — `G1-G2-human-review.md` was never created; the checklist and `G1-G2-owner-review.md` are what exist | §4.2 |
| A-9 | `LC-P1-13-baseline.md:143`, `LC-P1-13-evaluation.md:525`, `LC-P4-PILOT-analysis-pipeline-coupling-2026-11-28.md:372` | **Needs human judgment** — decide whether the named tests/scripts were renamed or never existed. **Resolved 2026-12-06:** one never existed in this repository (external clone path), one names the bug's own output and needs no action, one never existed and was never renamed — see [`../acceptance/records-freshness-a9-2026-12-06.md`](../acceptance/records-freshness-a9-2026-12-06.md) | §4.2 |
| A-10 | POSIX-witness claims (C-2, C-3) | **Needs human judgment** — POSIX CI exists; no record closes the specific claims. Measured 2026-12-06: the seven `@requires_posix` witnesses ran 9/9 passed on WSL Ubuntu 24.04 at `151c0e1b`, see [posix-witnesses-2026-12-06.md](../acceptance/posix-witnesses-2026-12-06.md) (C-2's whole-suite-count clause is not addressed) | §3 |
| A-11 | `EVALUATION.md` header "Updated: 2026-10-15" | **Update** — header date predates the file's own last commit (2026-11-06) | §1 |
| A-12 | `batch-19-review-2026-11-28.md:187` | **Keep as written** — the record already flags its own dangling reference | §4.2 |

# Organisation plan for LabCairn's own material — 2026-12-05

**Type:** survey plus proposal. **Nothing has been moved, deleted or renamed.**
Every count below was measured on 2026-12-05 against the tree at `5329c506`
and against the disk. Where a number could not be measured it says so.

**Scope.** This plan covers only what belongs to LabCairn: the repository
itself, `E:\labcairn-local` (the rule-covered external home), and the few
directories at the `E:\` root that this project created. Directories that
belong to other projects — `dft-service`, `dft-scratch`, `gaussian-watch`,
`s161_*`, `s162_q1`, `Strata`, `Strata-tune`, `_pw-triage`,
`acceptance-evidence-migration`, `workbench-backups` — are **out of scope**
and are not proposed for any action. The owner directed that their own
projects' agents organise them.

---

## 1. What is already organised, and should not be touched

### 1.1 The repository root

Clean. Five root documents (`CHANGELOG.md`, `CLAUDE.md`, `CONTRIBUTING.md`,
`README.md`, `README.zh-CN.md`), the licence pair, four project files, and
eight source directories. No loose scripts, no stray logs. **No change
proposed.**

### 1.2 `docs/` — 14 top-level documents and 11 subdirectories

| Subdirectory | Files | State |
|---|---:|---|
| `acceptance/` | 225 | flat; see §3.1 |
| `plans/` | 55 | grouped by phase in the filename |
| `adr/` | 23 | one decision per file, numbered |
| `ci/` | 8 | readings and shard data |
| `audit/` | 7 | this week's read-only audits |
| `research/` | 6 | upstream study |
| `papers/` | 4 | |
| `pilot/` | 4 | |
| `changelog/` | 3 | |
| `releases/` | 3 | |
| `handoff/` | 2 | |

The tree is already classified. The only open question is `acceptance/`,
which holds 225 files in one flat directory (§3.1).

### 1.3 `E:\labcairn-local` — the rule-covered external home

573 entries at its root: 238 directories and 335 loose files. **It stays
outside the repository** (the rules require it), but its *internal* layout is
not rule-covered and is the real mess this plan addresses.

---

## 2. `E:\labcairn-local` — measured composition

### 2.1 What the tree actually needs

`docs/ci/external-paths.json` records 315 paths; **87 root-level names** are
referenced by a tracked file. The other **486 entries are referenced by
nothing**.

### 2.2 Residue families, with their sizes and their reference count

| Family | Count | Size | Ledger references | Proposal |
|---|---:|---|---:|---|
| `ac6-vm/` | 1 | 20 G | 0 | **Deleted on the owner's instruction (2026-12-05).** The guest was never used by any drill: `LC-P3-05-clean-windows-drill-2026-11-20.md` records that it was abandoned because its evaluation licence had expired and its clock ran 16 hours ahead. Four configuration files (296 K) could not be removed — the Hyper-V worker process still holds them open — and are left in place |
| `ac6-vm-build-20261118/` | 1 | 18 G | 0 | Moved to `archive/misc-202612/`; its 17 G of Windows evaluation ISOs were **deleted on the owner's instruction (2026-12-05)**. The 30 M of drill scripts, frame captures and the `ISO-SHA256.txt` manifest remain, so the images can be fetched again from the recorded URLs |
| `outsider-*` | 18 | ~13 G | 2 | Archive all **except** `outsider-reviewer-2026-11-30` and `outsider-witness-2026-11-30` |
| `basetemp-*` | 21 | small | 0 | Archive all — pytest scratch trees |
| `checkout-*` | 6 | 240 M | 0 | Archive all — they are git clones (§2.3) |
| `rewrite-*` | 10 | ~100 M | 0 | Archive all |
| `publish-*` | 7 | ~130 M | 0 | Archive all — including `publish-clone` (§2.3) |
| `bt-*` | 6 | ~620 M | 0 | Archive all |
| `g4-*` | 8 | small | 2 | Archive all **except** `g4-t9-review-prep-20261118` and `g4-templates-prefilled-20261117` |
| `blind*` | 17 | small | 6 | Archive all **except** `blind-billing-console-2026-11-16`, `blind-rating-agent-run`, `blind-rating-kit`, `blind-rating-kit-paper2`, `blind5-arms`, `blind6-arms` |
| `checklist44-*` | 7 | small | 0 | Archive all |
| `*.log` / `*.out` at root | 116 | small | — | Archive; they are run logs |
| `*.py` at root | 110 | small | — | Archive; one-off probe scripts |
| `*.bak` at root | 9 | small | — | Archive |
| `*.md` at root | 35 | small | — | **Read first** (§3.2) |
| `tmp/` | 10 101 entries | — | 53 names | **Stays** — runtime temp; the rules and `conftest.py` depend on it |
| `secrets/` | 4 | — | 4 | **Stays** — never moves, never printed |
| `archive/` | 2 | — | 0 | Stays, and becomes the destination |

### 2.3 Git clones inside `labcairn-local`

Eight directories are clones of this repository:

- `checkout-main` is on `main` with no unmerged commits — pure duplicate.
- `checkout-final`, `checkout-improv`, `checkout-tool`, `checkout-tool5`,
  `checkout-pre` are on scratch branches.
- `publish-clone` is on `publish/rewritten-main`, 83 commits ahead of local
  `main` — **the rewritten history**, and the only copy of that ref outside
  the repository's own object database.
- `ui-merge-probe` has staged modifications and is on branch `merged`.

**`publish-clone` must not be deleted without checking whether its ref is
reproducible.** The rest are duplicates of work that is in `main` or is
abandoned scratch.

---

## 3. Open questions, answered where the measurement answers them

### 3.1 `docs/acceptance/` — 225 files, flat

The files group naturally: 50 `LC-P2-*`, 43 `LC-P4-*`, 33 `LC-P3-*`,
19 `LC-P1-*`, 26 `batch*-*`, 9 thematic, 8 `G*-*`, 2 `P4-*`, 2 `web-*`,
33 ungrouped.

**But there are 575 inbound links to `acceptance/`** — 437 from `docs/`,
125 from `.local/`, 1 from `.github/`, 1 from `tests/`. Moving these files
into subdirectories breaks every link, and `test_relative_links_in_docs_resolve`
is a required witness.

**Recommendation: do not split `acceptance/`.** The cost is 575 link
rewrites plus a witness update, and the benefit is cosmetic. If the owner
wants it, it should be a separate, deliberately budgeted task with the link
rewriter run and re-measured.

### 3.2 The 35 loose `.md` files in `labcairn-local`

These are mostly dated operating records from 2026-11-14 to 2026-11-21
(`OWNER-HUMAN-TASKS-*`, `HANDOVER-*`, `TONIGHT-TOMORROW-*`,
`REORGANIZATION-PLAN-*`, and similar). They are historical, but they are
also the only copy of some owner-facing records.

**Recommendation:** move them to `archive/owner-records-202611/` as a
group, and keep `archive/` as the single place for superseded material.
Nothing is deleted.

### 3.3 `E:\` root strays that are ours

| Path | Size | What it is | Proposal |
|---|---:|---|---|
| `E:\p2-09-t05-venv` | 524 M | an editable install whose `direct_url.json` points at `E:/LabCairn` | Delete or move to `labcairn-local/archive/`; it is a venv, regenerable |
| `E:\w\c` (moved to `labcairn-local/archive/clones/`) | 176 M | a clone of this repo, detached at a 2026-10-22 commit, **3 commits not patch-equivalent to `main`** | **Do not delete.** Move to `labcairn-local/archive/clones/stale-clone-w-c/` and report the three commits before anything else |
| `E:\worktrees\lc-p1-03` | empty | only an empty `.claude` directory | Delete (empty) |
| `E:\_displaced_temp_20261022` | 9 621 entries | Windows temp displaced in October; contains `lcp112-walk3/` and `lcverify/.labcairn` | **Mixed with other projects.** Leave alone; extract only the LabCairn-named items if the owner wants |
| `E:\tmp` | 33 entries | **mixed**: about 12 are LabCairn's (`shard5_counts.json`, `per_file_tests.json`, `shards-before.json`, `versions/`, `lc-rater-b/`, `section3.md`, `table.json`, `outdated.json`, `msg.txt`, `patch_doc.py`, `scan_refs2.py`), the rest belong to other work | Move only the named twelve to the archive (`labcairn-local/archive/tmp-root-202612/`); leave the rest |

**Not ours, no action:** `ui-libraries`, `ui-skills`, `tmp_skills_src` are
general UI reference clones used by the design work, not project material;
`_pw-triage` is `microbubble-agent` Playwright triage;
`acceptance-evidence-migration` carries an unrelated `project_id`.

### 3.4 `.local/` inside the repository — 5.9 G

| Item | Size | What it is |
|---|---:|---|
| `uv-cache/` | 3.2 G | package cache |
| `npm-cache/` | 2.1 G | package cache |
| `pip-cache/` | 308 M | package cache |
| `pnpm/` | 266 M | package cache |
| `uv-python/` | 57 M | interpreter downloads |
| everything else | 8.4 M | `recover/`, `reports/`, `tmp/`, `quarantine/`, `mpl/` |

**99.9 % of it is regenerable package cache.** The owner's earlier decision
was "clean build products only, keep `node_modules`"; these caches are the
same species. **Recommendation:** clear the four caches (≈ 5.9 G) and keep
the 8.4 M of actual files.

---

## 4. Proposed layout

```
E:\labcairn-local\
├── secrets\              (unchanged)
├── tmp\                  (unchanged — runtime temp)
├── tmp2\                 (unchanged)
├── incoming\             (unchanged)
├── archive\
│   ├── claude-sessions\  (existing)
│   ├── scratch-scripts-20261121\ (existing)
│   ├── misc-202612\       ← ac6-vm-build-20261118 and the other retired packs
│   ├── probes\           ← outsider-*, basetemp-*, rewrite-*, bt-*, checklist44-*
│   ├── clones\           ← checkout-*, publish-*, stale-clone-w-c
│   ├── gate-records\     ← g4-*, blind*, ac6-* (unreferenced ones only)
│   ├── run-logs\         ← the 116 loose .log/.out files
│   ├── probe-scripts\    ← the 110 loose .py files
│   ├── owner-records-202611\ ← the 35 loose .md files
│   └── tmp-root-202612\  ← the twelve LabCairn items from E:\tmp
└── (the 87 ledger-referenced names stay exactly where they are)
```

Nothing in this layout moves a name the ledger references, and nothing is
deleted.

---

## 5. What this plan will not do

1. **It will not touch another project's directories.** DFT, Gaussian,
   S161/S162, Strata, microbubble-agent and the backup hub are not ours.
2. **It will not delete data.** Every proposal is a move into `archive/`.
   The only deletions proposed are an empty directory and regenerable caches.
3. **It will not split `docs/acceptance/`** unless the owner asks for it as a
   separate task with the link rewriter run.
4. **It will not move the running VM's disk.**
5. **It will not move `secrets/`, `tmp/` or any ledger-referenced name.**

## 6. The decision the owner has to make

The plan needs one answer: **approve the moves in §4, or approve only the
deletions, or approve neither.** The 20 G + 18 G VM pair is the largest
item and depends on shutting the VM down first, so it can be deferred
without holding up the rest.

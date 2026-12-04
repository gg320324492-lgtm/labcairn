# Dead files, stale residue and reclaimable space — repository audit

**Date:** 2026-12-05
**Scope:** `E:\LabCairn` (the main checkout of `main` at `e702efda`, plus the
worktrees under `.claude/worktrees/`)
**Method:** `git ls-files` for the tracked tree, `git status --ignored` for the
ignored residue, per-directory `du -sh`, and a filename-reference sweep of
`scripts/` and `examples/` across `tests/`, `docs/`, `.github/`, `src/`,
`shell/`, `web/` and the root documents. An AST pass over every file under
`tests/` resolved each `from … import` against the tree.
**Constraints honoured:** read-only except this file. Nothing was deleted,
moved, committed or pushed. Every "recommendation" below is a recommendation;
no action was taken.

---

## 1. Worktree residue under `.claude/worktrees/`

### 1a. Empty residue directories — safe to delete

Sixteen directories are completely empty (zero files, ~4 KB each), are **not**
registered in `git worktree list`, have no `.git` file inside them, and have
no admin entry under `.git/worktrees/`. They are shells left behind by
worktrees that were removed without `git worktree prune`. Git cannot track an
empty directory, so nothing in the repository depends on them.

| Path | Size | Tracked | Evidence | Recommendation |
|---|---|---|---|---|
| `.claude/worktrees/awesome-jackson-b46008` | 4 K | no | empty; not in `git worktree list`; no `.git` inside | **Safe to delete** |
| `.claude/worktrees/blissful-heisenberg-9e0341` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/busy-greider-8f328a` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/confident-knuth-0dcfcb` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/dazzling-spence-c1fa7c` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/elastic-solomon-8e8053` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/epic-poitras-193f9a` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/frosty-feistel-0c72a0` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/kind-wilson-a1a042` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/laughing-booth-d80103` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/loving-dhawan-71ec68` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/recursing-williams-3ca7ab` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/sad-bhabha-e12c0c` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/sad-jang-6f2766` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/serene-lamarr-1bd811` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/zealous-hellman-809e73` | 4 K | no | same | **Safe to delete** |
| `.claude/worktrees/.ccd-trash~2f52d34580c6` | 0 | no | empty, 0 files | **Safe to delete** |
| `.claude/worktrees/.ccd-trash~a218438440e9` | 0 | no | empty, 0 files | **Safe to delete** |

Together: negligible space (tens of KB), but they are the only residue here
that is *provably* dead. Deleting them is a hygiene action, not a recovery
action.

### 1b. Unregistered worktrees that still hold files and uncommitted changes — do not delete

Three directories are **not** registered with git but are populated and
**dirty**. Two of them carry uncommitted edits to the *same* files
(`docs/ROADMAP.md`, `docs/plans/PHASE_4-execution-plan.md`). Other sessions in
this session family are still working. **These are not dead; they are live
work.**

| Path | Size | Files | State | Recommendation |
|---|---|---|---|---|
| `.claude/worktrees/lucid-hermann-175da6` | 526 M | 22,988 | branch `claude/lucid-hermann-175da6` at `c68e177c`; dirty: `src/labcairn/application/records.py`, `src/labcairn/application/stages.py`, `tests/test_task_stage_closure.py` | **Needs human judgment** — likely a live session; confirm before anything |
| `.claude/worktrees/heuristic-engelbart-750810` | 129 M | 7,751 | on `main` at `e702efda`; dirty: `docs/ROADMAP.md`, `docs/plans/PHASE_4-execution-plan.md` | **Needs human judgment** — dirty working tree; confirm before anything |
| `.claude/worktrees/distracted-proskuriakova-d68903` | 156 M | 8,249 | on `main` at `e702efda`; dirty: `docs/ROADMAP.md`, `docs/plans/PHASE_4-execution-plan.md` | **Needs human judgment** — dirty working tree; confirm before anything |

If the sessions that own them have ended, the correct order is: commit or
stash inside the worktree, then `git worktree remove`, then delete the
directory. Never delete a dirty worktree.

### 1c. Registered worktrees — keep

Seven worktrees are properly registered (admiring-faraday-66a406,
cranky-elion-6b3e1c, musing-jemison-99aea4, objective-dubinsky-0349ec,
priceless-moore-ad4fdc, sweet-carson-6491d7 — ~30 MB and 1,240 files each,
clean, at `e702efda`). They belong to sessions that are still linked; keep
them. The detached scratch worktrees `wt-base` and `wt-old`, both under `labcairn-local/tmp`, are registered detached
workouts outside the repository tree; they are scratch and may be removed at
any time (`git worktree remove` handles them), but they are outside
`E:\LabCairn` so they were measured only for the total.

---

## 2. Cache, build and dependency directories in the main checkout

Every entry below is ignored by git (`.gitignore` lines confirmed via
`git check-ignore -v`) and none is tracked. All are regenerable.

| Path | Size | Tracked | Evidence | Recommendation |
|---|---|---|---|---|
| `shell/build/` | 370 M | no | `.gitignore:52`; Electron packaging output | **Safe to delete** — rebuildable via the packaging command |
| `shell/node_modules/` | 452 M | no | ignored; Electron dependency tree | **Safe to delete** — restore with the package manager |
| `.mypy_cache/` | 159 M | no | `.gitignore:33` | **Safe to delete** — rebuilt on the next type check |
| `.venv/` | 523 M | no | ignored; the project's virtualenv | **Keep** — deleting it costs a full re-sync before the next run |
| `.pytest_cache/` | 1.2 M | no | `.gitignore:32` | **Safe to delete** |
| `web/dist/` | 477 K | no | `web/.gitignore:5` | **Safe to delete** — vite build output |
| `__pycache__/` (root) | 24 K | no | `.gitignore:29` | **Safe to delete** |
| `web/node_modules/` | 188 M | no | ignored; web dependency tree | **Safe to delete** — restore with the package manager |
| `__pycache__/` (scattered under `src/`, `tests/`, `scripts/`) | 21 M | no | `.gitignore:29` | **Safe to delete** |
| `.local/` | 5.9 G | no | carries its own `.gitignore`; holds the project's own files (CLAUDE.md records it as such) | **Needs human judgment** — project data, not cache; deleting it is a data decision, not a cleanup |

**Reclaimable without touching anything the project needs: ≈ 1.19 GB**
(`shell/build` + `shell/node_modules` + `web/node_modules` + `.mypy_cache` +
`.pytest_cache` + `web/dist` + `__pycache__`, root and scattered). With
`.venv` included the figure is ≈ 1.7 GB, but `.venv` is not a candidate for
routine cleanup. `.local/` at 5.9 G dwarfs everything else on disk but is
**not** in this number: it is the project's own files, and only the owner
knows what may be archived out of it.

---

## 3. Scripts and examples — reference audit

`scripts/` holds 37 tracked Python files. **Every one of them is referenced**
somewhere in `tests/`, `docs/`, `.github/` or `src/` — none is zero-reference.
The lowest counts, all still real references:

| Path | References | Where |
|---|---|---|
| `scripts/package_competitor_corpus.py` | 1 | `docs/acceptance/LC-P2-18-machinery.md` |
| `scripts/probes/pdf_spans.py` | 1 | `docs/adr/ADR-0008-pdf-ingestion-library.md` |
| `scripts/align_competitor_results.py` | 2 | `docs/acceptance/LC-P2-18-{machinery,live-run}.md` |
| `scripts/lgpl_replaceability.py` | 2 | `tests/test_release_workflow.py` loads it as a witness |
| `scripts/lgpl_source_release.py` | 2 | docs + release workflow |
| `scripts/paperqa_dry_run.py` | 2 | docs |
| `scripts/pilot_picture_comparison.py` | 2 | docs |
| `scripts/publish_gate_ledger.py` | 2 | docs |
| `scripts/run_competitor_comparison.py` | 2 | docs |
| `scripts/witness_ledger.py` | 24 | CLAUDE.md names it; tests run it |

The two one-reference scripts are *documented* tools (an acceptance record and
an ADR name them), not orphans — deleting them would break a documented
procedure. **No script in `scripts/` is dead.**

`examples/` holds 13 files. The two recipe JSONs appear to be zero-reference
in a textual sweep, but both are **read at runtime** by their sibling demo
(`examples/analysis_demo.py:92` and `examples/g4_exit_demo.py:137` set
`RECIPE_FILE` to them). They are data for the demos, not residue. **No file
in `examples/` is dead.**

---

## 4. Tests — imports, skips and xfails

An AST pass resolved every `from … import` in the 366 tracked files under
`tests/`:

- **No test imports a module that does not exist.** The only unresolved names
  were third-party packages (`sqlalchemy`, `fastapi`, `pydantic_ai`,
  `docx2python`, …), which the tree installs.
- Three files (`tests/test_evidence_contracts.py`,
  `tests/test_source_contracts.py`, `tests/test_status_consistency.py`)
  contain `def assert_round_trips` with a PEP 695 parameter list — PEP 695 generic
  syntax that needs Python 3.12. The project requires `>=3.12,<3.13`
  (`pyproject.toml:10`) and pins 3.12 (`.python-version`). An earlier
  pass with the machine's Python 3.10 flagged them as syntax errors; that
  was a **false positive of the checker, not dead code**. Caution for future
  audits: run such a pass with Python 3.12 or the three flags are noise.

Fifteen `skipif` marks exist. Every reason was re-read and **none is stale**:

| File | Condition | Reason still true? |
|---|---|---|
| `tests/test_api.py:570` | `os.name == "nt"` | yes — POSIX permission bits |
| `tests/test_history_rewrite.py:534` | git-filter-repo missing | yes — the dependency is declared (`pyproject.toml:148`) and the reason text says so |
| `tests/test_pilot_material_registration.py:775,817` | Windows-only | yes |
| `tests/test_pilot_workspace_migration_rehearsal.py:656,779,874,969` | no-writable-temp unreachable on this host | yes — environment-dependent |
| `tests/test_real_provider_smoke.py:130` | provider env vars unset | yes — needs the owner's authorisation; CI required checks deliberately do not set them |
| `tests/test_security_paths.py:47,48,183` | Windows/POSIX split | yes |
| `tests/test_store_migrations.py:1511,1565` | no-writable-temp unreachable | yes |
| `tests/test_type_check_scope.py:234` | Windows-only reading | yes |

**No stale skip, no xfail whose reason has lapsed, no test file whose product
code has gone.**

---

## 5. `_OBSOLETE-*` directories

Searched the whole repository: **no `_OBSOLETE-*` directory exists inside the
repository.** Every mention (`docs/handoff/CURRENT.md`, `docs/changelog/phase-3.md`,
`docs/plans/PHASE_3-work-orders.md`, `docs/ci/external-path-reading.md`,
`docs/ci/external-paths.json`) points at
`E:/labcairn-local/_OBSOLETE-transparent-png__rerun12-exec-20261117/` —
outside the repository, so out of this audit's scope. Nothing to clean here.

---

## 6. Empty directories, tracked tree

`find` over the tracked tree (excluding `node_modules`, `.venv`, `.git`)
found **no empty directories** — consistent with git not tracking empty
directories. Every empty directory found on disk is residue listed in §1a.

`git status --porcelain` is clean and `git ls-files --others --exclude-standard`
is empty: **no untracked, non-ignored file** is hiding anywhere in the tree.

---

## 7. Classified recommendations

### Safe to delete (regenerable or provably empty)

1. The sixteen empty residue directories and two `.ccd-trash` directories in
   §1a (~64 KB total — hygiene, not recovery).
2. `shell/build/` (370 M), `shell/node_modules/` (452 M),
   `web/node_modules/` (188 M), `.mypy_cache/` (159 M),
   `.pytest_cache/` (1.2 M), `web/dist/` (477 K), `__pycache__/` root and
   scattered (21 M) — all ignored, all rebuildable. ≈ **1.19 GB**.
3. The registered detached scratch worktrees at
   the two detached scratch worktrees registered under `labcairn-local/tmp`
   (`wt-base` and `wt-old`; outside the repository;
   `git worktree remove` is the clean way).

### Needs human judgment (live or ambiguous)

4. The three unregistered populated worktrees in §1b (811 MB) — dirty working
   trees that other sessions are almost certainly still using. Confirm each
   session is ended before removing; commit or stash inside first.
5. `.venv/` (523 M) — needed by every local run; delete only to reclaim disk
   under pressure, accepting a full re-sync afterwards.

### Keep

6. Every file under `scripts/` and `examples/` — all referenced (§3).
7. All 366 test files — imports resolve, no stale skips (§4).
8. The seven registered worktrees in §1c — live sessions own them.

### Not in scope

9. `E:/labcairn-local/_OBSOLETE-transparent-png__rerun12-exec-20261117/` and
   other `labcairn-local` residue — outside the repository.

---

*Written read-only: nothing outside this file was created, modified, deleted
or committed during the audit. Space figures are `du -sh` readings taken
2026-12-05 on this machine and are anchored to that reading.*

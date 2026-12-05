# E-drive layout survey — 2026-12-05

**Read-only survey.** No file was moved, renamed, deleted, committed or pushed. Sizes are
estimates from `du -sh` at depth 0, run on 2026-12-05; a few directories were still being
measured and are marked `n/a` where the run timed out. The two biggest measurements
(`Strata` 686 G, `Strata-tune` 1.5 G) are reported here only as they were read, per the
owner's correction these two belong to neither this project nor the organising exercise
and are therefore excluded from every recommendation below.

`E:\trial-material` was listed by name only; its contents were not read.

## 1. Inventory

| Path | Type | Size (est.) | What it is (from top two levels only) | Verdict |
|---|---|---|---|---|
| `LabCairn` | git repo | n/a | the project repository itself | The project |
| `labcairn-local` | data | n/a | records (`OWNER-MATERIALS-INDEX.md`, `HANDOVER-*.md`), `secrets/`, `tmp/`, `tmp2/`, `archive/`, `basetemp-*` witness runs, `ac6-*` drills | Rule-covered, stays outside the repo |
| `trial-material` | data | n/a | `advisor-sample`, `pilot`, `stripped`, `stripped-v2`, `trial-workspace` | Rule-covered, stays outside the repo; contents not read |
| `dft-service` | git repo + data | 215 G | DFT/MD compute service plus the ozone/UV aquaculture-water research archive; `01_research-material`, `.claude`, `.venv` | Plausibly LabCairn-adjacent (the computational work the project draws on); not rule-covered, needs the owner's call |
| `dft-scratch` | data | 93 G | scratch: `S155_md`, `S158_cps04a_prod`, `S158_fetch`, `S158_S159_supplementary-study_*.pptx`, Q1/Q2/Q4 PNGs | Plausibly LabCairn-related scratch work, not rule-covered, needs organising |
| `gaussian-watch` | tool | 3.0 M | `gaussian_watch.py`, `check-code.py`, `config.ini` — a watchdog over Gaussian runs | Plausibly LabCairn-related tooling, not rule-covered |
| `s161_q10_redo` | scratch | 4.9 M | `_probe_*.py` IRC/geometry probes | LabCairn batch prep, not rule-covered |
| `s162_q1` | scratch | 6.9 M | `_correct_gpu_verdict.py`, `_cupy_test.py` | LabCairn batch prep, not rule-covered |
| `s161_q7_prep`, `s161_q10_prep` | symlinks | — | point into `dft-service/.../S161/Q7` and `.../Q10` | LabCairn-adjacent; a symlink's target is a path, moving it breaks the link |
| `acceptance-evidence-migration` | scratch | 160 K | `case-pkg`, `evidence`, `migrated.zip`, `offline` | LabCairn evidence migration residue, not rule-covered |
| `tmp` | scratch | 550 K | `anchor-prettier-probe`, `apply_wix_edits.py`, `fingerprint-probe.py`, `lc-rater-b`, `mnb_asr_probe.pcm` | LabCairn scratch, not rule-covered, needs organising |
| `tmp_skills_src` | sources | 749 M | `claude-scientific-skills`, `Deep-Matter-Chem-Skills`, `skills`, manifests | LabCairn skill sources, not rule-covered |
| `ui-libraries` | sources | 1.4 G | `design-systems`, `foundations`, `terminal`, `web` | LabCairn UI library sources (Phase 4 line), not rule-covered |
| `ui-skills` | sources | 177 M | `hallmark`, `oil-ui`, `ui-design-brain`, `ui-ux-pro-max-skill`, … | LabCairn UI skill sources, not rule-covered |
| `p2-09-t05-venv` | venv | n/a | a venv whose `pyvenv.cfg` points back at `E:\LabCairn\.venv` and was created under `E:\lc-p2-09` | LabCairn residue; a venv is not portable, rebuilding is cheaper than moving |
| `magpie` | tool | 333 M | `magpie.exe`, `magpie.com`, `webview-profile` | The desktop app this session runs in; unrelated to the repo, leave alone |
| `DeepSeek harness purge` | git repo | 327 M | a cloned open-source repo (README.zh-CN, NATIVE-PANEL.md, bin/) | Not LabCairn; leave alone |
| `737bd4ad041b5ca9ce4298e03ceb1190` | cache | 8.5 G | thousands of `.f32*.hls` stream chunks | Stray cache, not rule-covered, candidate for deletion after owner confirmation |
| `_displaced_temp_20261022` | temp | 62 G | `.ollama`, `.pytest_cache`, `.tmp*` dirs | Stray temp from 2026-10-22, not rule-covered |
| `_pw-triage` | scratch | 121 M | playwright triage outputs (`final-*.md`, `cache/`) | Stray trial residue, not rule-covered |
| `workbench-backups` | backup | 1.9 G | the research group's AES-256-GCM encrypted backup hub (`readme.txt`, per-person subdirs) | Not LabCairn (the research group's backup drive); leave alone |
| `w` | git repo | n/a | a repo with no identifying name at the top level | Unidentified; leave alone |
| `home` | data | 228 K | `st107_out_leaf` — timestamped output dirs | Unidentified; leave alone |
| `Micro-Nano-Bubble-Technology-Lab` | git repo | n/a | a Next.js site repo (CNAME, DEPLOY_ALIYUN.md) | Other project; leave alone |
| `microbubble-agent` (+ `microbubble-agent;C`) | git repo | 1.1 T | an agent service with `.env`, webhook configs | Other project; the `;C` name is a shell-quoting accident, not a real second dir |
| `aqua-dream` | repo | n/a | README only: a second-priority pre-research project awaiting neon-overdrive | Other project; leave alone |
| `one-more-pixel` | repo | n/a | README only: a third-priority concept-stage game | Other project; leave alone |
| `neon-overdrive` | repo | n/a | the first-priority game sprint (RC freeze 12-07) | Other project; leave alone |
| `Minimax-H3` (122 G), `AI From First Principles` | repos | n/a / n/a | other cloned/started projects | Other projects; leave alone |
| a game-crack folder (3.3 G), a secret-scan scratch folder (3.7 G), a software-installer library | misc | n/a | a crack tool, a secret-scan scratch dir, commercial software installers | Unrelated; leave alone |
| `MATLAB`, `VS2022BuildTools`, `wsl`, `home`, `$RECYCLE.BIN`, `System Volume Information`, `.pnpm-store`, `vs-bootstrap` | system/tooling | n/a | installed toolchains, WSL distros, npm store, the VS bootstrapper | System; never organise |
| `Strata`, `Strata-tune` | repos | 686 G / 1.5 G | excluded per the owner's correction | Excluded from this report |

## 2. The two buckets

**Rule-covered, stays outside the repo (2):** `labcairn-local`, `trial-material`.
Both are pinned outside the repository by the project's own rules — `labcairn-local`
holds the runtime temp, secrets and records that tests assert live outside the checkout,
and `trial-material` is real material that must not be read, let alone moved into a
git-tracked tree. Neither is an organising candidate; both are correctly where they are.

**Not rule-covered, plausibly LabCairn-related (13):** `dft-service`, `dft-scratch`,
`gaussian-watch`, `s161_q10_redo`, `s162_q1`, `s161_q7_prep`, `s161_q10_prep`,
`acceptance-evidence-migration`, `tmp`, `tmp_skills_src`, `ui-libraries`, `ui-skills`,
`p2-09-t05-venv`. These are the only directories the layout proposal below touches.

**Not LabCairn, left alone (all others):** everything in the inventory table whose verdict
says leave alone. Nothing in this report proposes moving, merging or deleting any of them.

## 3. Three-tier proposal (proposal only, nothing executed)

```
E:\LabCairn\            tier 1 — the repository (unchanged; paths are burned into
                                 .venv, CI, docs, and the console-script launcher)
E:\labcairn-local\      tier 2 — rule-covered, stays outside:
                          secrets/   (already exists)
                          tmp/       (already exists; runtime temp stays here)
                          archive/   (already exists)
                          records/   <- the loose OWNER-*/HANDOVER-*/EVIDENCE-*.md files
                          data/      <- dft-scratch results, s161/s162 batch scratch
                          tools/     <- gaussian-watch, tmp_skills_src, ui-skills
E:\labcairn-work\       tier 3 — not rule-covered, plausibly LabCairn (NEW name needed):
                          dft/       <- dft-service, gaussian-watch
                          scratch/   <- s161_q10_redo, s162_q1, acceptance-evidence-migration
                          ui/        <- ui-libraries, ui-skills
```

The tier-3 container needs a name the owner chooses: anything that starts with `labcairn`
risks being confused with tier 2, which carries rule weight. `E:\labcairn-work` is a
placeholder, not a recommendation.

## 4. Non-movable items and why

- **`E:\LabCairn`** — the repo itself. `.venv`, CI shards, docs and the console-script
  launcher carry absolute paths; the CLAUDE.md rules about temp directories and copied
  virtualenvs exist precisely because these paths are load-bearing.
- **`labcairn-local`** — tests assert its contents are outside the repository; moving any
  part of it inside the checkout breaks those witnesses.
- **`trial-material`** — must stay outside the repo and unread; it is not an organising
  candidate at all.
- **The symlinks `s161_q7_prep`, `s161_q10_prep`** — a symlink stores a target path, not
  content; moving either end breaks the link. If `dft-service` moves, these must be
  re-pointed, not carried.
- **`p2-09-t05-venv`** — a virtualenv's launcher and `.pth` name their interpreter; the
  project's own record says a copied venv is not a venv of its own. Rebuild, don't move.
- **System/tooling** (`MATLAB`, `VS2022BuildTools`, `wsl`, `$RECYCLE.BIN`,
  `System Volume Information`, `.pnpm-store`, `vs-bootstrap`) — installed software;
  moving breaks installation and Windows' own expectations.
- **`magpie`, `DeepSeek harness purge`, `737bd4ad…`, `workbench-backups`, `w`, `home`,
  a game-crack folder, a secret-scan scratch folder, and a software-installer library, and every other-project directory** — not LabCairn. This
  report deliberately makes no proposal about them.

## 5. Questions for the owner

1. **Tier-3 name.** What should the new container for the not-rule-covered LabCairn
   directories be called? (`E:\labcairn-work` is a placeholder.)
2. **`dft-service` — in or out?** It is a private repo holding the DFT/MD service *and* the
   research archive the project draws on. If it stays where it is, the symlinks stay valid
   for free; if it moves, they must be re-pointed.
3. **`dft-scratch` (93 G) — archive or delete?** It is the bulk of the not-rule-covered
   material. Deleting it is the single largest reclaimable space on the drive, and it is
   the one item here whose loss would be hardest to undo.
4. **`737bd4ad…` (8.5 G HLS cache) and `_displaced_temp_20261022` (62 G)** — both read as
   pure residue; together they are the second-largest reclaimable space after `dft-scratch`.
   Confirm before anything is deleted; this report does not propose it.
5. **`tmp` vs `labcairn-local/tmp`.** Some of `E:\tmp` is LabCairn scratch and some is
   unrelated (`http-status-cheatsheet.html`). Which scratch belongs under
   `labcairn-local/tmp` and which is not ours is a per-file judgement this survey did not
   attempt.
6. **`w`, `home`, and the three unrelated folders** — unidentified or unrelated. No proposal; the owner
   knows what they are.

## Method and limits

Names and top-two-level listings only; no file contents were read except the README
headers of `aqua-dream`, `one-more-pixel`, `neon-overdrive`, `workbench-backups` and
`dft-service`, plus `p2-09-t05-venv/pyvenv.cfg`. `du -sh` at depth 0 was used for size
estimates; directories still measuring are marked `n/a`. Nothing was moved, deleted,
committed or pushed.

## Read 2026-12-05 (later the same day) — what was actually done

The owner approved a scoped clean-up and it was carried out. This section
replaces the proposal's tense with a measurement; nothing above is rewritten.

- **Deleted from `_displaced_temp_20261022`:** the 388 `lcp1*` directories
  (37,499,110 KB ≈ 35.8 G) and `pytest-of-pc/` (1.1 G). Every sampled clone
  was clean; they were Phase 1 verification trees. The remaining 9,231
  entries — Docker, CC Switch, Clash Verge, and the GUID directories — were
  left untouched.
- **Deleted:** the AC-6 Hyper-V guest (`ac6-vm/`, 20 G) and the 17 G of
  Windows evaluation ISOs beside it, on the owner's instruction. No drill
  ever used the guest; the Phase 3 drill record describes it as abandoned for
  an expired evaluation licence and a clock 16 hours ahead.
- **Deleted:** the stale venv `E:\p2-09-t05-venv` (524 M) and the empty
  `E:\worktrees\lc-p1-03`.
- **Moved, not deleted:** the old clone `E:\w\c` into
  `labcairn-local/archive/clones/`; the twelve LabCairn files under `E:	mp`
  into the archive.
- **`labcairn-local`:** 573 root entries to 96; about 490 directories and
  files moved into `archive/`; the 107 names a tracked file references, and
  `secrets/`, `tmp/`, `tmp2/`, `incoming/`, stayed where they were.
- **`.local/`:** the four package caches cleared, 5.9 G to 72 M.

Directories belonging to other projects were not touched at any point.

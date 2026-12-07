# Repository Map

**Status:** current index, 2026-11-12 (classification measured 2026-11-07).
This document classifies the tracked tree. It does not retire historical
records, rewrite frozen acceptance evidence, or authorise Phase 3
implementation.

**Read 2026-11-10 (re-measurement):** the 733-file figure in §1 is the scan at
`055c4fbe272def530147e94e0ccfa991e953e111`, a historical measurement that is
left as written. At the follow-up branch's measured code head
`202bceafde19f07fb4ffc6c9a3dd8792344acc11`, and again at its documentation-only
delivery head `fef141ee4ca2d4434ba004e53adfdf1a63a3a38c`, the count was **821
tracked files**. After the real-sample machine half landed, re-measured at
`e6bf6a20a9327cd0ef78a38b45925cd641c0b818`, `git ls-files | wc -l` prints
**823 tracked files**: 481 `.py`, 192 `.md`, 29 `.json`, 27 `.mjs`, 26
`.tsx`, 23 `.ts`, 13 `.csv`, 7 `.yml`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The two added files are the dated
real-sample Markdown record and its JSON summary. The 27 `.mjs` files are the
`shell/` witnesses and rehearsals recorded in §2 below. No witness in
`tests/` watches this document's file count; it is a dated measurement, not a
claim the CI gate holds.

**Read 2026-11-11 (re-measurement after the CHANGELOG split):** at
`e1019ca3fcfcdca01f3d46d24bec8c30bbca525f` the three phase archives had
raised the dated count to **826 tracked files** and **195 Markdown files**.
After the shell CI workflow and the T08 packaging configuration merged,
`7babd771c810eda460bd8c74983763e1e031b16c` printed **831 tracked files**.
After the full NOTICE dependency surface landed, the measurement at
`ebf86bd7cc78e131c20db7f5217dbfb016ea5b98` prints **833 tracked files**:
483 `.py`, 195 `.md`, 29 `.json`, 30 `.mjs`, 26 `.tsx`, 23 `.ts`, 13
`.csv`, 9 `.yml`, 3 `.pdf`, and the remaining configuration, fixture and
binary files. The 823 / 192, 826 / 195 and 831 / 195 figures are named
earlier measurements, not current totals.

**Read 2026-11-11 (after the packaging guard landed):** at
`422d20979b7306bd0cd8517e5f4261d77f57fe87` the measurement prints
**834 tracked files**: 483 `.py`, 195 `.md`, 29 `.json`, 31 `.mjs`, 26
`.tsx`, 23 `.ts`, 13 `.csv`, 9 `.yml`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The 833 figure is the one named
in the paragraph above; it, and the 823 / 192, 826 / 195 and 831 / 195
figures before it, are earlier measurements, not current totals.

**Read 2026-11-12 (after the NOTICE scope widened):** at
`51ed4cd11b911764d0010570251dad9c8914549e` the measurement prints
**836 tracked files**: 483 `.py`, 195 `.md`, 29 `.json`, 33 `.mjs`, 26
`.tsx`, 23 `.ts`, 13 `.csv`, 9 `.yml`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The two new files are the two the
widened scope added: `.github/web-lockfile-keys.mjs`, the reader §5.4 names
for the web tree, and `shell/test/notice-scope.test.mjs`, the witness that
watches NOTICE's scope against the surfaces it names. The 834 figure is the
one named above and is an earlier measurement, not the current total.

**Read 2026-11-12 (after the web attribution landed):** at
`93f6f37165e9528d901ab00cb3f1aae97a447d5f` the measurement prints
**838 tracked files**: 483 `.py`, 195 `.md`, 29 `.json`, 33 `.mjs`, 26
`.tsx`, 25 `.ts`, 13 `.csv`, 9 `.yml`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The two new files are the web
attribution's: `web/scripts/third-party-notices.ts` and
`web/src/thirdPartyNotices.test.ts`. The 836 figure is the one named above
and is an earlier measurement, not the current total.

**Read 2026-11-12 (after the four-surface licence coverage landed):** at
`4d09901ac6aac1f7d056e536b096596390f4daf4` the measurement prints
**852 tracked files**: 484 `.py`, 195 `.md`, 39 `.mjs`, 29 `.json`, 26 `.tsx`,
25 `.ts`, 13 `.csv`, 9 `.yml`, 6 `.txt`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The fourteen new files are the
licence coverage's: three readers under `.github/` (`installer-binaries.mjs`,
`notice-readers.mjs`, `npm-terms.mjs`), `scripts/notice_licence_watch.py`, six
licence files under `shell/licenses/` with `shell/nsis/licenses.nsh`, and the
three shell witnesses `shell/test/installer-binaries.test.mjs`,
`shell/test/shell-tree-terms.test.mjs` and `shell/test/web-tree-terms.test.mjs`.
The 838 figure is the one named above and is an earlier measurement, not the
current total.

**Read 2026-11-14 (after the browser re-run and the LGPL delivery landed):** at
`47787e348a5f3ff73a9d288a5eeb0b2bceb54251` the measurement prints
**855 tracked files**: 486 `.py`, 196 `.md`, 39 `.mjs`, 29 `.json`, 26 `.tsx`,
25 `.ts`, 13 `.csv`, 9 `.yml`, 6 `.txt`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The three new files since the reading
above are the browser re-run's dated record
(`docs/acceptance/LC-P3-01-browser-rerun-2026-11-13.md`) and the two LGPL
delivery scripts (`scripts/lgpl_replaceability.py`,
`scripts/lgpl_source_release.py`). The 852 figure is the one named above and is
an earlier measurement, not the current total.

**Read 2026-11-14 (after PRs #162–#164 merged):** at
`3cbcbc306c83204d8dc947e046c7ec6e1abd62d4` the measurement prints
**870 tracked files**: 487 `.py`, 198 `.md`, 46 `.mjs`, 30 `.json`, 28 `.tsx`,
26 `.ts`, 13 `.csv`, 9 `.yml`, 6 `.txt`, 3 `.pdf`, and the remaining
configuration, fixture and binary files. The fifteen new files since the
reading above are the version-selection surface (`web/src/app/versions.ts`,
`web/src/views/VersionSelect.tsx`, `web/src/views/VersionSelect.test.tsx`), the
two dated acceptance records
(`docs/acceptance/LC-P3-01-version-select-2026-11-14.md`,
`docs/acceptance/LC-P3-05-input-update-supply-2026-11-14.md`), the LGPL
archive-fetch script (`scripts/lgpl_upstream_archives.py`), and the shell's
supply-and-policy files (`shell/src/command-line.mjs`,
`shell/src/shell-env.mjs`, `shell/labcairn-shell.cmd`,
`shell/shell-env.template.json`, `shell/scripts/installer-hash.mjs`,
`shell/scripts/rehearse-packaged-shell-env.mjs`,
`shell/test/command-line.test.mjs`, `shell/test/shell-env.test.mjs`,
`shell/test/update-path.test.mjs`). The 855 figure is the one named above and
is an earlier measurement, not the current total.

## 1. Classification measured on 2026-11-07

The read-only scan measured **733 tracked files** at
`055c4fbe272def530147e94e0ccfa991e953e111`; the 2026-11-06 figure was **727**
before this map was added, and the six files since are this map and five
Phase 3 planning and decision records: 448 Python files, 169 Markdown
files, 27 JSON files, 24 TSX files, 23 TypeScript files, 13 CSV files, 7
workflow YAML files, and the remaining configuration, fixture and binary
files. It found **0 exact-byte duplicate groups**, **199 Python test files**,
**3,419 declared test functions**, and **38 fixture files**; all four were
re-measured on 2026-11-07 and none of them moved. **Read 2026-11-08:** those
figures are the scan at the commit named, not a running total — the Phase 3 G1
work-order board `docs/plans/PHASE_3-work-orders.md` joined the tree on
2026-11-08 and moves the Markdown count by one whenever the scan next runs. **Read 2026-11-09:** the Phase 3 G1 batch adds seventeen files to the tree — nine under `src/labcairn/editing/`, three documents (`docs/adr/ADR-0021-manuscript-editing-rewrite.md`, `docs/acceptance/LC-P3-02-support-matrix.md`, `docs/acceptance/LC-P3-02-substitute-run-2026-11-08.md`) and five test-side files, one of which is not a `test_*.py` and so carries no shard entry — and every figure above is the scan at the commit named, not this total. The re-scan is a dated follow-up, not a merge-time claim. Test paths are keys in
`.github/ci-shards.json`, `tests/evaluation/manifest.py` and the witness
ledger; they are kept and are not renamed by a cosmetic tidy.

The twelve names that look historical — `ADR_TEMPLATE.md`, `gold_set`,
`*-draft.md`, `test_scaffolding.py` and similar — all have live references in
acceptance records or CI registrations. They are named records, not stale
copies. A file is deleted only when its own claim is retired and its
references are removed in the same change.

## 2. Product source

| Directory | Holds |
|---|---|
| `src/labcairn/` | The product package: API, CLI, security, storage, material readers, paper chain, version graph, roles, skills, analysis, figures, reports and the manuscript editing seam. |
| `migrations/versions/` | Ordered schema migrations. A deployed store keeps every prior migration. |
| `web/src/` | The local workbench: app shell, views, generated API contract and browser tests. |
| `shell/src/` | The Electron desktop shell's main process, service supervisor, window factory, sandboxed preload and live session-guard IPC decisions. |
| `shell/test/`, `shell/scripts/` | The shell's Node witnesses (drain, run modes, security baseline, live guard, dependency surface, native surface) and its real-window rehearsals. These are `mjs` files, not pytest files, and carry no shard entry. |

`pyproject.toml`, `uv.lock`, `.python-version`, `web/package.json`,
`web/pnpm-lock.yaml`, `shell/package.json` and `shell/pnpm-lock.yaml` are build
and dependency pins, not generated debris.
`LICENSE` is the single MIT grant; `NOTICE` records third-party terms.

## 3. Tests and measurement machinery

| Directory or file | Holds |
|---|---|
| `tests/test_*.py` | Product witnesses. Each claim about behaviour needs one; a green tree with a deleted witness is not evidence. |
| `tests/evaluation/` | Evaluation harness, aggregate, report, manifest and JUnit interpretation. |
| `tests/fixtures/public/` | Public synthetic fixtures. Their notice points to the root MIT grant. |
| `tests/fixtures/papers/` | Public paper-shaped fixtures; material words from the owner's pilot corpus stay outside this repository. |
| `tests/docx_corpus.py`, `tests/gold_set_fixtures.py` | Fixture builders and corpus helpers, not duplicate datasets. |
| `conftest.py` | Pytest's shared temporary-root rules. |
| `.github/ci-shards.json` | Runner-measured per-file costs and the six-shard partition. A new test file must be registered here. |
| `scripts/witness_ledger.py` | Compares test-function names across two revisions after a merge. |
| `scripts/cjk_ceilings.py` | Measures the longest Han run per tracked file; the pin watches material leakage. |

`tests/test_ci_shard_coverage.py`, `tests/test_no_reference_leakage.py`,
`tests/test_status_consistency.py`, `tests/test_scaffolding.py` and
`tests/test_readme_accuracy.py` are guards of the measurement machinery
itself. Their historical-looking names are not permission to prune them.

## 4. Documentation and records

| Directory | Holds |
|---|---|
| `README.md`, `README.zh-CN.md` | Public current-state entry points and the status banner. |
| `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/README.md` | Public release record, contribution rules and documentation index. The changelog's dated record lives in the phase archives below. |
| `docs/changelog/` | The phase archives of the changelog: `phase-1.md` (gates G0 to G5), `phase-2.md`, `phase-3.md`. A dated entry joins the archive of its phase. Split 2026-11-11; see the changelog's own entry. |
| `docs/ROADMAP.md`, `docs/handoff/CURRENT.md` | Current phase, delivery pointer and handoff state. Dated sections below the current pointer are historical snapshots. |
| `docs/PHASE_1_WORKORDERS.md`, `docs/plans/PHASE_2-work-orders.md`, `docs/plans/PHASE_3-work-orders.md` | Work-order and gate records. Their old rows are evidence of how a phase was judged. |
| `docs/plans/` | Task breakdowns, ADR impact matrices, the dated Phase 3 scoping pack, the English Phase 3 planning proposal and its execution plan, the Q1–Q96 design traceability, the multisource research-learning supplement of 2026-11-07, the Phase 3 G1 work orders issued 2026-11-08 and other design-only records. |
| `docs/plans/LC-P4-MS-work-order.md` | The Phase 4 multi-source learning work order: the order the paper trajectory, decks and meeting text enter, the evidence plan for G3-1 through G3-4, and what is explicitly out of scope (no audio processing in the first version). |
| `docs/adr/` | Architecture decisions. `Proposed`, `Accepted` and archived states are part of the decision record. |
| `docs/acceptance/` | Named-commit acceptance reports, measured gate verdicts and dated owner decision records. Do not rewrite a frozen verdict to make it look current; add a dated current pointer instead. |
| `docs/research/`, `docs/UPSTREAM_REFERENCES.md` | Upstream source study and binding exclusion checklist. |
| `docs/EVALUATION.md`, `docs/THREAT-MODEL.md`, `docs/RELEASE-NOTES.md`, `docs/REVIEW-DOSSIER.md` | Evaluation protocol, threat model, release record and review dossier. |
| `docs/review-checklist-2026-11-14.md` | The review checklist distilled from the 2026-11-14 multi-round review: six checkable rules (R1–R6) for every gate's review window, each anchored to the day's red run or review catch and its repair commit. |
| `docs/acceptance/rule-memory-and-skills-provenance-2026-12-07.md` | The inventory of the guidance-rule memory outside the tree: the store's path, its counts and per-rule ids, the correction to a count an earlier record carried, and the writing-skills template that had no record. It carries the re-measurement command; read it before quoting any rule or corpus count. |

A stale sentence in a dated acceptance snapshot is a historical fact. A stale
sentence in a current pointer is a defect. The two cases are handled
differently.

## 5. CI, release and operational files

`.github/workflows/` holds eight workflows: `lockfiles.yml`,
`provider-smoke.yml`, `python.yml`, `reference-exclusion.yml`, `release.yml`,
`security.yml`, `shell.yml` and `web.yml` — counted from the directory at
`1e183b16437cf17a7638456b8d2350198eced7b5` on 2026-11-11, the reading
`tests/test_ci_shard_coverage.py::test_the_workflow_directory_count_the_map_prints_is_the_count_it_holds`
re-derives with the shared reader `tests/workflow_job_names.py`. The earlier
figure of seven is the count before `shell.yml` joined on 2026-11-11. **Which
names branch protection requires is read from GitHub, not from this
directory**: the reading taken on 2026-11-11 named fifteen of the tree's
names, the 2026-11-18 re-read named the same fifteen, and the re-read taken
later on 2026-11-18 at `f11fc332278de65c5db8d4d7bb997d10b50e3c75` named
**seventeen required contexts** — those fifteen and the two `shard 5` legs the
matrix grew on 2026-11-15, which the owner added to GitHub's protection that
day — listed in `.github/CI.md`, where `lint` is a required check among them.
The workflows' shape gives 21 now — the matrix went to eight shards on
2026-12-07 — so the reading and the shape no longer agree: the four new legs
(`shard 6` and `shard 7`, on both platforms) are named in
`docs/ci/required-checks-reading.json`'s `pending_protection_additions` and in
the `unprotected-jobs` block of `.github/CI.md`, because adding them to
GitHub's protection is the owner's setting; `shell-test (…)`'s
two legs are not in the reading.
`.github/remeasure_shards.py` and `.github/make_ci_shards.py` maintain the
measured shard partition from a runner log.

`.gitleaks.toml`, `.gitattributes`, `.gitignore`, `.env.example`,
`.python-version`, `web/.npmrc` and the editor configuration files are
configuration, not scratch files.

## 6. Generated and ignored files

`.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/`, `build/`,
`web/dist/`, `.local/`, `.venv/`, `web/node_modules/`,
`shell/node_modules/` and `.claude/worktrees/` are ignored local artefacts.
They are reproducible or machine-local and must never be staged. `.local/` may hold owner-side records;
it is not a second source tree. Runtime test temporary directories belong
outside the checkout.

The 2026-11-06 tidy removed the disposable caches and build output but kept
the virtual environment, local workspace and installed web dependencies.

## 7. Historical records and naming

Names that carry `draft`, `gold_set`, `snapshot`, `evidence`, `acceptance` or
`TEMPLATE` are retained where a live record cites them. Renaming one is a
three-register change: the reference, the CI shard list and the evaluation
manifest must move with it, and runner-measured costs must be re-measured.
No such rename is part of this tidy.

## 8. What this map does not do

It does not delete a witness, accept a model-proposal edge, rewrite a gate
verdict, change a credential, start Phase 3 implementation, publish a
release, or replace the records it classifies.

# W4-C2 frozen-backend trim — acceptance record (2026-12-30)

**Date:** 2026-12-30 (observations CST).
**Type:** dated acceptance record for the owner-approved W4-C2 frozen-backend trim.
**Base:** `origin/main` `d6a94bb6` (`Record the trial kit preparation on 190959e1 (#387)`, which includes #388 and #389), on branch `chore/w4-c2-freeze-trim-2026-12-30`.
**Basis:** [the 2026-12-28 W4-C2 proposal](../audit/w4-c2-freeze-trim-proposal-2026-12-28.md) §4–§5; owner approval recorded for 2026-12-30.
**Status:** applied and verified locally; PR #390 is open on the branch. CI's binary-allowance witness caught the trimmed `uv.lock` size still declared at 305,436 bytes; the declaration is updated to 165,997 bytes in a follow-up commit on the branch. No product source file under `src/` was changed.

## 1. Result in one line

**The frozen backend fell from 226,801,997 B (2,925 files) to 156,408,805 B (740 files), and the unsigned NSIS installer fell from 233,910,107 B historical baseline to 194,146,634 B.** The trimmed frozen executable passed the feature smoke for synthetic DOCX, PDF, XLSX and CSV ingestion, a grouped analysis SVG figure, a four-form report, provider configuration parsing for OpenAI, Anthropic and OpenAI-compatible entries, and the no-approval probe refusal path, with no real credential and no external call. NOTICE and the release workflow's licence checks were re-measured against the trimmed closure and pass.

## 2. What changed

| File | Change |
|---|---|
| `pyproject.toml` | `pydantic-ai-slim[anthropic,openai]>=1,<2` replaces the full extra list; the comment records the owner's 2026-12-30 W4-C2 approval, keeps the 2026-11-17 logfire decision, and retains `tiktoken` because `openai` requires it. |
| `uv.lock` | Re-resolved with `uv lock`; 88 package records removed, 0 added (173 -> 85 lock packages). `uv lock --check` exits 0 and `uv sync --locked --offline` exits 0. The runtime export is 69 requirement rows: 68 on each of Linux, macOS and Windows, union 68, with `httpx2-jsfetch` installing on no supported platform. |
| `tests/size_binary_registry.json` | The `uv.lock` allowance is updated from 305,436 to 165,997 bytes to match the trimmed lock; no test logic changed. |
| `shell/scripts/build-backend-freeze.mjs` | Adds `--exclude-module mypy` (development tool), `--hidden-import matplotlib.backends.backend_svg` (the SVG canvas is imported dynamically when a figure is saved; the automatic backend hook collected only Agg), and `--copy-metadata pydantic_ai_slim` and `--copy-metadata genai_prices` (both read their own distribution metadata at import; without the metadata the frozen provider probe swallowed `PackageNotFoundError` and reported no reading). |
| `NOTICE` | §0.1 Python closure row (69; terms MPL-2.0 and GPL-3.0), §2.2 closure figures and fourteen-row census, and §2.3 entries (certifi MPL-2.0, numpy 2.5.4 OpenBLAS exception, Pillow 13.0.0 FreeType/brotli/zlib) re-measured; the removed tqdm and pywin32 entries are gone. |
| `scripts/notice_licence_watch.py` | Docstring updated to the 69/68/14-row closure; no comparison logic weakened. |
| `tests/test_release_workflow.py` | Closure figures, census row count, bundled-entry count and conditional cross-check updated for the trimmed closure; controls still prove each arm can fail. |
| `.github/workflows/release.yml` | The dependency-licence comment reflects the 68-per-platform closure; the `CONDITIONAL` allow-list is `MPL-2.0: {certifi}` (tqdm left the closure). |
| `docs/audit/w4-c2-freeze-trim-proposal-2026-12-28.md` | Status and outcome section updated with the measured result. |

No import under `src/`, `tests/`, `scripts/`, `shell/` or `web/` referenced a removed package. The product protocol set remains OpenAI, Anthropic and OpenAI-compatible.

## 3. Freeze measurements

Built with PyInstaller 6.22.3 through `node shell/scripts/build-backend-freeze.mjs`; final build 50.7 s, exit 0, `freeze: ok`. The baseline is the existing frozen tree measured on 2026-12-28.

| Artifact | Baseline | Trimmed | Difference |
|---|---:|---:|---:|
| Frozen tree bytes | 226,801,997 | 156,408,805 | -70,393,192 (-31.0%) |
| Frozen tree files | 2,925 | 740 | -2,185 (-74.7%) |
| `labcairn.exe` bytes | 44,909,996 | 29,718,484 | -15,191,512 (-33.8%) |
| `labcairn.exe` sha256 | — | `b50b44a80bdaf8531a2edfa18154b4a7fb0b21ba7c4748dc846d61de2d67b660` | — |
| `_internal` bytes / files | — | 125,895,369 / 641 | — |
| `migrations` bytes / files | — | 794,952 / 98 | — |

Absent from the trimmed tree include mypy, botocore, boto3, grpc, google, hf_xet, tokenizers, cohere, fastavro, fastmcp, temporalio, xai_sdk, mistralai and groq. Present as required include tiktoken, numpy, matplotlib (including the SVG backend), Pillow, cryptography, pdfminer, pypdfium2_raw, lxml and pydantic_core.

## 4. Installer measurements

Built with electron-builder 26.18.0 (`pnpm exec electron-builder --win`) under Node v24.16.0 and pnpm 9.15.9, unsigned by design (no certificate configured), with the output directory outside the checkout. The historical baseline is the 233,910,107 B installer recorded in the 2026-12-28 proposal; the older external installers were not touched.

| Artifact | Bytes | sha256 |
|---|---:|---|
| `LabCairn Setup 0.1.0.exe` | 194,146,634 | `6163b703784a7153be2755a91826dabc05faccb7ca11c7d33387498cb72f15c1` |
| `LabCairn Setup 0.1.0.exe.blockmap` | 202,518 | `3230a7d791479e8b0723af3af2462c185ddb0e796d3ce6140b33a44d184b09a5` |
| `builder-debug.yml` | 7,646 | `31af89a008ad6573f531840c5263de8e1b97829c0f6865ee0529445ceda3ed25` |
| `win-unpacked/LabCairn.exe` | 249,831,936 | `3a324514123981ca01e6b8f836a8b5e163e094f6d59cec9ab939b035bf45d4a0` |
| `win-unpacked` total | 540,788,115 (834 files) | — |

The installer is 39,763,473 B (17.0%) smaller than the 233,910,107 B historical baseline. It is above the proposal's rough 170–180 MB estimate because NSIS compression of the removed backend files saves less than the raw tree delta; the measured backend (156.4 MB) is inside the proposal's 150–165 MB expected range. The packaged `win-unpacked/resources/backend/labcairn/labcairn.exe` is byte-identical to the final freeze executable (`b50b44a8…`), the packaged backend carries all 740 files, and `win-unpacked/resources/web-dist/index.html` is present (595 B). The packaged resources are `app.asar`, `app.asar.unpacked`, `backend`, `elevate.exe`, `labcairn-shell.cmd`, `shell-env.template.json` and `web-dist`.

The build required a short node_modules path: NSIS 3.0.4.1 could not open an include path of 264 characters under the long worktree path. The shell node_modules was temporarily moved to a short junction path for packaging and restored afterwards; no tracked file was changed for this workaround.

## 5. Frozen feature smoke

The smoke ran the final `shell/build/backend-freeze/labcairn/labcairn.exe` against a throwaway workspace outside the checkout, with synthetic material only. No raw material bytes, credentials, session token or API key value are recorded here.

| Step | Result |
|---|---|
| `init --json` | exit 0; database revision `0047`; policy digest `a6ea1c0097f80a6bcb1deaa04b8a0c274a44ed57b82db9d74fadcaca8b558b01`. |
| Synthetic sources | Four bound sources, all readable: DOCX `src-3298d6e66d6e20d3`, PDF `src-d30c5f2b1ffad661`, XLSX `src-c01684653085ac47`, CSV `src-925b4c8616fe959a`. `sources inspect` exit 0 for all four; `task run` inventory exit 0 for all four with output hashes. |
| Empty-task report refusal | `task report` exit 3, `report_content_refused` (nothing in the task to carry). |
| CLI approval chain | `task approval-request` exit 0, approval `01a2c4d4-d064-74c8-9e61-c4efd70f113d`; `task approval-grant` exit 0. |
| CLI figure with CLI approval | `task figure` exit 3, `approval_refused` / `args_changed`. This is a pre-existing surface gap, not introduced by the trim: `task approval-request` digests the raw arguments without the operator's canonical defaults (`grouped_aggregate` adds `aggregate_parameters: {}`) and does not set `depends_on` to the source content hash, while `run_analysis` digests both. The frozen service's `POST /approvals` route carries both fields and is the route used below. |
| Frozen local service | `serve --port <ephemeral> --json` answered `GET /health` 200 with the smoke task id; `POST /approvals` returned 201 for approval `01a2c4d4-dd59-7075-aa15-cc0e39529b87` (args digest `f82a2273da98bc8d5a1797f2aa395baa1cb3564c2dc62d51878eb1d23784c566`, `depends_on` = XLSX content hash); `POST /approvals/{id}/grant` returned 200 with state `granted`. |
| Figure | `task figure` exit 0 with that approval; result kind `GroupedResult`; SVG at `output/01a2c4d4-abc6-7b18-ac46-8dfbba3d500c/analysis/labcairn.analysis.grouped_aggregate/01a2c4d4e14077e59fb296a775655aae.figure.svg`, sha256 `98af9f75ce740feb320666e45f79ec5bcd8d0a09bd6d81d9280c116e8c7023f2`; manifest sha256 `b3e86f73d80dc05bde52a253d37837090a55f7c996d257dda7983ee8c7cd1147`. |
| Report | `task report` exit 0; revision 1 at `output/01a2c4d4-abc6-7b18-ac46-8dfbba3d500c/report/v1/report.json`, sha256 `3104e64d82f695c476c1427726736d87169dbd43ef29c6107cbe7c0266bf0c28`; eight produced files: figure SVG, manifest JSON, report manifest JSON, report.docx, report.html, report.json, report.md and report.pdf. |
| Provider config parsing | `providers.json` with `openai`, `anthropic` and `openai_compatible` entries: `doctor --json` exit 0, three provider findings, all `probed: false`; the OpenAI-compatible entry used `http://127.0.0.1:9/v1`. |
| Probe refusal without approvals | `doctor --probe --json` exit 0 with fake credential environment values and no model.request approval; all three providers `probed: false` and each `probe_error` names the missing approval (`no approval covers the tool_calls probe of …`). Model construction for all three protocols ran before the consent gate refused; no request was sent. |
| Malformed provider config | `doctor --json` exit 3, `workspace_unusable` refusal (no traceback). |
| Missing base_url / unknown protocol | `doctor --json` exit 1 with an uncaught `ValueError` traceback in each case (existing CLI behavior; recorded honestly, not changed by this card). |

The smoke produced no real model request and used no real credential; the credential environment values were the literal string `smoke-not-a-real-key`.

## 6. Verification

| Check | Result |
|---|---|
| `uv lock --check` | exit 0. |
| `uv sync --locked --offline` | exit 0; 85 packages resolved. |
| `scripts/notice_licence_watch.py` | exit 0; closure 69 rows (68 Windows, 68 macOS, 68 Linux, union 68, one on no platform); census 14 rows; 68 labels read here plus one foreign `httpx2-jsfetch`; §2.3 entries 3; no closure, census, bundled, version, terms or conditional findings. |
| `tests/test_release_workflow.py` | 37 passed, 3 skipped (the three skips require upstream archive directories that are not present in this run). |
| Full preflight | `scripts/preflight.py` exit 0, 10 steps OK: ruff check, ruff format check, mypy --strict, Python witnesses 1366 passed (2 warnings), web lint, web format:check, web typecheck, web test 69 files / 658 tests, web build, shell npm test 221 tests. |
| External-path witness | `tests/test_external_path_references.py` 10 passed; this card adds no new `E:/labcairn-local` path. |
| Witness ledger | `scripts/witness_ledger.py d6a94bb6 HEAD`: before 5126 test functions / after 5126 test functions; `LOST -- none. Every test function that existed before still exists.` |
| `tests/test_tree_carries_no_oversized_or_undeclared_binaries.py` | 9 passed after updating the `uv.lock` allowance; before the fix the size-drift test failed as CI reported. |
| Python-only preflight after the fix | `scripts/preflight.py --python-only` exit 0, 4 steps OK: ruff check, ruff format check, mypy --strict, Python witnesses 1366 passed (2 warnings). |

## 7. Risks and limits

- The installer is 194.1 MB, 14.1 MB above the proposal's rough 170–180 MB estimate, though 17.0% below the historical 233.9 MB installer and with the backend inside the expected 150–165 MB range.
- The CLI `task approval-request` path for `analysis.run` still cannot mint a grant that the run accepts (canonicalisation of operator defaults and the `depends_on` source hash are missing from the CLI surface). The frozen service's `POST /approvals` route works and was used; fixing the CLI surface is outside this card.
- `doctor --json` still exits 1 with a raw `ValueError` traceback for a missing OpenAI-compatible `base_url` and for an unknown protocol; malformed JSON is a structured `workspace_unusable` refusal. This is existing behavior, not introduced by the trim.
- The installer is unsigned (no certificate configured), as before.
- No live provider request was made; the smoke verifies configuration parsing, model construction and the consent refusal path, not a billed provider call.
- **Preflight gap recorded, not fixed:** `tests/test_tree_carries_no_oversized_or_undeclared_binaries.py` is not in `scripts/preflight.py`'s `PYTHON_WITNESSES`, so the local full preflight did not catch the trimmed `uv.lock` size-allowance drift; CI's `python-quality` shard did. The allowance is updated; adding this witness to preflight is left for a follow-up.
- **Cross-card flaky witness (recorded, not changed here):** the commander reported that PR #389's `web-quality` job saw one flaky failure in `web/src/app/workbench.test.tsx > draws the one screen the address names` (a `findByRole` timeout), which passed on rerun and passed locally and in the other CI runs. Card G does not touch that test or fix it; this is a recorded witness for a separate follow-up card.

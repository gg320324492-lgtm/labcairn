# W4-C2 — frozen-backend trim: measurement and proposal (2026-12-28)

**Status:** approved by the owner on 2026-12-30 and applied on branch
`chore/w4-c2-freeze-trim-2026-12-30`. The 2026-11-17 release-graph decision was
re-opened explicitly for this trim. The dated measurements, smoke and
verification are in [the 2026-12-30 acceptance record](../acceptance/w4-c2-frozen-backend-trim-2026-12-30.md); §7 records the outcome here.

**Measured on:** this machine, 2026-12-28, against the existing frozen tree at
`E:/LabCairn/shell/build/backend-freeze/labcairn` and the project virtualenv
`E:/LabCairn/.venv` (Python 3.12.13). The tree was not rebuilt; the installer
was not rebuilt. Sizes are bytes on disk, not runner measurements.

## 1. Baseline measured here

| Artifact | Measured | Audit 2026-12-27 |
| --- | ---: | ---: |
| Frozen backend tree | 226.8 MB (2,925 files) | 222 MB |
| `labcairn.exe` | 44.91 MB | 44,909,996 B |
| `_internal/` | 24.71 MB at its top level; the rest is nested packages | 179 MB total |
| Installer | not rebuilt here | 233,910,107 B |

Largest entries in the frozen tree (measured):

| Entry | MB |
| --- | ---: |
| `_internal/numpy.libs` | 21.16 |
| `_internal/botocore` | 18.91 |
| `_internal/matplotlib` | 14.39 |
| `_internal/PIL` | 13.51 |
| `_internal/grpc` | 12.04 |
| `_internal/cryptography` | 9.90 |
| `_internal/hf_xet` | 8.29 |
| `_internal/pdfminer` | 7.89 |
| `_internal/tokenizers` | 7.86 |
| `_internal/pypdfium2_raw` | 7.38 |
| `_internal/lxml` | 6.91 |
| `_internal/numpy` | 6.37 |
| `_internal/pydantic_core` | 5.54 |
| `_internal/tiktoken` | 2.45 |
| `_internal/fastavro` | 0.90 |
| `_internal/mypy` | 0.73 |
| `_internal/google` | 0.72 |
| `_internal/boto3` | 0.66 |

## 2. What the product actually uses

`src/labcairn/providers/credentials.py` defines `Protocol` with exactly three
values: `OPENAI`, `ANTHROPIC` and `OPENAI_COMPATIBLE`. No product file imports
`botocore`, `boto3`, `grpc`, `google`, `hf_xet`, `tokenizers`, `fastavro`,
`mypy` or `tiktoken` directly; they arrive through the dependency graph.

`pyproject.toml` currently declares:

```
pydantic-ai-slim[ag-ui,anthropic,bedrock,cli,cohere,evals,fastmcp,google,
groq,huggingface,mcp,mistral,openai,retries,spec,temporal,ui,vertexai,xai]
```

The 2026-11-17 owner decision dropped only the `logfire` extra. The remaining
extras are the release graph the owner kept.

## 3. Candidate trim and dependency evidence

Reverse-dependency checks in the installed environment:

| Package | Frozen MB | Why it is present | Can it leave with the current protocol set? |
| --- | ---: | --- | --- |
| `botocore` | 18.91 | `pydantic-ai-slim[bedrock]` / `boto3` | yes, if `bedrock` is dropped |
| `boto3` | 0.66 | `pydantic-ai-slim[bedrock]` | yes, with `bedrock` |
| `grpc` | 12.04 | `google-genai` / `xai-sdk` / `temporalio` extras | yes, if `google`, `vertexai`, `xai`, `temporal` are dropped |
| `cryptography` | 9.90 | `Authlib`/`joserfc` via `fastmcp`, or `google-auth` via `google`/`vertexai` | yes, if those extras are dropped; verify the rebuilt closure |
| `hf_xet` | 8.29 | `huggingface-hub` via `pydantic-ai-slim[huggingface]` | yes, with `huggingface` |
| `tokenizers` | 7.86 | `cohere` via `pydantic-ai-slim[cohere]` | yes, with `cohere` |
| `fastavro` | 0.90 | `cohere` | yes, with `cohere` |
| `google` | 0.72 | `google-genai` via `google`/`vertexai` | yes, with those extras |
| `mypy` | 0.73 | development tool, not a runtime dependency | yes, via a freeze exclude or a clean freeze environment; not a dependency-graph change |
| `tiktoken` | 2.45 | `pydantic-ai-slim[openai]` requires it | **no** while `openai` stays |

The directly named removable entries total about 60.0 MB in this tree. The
audit's 65 MB figure includes transitive packages (`s3transfer`, `jmespath`,
`google-auth`, `google-api-core`, `googleapis-common-protos`, `cohere`,
`huggingface-hub`, `temporalio`, `xai-sdk`, `mistralai`, `groq`, `fastmcp`,
`mcp`, and others). A rebuilt freeze is required to measure the real closure;
the expected range is backend 226.8 MB to about 150-165 MB and installer
233.9 MB to about 170-180 MB.

## 4. Proposed change (approved and applied 2026-12-30)

1. After the owner re-opens the 2026-11-17 release-graph decision, reduce the
   `pydantic-ai-slim` extra list to the protocols the product implements:
   `openai` and `anthropic` (plus any extra a product import actually needs,
   verified by `-X importtime` and the feature smoke below). Drop `bedrock`,
   `google`, `vertexai`, `huggingface`, `cohere`, `groq`, `mistral`, `xai`,
   `temporal`, `fastmcp`, `mcp`, `ag-ui`, `cli`, `evals`, `spec`, `ui` and
   `retries` only if the rebuilt tree proves none is needed.
2. Keep `tiktoken` while `openai` is declared; do not remove it by hand.
3. Exclude `mypy` from the freeze (it is a development tool) if it remains in
   the build environment; this is a freeze-script change, not a dependency
   change.
4. Rebuild the freeze and installer, then record the new tree size and
   installer bytes in this document.

## 5. Witness plan for the owner-approved change

- **Freeze size check:** measure the rebuilt `shell/build/backend-freeze/labcairn`
  tree and installer bytes; compare with the baseline above.
- **Feature smoke:** run the product's own DOCX, PDF, XLSX, figure, report and
  provider paths against the rebuilt frozen executable. The provider smoke
  covers OpenAI, Anthropic and OpenAI-compatible configuration parsing and the
  existing refusal paths; no real credential or external call is required for
  the local smoke.
- **No feature loss:** the existing test suite and the frozen-exe drill must
  pass; any missing module is a rollback trigger.

## 6. Decision gate

The 2026-11-17 decision kept the pydantic-ai extras. This card does not
re-open it. The owner must explicitly approve the release-graph trim before
any dependency, lockfile, freeze or installer change is made.

**Opened 2026-12-30:** the owner approved the W4-C2 release-graph trim; the
change was applied on branch `chore/w4-c2-freeze-trim-2026-12-30`.

## 7. Outcome (2026-12-30)

- Frozen backend tree: **156,408,805 B / 740 files** (baseline 226,801,997 B /
  2,925 files; -70,393,192 B, -31.0%).
- `labcairn.exe`: **29,718,484 B** (baseline 44,909,996 B; -15,191,512 B,
  -33.8%), sha256 `b50b44a80bdaf8531a2edfa18154b4a7fb0b21ba7c4748dc846d61de2d67b660`.
- Installer: **194,146,634 B** (historical baseline 233,910,107 B; -39,763,473 B,
  -17.0%), sha256 `6163b703784a7153be2755a91826dabc05faccb7ca11c7d33387498cb72f15c1`.
  It is above this proposal's rough 170-180 MB estimate because NSIS
  compression saves less than the raw tree delta; the backend is inside the
  150-165 MB expected range.
- Runtime closure: **69 requirement rows**, 68 on each of Linux, macOS and
  Windows, union 68, one on no supported platform (`httpx2-jsfetch`).
- Freeze-script additions found by the smoke: `--exclude-module mypy`,
  `--hidden-import matplotlib.backends.backend_svg`, and metadata copies for
  `pydantic_ai_slim` and `genai_prices`. No product source file changed.
- NOTICE §0.1/§2.2/§2.3, `scripts/notice_licence_watch.py`,
  `tests/test_release_workflow.py` and `.github/workflows/release.yml` were
  re-measured for the trimmed closure; `uv lock --check` and
  `uv sync --locked --offline` pass. The frozen feature smoke and its honest
  limits are recorded in
  [the 2026-12-30 acceptance record](../acceptance/w4-c2-frozen-backend-trim-2026-12-30.md).

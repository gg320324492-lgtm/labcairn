# The model registry's backend: configuration, read route, and the honoured choice

**Date:** 2026-12-11
**Kind:** backend card of the hosted model registry (Phase 5.3)
**Branch:** `claude/adoring-hellman-4b0b13` (worktree `adoring-hellman-4b0b13`),
based on `84ea4fa5`. Not pushed, no pull request, no CI run.

## 1. What this card is

A reader picks a model by its display name and sends the registry id back.
The service owns the registry configuration, answers `GET /models` with the
five agreed fields and nothing else, resolves the choice on the three request
bodies, and refuses an unknown or unavailable id rather than substituting
another model. The credential stays outside the repository and never appears
in a response.

## 2. What was built

**The registry and its reader** (`src/labcairn/providers/registry.py`):
`models.json`, a sibling of the workspace's `providers.json`. Each entry
carries an id, display name, protocol (`anthropic`, `openai` or
`openai_compatible`), provider model id, base URL, timeout, output ceiling,
availability, note, and a credential source description. The reader rejects
an unknown protocol, a duplicate id, a missing or empty required field, an
unknown key, a non-positive timeout, an OpenAI-compatible entry without a
base URL, an available entry with no credential source, and an available
entry whose note still says `unavailable`. The shape admits many models and
several protocols; it is seeded below with the one model this workspace
already configures.

**The read route** (`GET /models` in `src/labcairn/api/routes.py`): serves
`id`, `display_name`, `protocol`, `available` and `note` for every registry
entry, and no base URL, provider model name or credential source. A service
assembled without a registry answers an empty list. The path moved from
`AGREED_PATHS` to `API_PATHS` in `web/src/api/paths.ts`, and the generated
types replaced the hand-written `RegistryModel` in
`web/src/models/contract.ts`.

**The honoured choice.** `POST /conversations`,
`POST /conversations/{id}/messages` and `POST /review/suggest` accept an
optional `model_id`. Absent or null keeps the earlier behaviour. A named
model is resolved before any write; an unknown id is refused with
`model_not_registered`, and an unavailable id with `model_unavailable`.
The suggestion route builds the real transport from the resolved entry's own
protocol, model, base URL, timeout, ceiling and credential source, with the
workspace's probe cache and key; it does not fall back to the authorisation
record's provider when a choice is sent.

**The conversation's registration.** Within one conversation, the first turn
that resolves a model writes one registration row: conversation id, model id,
protocol, provider model, registering turn id and moment. A later turn on the
same model references that row and writes nothing; a turn on another model
registers it once and makes it the conversation's current model. The read
answers `current_model_id` and the registry's `current_model_display_name`.
An unknown or unavailable id refuses and registers nothing. The mechanism
uses migration `0042_model_registry_choices.py`, which adds
`conversation_model_registrations` and the nullable model ids on the
conversation and message rows.

## 3. The registry file and its keys' provenance

The registry lives outside the repository at
`E:/labcairn-local/pilot-ws/models.json`, beside the workspace's existing
`providers.json`. It is seeded with the one model this workspace already
configures:

| field | value |
|---|---|
| id | `minimax-m3.1-flash` |
| display name | `MiniMax M3.1 Flash` |
| protocol | `anthropic` |
| provider model id | `MiniMax-M3.1-Flash` |
| base URL | `https://api.minimax.cn/anthropic` |
| timeout | 60 s |
| output ceiling | 6089 tokens |
| availability | available |

The credential is the existing source named by the workspace's provider
configuration, `E:/labcairn-local/secrets/minimax-m31-flash-active.txt`.
The registry records the source path only; `load_credential` resolves the
value, and no record or response reads it. Both external paths are entered
in `docs/ci/external-paths.json`.

## 4. The refusals

| refusal | reason | witness |
|---|---|---|
| unknown protocol | `RegistryError` naming the protocol | `test_an_unknown_protocol_is_refused` |
| duplicate id | `RegistryError` naming the id | `test_a_duplicate_id_is_refused` |
| missing or empty required field | `RegistryError` naming the field | `test_a_missing_field_is_refused`, `test_an_empty_field_is_refused` |
| unknown key | `RegistryError` naming the keys | `test_an_unknown_key_is_refused` |
| malformed JSON or absent file | `RegistryError` | `test_malformed_json_is_refused`, `test_a_missing_file_is_refused` |
| available with no credential source | `RegistryError` | `test_an_available_model_without_a_credential_source_is_refused` |
| available with note `unavailable` | `RegistryError` | `test_an_available_model_whose_note_says_unavailable_is_refused` |
| unknown id at a route | 403 `model_not_registered` | `test_an_unknown_id_is_refused_before_any_write` |
| unavailable id at a route | 403 `model_unavailable` | `test_an_unavailable_id_is_refused_with_its_own_reason` |
| unavailable or unknown id at a route | no registration row | `test_a_refused_id_registers_nothing` |

## 5. Commands and exit statuses

The run used the worktree's own `uv sync --frozen` environment, with
`TEMP`, `TMP` and `MPLCONFIGDIR` outside the repository and a fresh
`--basetemp` for each run.

```
uv run python -m ruff check .                                     # 0
uv run python -m ruff format --check .                           # 0
uv run python -m mypy --strict src                               # 0
uv run python -m pytest tests/test_api.py tests/test_model_suggestions.py \
  tests/test_home_api.py tests/test_model_registry.py \
  tests/test_model_registry_api.py tests/test_store_migrations.py \
  tests/test_service_model_wiring.py tests/test_cli_suggest.py \
  -q --basetemp=...                                               # 0 (255 passed, 1 skipped)
uv run python -m pytest tests/test_status_consistency.py \
  tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py \
  tests/test_no_reference_leakage.py tests/test_evaluation_harness.py \
  tests/test_external_path_references.py -q --basetemp=...         # 0 (as recorded in §6)
cd web && pnpm typecheck                                          # 0
cd web && pnpm test                                               # 0 (63 files, 690 tests)
cd web && pnpm format:check                                       # 0
```

The status-anchor witness initially reported 25 drifted pointers caused by
the moved lines in `src/labcairn/api/routes.py`, `src/labcairn/api/app.py`,
`src/labcairn/cli/commands.py` and the regenerated `web/src/api/generated.ts`;
each pointer was re-anchored to the line that now carries its cited words, and
the witness is green after that correction.

## 6. What was not run

* The full Python suite. The affected suites and the tree's own witnesses were
  run; the whole suite was not.
* CI, and therefore `python .github/remeasure_shards.py <run-id>`. This card
  changes files under `src/` and `tests/`, so the shard-cost anchor in
  `.github/ci-shards.json` is invalidated: the two new test files are placed
  in the existing shards and the evaluation manifest, but their measured costs
  and the re-balanced partition must come from a runner. The main window runs
  the re-measurement after the push.
* A real model call. The transport wiring is exercised against a credential
  file in a temporary workspace; no request was sent to a provider.
* The browser preview. The frontend change is the generated type and the path
  move; typecheck, lint, format and the web suite cover it.

## 7. Files

* `src/labcairn/providers/registry.py` — the registry, its validation and
  its public wire shape.
* `src/labcairn/api/contracts.py` — `RegistryModelWire`, and `model_id` on
  the three request bodies.
* `src/labcairn/api/app.py` — the `model_registry` injection.
* `src/labcairn/api/routes.py` — `GET /models`, model resolution, the
  per-model transport, and the registration-carrying conversation routes.
* `src/labcairn/application/home.py` — the choice on the turn, the
  once-per-model registration, and the conversation's current model.
* `src/labcairn/application/refusal.py` — `model_not_registered` and
  `model_unavailable`.
* `src/labcairn/db/models.py` and
  `migrations/versions/0042_model_registry_choices.py` — the registration
  table and the nullable model ids.
* `src/labcairn/cli/commands.py` — reads the workspace's `models.json` and
  wires it into the service.
* `web/src/api/paths.ts`, `web/src/models/contract.ts`,
  `web/src/api/generated.ts`, `web/src/test/fakeApi.ts` — the path moves into
  `API_PATHS`, the generated type, and the fixtures' new field.
* `tests/test_model_registry.py`, `tests/test_model_registry_api.py` — the
  registry's refusals and the service-edge witnesses, including the four
  registration witnesses.
* `tests/test_store_migrations.py`, `tests/evaluation/manifest.py`,
  `.github/ci-shards.json`, `docs/ci/external-paths.json` — the new table,
  the new files' class and shard placement, and the two external paths.

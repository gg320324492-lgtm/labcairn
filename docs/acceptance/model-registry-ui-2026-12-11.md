# The model registry's picker: what the interface half is, and what it waits for

**Date:** 2026-12-11
**Kind:** frontend card of the hosted model registry (Phase 5.3)
**Branch:** `claude/ecstatic-banach-7a1893` (worktree `ecstatic-banach-7a1893`),
based on `555e2f70`. Not pushed, no pull request, no CI run.

## 1. What this card is

A reader picks a model by its display name, the way one picks a model in any
agent product, and never types a URL or an API key. The registry itself (the
service-side configuration file, the credential file outside the repository,
the `GET /models` route) is the next card. This card is the interface half: the
picker, the wiring that carries the choice, the agreed contract written down as
types, and the fixtures that mirror it.

Everything here is under `web/src`, plus the Han registries the tree's
accounting holds (`tests/test_chinese_totals_pin.py` and
`tests/cjk_run_classes.json`). No Python under `src/` was touched and no
backend behaviour changed.

## 2. What was built

**The contract, as types** (`web/src/models/contract.ts`): the shape of a
registry model, the three read states, the reader that refuses an answer which
is not a list of models, and `ModelChoice`, the `model_id` a request body
carries.

**One read for the frame** (`ModelsProvider.tsx`, `ModelsContext.ts`): the
registry is read once per page and every surface draws that answer.

**One choice for the frame** (`selection.ts`): the composer's chip and the
settings popover's row write the same store, the way the suggestion source
already does. What is stored is the id the reader picked; which model the
requests carry is derived from the registry's answer - the chosen one while it
is available, else the first available model, else none. The choice is not
persisted: the page starts with the registry's first available model.

**The picker** (`ModelPicker.tsx`): one radio row per model the registry
returned, in its order, labelled by its display name and nothing else. An
unavailable model is drawn, marked, and cannot be chosen. A registry with no
available model is a state with its own sentence, not an empty list.

**The composer's chip** (`skills/HomeComposer.tsx`): the chip is now a button
that names the chosen model and opens the picker in a popover. The composer is
off when no model is available, or when the list could not be read. It no
longer reads `GET /agent/configuration`; the registry's availability is the
fact the chip shows.

**The settings row** (`app/SettingsPopover.tsx`): a row labelled with the
interface's word for "model", offering exactly the registry's models by display
name, with unavailable ones disabled and the whole row disabled with a sentence
when there is none to choose or the read failed.

**The request bodies**: `POST /conversations`,
`POST /conversations/{conversation_id}/messages` and `POST /review/suggest`
each carry `model_id` - the chosen model's id, or `null` when no model is
available. The review desk reads the same store, so a run started from the desk
names the model the picker shows.

**The fixtures** (`test/fakeApi.ts`): `GET /models` answers from
`state.models`, and `failModelList` makes the read fail. The initial registry
holds the MiniMax configuration the workspace already runs (`minimax`,
display name `MiniMax-M3.1-Flash`, protocol `anthropic`, available) and one
entry that is not available, so the unavailable state can be seen without
changing the list.

**Two stylesheet rules**: the model popover opens towards the row's start, so
it stays inside the frame under a chip at the row's end; and a settings select
cannot grow wider than its row.

## 3. The contract as agreed

`GET /models` returns the registry's models:

```json
[
  {
    "id": "minimax",
    "display_name": "MiniMax-M3.1-Flash",
    "protocol": "anthropic",
    "available": true,
    "note": null
  }
]
```

- `protocol` is one of `anthropic`, `openai`, `openai_compatible`.
- `note` is the registry's own note, or `null`.
- Display names only reach the reader. No base URL and no key appears in the
  response or in the interface, and no field in the interface accepts one.

The choice travels as `model_id` in the request bodies of the conversation
send and of the suggestion run.

Two details the card had to settle and the contract did not name:

- **The credentials of the read.** The interface reads `/models` with the
  workbench's own client (the service token, no cookie), the same client that
  reads `/agent/configuration`. If the backend card makes the route a
  signed-in one, the reader moves to the account client.
- **Where the path lives.** `/models` is in `AGREED_PATHS` in `api/paths.ts`,
  not in `API_PATHS`, because the drift check holds that every path in
  `API_PATHS` is a route the service declares today and the service does not
  declare this one yet.

## 4. What is deferred to the backend card

- The `GET /models` route itself, and the service-side configuration file and
  credential file it reads. Only the existing MiniMax configuration is
  registered at first.
- Moving `AGREED_PATHS.models` into `API_PATHS` once the service declares the
  route, at which point the drift check covers it; and the generated types
  replacing `web/src/models/contract.ts`.
- Making the service honour `model_id`. Until then the fixtures accept it and
  the real service ignores it, so against the real service the read fails and
  the composer is off.
- Whether `note` may ever carry anything the interface should not draw. The
  interface draws the note as the registry gave it.

## 5. Verification

Commands run from `web/` unless stated otherwise, with the exit status each
one returned.

| Command | Exit | Result |
| --- | --- | --- |
| `pnpm install --frozen-lockfile --prefer-offline` | 0 | dependencies installed in the worktree |
| `pnpm typecheck` | 0 | no diagnostics |
| `pnpm lint` | 0 | 0 errors, 12 warnings, all in `src/accounts` files this card did not touch |
| `pnpm test` | 0 | 63 files, 690 tests passed; run three times in a row after the last change |
| `pnpm format:check` | 0 | all files formatted |
| `pnpm build` | 0 | production build, third-party notices in order |
| `uv sync --frozen` (repository root) | 0 | the worktree's own virtual environment |
| `uv run python -X utf8 scripts/cjk_ceilings.py --classify --json` | 0 | re-measured the runs of `web/src/app/strings.ts` |
| `uv run pytest tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py tests/test_chinese_run_classes.py -q` | 0 | 128 passed, with the base temp directory outside the repository |
| `uv run python scripts/build_external_path_ledger.py --write` | 0 | the ledger holds the two paths section 6 names |
| `uv run pytest tests/test_external_path_references.py -q` | 0 | the ledger's own witness |
| `node capture.mjs http://127.0.0.1:5199/ <outDir>` | 0 | 6 screenshots, no page errors |

**The Han registries were re-pinned.** `web/src/app/strings.ts` gained the
model picker's seven sentences and lost the chip's old one: its Han total moved
from 7669 to 7700, and its classified runs from 1360 to 1366. Both registries
were re-measured in the same change. No other file's load moved.

**The witnesses were mutation-checked.** Seven mutations, each breaking one
property the card claims, were applied one at a time to the worktree and each
was caught by the test named for it: the conversation bodies dropping
`model_id`; the suggestion run dropping it; an unavailable row becoming
choosable; an unavailable model becoming the one the requests carry; the
settings row drawing the id instead of the display name; the reader accepting
any answer as a list of models; and the picker listing a model the registry did
not return. 7 of 7 were killed, and every file was restored afterwards.

**One witness was flaky and was fixed.** The settings test asserted the
sentence for "no available model" straight after the row was found disabled,
and the row is disabled while the registry is still being read as well; under
full-suite load the assertion ran in between. The test now waits for the
sentence itself, and three consecutive full-suite runs were green.

**What was not run.** The Python suite as a whole; the application against the
real service (the route it would call does not exist yet); CI, a push or a pull
request, which this card does not start.

## 6. Screenshots

Outside the repository, captured in headless Edge from the worktree's own
development server with the fake API answering `fetch` (the registry's route
does not exist in the service yet), at 1191x742 CSS px and 2x device pixels, in
both themes:

- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/home-dark.png`
- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/home-light.png`
- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/picker-dark.png`
- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/picker-light.png`
- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/settings-dark.png`
- `E:/labcairn-local/design-review-20261211/model-registry-ui/shots/settings-light.png`

The script that took them is
`E:/labcairn-local/design-review-20261211/model-registry-ui/capture.mjs`.

The first capture showed the model popover running past the right edge of the
frame, with the unavailable row's state out of sight; the popover now opens
towards the row's start, and the six images above are from the second capture.

## 7. Things a reader may want to know

- **The protocol is not drawn.** The picker shows the display name and the
  registry's note; the protocol travels in the response and is checked by the
  reader, but the interface has no label for it.
- **A choice that goes away falls back.** If the model the reader chose is no
  longer available, the requests carry the first available model rather than
  naming a model the service cannot run.
- **A disabled control in jsdom.** `fireEvent.click` on a disabled radio still
  reaches React's change handler under jsdom, which a browser does not do; the
  picker's handler ignores a change for a model that is not available, so the
  test and the browser agree.

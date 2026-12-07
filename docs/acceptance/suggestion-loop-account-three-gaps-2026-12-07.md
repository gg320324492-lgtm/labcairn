# The suggestion loop's account — three gaps closed, 2026-12-07

**What this is.** Three defects measured against the tree in the
suggestion loop's account, each built and witnessed:

1. The remedy the provider layer classifies never reached a reader.
2. The local stand-in wrote an English instruction sentence into a
   Chinese manuscript.
3. A suggestion carried no reason for itself, at any layer.

**Where this lives.** Worktree `determined-euclid-c70865`, branch
`claude/determined-euclid-c70865`, three commits on top of `f59ec285`:

- `c055d00d` — the request's remedy reaches the run record.
- `b955a9f6` — the stand-in answers in the interface's language.
- `48180618` — the grounds contract, storage, wire and desk.

No push, no pull request, no CI run. The local measurements below are
the evidence until a runner says otherwise.

## 1. The remedy reaches a reader

`src/labcairn/providers/errors.py` classifies every provider failure as
`(retryable, user_action, message)`. `SuggestionRequestEntry` recorded
only `retryable`, so the desk could say a failure was final and never
say that the credential or endpoint had to change first.

- **The entry** (`src/labcairn/application/model_suggestions.py`) now
  carries `user_action` — the class names `retry`, `settings`, `none`,
  never prose — and reads it back from the stored request record.
  A record written before the field reads `None`.
- **The wire** needed no contract change: `ReviewSuggestRun.requests`
  serves the entry objects as they are. `web/src/api/generated.ts` was
  regenerated.
- **The desk** (`web/src/views/ReviewDeskView.tsx`) maps the three
  values onto `重试这条意见` / `调整模型设置后再试` / `无需处理`, and draws
  no remedy when the record has none — an absent remedy is not
  "nothing to do".

Witnesses:

- `tests/test_model_suggestions.py::test_a_non_retryable_failure_is_not_retried_and_falls_back`
  asserts a 401's entry carries `user_action == "settings"` on the run
  **and** after `read_suggestion_run`, so the field survives the row.
- `tests/test_review_api.py`'s per-request field-set witness names
  `user_action`.
- `web/src/views/ReviewDeskView.test.tsx` draws three failed entries
  (retry/settings/none), asserts the three Chinese sentences and that
  the class names are not shown; a fourth entry without the field draws
  no remedy line.

## 2. The stand-in writes the interface's language

D-4 kept the substitute and recorded its English template as the known
cost. That cost is removed:

- `SubstituteTransport.send` now reads the comment back out of the
  desensitised prompt (`_comment_from_prompt`) instead of quoting the
  prompt's English instruction, and renders its template in Chinese.
- `SubstituteSuggestionSource`'s substitution marker is Chinese too,
  instead of the old English note.
- Both still carry only the paragraph and the comment the event
  carried, and every suggestion still answers under `substitute-model`.

Witnesses: the substitute-run test asserts the Chinese marker and the
absence of the English sentence in every stored suggestion; a second
test drives `SubstituteTransport` with a real desensitised request and
asserts the Chinese template, the comment it was given, and that no
author name appears.

**What the fakes hold.** The tests drive the deterministic stand-in and
scripted transports. They establish that the template is Chinese and
that it names only request material; they cannot establish how a real
model phrases its replacement.

## 3. A suggestion carries its grounds

The loop's prompt now asks for exactly two labelled lines:

```
GROUNDS: <one line saying why the replacement answers the comment>
REPLACEMENT: <the replacement text for the passage>
```

- **Parse** — `parse_grounded_answer` splits the answer. A missing
  `REPLACEMENT:` label keeps the whole answer as text with no grounds; a
  `GROUNDS:` label after the replacement is not treated as a reason. The
  loop never invents a reason and never refuses the answer.
- **Store** — `ApprovedEdit.grounds` and `ReviewSuggestionRow.grounds`
  (migration `0037`, nullable, no backfill), with the same
  column-presence probe the evidence field uses. An empty or whitespace
  grounds is stored as `None`.
- **Wire** — `ReviewSuggestionData.grounds` (nullable) on the read and
  `ReviewSuggestionBody.grounds` on `POST /review/suggestion`;
  `generated.ts` regenerated. The web contract and the sample fixture
  carry the field.
- **Draw** — `ReviewDeskView`'s suggestion block draws `建议理由` under
  the rewrite only when a reason is present.

Witnesses: `test_a_labelled_answer_keeps_its_grounds_and_drops_the_labels`
(a scripted transport answers in the shape; the store and
`GET /review/opinions` return the reason and a label-free replacement),
`test_an_answer_without_the_labels_degrades_to_no_grounds` (the whole
answer is the replacement, `grounds` is `None`),
`test_the_grounds_parser_keeps_what_it_cannot_read_as_the_replacement`
(the malformed cases), the field-set witnesses in
`tests/test_review_desk_live.py`, and the desk test that draws the
reason when the wire carries one and nothing when it does not.

**What the fakes hold.** Scripted transports and the local stand-in
exercise the whole path. They establish the contract's shape and both
degradation branches. They do not establish that the authorised external
model follows the instruction.

## Real-model verification is outstanding — and needs the owner's word

No real model request was made: it costs the owner money and the
machine would leave the workspace. A real request, when the owner
authorises one, must establish:

1. The real model answers in the `GROUNDS:` / `REPLACEMENT:` shape at
   all, and the loop stores only the replacement text without labels.
2. The grounds the model gives are a reason rather than a restatement,
   and the desk shows it under the right suggestion.
3. On a real provider failure, `classify_exception` produces the
   `user_action` the desk now draws (`retry` for a transient 5xx,
   `settings` for an auth rejection), on the same entry as `retryable`.
4. The substitute's Chinese template is what a reader sees when the run
   falls back.

Until that happens, items 1–3 are held only by the fakes and the
contract; this record is the pointer that they were not measured
against a live model.

## Measurements taken

On the tree after the three commits, Windows 11, the worktree's own
`uv sync` venv and `pnpm` install:

- `pytest` over the touched files (suggestion loop, store migrations,
  API and review routes, Chinese accounting, leakage):
  **328 passed, 1 skipped** — `--basetemp` outside the repository.
- `pnpm --dir web test`: **605 passed (52 files)**.
- `ruff check`, `ruff format --check`, `mypy --strict` on every changed
  Python file; `pnpm typecheck`; prettier on the changed web files.

The Chinese accounting was re-measured, not carried: the totals pin,
the longest-run registry and the run-class registry were re-derived from
the tree after the new strings landed, and all three witnesses pass.

## One deviation, stated plainly

The desk's words live in `TEXT`, the Chinese-primary table for the four
screens (ui-spec §3.3 gives those screens no English layer); only the
reused panels' `PANELS` / `PANELS_EN` pair has a second layer. The new
desk strings are therefore Chinese-only, like every existing
run-record string beside them, and `PANELS`/`PANELS_EN` were left
untouched. Adding an English second layer for the desk would be that
mechanism's own change, not this one's.

## What was not touched

Nothing under `docs/design/` was edited. No test file was added, so
`.github/ci-shards.json` is unchanged. No branch was pushed and no pull
request opened.

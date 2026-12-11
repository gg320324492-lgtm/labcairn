# The desk's suggestion carries the selected Skill, with one real request

**Kind:** measurement and development record. **Date:** 2026-12-11.
**Branch:** `skill-suggestions`, from `main` at `729724ba`.
**Status:** the change is committed on the branch (`f7b74f4e`); one real
model request was made under the owner's authorisation of 2026-12-11. Not
pushed, no pull request, no CI.

## 1. What was found before anything was built

The card assumed a model-backed conversation existed and only lacked
verification. It does not exist: `POST /conversations/{id}/messages` keeps
the reader's turn and returns `reply_deferred: true` with no agent turn —
`send_conversation_message` says so itself, and `agent_prompt` is composed
and returned, never sent. The product's only live model path is the review
desk's suggestion loop (`model_suggestions`), and that loop did not consult
the round's selected Skill at all.

The owner chose the smaller path that uses the existing, consented model
route: **let the desk's suggestion consume the Skill.** No request was
spent on the non-existent conversation transport.

## 2. The change

- `desensitised_prompt` takes `style_lines` and appends a style block to
  the request body: the Skill's prompt lines (counts over the three closed
  vocabularies), with one sentence telling the model to consult the style.
- `ProviderSuggestionSource`, `SuggestionLoop` and `suggest_for_version`
  thread the lines; `suggestion_approval_use` derives the approval digest
  over the same bytes the request sends, so the question and the request
  remain one digest.
- `POST /review/suggest` resolves the lines from the signed-in
  organization's round selection through `read_round_skill`; no session
  means no style, and another organization's selection is `None`.

Three witnesses were added in `tests/test_model_suggestions.py`: the
prompt carries the lines when they are passed; it carries no style block
when none is selected; and the approval's arguments digest changes when
the style lines change (the digest covers the prompt).

## 3. One real request

**Authorisation:** the owner's one-request authorisation of 2026-12-11.

- Workspace: `E:/labcairn-local/tmp/skills-e2e/ws` (schema 0041, a scratch
  workspace; the live pilot store untouched).
- Synthetic material: `material-commented.docx`, written for this check,
  one comment anchored to one sentence.
- Round: `proj-1` / `ver-3`; opinion `fb-c774a45df16962fe`; the round
  selected `advisor-4` (four prompt lines).
- Scratch authorisation record: `providers.json` written for this check,
  provider `minimax`, destination the provider's base URL, scope
  `materials/**`; the credential file stays outside the repository and is
  not printed. The scratch policy gained one `model.request` rule for the
  same scope.
- Run `run-skill-style-verification-4`, approval
  `01a2646e-1dd6-7be0-996c-3f8fbe8daa80`:

| figure | value |
|---|---|
| model | `MiniMax-M3.1-Flash` |
| outcome | `answered` on the first attempt |
| elapsed | 49.531 s |
| tokens | 322 estimated; the provider reported no usage, so the figure is LabCairn's estimate (`tokens_measured` 0) |
| suggestions recorded | 1 |
| opinions skipped | 0 |

The request carried the four style lines; the run's stored entry and the
new witnesses hold that. The response prose is not recorded here.

## 4. A defect found on the way, not fixed here

The CLI-built workspace context carries the task id as a string
(`ApplicationContext.task_id` returns `workspace.task_id`, bound from the
config string), while approvals store it as a UUID. Any stored-approval
consume through such a context refuses with
`approval_refused: task_scope_mismatch` — the refusal the first three
attempts hit before anything was sent. The verification script bound the
task id as a UUID and the request went through. **This needs its own fix
card:** the CLI's context should parse the task id to a UUID at the
boundary, and a witness should hold it.

## 5. What was not verified

- **The desk's HTTP route with a signed-in session.** The run was driven
  at the application layer with the same functions the route calls; the
  route dependency change is covered by the API tests' construction but no
  browser walk was made.
- **The UI.** No screenshot; the composer's conversation is unaffected by
  this change and still defers its reply.
- **The provider's own usage report.** None was returned; the token figure
  is an estimate.

## 6. Commands and exit statuses

```
pytest tests/test_model_suggestions.py                       38 passed
pytest tests/test_service_model_wiring.py \
       tests/test_cli_suggest.py tests/test_review_api.py \
       tests/test_api.py                                     212 passed, 1 skipped
pytest tests/test_status_consistency.py \
       tests/test_external_path_references.py                886 passed
ruff check / format --check / mypy --strict                  clean
```

The status witness's drifted anchors were re-anchored as part of the
change. A push will invalidate the shard-cost anchor; the main window runs
`python .github/remeasure_shards.py <run-id>` on the run after the push.

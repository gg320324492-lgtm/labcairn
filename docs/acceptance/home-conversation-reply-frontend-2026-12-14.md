# The home composer asks for consent and draws the answer — acceptance record, 2026-12-14

**Kind:** frontend card of the home workbench (Phase 5.3), the half PR #308
named in §7 of `home-conversation-reply-backend-2026-12-14.md`.
**Tree:** `main` at `51abb4cc` (PR #308's merge commit), branch
`claude/youthful-davinci-4a2275` in its own worktree.
**Status:** implemented and witnessed locally; what was not verified is §5.
The CI run, the shard re-measurement and the merge are recorded in §7.

## 1. What this card is

A home turn used to be recorded with a note that the reply came later. The
backend answers the turn in one request now, behind the same gates the desk
walks, and this card is the page's half:

1. the composer's copy stops promising a later reply;
2. a send derives the reply's approval (`POST
   /conversations/{id}/approval-use`), asks `POST /approvals` for it, takes the
   operator's grant (`POST /approvals/{id}/grant`) and presents the id with the
   turn — the order the figure and the suggestion desk already walk;
3. a permitted reply is drawn as the agent's turn under the agent's name, and
   the existing read (`GET /conversations/{id}`) still serves it when the
   conversation is opened again;
4. a refused reply keeps the reader's row and says why, in the interface's
   language, for every reason the backend documents (`reply_refusal`).

**A workspace with no transmit grant is refused at the ask, and no turn is
recorded.** The backend's alternative — record first, then refuse — is right
for a reply it was permitted to attempt against a different gate; an ask the
workspace's grant refuses is not an attempt, and recording against it would
put a question in the store for a reply the same click already knew could not
be sent. The page draws the ask's refusal under the composer and keeps the
question in the box.

## 2. The service change this card needed

**`ConversationApprovalUseBody.prompt` became optional.** The derivation's
prompt is `agent_prompt` — it depends on the project's newest round and the
requesting organization's skill, so a page holds no copy of it before a turn
exists, and the only way to hold one is the send's own answer, which already
answers the turn. A page that reproduced `agent_prompt` would be the second
derivation the route exists to prevent. `POST
/conversations/{id}/approval-use` now composes the prompt from
`agent_prompt` when the body carries none, with the same organization the send
resolves the skill by; a body that carries a prompt is still answered from it.

- `src/labcairn/api/contracts.py` — `ConversationApprovalUseBody.prompt` is
  `str | None`; the docstring says why.
- `src/labcairn/api/routes.py` — the route takes `optional_account` and fills
  the prompt from `agent_prompt` when the body omits it.
- `web/src/api/generated.ts` — regenerated:
  `uv run python -m labcairn.api.typescript web/src/api/generated.ts`.
- `tests/test_conversation_reply.py` —
  `test_a_body_with_no_prompt_is_derived_from_the_conversation_itself`: the
  route's answer equals `conversation_reply_use(..., prompt=agent_prompt(...))`
  in every field. Under the mutation that fills the prompt with any other
  string, this test fails and no other does.

## 3. What changed on the page

| File | What changed |
|---|---|
| `web/src/app/strings.ts` | `composer.note` stops saying the reply comes later; `composer.deferred` (the old deferred-reply sentence) is replaced by `composer.refusal.*`, one sentence per documented refusal reason, plus a `reply_deferred` fallback and a templated unknown-reason sentence. All Chinese; no English reaches a reader. |
| `web/src/api/paths.ts` | `API_PATHS.conversationApprovalUse` and `conversationApprovalUsePath`. |
| `web/src/skills/api.ts` | `conversationApprovalUse` (thin, on the generated types) and `authorizeConversationReply` (derive → ask → grant, returning the approval id). No approval is minted on this side, and the ask names no stage: a conversation turn is not a step of the revision round, so the service's `approval` default is the row it writes (`test_every_stage_name_the_front_end_asks_under_is_declared_or_the_figure_s` would have refused a fourth name). |
| `web/src/skills/HomeComposer.tsx` | The send walks ask-then-turn; a permitted reply is drawn as an agent's turn with the style note the prompt carried; a refused one keeps the reader's row and draws `refusalNote(reply_refusal)`; an ask refused under the composer stops the send. The header comment says the new order. |
| `web/src/test/fakeApi.ts` | Answers `/approval-use`, mints and grants a conversation's approval under its own id, records the agent's turn or the refusal the test set (`conversationReplyRefusal`), and counts the asks (`conversationApprovalUses`, `conversationGrants`); `refuseConversationApproval` makes the ask refuse. Distinct approval ids per mint, because the previous fixed id was returned by a greedy prefix match on `/grant`. |
| `web/src/skills/SkillsLibrary.test.tsx` | The old "reply is deferred" test is replaced by three: the ask grants and the turn presents the id, with the derivation carrying no prompt; a refused reply keeps the question and says why; a refused ask records no turn. |
| `web/src/models/ModelPicker.test.tsx` | The two turn bodies now also carry `approval_id`, because the gates require one. |
| `tests/test_chinese_totals_pin.py`, `tests/cjk_run_classes.json` | Re-measured and re-pinned: `web/src/app/strings.ts` 7704 → 7850 Han characters, and the fourteen new runs are registered `product-vocabulary` by the owner's Chinese-primary ruling. The longest-run pin did not move (`strings.ts` stays 22). |
| `docs/RELEASE-NOTES.md`, `docs/REVIEW-DOSSIER.md`, `docs/design/ui-spec-2026-12-05.md`, `docs/plans/PHASE_2-work-orders-draft.md`, `web/README.md` | Anchor line numbers re-pointed at the lines `tests/test_status_consistency.py` named (`routes.py` +1 for the import, +16 for the route body; `fakeApi.ts` +62; `paths.ts` +10). |

## 4. What was measured

- **`pnpm --dir web test`: 67 files, 724 tests, all pass.**
  `pnpm --dir web typecheck`, `lint`, `format:check` and `build` are clean
  (`format:check` after `prettier --write` on the six files it flagged).
- **`ruff check .`, `ruff format --check .`, `mypy --strict` on the two changed
  Python modules:** clean.
- **The backend suites the change touches:** `tests/test_conversation_reply.py`
  (10, one new), `tests/test_api.py`, `tests/test_skill_library_api.py`,
  `tests/test_home_api.py`, `tests/test_service_model_wiring.py`,
  `tests/test_model_suggestions.py` — 228 pass, 1 skipped (POSIX permission
  bits), measured locally with `COLUMNS=200` and a `--basetemp` outside the
  tree.
- **The Han accounting:** `tests/test_no_reference_leakage.py` and
  `tests/test_chinese_totals_pin.py` — 118 pass, re-measured after the final
  edit and re-pinned.
- **The ui-spec anchors:** `tests/test_status_consistency.py` — 926 pass after
  the repair, each repair being the line the witness named.

**The mutation checks.** Each was applied, the witnesses run, and the tree
restored:

| Mutation | Witness that failed |
|---|---|
| the turn is sent with `approval_id: null` | the consent test and both `ModelPicker` turn bodies (3 tests) |
| the agent's reply is not drawn | the consent test (1) |
| `agent_reply` is ignored, the composer renders as permitted | the refusal test (1) |
| the route fills a prompt that is not `agent_prompt`'s | `test_a_body_with_no_prompt_is_derived_from_the_conversation_itself` |

## 5. What was not verified

- **No real model request was made, and none can be from this page.** The
  shipping service wires no conversation transport
  (`_conversation_reply_backend` returns `None`), so a turn on the main line
  refuses `model_suggestion_no_provider` — the reason this record's refusal
  test draws. The real provider path stays wired and unexercised, as the
  backend's record says; a host card wires the transport and the tenants that
  may grant a conversation's transmit.
- **The ask refuses on a main-line workspace for the same reason.** A main-line
  service has no grant for the conversation's `transmit` purpose unless an
  operator's record supplies one, so the ask is refused
  `consent_no_grant` before any turn. That is the page's order working as
  built, not a defect; what a permitted ask looks like end to end is the
  fake's answer, not a runner's.
- **The shard costs were not re-measured on this machine.** `web/src` files
  are not in any shard, but `tests/test_conversation_reply.py`,
  `tests/test_chinese_totals_pin.py` and the pin files changed, so the
  shard-cost anchor must be re-read from the CI run (§7).
- **Nothing was opened in a browser for this record.** The page's behaviour is
  witnessed at the network boundary by the fake; the record does not claim a
  click-through against a live provider.

## 6. The refusal vocabulary

The sentences themselves are `web/src/app/strings.ts`'s, under
`composer.refusal.*` — one per reason below, plus a `reply_deferred` fallback
and a templated unknown-reason sentence. They are Chinese, they are the
product's vocabulary, and they are not repeated here: a record in this tree
carries no Chinese run longer than the product's own (the reference-exclusion
gate's cap), and the words live where the tree's own accounting can see them.
`tests/test_no_reference_leakage.py`'s registry is what pins them.

| `reply_refusal` | string key |
|---|---|
| `model_suggestion_no_provider` | `composer.refusal.noProvider` |
| `conversation_model_not_chosen` | `composer.refusal.noModel` |
| `conversation_model_unresolved` | `composer.refusal.unresolvedModel` |
| `approval_missing` | `composer.refusal.approvalMissing` |
| `consent_scope_not_covered`, `consent_no_grant`, `consent_destination_not_granted` | `composer.refusal.noConsent` |
| `model_answer_empty` | `composer.refusal.empty` |

An ask refused before the turn draws the same sentences (the ask's refusal
reasons are the gate's own), and a failure with no reason draws the client's
sentence.

## 7. CI and the merge

**PR #312 merged into `main` as `89c5a6c9`**, after three runs. The first
(run 49257229314, `a3225491`) failed `release-contents` and the `python`
shards on the Chinese this record had copied into its own refusal table — the
reference-exclusion gate refuses Han in a record, and the words belong to
`app/strings.ts`; the stage-name witness also refused the ask's
`stage_name: 'conversation'`, a name the revision plan does not carry.
`f73114a9` fixed both. The second run was green (26 pass, 0 fail, 1
skipping) on `9bf2d4ef`; `main` had moved, so the merge of `origin/main` at
`cf8459b9` was pushed as `0cf3ceba` and the third run was green on it —
**26 pass, 0 fail, 1 skipping (evaluation, scheduled)**.

**The shard costs were re-measured** from run 49262747564, the merge commit's
own run:

```
python .github/remeasure_shards.py 49262747564 \
  --measured-at 89c5a6c9830912bccf439f89747fccebd68c4be7
```

Every shard balances at 204.2 s on Ubuntu and 423.8 s on Windows (ratio
1.000), and the figures the three documents print were carried through —
`.github/CI.md`'s offline total is 1633.1 s, `python.yml`'s floor sentence
names `test_outsider_claim_count.py` at 89.38 s, and the evaluation plan's
wall clock reads 423.8 s / 204.2 s over eight shards.

**The witness ledger** `51abb4cc..89c5a6c9`: LOST none; ADDED one,
`test_a_body_with_no_prompt_is_derived_from_the_conversation_itself`.

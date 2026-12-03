# The desk's ask and the loop's spend — 2026-12-03

**Status: the two spellings do not always compute one digest, and the split is
measured and witnessed. No product code was changed; the remedy is the
owner's decision.**

**What was asked.** The suggestion-loop approval change landed as `c214ff1f`
and merged into `main` at `b986607b` ("Merge the suggestion loop's approval
ask"). It adds `suggestionApprovalBody()` in `web/src/api/paths.ts:563` and
describes it as *the one spelling of the ask for one opinion's suggestion
request*: capability `model.request`, the material's key in its root, and the
arguments the approval's digest is computed over (`provider`, `model`, `path`,
`excerpts`, `purpose`). The backend has its own derivation,
`suggestion_approval_use()` at `src/labcairn/application/model_suggestions.py:837`,
whose docstring says *"This is the one derivation"* and whose source prompt
`desensitised_prompt()` carries the same claim at line 193: *"This is the one
spelling of the request body, shared by the approval derivation and the
source."*

Two independent pieces of code compute one digest. If they disagree, the ledger
refuses the spend; the web witnesses drive a fake API that does not check the
digest, and the Python witnesses derive both the ask and the spend through
`suggestion_approval_use`, so neither suite would notice a split. This record
compares them field by field and measures the result.

## The digest both sides must agree on

`compute_args_digest()` (`src/labcairn/runtime/operation.py:119`) hashes the
canonical JSON of:

| payload key | value |
|---|---|
| `schema_version` | the literal `1` |
| `task_id` | `str(context.task_id)` — the service's task, neither side sends it |
| `capability` | `"model.request"` |
| `resource_key` | `resource.resolved_key` — the root-resolved key, not the caller's spelling |
| `args` | `parse_args(capability, {**arguments, "path": resource.declared_key}).model_dump(mode="json")` |
| `depends_on` | `sorted(depends_on)` |

Canonicalisation is `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`, then SHA-256.
Argument keys are therefore **sorted**, so model field order does not matter;
non-JSON values and integer keys are refused (`_reject_undigestible_args`).
The `args` mapping is the validated argument model's JSON form —
`ModelRequestArgs` (`src/labcairn/security/capabilities.py:312`) with the five
fields `provider`, `model`, `path`, `excerpts`, `purpose`. **`path` is not the
caller's to choose**: `decide()` (`src/labcairn/application/consent.py:150`)
overwrites it with `resource.declared_key` on both the ask and the spend.

The ask path is `request_approval` (`src/labcairn/application/approvals.py:150`):
resolve `resource_in(root_id, resource_key)` → `consent.evaluate` → the same
`parse_args` → `digest_arguments()` → `compute_args_digest(..., resource_key=resource.resolved_key, depends_on=use.depends_on)`.
The spend path is `consume_approval` (`approvals.py:291`) → `consent.consume`
→ `ApprovalLedger.consume` (`src/labcairn/security/approval.py:278`), which
**recomputes** the same digest from the arguments as they are right now and
compares it with the row's.

## The comparison table

The backend column is `suggestion_approval_use()`; the web column is
`suggestionApprovalBody()` plus its caller in
`web/src/views/ReviewDeskView.tsx:753-771`.

| digest component | backend | web | same? |
|---|---|---|---|
| `capability` | `CapabilityId.MODEL_REQUEST` = `model.request` | literal `'model.request'` | **yes** |
| `task_id` | `context.task_id` | not sent (the service's own) | **yes by construction** |
| `resource_key` (digest) | `resource.resolved_key`, resolved from `root_id` + the material's declared key | resolved by the service from the `rootId`/`resourceKey` props | **yes iff the props name the version's material** — the prop's provenance is not fenced (below) |
| `root_id` (not itself digested) | `resource.root_id` | `rootId` prop | **yes iff the prop is the version's own root**; a wrong root changes `resolved_key` too |
| `args.provider` | `provider` argument of the derivation (the backend's configured provider) | `provider` prop | **yes iff both name the same provider** |
| `args.model` | `self._primary.model_id` | `model` prop | **yes iff both name the same model id** |
| `args.path` | `resource.declared_key` | `inputs.resourceKey` | **yes, and the value is inert** — `decide()` overwrites it with the resource's declared key on both sides |
| `args.excerpts` | `(desensitised_prompt(event, redactor),)` — the template, then `Redactor.scrub` over comment and passage | `[suggestionExcerpt(opinion)]` — the same template, **not scrubbed** | **no, when the text carries a credential-shaped run** (measurement below) |
| `args.purpose` | `MODEL_SUGGESTION_PURPOSE = 'transmit'` | `SUGGESTION_PURPOSE = 'transmit'` | **yes today, two spellings** (pinned by witness) |
| `depends_on` | `()` | `[]` | **yes** (sorted, empty) |
| `expires_at` | the ask's window | `suggestionExpiry()` = now + 10 min | not digested; window only |
| `stage_name` | `"approval"` (default) | `'suggestion'` | not digested; run/stage naming only |

The excerpt template is identical, byte for byte, on both sides: the same six
pieces in the same order, with the comment's and the passage's texts, and a
plain excerpt renders to the same string (`test_the_desk_excerpt_is_the_loop_template_and_the_service_scrubs`).
The difference is the **redaction**: the service's `desensitised_prompt`
always returns `Redactor().scrub(raw)`, and a bare `Redactor()`
(`src/labcairn/providers/redaction.py:84`) applies its four `_SHAPES` rules
even with no secret registered — `sk-…`, `Bearer …`, `api_key|access_token|secret|token ...`,
`x-api-key ...`, all replaced with `<redacted>`. The page's `suggestionExcerpt`
applies none, and its comment says so:

> The redactor the service runs has no secret registered on this side, so the
> bytes are the comment's and the passage's, unscrubbed.

The first clause is true; the second does not follow from it. The service also
sends the scrubbed bytes: `ProviderSuggestionSource.__call__` builds every
request with `desensitised_prompt(event, redactor=self._redactor)`
(`model_suggestions.py:398`).

## Measurement

A read-only replay of the two digest computations (the script is kept with the
session notes; inputs: `task_id=018f4a0e-…-0001`,
`resource_key=sources/drafts/chapter-2.docx`, `provider=anthropic`,
`model=claude-sonnet-4-5`, `depends_on=()`):

```
plain prose
  web excerpt == backend prompt: True
  ask digest:   be5f3c19ac2f3dd7072d2697f60ee74b94d73e9a8b19f6ad1fdadec7679aef9e
  spend digest: be5f3c19ac2f3dd7072d2697f60ee74b94d73e9a8b19f6ad1fdadec7679aef9e
  same:         True

credential-shaped run in the reviewer comment ("Rotate token: abcdefgh1234 …")
  web excerpt:    … Rotate token: abcdefgh1234 and say so in the reply. …
  backend prompt: … Rotate <redacted> and say so in the reply. …
  ask digest:   48a0059f53c1d71add2940fe255dc197c82080778ea774518230aa3abdb74488
  spend digest: 846e2d683915a9aacfc9b6101817f7eab50de0a0b74066051762c07d56fe90f3
  same:         False

provider key in the anchored passage ("Set the key sk-ant-abcdef123456 …")
  ask digest:   0e836df8884cf955faebc71a03b44d0ec82a637a971b14516da0c995bf636307
  spend digest: 1109567d274322276117441045faac20cbef0b062d285620a6d93d85e4ca4df1
  same:         False
```

End to end, the same split is the ledger's refusal: the desk asks, the approval
is granted, and the loop's spend is refused

```
application refused (approval_refused): the approval does not cover this
request: args_changed. <detail>
```

while the plain opinion's spend succeeds and the approval moves to `CONSUMED`.

## Which side is right

**The backend is right, and the basis is the bytes actually sent.** The
approval must authorise the request the loop makes; the loop sends
`desensitised_prompt(event, redactor)`. The desk's ask currently authorises a
string the service will never send — it would consent to transmitting the
credential-shaped text that the service then removes. So the desk's excerpt is
the side to change, not the digest or the redactor: the redactor's shape rules
are a security boundary that also protects the provider's logs and error
echoes.

A secondary consequence worth naming: the raw credential-shaped run in the
desk's `POST /approvals` body travels to the local service and is validated,
but the approval row stores only the digest (`make_approval`,
`src/labcairn/security/approval.py:358`), so the raw text is not persisted by
this path. The split is a correctness/consent defect, not a stored-secret leak.

## The witnesses

All five live in `tests/test_model_suggestions.py` and read the page's own
sources rather than restating them where the cross-language boundary can be
read as text.

| witness | what it holds |
|---|---|
| `test_the_desk_ask_and_the_loop_spend_compute_one_digest_on_a_plain_opinion` | the agreeing case: one digest, ask → grant → spend succeeds, approval `CONSUMED` |
| `test_a_credential_shaped_opinion_splits_the_desk_ask_from_the_loop_spend` | **the recorded gap**: the two digests differ and the spend is refused `args_changed`; it goes red when the desk is fixed, and the record says what replaces it |
| `test_the_desk_body_names_every_argument_the_loop_requires` | `suggestionApprovalBody`'s returned `arguments` keys, read from `paths.ts`, equal `ModelRequestArgs.model_fields`; capability and empty `depends_on` |
| `test_the_desk_excerpt_is_the_loop_template_and_the_service_scrubs` | the page's six excerpt tokens, in order, render to the Python replica and to `desensitised_prompt`; the page applies no redaction (the gap, stated) |
| `test_the_desk_purpose_is_the_loop_purpose` | `SUGGESTION_PURPOSE` in `paths.ts` equals `MODEL_SUGGESTION_PURPOSE`, and the body's default is that word |

**Mutation checks** (measured, then reverted):

* `desensitised_prompt` returning `raw` instead of `redactor.scrub(raw)` — the
  credential witness goes red (the two digests become equal,
  `b870b496…`), the plain witness stays green.
* The template's `"Anchored passage:"` changed to `"Anchored excerpt:"` — the
  plain witness and the template witness go red; the credential witness stays
  green (its split does not depend on the template's word).

## What the record does not fence

* **The four authorisation props.** `provider`, `model`, `rootId` and
  `resourceKey` are handed to `ReviewDeskView` by its caller; the page cannot
  derive them (the provider record is a file no route serves). No witness
  checks that the caller hands the values the loop will use. A wrong prop
  refuses the spend rather than sending anything unauthorised, so the failure
  is loud — but it is unchecked.
* **The ask filter differs.** The page's `locatable`
  (`ReviewDeskView.tsx:134`) asks for an opinion whose `anchor_text !== null`;
  the loop's `_locatable` (`model_suggestions.py:1359`) also requires
  `anchor_text.strip()` to be non-empty. An opinion anchored to a
  whitespace-only passage therefore gets an approval asked and never spent.
  That is an unspent approval, not a digest split; it is recorded here rather
  than fixed.

## What is not done

**No fix.** The desk's excerpt is the side that must change, but *how* is the
owner's decision, and the options have different costs:

1. **The desk applies the service's shape rules before asking.** One TS copy of
   the four regexes; a witness could compare the rule list against the Python
   `_SHAPES` by source text. The redactor's rules are then spelled in two
   languages, which is the pattern this record is about.
2. **The service derives the excerpt and serves the ask body.** One derivation,
   no second spelling; the desk asks a route for the body instead of building
   it. Bigger change, and it moves the approval ask behind a new route.
3. **The loop stops scrubbing shape rules for the suggestion path.** Rejected
   by this record's measurement: the redactor is a security boundary and the
   prompt is what goes to the provider.

Until the owner decides, a real suggestion run from the desk is refused for any
opinion whose comment or anchored passage contains a credential-shaped run. The
desk's `role="alert"` shows the refusal and stops the walk, so the failure is
visible rather than silent.

## How this was verified locally

At `b986607b`, on the worktree `zen-cannon-d06551`:

* `ruff check .` — clean; `ruff format --check .` — 639 files already formatted.
* `mypy --strict .` — 639 files, no issues.
* `pytest tests/test_model_suggestions.py` — 27 passed (the file's five new
  witnesses among them); the two mutations above were run separately and
  reverted.
* `pytest tests/test_ci_shard_coverage.py` — 55 passed: the edited file's
  recorded cost is below the partition's slack, so no re-measurement fires
  from this change. **The runner's costs are still the authority**; the batch's
  next CI run is where `python .github/remeasure_shards.py <run-id>` re-reads
  them.
* No model request was made, no CI run was started, nothing was pushed, and no
  pull request was opened.
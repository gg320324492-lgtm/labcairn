# The library surface's refusal inventory — 2026-12-01

The fourth surface, after the CLI's 25 commands, the API's 62 endpoints and
the web workbench's 36 paths. **What this surface is:** the package an
external program calls when it ``import``s it — the public functions and
classes of ``src/labcairn/``, which is where the application layer's
operations, the store's readers and every other module's exports live. The
CLI, the API and the web workbench are surfaces *over* it; a caller that
imports the package reaches the refusals below directly, with no surface
between.

**How the inventory was made.** Three AST passes, all reproducible:

1. **The surface.** Every module under ``src/labcairn/`` that declares
   ``__all__`` (165 of them), read with Python 3.12 — the system's 3.10
   cannot parse the PEP 695 generics this tree uses. Each name the module
   declares, resolved to the function or class it names: **1834 exported
   names** (833 re-exports through package ``__init__``, 468 functions,
   523 classes, 10 exception types). The package roots' own ``__init__``
   files are the contract: a name not in one is not part of the surface
   this inventory claims to cover.
2. **The refusal sites.** Every ``raise`` of a refusal-shaped type inside
   each exported function's body, with the literal words at the site
   (interpolations split at their markers): **978 raise sites** across
   the tree, 284 of them ``ApplicationRefusedError``.
3. **The witnesses.** Each refusal's literal segments of ≥10 characters
   (the product's own words, interpolation aside), searched against every
   test file under ``tests/``. A function is watched only when a test
   **quotes** one of those segments — not when a test merely holds the
   exception or branches on its reason code.

**Why the ≥10-character rule.** Shorter fragments ("the rule", "no such")
occur in ordinary prose and would call a docstring a witness. The rule is
deliberately strict: it under-reports rather than over-reports, and every
candidate it names was checked by hand before it was believed.

**Where the hand-checking disagreed with the script.** Sixteen candidates
from the first pass were verified one by one; five of them turned out to
be quoted somewhere the script's blob search had missed (a CLI-surface
witness that renders the library's words through the console, a grant
withdrawal watched at its own layer, and three reason-only witnesses
that quote the words in a neighbouring test). The final count of
**unwatched exported functions whose refusal words no test quotes: 64**,
of which the application layer's own share is the 15 witnessed below.

## The gap the API inventory found, confirmed here too

The API layer's witnesses compared the **reason** a caller branches on
(``arguments_invalid``, ``origin_refused``) and not the words the product
writes. **The library half of the same surface had the same gap, and
worse: it had never been enumerated at all.** Measured here: of the
application layer's 154 exported names, 34 have refusal words inside them;
18 of those are quoted by some test; **16 are watched only as "a refusal
appeared"** — ``test_application_layer.py`` asserts ``reason is
ApplicationRefusal.GUIDANCE_TRANSITION_NOT_POSSIBLE`` and never the
sentence beside it. A product that reworded a refusal would turn nothing
red while every test stayed green.

## The missing ones, ranked by risk

**Tier one — a refusal a caller could mistake for a write.** A state
machine that refuses a transition but is watched only as "a refusal
appeared" would let a reworded product still refuse while saying something
else; the caller reads a sentence that no longer describes what happened.

1. **The guidance state machine's writes** — confirmation, publication,
   retraction, dispute, and the check-side confirmation and withdrawal
   (six exported operations, one shared state machine). The publication
   one is the worst of them: a rule already shared with the group is not
   published twice, and the sentence names who published it first.
2. **The approval's consumption** — an approval is spent once; the
   digest is recomputed at the moment of use. A caller reading "no
   approval" hunts a different bug than the one that is there.
3. **The role contract's versioning** — a second contract for the same
   role and version is refused; the old terms must not be gone.
4. **The settled decision** — correcting a settled relationship is a new
   decision, not a re-reading; the layer's sentence names that the
   contract refused, which is what tells a caller it is not a store one.

**Tier two — the read and argument paths.** A version read of a rule the
memory does not hold; a version read of a version the store does not
hold; an edge read of an edge the store does not hold; the arguments a
capability cannot use. These refuse loudly and name what was wrong, but
nothing compared the words.

## What was added

`tests/test_application_refusal_words.py` — **15 witnesses**, one per
refusal whose words nothing quoted, each quoting the product's own
sentence and nothing else, each driven through the application layer's
own exported operations (the surface an external program calls):

- the six state-machine refusals, tier one items 1 and 2 (candidate-only
  confirmation, confirmed-only publication, already-shared republishing,
  withdrawn-not-disputed, not-shared-not-retracted, candidate-only check
  confirmation, already-withdrawn check re-withdrawal, unconfirmed check
  unbindable);
- the never-issued approval, tier one item 2;
- the already-defined role contract, tier one item 3;
- the settled decision, tier one item 4;
- the four read and argument refusals, tier two.

Every witness was **mutation-checked**: the product's sentence swapped
for a generic one, the witness red **for that property** — the guidance
state machine (2 red), the papers reads and the settled decision (3
red), the approval consumption (1 red), the role contract (1 red). The
first guidance mutation, which only appended words after the asserted
span, stayed green: the assertion is a substring check, and a mutation
that leaves the asserted span intact is not a mutation of the property.
The witnesses assert whole distinctive spans for that reason.

Registered in `tests/evaluation/manifest.py` as
`("negative", "state-transitions")` — the same class the other
refusal-word witnesses carry — and in `.github/ci-shards.json`'s costs
at 0.0 on both platforms, **the partition is re-measured by whoever
integrates**: the shard-coverage witness is red on this tree for exactly
that reason (the file is in no shard yet), and three of its other
readings were already red before this file existed — measured, not
carried forward.

## Product findings (recorded, not changed)

1. **An unreachable refusal branch — removed on 2026-12-05.**
   `request_approval`'s sentence "the approval's arguments are not
   digestible" is unreachable for capabilities whose arguments pydantic
   validates first: a NaN argument is refused *earlier*, inside
   `consent.decide`, as "the analysis.run arguments are not usable", and
   the digest branch never runs. The reachability was re-measured on
   2026-12-05 (pydantic 2.14.1, Python 3.12.13) rather than carried
   forward, and the measurement was finer than the inventory's claim:

   - a NaN at a typed position (e.g. `parameters` itself a float) is
     refused by pydantic before the digest is computed;
   - a NaN one level deeper, inside `parameters`' `dict[str, Any]`, is
     **accepted** by pydantic and washed to `null` by the canonical-JSON
     dump in `consent.Authorisation.digest_arguments` — the request
     succeeds, and no digest refusal appears, so the branch is still
     unreachable from `request_approval`;
   - only a caller that bypasses consent and hands
     `compute_args_digest` a NaN payload directly reaches the digest's
     own refusal, which `_reject_undigestible_args` raises as "args are
     not JSON-representable".

   The branch was removed (option A) in both places that carried it:
   `approvals.request_approval` and `stages._args_digest` — the same
   dead branch, same sentence shape, same pre-check. The witnesses are
   `test_arguments_that_cannot_be_used_are_refused_by_name` (asserting
   the earlier sentence **and** that the deleted one never appears) and
   `test_a_nan_inside_the_parameters_never_reaches_the_digest` (a NaN
   inside `parameters` is washed to `null` before the digest is computed;
   recomputing the digest from the washed form matches the approval row).
   Both were mutation-checked: restoring the deleted wording turns the
   first red for that property, and switching the washing dump off turns
   the second red. The digest algorithm itself was not touched.
2. **A wording that drifts between layers — closed on 2026-12-05.**
   The drift was real when this inventory was written, and it is gone
   now, closed by two commits rather than by this record. Measured on
   the current tree (`c68e177c`, Windows, Python 3.12) rather than
   carried forward:

   - **The layer move closed the drift itself.** Commit `dc141304`
     (2026-10-31, *the mentor line's reads and writes move into the
     application layer*) deleted the domain layer's three
     ``TRANSITION_NOT_POSSIBLE`` sites and gave the state machine to
     `application/guidance.py`. The division is now by *subject*: the
     domain layer raises the rules about words and people — the closed
     vocabulary, the empty fields, the source binding, the second
     reader, the reason a resolution must carry (nine reasons); the
     layer raises the state machine and the not-found refusals (five
     reasons). One refusal is raised in both layers,
     ``CHECK_NOT_CONFIRMED``, and both sites carry the **same**
     sentence — *the check {x} is in state {x}, and a rule may name only
     a check a person has confirmed* — so even the shared reason does
     not drift.
   - **The witnessing commit closed the unwatched half.** Commit
     `e268690e` (2026-12-01, this inventory's own) added
     `tests/test_application_refusal_words.py`, which quotes the layer's
     sentences verbatim — *a rule in state 'confirmed' cannot be
     confirmed; only a candidate can* and its seven siblings. The
     console and the API render ``error.to_payload()["message"]``
     byte for byte (`cli/commands.py`'s ``_refusals``, the API's
     refusal handler), so a caller of the layer and a reader of the
     console read one sentence, and both are watched.

   **What the measurement still shows, recorded rather than fixed.**
   Three sites' words no test quotes — `application/guidance.py:332`
   (*the rule is already withdrawn, for {x}*), `:646` (*a withdrawn rule
   names no check*) and `:820` (*no check carries the id {x}*). These
   are residual sentences of reasons that **are** watched, not
   cross-layer drift, so they are out of this finding's subject; the
   inventory's own rule (a value that can change is re-measured) is
   what would catch them next.

## What this inventory itself might have missed

- **Names not in ``__all__``.** A module that exports a function without
  declaring it in ``__all__`` is invisible to pass 1. The package roots'
  ``__init__`` files are the contract this inventory trusts; a module
  that breaks the convention is a surface this inventory does not cover.
- **Exception types as surfaces.** The ten exported exception types are
  counted as names, but their own refusal behaviour (what a caller
  branches on when it catches them) is not inventoried.
- **Refusals raised by helpers the exported function calls.** Pass 2
  reads the raise sites *inside* each exported function's body; a
  refusal raised by a helper two frames down is caught by the function
  and re-raised, but a refusal raised by a helper the function does not
  wrap (it propagates) is only seen if the helper's own module exports
  the helper.
- **The web and CLI surfaces as callers.** A CLI or web witness that
  renders the library's words *is* a witness of the library refusal, and
  pass 3's blob search counts it. The five candidates it caught that
  way were hand-checked; a longer list would not have been.
- **Words that are not literals.** A refusal whose sentence is built
  from a constant elsewhere, or from a vocabulary table, carries words
  pass 2 does not read. The application layer's refusals are literal at
  the raise site; other layers may not be.

**Measured on:** this tree, at `1f7d8930` plus this record and the
witness file, with the worktree's own `uv sync` venv — the shared venv
runs another tree's code, which is the failure mode the repository's own
rules name.

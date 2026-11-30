# The API's refusals, watched on their own words

**Date:** 2026-11-30
**Tree:** `claude/batch-22-cards` (the head of pull request #226)
**Witness added:** `tests/test_api_refusal_words.py`, registered in
`tests/evaluation/manifest.py` (negative / refusal-wording) and in
`.github/ci-shards.json` (shard 0 on both platforms, cost 0.0 until a
runner measures it).

## The method

**The CLI's refusals are enumerated by construction, and the API's were
not.** `tests/test_cli_refusal_enumeration.py` parses the CLI's package,
finds every site that raises one of the CLI's own exception classes or
calls its `_refuse` helper, resolves each site's message into its literal
runs, and requires that every refusal has a witness of its own — a test
that reaches the surface and *compares* a phrase of the product's words,
not merely holds one. Its own record says why a table counted by hand is
wrong the moment the code moves.

This file asks the same question of the API, and the answer is measured
by the same machinery rather than by a second hand count:

1. **the surface** — `src/labcairn/api/` parsed with `ast`, every site that
   raises `ApplicationRefusedError` or `GuardRefusedError`, with the reason
   and the message's literal runs;
2. **the witnesses** — every test whose module reaches the API package
   (an import of `labcairn.api…`, module level), and every test function
   in it, read with `tests/refusal_witnesses.compared_texts` — the shared
   reading that returns only the texts a test *compares*;
3. **the match** — bidirectional, as the CLI's is: a witness watches a
   refusal when it compares a phrase the refusal says, or the refusal's
   phrase is inside a phrase the witness compares.

**The prototype is not shipped.** It ran against this tree and produced
the gap list below; the shipped witness is the eight tests in
`tests/test_api_refusal_words.py`, one per refusal whose words nothing
compared, each quoting the product's own words.

## The inventory

**The CLI.** 25 commands and subcommands (`app.command` and the five
`add_typer` groups), enumerated from the decorators rather than by hand.
Every refusal the CLI raises is watched by construction, and the
enumeration passes on this tree — twelve witnesses, all green. The
doctor's `problem` carries two words for the store's two faults
(`not a database` for the shape, `unreadable` for the state), and both
are quoted by `tests/test_pilot_workspace_migration_rehearsal.py`.

**The API.** 62 endpoints (`@router.get/post/…` in `src/labcairn/api/`),
enumerated from the decorators. **Seventeen sites raise a refusal
directly** — thirteen in `routes.py` (two of them inside helpers a route
calls), three in `app.py`'s guard middleware, one in `selection.py`. The
eighteenth site is in spirit and not in the count: the unwired stream's
refusal is raised through a helper (`raise unwired_refusal()` in
`events.py`), so a scan that counts direct raises does not see it — and
its words are quoted by `tests/test_api.py` through the service, which
is the witness this file's enumeration did not need to add. The layer
below them raises far more, and every one of those is rendered by the
one exception handler in `app.py`, so the route is where the surface's
own words are chosen.

**The library.** `src/labcairn/application/` raises `ApplicationRefusedError`
in 213 sites — counted by parsing the package and finding every direct
raise, which is the same reading the API's inventory uses. **They are
watched through the surfaces, not through a second enumeration of their
own** — the layer's `refusal.py` says so in its own docstring, and the
CLI's and the API's witnesses reach the layer through the surface they
are testing. A second enumeration of the layer would be a third place
to disagree with the first two.

## What was missing, ranked

**1. A refusal's words changed while its reason did not, and every
witness passed.** The witnesses that reach the API's routes compare the
*reason* — `arguments_invalid`, `origin_refused`, `not_implemented` — the
branch a caller takes, and not the words the product writes beside it,
what a person reads. Eight refusals had **no witness quoting their words
at all**. The risk is not a missing test; it is that the words are the
part a reader acts on, and a message that said *task ids are UUIDv4*
would pass every one of the witnesses that quoted `arguments_invalid`.

**2. The same gap, on the CLI, is already closed.** The CLI's
enumeration requires the words; the API's witnesses did not. The
asymmetry is the finding: the surface a person reads in a terminal is
watched on its words, and the surface a script reads over a socket is
watched on its reason.

**3. The file-granularity bound is a bound, and it is known to be
one.** A test that reaches the API only through another module's rig —
a fixture another file builds, a helper it calls — is not a candidate,
and the CLI's enumeration records the same limit in its own docstring.
Measured on this tree: **no refusal is watched only by such a test**,
so the bound cost nothing here; it is recorded because widening it is a
change to the set of candidates and not a filter, and the next surface
to be inventoried may not be so lucky.

## What was added

Eight witnesses, one per refusal whose words nothing compared, each
comparing the product's own words — so the witness fails when the words
change and not when the reason does:

| Refusal | The words a witness quotes |
|---|---|
| `_selected_task_id` (a UUID of another version) | *task ids are UUIDv7* |
| `_parsed_approval_id` (not a UUID) | *approval ids are UUIDs* |
| the origin guard | *a page on another site cannot drive a local service* |
| the session guard | *did not present the session token* |
| `_stage_work` (no stage work given) | *was not given a stage work to perform* |
| `_interrupted_or_refuse` (unknown receipt) | *names nothing to resolve or replay* |
| the publication door (nobody signs) | *Name the mentor whose word it is* |
| `UnwiredTaskSelector` (no way to select) | *stays bound to the task it was started with* |

**Each is mutation-checked.** The product's messages were changed one at
a time and the file went red on exactly the test that quotes the changed
words — six of the eight on the first pass; the origin guard's and the
selector's each needed a second pass, because their phrases are split
across two adjacent string literals and the first mutation changed the
other half of each. **A mutation that does not turn the witness red is a
mutation of the wrong phrase**, and the second pass is what found it.

## What this inventory can miss

**The enumeration is of the sites that raise, not of the refusals a
surface can produce.** A route that delegates to the layer and renders
the layer's refusal has no raise site of its own, and its words are the
layer's — watched by the layer's own witnesses through whichever surface
reaches it. The one exception handler in `app.py` renders every layer
refusal with the layer's own payload, so the words travel unchanged; what
is not watched is a surface that *rephrases* one, and no route does.

**The witnesses are read by construction, and the construction has the
CLI's limits.** A test that reaches the API only through another module's
rig is not a candidate, and the bound is the file — recorded here, as the
CLI's enumeration records it, because widening the bound is a change to
the set of candidates and not a filter.

**The costs are zero until a runner measures them.** The shard file's
`costs` for this file are 0.0 on both platforms, and the balance witness
passes on the slack, as its own docstring says it does for a file that
costs less than the slack. **The re-measurement is a runner's job.**

**A refusal that is unreachable is not a gap and not a finding.** The
prototype's first pass reported the guard refusals as unwatched because
their messages are assembled from two literals; the second pass found
the witnesses quoting their reasons. **A table that reports a false gap
is a table nobody trusts, and the false gap is the reason this record
says which refusals were checked by hand after the machine found them.**

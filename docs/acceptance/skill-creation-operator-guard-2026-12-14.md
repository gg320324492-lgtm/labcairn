# Creating a Skill is the operator's: the service-side guard

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14 with the command quoted beside it.
**Tree:** branch `claude/angry-davinci-9b8b20`, merged over `79c62d0f`
(`origin/main` when the branch was brought up to date: the shard-anchor
re-pin of `#303`, the Skill download-route moves of `#304` and `#305`, and
`#306`–`#307`). This record is committed with the work it describes. The
code anchors below were re-read against this tree after the base moved; the
measurements were taken on the same tree.
**Status:** measured, local evidence only at the time of writing. No push, no
pull request and no CI run when this record was written; the delivery run that
follows it is recorded in the pull request.

## 1. The gap this closes

The owner decided on 2026-12-13 that **user-facing distillation is closed for
the initial trial**: the Skills are curated by the operator and served from
the server, and a member's part is to select one, select one while revising,
and download one the server provides
(`docs/acceptance/owner-decisions-2026-12-13.md`, the Skills section). The
app no longer offers to create a style.

The service still did. `POST /skills` was guarded only by a signed-in account
(`src/labcairn/api/skill_routes.py`, the `signed_in` dependency), so any
member of any organization could create a Skill through the API while the
product said only the operator curates them. The pilot acceptance reading
found this and recorded it as an open gap, not fixed there
(`docs/acceptance/skill-acceptance-5-4-2026-12-14.md` §5). **"Closed in the
app" and "closed on the service" are two different surfaces, and only the
first was true.** This record closes the second.

## 2. The guard, and the assumption it makes

**The capability is the deployment's configuration, not a role.** There is no
operator role in the account model, and the `owner` membership role is a
different thing: it says who may invite and revoke inside one organization.
The owner's decision gives curation to **the service's operator**, which is
one deployment-wide party, not to whichever account administers an
organization. So the guard is a list of sign-in addresses the deployment
names before the service starts:

- `src/labcairn/skill_library/operators.py` reads
  `LABCAIRN_SKILL_OPERATORS`, a comma-separated list of sign-in addresses,
  the same way `src/labcairn/networking.py` reads the deployment's public
  origin. Entries are normalized (trimmed, lower-cased) and a malformed one
  is **refused at start-up** with `skill_operator_not_an_address` rather than
  skipped — a skipped entry would leave a deployment that meant to name an
  operator running with none, and every request would still answer.
- `create_app` takes the list (`skill_operators=`), normalizes it once, and
  puts it on `app.state.skill_operators`. **Its default is empty**, and an
  empty list closes creation to everyone, which is the trial's state.
- `src/labcairn/api/skill_routes.py`'s `_skill_operator` dependency is
  `signed_in` plus one set membership over the signed-in account's
  destination — the address is normalized at sign-up and never changes, so it
  is a stable name. `POST /skills` depends on it. Every other Skills route
  (list, detail, download, archive, round selection) is unchanged and still
  asks only for a signed-in account.
- `src/labcairn/cli/commands.py`'s `serve` reads the configuration and hands
  it to `service_app`, which passes it to `create_app` in both the hosted and
  the local-first branches — the local-first service has the same
  `POST /skills` route and the same closed default.

**The refusal.** A signed-in account that is not configured is answered
`403` with reason `skill_creation_operator_only` and the detail *"creating a
Skill is the operator's curation; a member selects and downloads the Skills
the service provides"*. The detail never names a configured address.

**The assumption this record states.** The owner's decision is a sentence and
not a rule, so this card chose the smallest guard that honours it: an
operator is a **deployment-configured sign-in address**, not an account
attribute, not a new role, and not the organization's owner. Two consequences
follow and are the assumption rather than a measured fact: (1) the operator
is configured out of band, in the deployment's environment, by whoever runs
the service; (2) an organization's `owner` account has no special creation
right, and the witness
`test_an_organizations_owner_is_not_an_operator_unless_configured` pins that
reading away. **If the owner wants a role or an in-product grant instead,
this is a different card**, and this record is where that starts.

**Archive was not guarded.** The decision closed distillation; it said nothing
about retiring a style from selection, the library was built with archive open
to any member, and the app still offers it. The witness below keeps archive
open to a member and shows the archive records the member and does not rewrite
the first archive's actor or moment.

## 3. What was measured

The worktree's own virtualenv, built with `uv sync` (Python 3.12.13). Every
run used `--basetemp` outside the repository, per the repository's rule; the
paths are written against `$TEMP`, which this machine sets to the project's
temp root outside the checkout, so the record names no literal directory.

```
COLUMNS=200 .venv/Scripts/python.exe -m pytest tests/test_skill_library_api.py -q \
  --basetemp="$TEMP/angry-davinci-skill-guard"
# 48 passed in 18.05 s
```

| witness | what it holds |
|---|---|
| `test_the_operator_may_create_a_skill_and_the_row_names_the_actor` | the configured operator creates and archives; the row records their account id as both `distilled_by` and `archived_by` |
| `test_a_member_is_refused_creation_and_may_select_download_and_archive` | the operator's skill exists; a member's own creation is `403 skill_creation_operator_only` and stores nothing; the member lists and downloads the operator's skill whole; the member archives it, the row records the member, and a second archive by the operator does not rewrite the first actor or moment |
| `test_an_organizations_owner_is_not_an_operator_unless_configured` | another organization's `owner` — signed in, holding the membership role — is refused; the role is not the capability |
| `test_an_unconfigured_service_refuses_creation_for_its_first_account` | with no operator configured, the service's first account is refused; the default is closed, not open |
| `test_the_operator_list_is_read_normalized_and_comma_separated` | the list is normalized and blank entries are separators |
| `test_an_unset_operator_list_configures_none` | an unset variable is the closed default |
| `test_a_malformed_operator_address_is_refused_at_startup` | an entry that can never be an address is refused with `skill_operator_not_an_address` |
| `test_the_service_builder_carries_the_operator_list` | `service_app` hands the list to the app and it is normalized there |

The affected suites around the route were run too:

```
COLUMNS=200 .venv/Scripts/python.exe -m pytest \
  tests/test_ci_shard_coverage.py tests/test_api.py tests/test_hosted_isolation.py -q \
  --basetemp="$TEMP/angry-davinci-skill-guard-related"
# 188 passed, 1 skipped in 96.56 s (the skip is POSIX permission bits on Windows)
```

Static checks, the same three `lint` runs on CI:

```
.venv/Scripts/python.exe -m ruff check .      # All checks passed
.venv/Scripts/python.exe -m ruff format --check .   # clean
.venv/Scripts/python.exe -m mypy --strict     # Success: no issues found in 688 source files
```

### 3.1 The mutation checks

Each mutation was applied to the source, the witness file run, and the file
restored; the restored tree is the one the row above measured.

| mutation | witness that went red | witnesses that stayed green |
|---|---|---|
| `POST /skills` depends on `signed_in` again (the old shape) | the member-refused, the-owner-is-not-an-operator and the-unconfigured-service witnesses — 3 failed | — |
| the address check accepts anything (`_ADDRESS = "^.*$"`) | `test_a_malformed_operator_address_is_refused_at_startup` | — |
| `create_app` defaults an empty list to one known address (`... or frozenset({"closed@example.com"})`) | `test_an_unconfigured_service_refuses_creation_for_its_first_account` | — |

A mutation that made an empty list default to the *harness's* address
(`owner@example.com`) stayed green, and that is not a hole: no witness in this
file signs up as that address on an unconfigured service, so the mutation
changed a state none of them reach. The default-closed property is held by the
witness that signs up as a *different* first account, which is the one that
went red when the default was opened at all.

## 4. What the shard costs

No `tests/` file was added and no file was deleted; `tests/test_skill_library_api.py`
changed by additions and replacements. Its recorded cost is on the runner's
table (`16.14 s` Ubuntu, `21.51 s` Windows), and the shard file's partition
is balanced at its recorded costs. Under the stale-cost rule, a changed file
is re-measured when it **exceeds the partition's slack**: Ubuntu's slack is
`118.6 s` and Windows' is `246.8 s` (`min(load) * 1.6 - max(load)` over the
recorded per-leg sums). The change here is smaller than both, and this record
makes no claim that it is. **The costs were not re-measured, and the reason is
that the change cannot move a shard past its limit; a runner's re-measurement
is the evidence should that ever be in doubt.**

## 5. What was not verified, and what this does not claim

- **No CI run and no push** when this record was written; the delivery run
  that follows is recorded in the pull request.
- **No in-product grant or role.** The operator is an environment entry; there
  is no screen that grants it and no table that records it. Whether curation
  should be an account attribute the owner can change from the product is the
  other card §2 names, not this one.
- **The hosted deployment was not started.** The guard is measured through
  `create_app` and `service_app` in the test harness, not through a running
  `labcairn serve` against a real hosted root. The environment read
  (`SkillOperatorConfiguration.from_environment`) is measured on its own.
- **The UI was not touched.** The app already offers no way to create a style
  (2026-12-13), so the member's surface is unchanged; the service now agrees
  with it.
- **A configured operator whose address has no account** is not an error: the
  list is matched against whoever signs in, and an address nobody holds simply
  never matches. This is by design and not watched, because the interesting
  property — that a *signed-in* account not on the list is refused — is.

## 6. The records this supersedes or amends

- `docs/acceptance/skills-library-backend-2026-12-10.md` §1.5 — the row "any
  member may distil and archive" is marked superseded for distillation; the
  witness it named was replaced.
- `docs/acceptance/skill-acceptance-5-4-2026-12-14.md` §5 — the open gap is
  marked closed, with the paragraph kept as what was true when it was written.
- `docs/design/skills-library-2026-12-10.md` §10.7 item 3 — "who may distil"
  is answered for distillation; archive stays as built.
- `docs/acceptance/hosted-alignment-2026-12-12.md` §1.4 and
  `docs/plans/hosted-deployment-checklist-2026-12-13.md` §2 — the deployment's
  environment now names `LABCAIRN_SKILL_OPERATORS`.
- `.env.example` — the variable is documented with the closed default.

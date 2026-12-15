# Hosted alignment: physical organization stores, adoption, and networking

**Written:** 2026-12-12.
**Status:** implemented and measured locally. Not pushed, no pull request, no
CI run. The full suite was not run; the affected suites and the tree witnesses
listed below were run.
**Owner's decisions:** one backend card; one store file per organization;
environment-driven domain, TLS mode and allowed origins; domain and
certificate deployment remain the owner's.
**Design:** `docs/plans/PHASE_5-hosted-platform-and-skills.md` section 5.2 and
`docs/design/networking-configuration-2026-12-10.md`.

## 1. What was built

### 1.1 The store-resolution seam

`src/labcairn/hosted/stores.py` resolves an authenticated organization id to
`<LABCAIRN_HOSTED_ROOT>/<organization_id>.db`. The id is checked against a
closed ASCII shape and reserved deployment names before it becomes a path.
The organization's workspace, policy and current-task selection live under its
own directory. The first use migrates the database to head; a process keeps
one engine and session factory per organization, while every request receives
a separate SQLAlchemy session.

`src/labcairn/api/request_context.py` is the request seam. In hosted mode it:

1. opens a request-owned session on the deployment-wide accounts store;
2. authenticates the account session and reads its organization membership;
3. copies only that organization's identity row into its own store, satisfying
   the Skills foreign key without putting tenant rows in the accounts store;
4. opens the organization's store and binds its workspace and policy.

The organization id and store path are never request parameters. Account
routes stay on the deployment store; Skills and tenant routes use the
resolved organization store. Stage, suggestion, role and claim-extraction
backends are rebuilt from the request context in hosted mode, so a closure
cannot write the process's bootstrap store.

With no hosted networking variables, the original local context is forked
exactly as before. The local workspace, policy, task binding and service token
path are unchanged.

### 1.2 Task selection

The plan's "single-task binding revisited for a multi-project home" is only
partly implemented. `POST /task/select` now stores a selection file inside the
caller's organization directory, and every hosted request reads that file
rather than a process-global context. A selection naming a task the
organization does not hold is refused, and another organization's selection
cannot change it. The fallback for an organization with no task is a fixed
empty UUID, not another organization's task id.

A richer project home is deferred: it needs a project-to-workspace ownership
model and a request-scoped task API, not merely a per-organization database.
The current API remains task-scoped; no frontend redesign was made.

### 1.3 Local workspace adoption

`labcairn hosted adopt --organization <id> [--hosted-root <dir>] --json`
copies the selected local workspace's `labcairn.db` into one organization's
hosted store. The implementation:

* takes a WAL-safe SQLite backup before reading the source;
* migrates that snapshot to head;
* computes a row count and typed-value digest for every table, including FTS
  tables, with rows sorted independently of physical page order;
* copies to a temporary file beside the destination, verifies the counts and
  digests again, and installs it with a no-overwrite hard-link operation;
* refuses a missing source, unsafe organization id, source-equals-destination,
  digest mismatch, revision mismatch, or an existing different store;
* treats an identical re-run as a no-op and returns `adopted: false`.

The organization identity row that hosted first use writes is excluded from
the comparison. Every other row still participates, so a later tenant write
makes a re-run conflict rather than overwrite it.

### 1.4 Networking

`src/labcairn/networking.py` validates four environment variables together:

| Variable | Required value |
| --- | --- |
| `LABCAIRN_HOSTED_ROOT` | deployment-owned directory |
| `LABCAIRN_DOMAIN` | DNS name without scheme, path or port |
| `LABCAIRN_TLS_MODE` | `proxy` |
| `LABCAIRN_ALLOWED_ORIGINS` | comma-separated HTTPS origins on the domain or its subdomains, including the exact public origin |

With none set, local-first mode is unchanged. With any set, all four are
required.

**A fifth variable is read beside them (2026-12-14).** `LABCAIRN_SKILL_OPERATORS`
lists, comma-separated, the sign-in addresses that may create a Skill
(`src/labcairn/skill_library/operators.py`). Unset or blank means no operator
and creation is refused to every account, which is the trial's closed state;
a malformed entry is refused at start-up with `skill_operator_not_an_address`.
It is read whether or not the four above are set, because a local-first
service has the same `POST /skills` route and the same closed default. See
`docs/acceptance/skill-creation-operator-guard-2026-12-14.md`.

Named refusals are `hosted_root_required`, `hosted_root_invalid`,
`hosted_domain_required`, `hosted_domain_invalid`, `hosted_tls_mode_required`,
`hosted_tls_mode_invalid`, `hosted_allowed_origins_required`,
`hosted_allowed_origins_duplicate`, `hosted_allowed_origin_invalid`, and
`hosted_public_origin_required`. A variable that is present but blank still
selects hosted validation; it does not silently restore local-first mode.
`hosted_task_selection_unreadable`, `hosted_policy_invalid`, and
`hosted_policy_unwritable` refuse a tenant request rather than selecting a
different task or continuing with unknown permissions.

The service still binds a loopback address and speaks HTTP. The owner's proxy
terminates TLS and must forward `Origin` unchanged. No certificate, private
key or credential is read, generated or stored by this change. The central
model registry is read from `<hosted-root>/models.json`; local mode keeps its
workspace's registry.

## 2. Isolation witnesses

`tests/test_hosted_isolation.py` creates two accounts in two organizations,
each with a task, project, conversation and Skill in a separate physical file.
It witnesses:

* each organization's project and conversation listings contain only its own
  rows;
* the other organization's conversation id is refused on read;
* the other organization's project id is refused for a conversation write;
* the other organization's conversation id is refused for a message write,
  and the owner's thread is unchanged;
* the other organization's task id is refused for selection;
* selection is per organization, not process-global;
* anonymous project, conversation, task and write requests are refused with
  401 `session_missing`;
* the two store paths differ and neither file contains the other's project
  id;
* an unknown `organization_id` or `store_path` in a body is refused as an
  invalid field, and an organization header or query parameter cannot change
  the resolved store;
* Skills are listed, read and archived only in their own organization;
* a tenant setup failure closes the request's store session;
* the hosted account cookie is `Secure`, `HttpOnly` and `SameSite=Strict`;
* account routes remain deployment-scoped.

`tests/test_hosted_stores.py` witnesses first-use migration, separate files,
refusal of traversal-shaped or reserved organization ids, and an explicit
refusal when the current-task selection cannot be read. A blank-but-present
networking variable is also witnessed: it is an incomplete hosted
configuration, not local-first mode.

### 2.1 Mutation check

A temporary mutant changed `HostedStores.store` to open one `shared.db` for
every organization. The project-list isolation witness failed with both
organizations seeing both projects. The original source bytes were restored
after the run. The harness lives outside the repository and is not part of
the delivered tree.

## 3. Local measurements

All commands ran in this worktree's own `uv sync --frozen` environment. The
pytest base directory was outside the repository on the E drive. Each run
used a different `--basetemp`.

| Command | Exit | Result |
| --- | --- | --- |
| `python -m pytest -q tests/test_hosted_stores.py tests/test_hosted_migration.py tests/test_networking_config.py tests/test_hosted_isolation.py tests/test_hosted_cli.py --basetemp=<outside the repository>` | 0 | 55 passed |
| `python -m pytest -q tests/test_hosted_stores.py tests/test_hosted_migration.py tests/test_networking_config.py tests/test_hosted_isolation.py tests/test_hosted_cli.py --basetemp=<outside the repository>` | 0 | 56 passed |
| `python -m pytest -q tests/test_accounts_api.py tests/test_api.py tests/test_home_api.py tests/test_skill_library_api.py tests/test_cli_layer_models.py tests/test_service_launch.py tests/test_cli_serve_seam.py --basetemp=<outside the repository>` | 0 | 204 passed, 1 skipped (POSIX permission bits) |
| `python -m pytest -q tests/test_service_launch.py --basetemp=<outside the repository>` | 0 | 25 passed |
| `python -m pytest -q tests/test_hosted_migration.py::test_re_run_after_hosted_identity_is_written_is_a_no_op --basetemp=<outside the repository>` | 0 | 1 passed |
| `python -m pytest -q tests/test_hosted_isolation.py::test_the_hosted_account_cookie_is_secure_and_http_only tests/test_accounts_api.py::test_a_browser_gets_the_session_in_an_http_only_cookie --basetemp=<outside the repository>` | 0 | 2 passed |
| `python -m pytest -q tests/test_status_consistency.py tests/test_evaluation_harness.py tests/test_ci_shard_coverage.py tests/test_application_layer.py::test_no_module_outside_the_layer_reaches_past_it --basetemp=<outside the repository>` | 0 | 1027 passed |
| `python -m pytest -q tests/test_status_consistency.py tests/test_evaluation_harness.py tests/test_ci_shard_coverage.py tests/test_external_path_references.py tests/test_no_reference_leakage.py tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py tests/test_pilot_records_carry_no_names.py tests/test_application_layer.py::test_no_module_outside_the_layer_reaches_past_it --basetemp=<outside the repository>` | 0 | 1727 passed |
| `python -m pytest -q tests/test_external_path_references.py tests/test_no_reference_leakage.py tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py tests/test_pilot_records_carry_no_names.py --basetemp=<outside the repository>` | 0 | 698 passed |
| `python -m pytest -q tests/test_cli.py::test_loading_the_cli_does_not_load_the_layer tests/test_cli.py::test_the_cli_module_names_no_layer_module_at_module_level tests/test_cli.py::test_the_cli_reaches_no_store_reader tests/test_pilot_workspace_migration_rehearsal.py::test_the_cli_has_no_command_that_migrates_an_existing_workspace --basetemp=<outside the repository>` | 0 | 4 passed |
| `python -m pytest -q tests/test_api.py::test_the_checked_in_typescript_is_what_the_python_models_produce tests/test_api.py::test_no_module_of_the_api_reaches_the_store --basetemp=<outside the repository>` | 0 | 2 passed |
| `python -m ruff check <changed Python files>` | 0 | clean |
| `python -m ruff format --check <changed Python files>` | 0 | clean |
| `python -m mypy --strict <changed Python modules and tests>` | 0 | clean |
| shared-store mutant, project-list witness | 1 | failed for the intended property; source restored |

The new test files are registered in `tests/evaluation/manifest.py` and in
both platform partitions in `.github/ci-shards.json`. Their cost entries are
`0.0`, explicitly unmeasured. The shard-cost anchor is invalidated by the
Python changes under `src/` and `tests/`; the main window must run
`python .github/remeasure_shards.py <run-id>` after the push.

## 4. What was not run or deployed

* No full-suite run.
* No push, pull request or CI run.
* No live domain, DNS, reverse proxy, certificate, firewall or supervisor was
  configured or exercised. Those remain the owner's deployment steps.
* No frontend redesign and no packaged-shell remote-origin change.
* No real model call, mail delivery or external credential was used.

## 5. Deferred

* A richer multi-project home and project-owned workspace binding. The
  per-organization task selection is the cheap, tenant-safe part; the richer
  model needs its own ownership and API design. **Landed in dated pieces
  (2026-12-14/15):** #315 (`27b5eba9`) groups the home's project cards under
  a per-workspace heading, #319 (`68a9eea9`) adds workspaces, binds each
  project to one and serves `GET /workspaces`, and #325 (`87eb26b2`) serves
  the workspace-scoped project and conversation reads. The records are
  `docs/acceptance/multi-project-home-frontend-2026-12-14.md`,
  `docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md` and
  `docs/acceptance/workspace-scoped-reads-2026-12-15.md`.
* Hosted claim extraction remains unwired and refuses with
  `claim_extraction_no_provider`; this card does not invent a provider the
  owner has not supplied. **A configured seam landed 2026-12-14** (PR #316
  -> `8ac171c9`; branch commits `adb33113`, `53643968`): extraction is one
  callable in `src/labcairn/hosted/extraction.py` configured by a
  `claim_extraction` block in the workspace's `providers.json`, and an
  unconfigured deployment still refuses `claim_extraction_no_provider`. What
  remains unwired is a real provider the owner has not supplied. The record
  is `docs/acceptance/hosted-claim-extraction-seam-2026-12-14.md`.
* Actual TLS and domain deployment, certificate renewal and proxy policy.

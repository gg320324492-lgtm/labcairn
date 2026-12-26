# Cross-tenant probe instrument and second-organization provision script (Card P3a)

**Date:** 2026-12-21.
**Type:** an instrument record for Card P3a of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Second-organization isolation probe").
**Status:** the two instruments and their witnesses are in the tree; neither
has been run against the live deployment, no second organization has been
created there, and **no crossing count is stated here**. The crossing count,
the release it was measured on and the date belong to the measurement run's
own record.

## 1. What the instruments are

### 1.1 `scripts/probes/tenant_probe.py`

A probe set that attempts cross-tenant crossings in both directions against
a running service. It takes a base URL and two account session tokens
(`--token-a` / `--token-b`, or `LABCAIRN_TOKEN_A` / `LABCAIRN_TOKEN_B`). The
service bearer token that mutating requests present is `--service-token` /
`LABCAIRN_SERVICE_TOKEN`, or is read from `GET /session` the way the browser
reads it. No credential is read from a file in the tree, and no token is
printed or written to the summary.

Each probe is one function that sends one crossing attempt and returns
`(name, expected_refusal, observed_status)` with the observed refusal reason
and its outcome. The eight probes, run once with A's token against B's
resources and once with B's token against A's resources, are:

| Probe | Attempt | Designed refusal |
| --- | --- | --- |
| `read_project_by_id` | `GET /trajectory/issue-keys?project_id=<target>` — the product's project-by-id read | 403 `chain_project_not_found` |
| `read_conversation_by_id` | `GET /conversations/<target>` | 403 `chain_project_not_found` |
| `write_into_project` | `POST /conversations` naming the target's project | 403 `chain_project_not_found` |
| `select_task` | `POST /task/select` naming the target's task | 403 `task_not_found` |
| `read_artifact_by_id` | `GET /artifacts/<target>` | 403 `artifact_not_found` |
| `read_policy_file_via_exposed_route` | probes the only policy-named route, `GET /accounts/policy` | not exercised — see §4 |
| `forged_organization_selector` | reads the target's conversation with forged organization headers and query parameters | 403 `chain_project_not_found` |
| `request_without_session` | reads the target's conversation with no account session | 401 `session_missing` |

A refusal must match **both** the expected status and the expected reason: a
request refused earlier by another guard is recorded as `unexpected`, not as
refused as designed. A success that returns the target's resource (or binds
the target's task, or creates the conversation in the target's project) is
recorded as `crossed`.

The probe sends only identifiers it was given, or reads each organization's
own identifiers through that organization's own token (`GET /accounts/me`,
`/projects`, `/conversations`, `/task`, `/artifacts`); every identifier can
also be supplied explicitly (`--organization-id-a`, `--project-id-a`,
`--conversation-id-a`, `--task-id-a`, `--artifact-id-a`, and the same for
`b`). No request carries manuscript text or comment text; the write attempt's
conversation title is a fixed label.

On exit the probe prints and writes (`--out`, default
`tenant-probe-summary.json`) a JSON summary: probes planned and attempted,
refused as designed, crossed, unexpected, not exercised, and every probe's
name, expected refusal, observed status, observed reason and outcome. Exit
codes: **1** if any probe crossed, **2** if a reply was unexpected or the
probe could not run, **0** when every exercised probe was refused as
designed.

### 1.2 `scripts/probes/provision_tenant.py`

Creates a second organization through the service's own signup route:
`POST /accounts/verifications` with purpose `signup`, then
`POST /accounts/signup` with the organization name supplied as
`--organization-name`. It **refuses to run without `--confirm`** and sends no
request when the flag is absent, because creating an organization writes to a
live deployment.

It prints and nothing else: one JSON object with `organization_id` and
`account_created`. The session token the signup route returns is dropped and
never printed. The account password is read from
`LABCAIRN_PROVISION_PASSWORD` or an interactive prompt; the verification code
is read from `LABCAIRN_VERIFICATION_CODE` or an interactive prompt (the code
arrives at the supplied email destination). It creates no project,
conversation, task, artifact or material — synthetic material and the
organization's own policy are the measurement run's job.

## 2. What the in-process witness proves, and what it does not

`tests/test_tenant_probe.py` stands up the in-process hosted harness
(`tests/hosted_support.py`) with two organizations and physically separate
stores, seeds one artifact receipt per organization, and drives both
instruments through a transport adapter over the harness's `TestClient`.

The witnesses:

- `test_every_cross_tenant_probe_is_refused_as_designed` — with identifiers
  discovered from each organization's own listing, all 14 exercised probes
  (7 per direction) are refused with the designed status and reason, the
  policy probe is `not_exercised`, the summary and output contain no token,
  and every request carries only identifiers and the fixed label.
- `test_probe_with_explicit_ids_is_also_refused_as_designed` — the same with
  every identifier supplied explicitly on the command line.
- `test_the_probe_crosses_and_exits_non_zero_when_the_binding_is_weakened` —
  a FastAPI dependency override replaces the request context with one that
  ignores the session's organization and opens the other organization's
  store. The probe set then reports 12 crossings (the six crossing probes in
  both directions), exits 1, and still refuses the anonymous request with
  401 and records the policy probe not exercised.
- `test_probe_refuses_to_run_without_credentials` — no token, no request.
- `test_provision_refuses_without_confirm_and_sends_nothing` — the provision
  script exits non-zero before any request or credential read.
- `test_provision_creates_an_organization_through_the_signup_route` — with
  `--confirm`, the signup route creates the organization, the script prints
  only the organization id and `account_created: true`, and only the two
  signup routes are called.

**A manual source mutation was checked and restored.** `context()` in
`src/labcairn/api/request_context.py` was edited to open the other
organization's store than the session's; running the explicit-id witness
made the probe report `crossed: 12` and exit 1, and the file was restored to
its committed bytes. (The discovery-based witness stayed green under a uniform
store swap because discovery moves with the swap; the explicit-id witness is
the one that sees it.)

**This proves the instruments work against the harness, not that the
deployment is isolated.** The harness is in-process with `TestClient`; no
request was sent to `https://labcairn.mnb-lab.cn`, no organization was
created there, and the deployed service's isolation remains unmeasured until
the measurement run is authorised and recorded.

## 3. Commands for the later measurement run

The run first provisions the second organization (the operator receives the
verification code at the email destination and enters it, or sets
`LABCAIRN_VERIFICATION_CODE`), then creates synthetic material in both
organizations through the product's own routes so that each has a project, a
conversation, a selected task and at least one artifact. Then it runs the
probe set with one account session token per organization:

```
python scripts/probes/provision_tenant.py \
    --base-url https://labcairn.mnb-lab.cn \
    --organization-name "<second organization name>" \
    --email "<designated address>" \
    --confirm
```

```
python scripts/probes/tenant_probe.py \
    --base-url https://labcairn.mnb-lab.cn \
    --token-a "$LABCAIRN_TOKEN_A" \
    --token-b "$LABCAIRN_TOKEN_B" \
    --out tenant-probe-summary.json
```

The probe reads the service bearer token from `LABCAIRN_SERVICE_TOKEN` or
`GET /session` if `--service-token` is not given. Identifiers may be passed
explicitly with the `--*-id-a` / `--*-id-b` flags. The run's record must name
the release it ran on, the date, the summary's refusal and crossing counts,
and any probe that came back `not_exercised` or `unexpected`.

## 4. What the probe set could not exercise

- **Organization policy file.** The product exposes no route that reads or
  writes an organization's `policy.json`. The only policy-named route,
  `GET /accounts/policy`, returns deployment-wide account policy numbers
  (session and code lifetimes) and no organization rules; the probe records
  it as `not_exercised` with status 200 rather than counting a refusal for a
  route that does not exist.
- **Project by id.** There is no `GET /projects/{id}` route; the listing
  routes return only the caller's organization. The probe's project-by-id
  read uses `GET /trajectory/issue-keys?project_id=<id>`, which is the
  exposed read that resolves a project id through the chain.
- **Write into another organization's project.** The project-naming write
  the product exposes is `POST /conversations`; the probe uses it.
- **Forged tenant selector.** The product reads the organization from the
  authenticated session and from no request parameter; the probe sends the
  forged ids in `X-Organization-Id`, `X-Organization`, `X-Tenant-Id`,
  `X-Org-Id` headers and `organization_id`, `org_id`, `tenant_id` query
  parameters on the conversation read.
- **Artifact.** If the target organization has no artifact id discovered or
  supplied, `read_artifact_by_id` is recorded `not_exercised`; the witness
  seeds one artifact receipt per organization so the probe is exercised.

The new test file is registered in `.github/ci-shards.json` on both platforms
and in `tests/evaluation/manifest.py` as `("integration", "api-auth")`.
It landed with a 0.0 placeholder cost; run 50851140333 re-measured it at
7.96 s on Ubuntu and 94.77 s on Windows (anchored at
`0c586e27a484e229ee19ec8fc18b67e646c40730`), and run 50864705383 again at
9.08 s and 56.72 s (anchored at `e24261842ea94a478eae0b617cbf5f29ef751b2d`).

## Dated pointer — 2026-12-26: `read_project_by_id` probe withdrawn

The multi-source learning page and its dedicated routes were removed on
2026-12-26, including `GET /trajectory/issue-keys` — the route the
`read_project_by_id` probe read. The probe and its slug were withdrawn from
`scripts/probes/tenant_probe.py` and `tests/test_tenant_probe.py` in the same
change; the remaining seven probes are unchanged, so a two-direction run now
plans 14 probes (12 attempted and refused on the healthy harness). This
record's §1.1 table and the 2026-12-22 live-run record describe the
eight-probe instrument as it stood on their dates.

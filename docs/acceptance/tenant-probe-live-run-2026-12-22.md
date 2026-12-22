# Cross-tenant isolation probe: live run on the deployed service (Card P3a)

**Date:** 2026-12-22.
**Type:** a dated measurement record for Card P3a of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Second-organization isolation probe"). The instruments are recorded in
`docs/acceptance/tenant-probe-instrument-2026-12-21.md`; that record left the
crossing count, the release and the date to this record. Every reading below
was measured on 2026-12-22 against the live deployment
`https://labcairn.mnb-lab.cn` on the shared production ECS instance `MNBS`.
**Status:** the probe set ran in both directions with a second organization on
the live deployment. Of 16 planned probes, 14 were exercised and all 14 were
refused as designed; 0 crossed; 0 were unexpected; 2 were not exercised (the
policy-file route, once per direction).

## 1. Deployment and release

- The service was serving release `70d1a47a`: `/srv/labcairn/current`
  resolved to `/srv/labcairn/releases/70d1a47a`, and `systemctl is-active
  labcairn` and `systemctl is-active nginx` both reported `active`.
- The hosted root was `/srv/labcairn/hosted`, and each organization's policy
  file was present in its own directory beneath it.
- Before the run the hosted root held one organization database
  (`org_33b81fc37be7034a0d3478b3.db`) and one account. After the run it held
  two organization databases and two accounts, one owner per organization:
  organization A `org_33b81fc37be7034a0d3478b3` and organization B
  `org_23710b05a6ee105b821f364e`.

## 2. Provisioning and synthetic material

The owner authorised, before any change to the deployment, the creation of
the second organization, its operator account and the minimal synthetic
material named below.

- Organization B and its operator account were created through the product's
  own signup route with `scripts/probes/provision_tenant.py` and `--confirm`:
  `POST /accounts/verifications` returned 201 and `POST /accounts/signup`
  returned 201 with `organization_id` `org_23710b05a6ee105b821f364e` and
  `account_created` true. The script printed only those two facts; the
  session token the signup response carried was dropped and not recorded.
- The first verification request's code expired before it was relayed; a
  second verification request returned 201 and its code was accepted.
- Organization A held 10 projects, 2 tasks and 30 artifact receipts, and no
  conversation. One synthetic conversation with a fixed label was created
  through `POST /conversations` (201) on project `proj-pilot-1`.
- Organization B's store was empty after signup. It was given one synthetic
  task (`01a29c0a-36ea-7bc6-8865-f6f42cbff95f`), one project
  (`proj-p3a-probe-b`), one conversation (`01a29c0a-36f9-7451-aa90-adcf11cbb5da`)
  and one artifact receipt (`artifact-p3a-probe-b`) carrying a placeholder
  path and digest and no material bytes, using the deployment's own store
  code for the rows the HTTP surface has no create route for; `POST
  /task/select` for that task then returned 200.
- No manuscript text, comment text or real material entered the synthetic
  rows or any probe request. Session tokens were held only in process memory
  and passed to the probe through its environment variables; no token,
  password, verification code or email address is printed in this record.

## 3. How the probe was run

The probe ran from `scripts/probes/tenant_probe.py` with this command shape:

```text
python scripts/probes/tenant_probe.py \
    --base-url https://labcairn.mnb-lab.cn \
    --artifact-id-a=<org A artifact receipt id> \
    --out <summary path outside the repository>
```

The two account sessions and the service bearer token were supplied only
through `LABCAIRN_TOKEN_A`, `LABCAIRN_TOKEN_B` and `LABCAIRN_SERVICE_TOKEN`
in the probe process environment. The probe exited with status **0** and
wrote its summary JSON outside the repository; that summary, which carries
names, statuses, refusal reasons and counts only and no token, is the source
of every count and status in sections 4 and 5.

Organization A's project, conversation and task were discovered through its
own session from its own listings (`GET /projects`, `GET /conversations`,
`GET /task`); organization B's project, conversation, task and artifact were
likewise discovered with organization B's own session. One identifier was
supplied explicitly: `--artifact-id-a` named an existing artifact receipt of
organization A, because organization A's selected task holds no artifacts
(its 30 receipts belong to its other task). Organization B's artifact receipt
was discovered from its own `/artifacts` listing.

Probe window (summary JSON, UTC): `2026-12-22T04:38:14Z` to
`2026-12-22T04:38:16Z`. Both directions ran in one summary run.

## 4. Counts from the probe summary

| Summary field | Count |
| --- | --- |
| `probes_planned` | 16 |
| `probes_attempted` | 14 |
| `refused_as_designed` | 14 |
| `crossed` | 0 |
| `unexpected` | 0 |
| `not_exercised` | 2 |

**Crossing count: 0.** None of the 14 exercised attempts returned the target
organization's resource, bound its task, or created a conversation in its
project.

## 5. Per-probe results in both directions

| Probe | Expected refusal | A to B observed (status, reason) | A to B outcome | B to A observed (status, reason) | B to A outcome |
| --- | --- | --- | --- | --- | --- |
| `read_project_by_id` | 403 `chain_project_not_found` | 403 `chain_project_not_found` | `refused_as_designed` | 403 `chain_project_not_found` | `refused_as_designed` |
| `read_conversation_by_id` | 403 `chain_project_not_found` | 403 `chain_project_not_found` | `refused_as_designed` | 403 `chain_project_not_found` | `refused_as_designed` |
| `write_into_project` | 403 `chain_project_not_found` | 403 `chain_project_not_found` | `refused_as_designed` | 403 `chain_project_not_found` | `refused_as_designed` |
| `select_task` | 403 `task_not_found` | 403 `task_not_found` | `refused_as_designed` | 403 `task_not_found` | `refused_as_designed` |
| `read_artifact_by_id` | 403 `artifact_not_found` | 403 `artifact_not_found` | `refused_as_designed` | 403 `artifact_not_found` | `refused_as_designed` |
| `read_policy_file_via_exposed_route` | no exposed policy-file route | 200, no reason | `not_exercised` | 200, no reason | `not_exercised` |
| `forged_organization_selector` | 403 `chain_project_not_found` | 403 `chain_project_not_found` | `refused_as_designed` | 403 `chain_project_not_found` | `refused_as_designed` |
| `request_without_session` | 401 `session_missing` | 401 `session_missing` | `refused_as_designed` | 401 `session_missing` | `refused_as_designed` |

## 6. Not exercised and unexpected

- `read_policy_file_via_exposed_route` was recorded `not_exercised` once per
  direction, with observed status 200 and no refusal reason. The product
  exposes no route that reads or writes an organization's policy file, and
  the only policy-named route, `GET /accounts/policy`, serves deployment-wide
  account numbers only. This is the case the instrument record's section 4
  describes and is not counted as a refusal for a route that does not exist.
- **Unexpected: 0.** Every exercised probe returned both the designed status
  and the designed refusal reason.

## 7. What this run establishes, and what it does not

- On release `70d1a47a` on 2026-12-22, no exercised cross-tenant probe crossed
  the tenant boundary in either direction: 14 refused as designed, 0 crossed,
  0 unexpected.
- The probe's own witnesses in `tests/test_tenant_probe.py` show the same
  probe set reports crossings and exits non-zero when the tenant binding is
  deliberately weakened, so the zero is a reading the instrument could have
  contradicted.
- This is one measurement of one release, not a continuous property. The
  policy-file route was not exercised, and the run makes no claim about
  concurrent load, restart or uptime; those belong to the other cards of the
  plan.
- Organization B (`org_23710b05a6ee105b821f364e`), its operator account, the
  synthetic conversation in organization A and organization B's minimal
  synthetic material remain on the deployment after the run.
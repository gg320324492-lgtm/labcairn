# Hosted deployment G5: provider details and spend authorization not supplied

**Date:** 2026-12-17.
**Type:** a dated acceptance record. Nothing was configured and no model request
was made; what this record measures is the state of gate G5 and of the deployed
service against it.
**Tree:** branch `claude/angry-kapitsa-6245d4`, a worktree over `c94354dc`
(`main`). The record is the only repository change.
**Status:** blocked at G5. No push, no pull request, no CI run, no live or
authenticated model request and no spend. No credential was read, printed,
copied or invented, and no secret value appears in this record.

## 1. What G5 requires

`docs/plans/hosted-deployment-execution-plan-2026-12-15.md` §3 names G5 as
*"model configuration and explicit spend authorization"*, gating Stage 10
(§14). The owner-supplied inputs it depends on are §2 items 13–15 and §19 item
12:

| Plan item | What the owner supplies | Where it lands |
|---|---|---|
| §2 item 13 | Model provider protocol, model id, display name, endpoint, output ceiling, and credential path | `<hosted_root>/models.json` and a key file outside the repository |
| §2 item 14 | Whether claim extraction and the suggestion loop are authorised, and the authorisation record's values | `<hosted_root>/<organization_id>/workspace/providers.json` |
| §2 item 15 | Explicit authorization for one live model request, because it spends money | the model-validation step |

The execution plan itself records every one of them as not supplied as of
2026-12-15. `docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md`
(worktree `claude/hungry-rhodes-78260a`, not yet on `main`) records the same
absence after the server deployment: no model registry, no provider
credential, no claim-extraction authorization and no live spend authorization.

## 2. What was measured

The measurement was read-only and made on 2026-12-17 against the shared ECS
`MNBS` (`labcairn.mnb-lab.cn`) and on this machine. Every listing below shows
names, modes and exit statuses only; no file holding a credential was opened.

### 2.1 Server state

The server was reached over SSH with the operator's existing key, as Stage 0
authorized. The commands were:

```bash
ssh root@60.205.93.8 'test -e /srv/labcairn/hosted/models.json; echo "models_json_exists_exit=$?"'
ssh root@60.205.93.8 'test -e /srv/labcairn/secrets/minimax-m31-flash-active.txt; echo "provider_key_exists_exit=$?"'
ssh root@60.205.93.8 'ls /srv/labcairn/secrets; echo "ls_secrets_exit=$?"'
ssh root@60.205.93.8 'find /srv/labcairn/hosted -maxdepth 4 \( -name models.json -o -name providers.json \) -print; echo "find_exit=$?"'
ssh root@60.205.93.8 'systemctl is-active labcairn; echo "active_exit=$?"'
ssh root@60.205.93.8 'curl -sS -m 5 -w "\nmodels_http=%{http_code}\n" http://127.0.0.1:8100/models; echo "curl_exit=$?"'
```

The readings:

| Reading | Result |
|---|---|
| `/srv/labcairn/hosted/models.json` exists | no — `test -e` exit `1` |
| `/srv/labcairn/secrets/minimax-m31-flash-active.txt` exists | no — `test -e` exit `1` |
| `ls /srv/labcairn/secrets` | `smtp.json` and `smtp.json.save` only; exit `0` |
| `find /srv/labcairn/hosted` for `models.json` or `providers.json` | no output; exit `0` |
| `systemctl is-active labcairn` | `active`; exit `0` |
| `GET http://127.0.0.1:8100/models` (unauthenticated) | body `[]`, HTTP `200`; `curl` exit `0` |

The SSH commands themselves exited `0`. The empty list from `GET /models` is
the product's unconfigured-registry answer (the served release is `e985a8d7`);
it is not a supplied registry. The hosted root holds the deployment accounts
store, the organization store and one organization directory, and no
`models.json` or `providers.json` in any of them. The only secret file under
`/srv/labcairn/secrets/` is the SMTP settings file from Stage 9.

### 2.2 Local state

The places where an owner-supplied path or value could have reached this
session were checked:

- the card's own hand-off names the records and the rule, and supplies no
  provider protocol, model id, endpoint, credential path, authorization or
  spend approval;
- `E:/labcairn-local/secrets` holds the same five files it held before (the
  Phase 2 approval record and the existing local pilot key material); no new
  key file and no file named for the hosted deployment was added;
- `E:/labcairn-local/pilot-ws/models.json` is the local pilot's single-entry
  registry for `minimax-m3.1-flash` (protocol `anthropic`, model id
  `MiniMax-M3.1-Flash`, credential source in `E:/labcairn-local/secrets`). It
  is the pilot workspace's registry for local use, not a registry placed at
  `/srv/labcairn/hosted/models.json`, and copying that credential to the
  shared server or spending with it is not authorized by G5. Nothing was
  copied or sent;
- no note in this group's shared notes folder records owner-supplied G5 values
  or a spend authorization.

## 3. What is missing, exactly

The following has not been supplied and no value was invented for any of them.

1. **The deployment model registry** at `/srv/labcairn/hosted/models.json`
   (plan §8.3), for every model to be offered:
   - registry `id` and `display_name`;
   - `protocol` (one of `openai`, `anthropic`, `openai_compatible`);
   - `model_id` (the provider's own model name);
   - `base_url` (required for `openai_compatible`, optional otherwise);
   - `timeout_s` and `max_output_tokens` (the output ceiling);
   - `available` and any `note`;
   - `credential_file` naming the server-side key path, or `credential_env` if
     an environment source is intended (the hosted service environment set is
     closed and does not carry provider credentials, so a file path is the
     planned form).
2. **The provider credential file** on the server, named by the registry entry,
   placed outside the repository at `/srv/labcairn/secrets/<provider-name>.key`
   with owner `root:labcairn` and mode `0640` (plan §7). The key value itself
   is supplied by the owner into that file; it is never passed on a command
   line, never echoed and never committed. No such file exists for any hosted
   provider.
3. **The authorization decision for claim extraction and the suggestion loop**
   (plan §2 item 14 and §8.4): whether either feature is authorised, and if so
   the closed record's values for
   `/srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3/workspace/providers.json`:
   - the provider entry's `protocol`, `model` and `credential_file`;
   - `claim_extraction.provider`, `destination`, `subject_ref`, `granted_by`
     and `granted_at` (ISO-8601).
   If the owner does not authorize either feature, a statement to that effect
   is enough; an absent record is the ordinary unauthorised state and the
   route keeps refusing with `claim_extraction_no_provider`.
4. **Explicit authorization for one live model request** (plan §2 item 15),
   because it spends money, with the date of the authorization and the budget
   the owner allows. No live request, authenticated model request or spend was
   made.

## 4. What was not done

No registry file was written on the server or locally for the hosted
deployment. No credential was placed, copied or read. No `providers.json` was
written. No authenticated `GET /models` request was made; no session token was
copied into a command or into this record. No service restart was performed.
No provider request was sent and no money was spent. No application,
configuration, test or other source file was changed; the external-path ledger
records this document as a site on the two local paths it names.

## 5. Closed the same day — dated pointer

**This record's blocked state no longer stands.** On 2026-12-17 the owner
supplied a DeepSeek key (pay-as-you-go, lightweight tier), authorised both the
suggestion loop and claim extraction, and authorised normal spend plus one
capability probe. The registry, the two authorisation records and the probe
were written, the service was restarted, and the wiring was measured built.

See [`hosted-deployment-g5-closed-2026-12-17.md`](hosted-deployment-g5-closed-2026-12-17.md).
The measurements above are kept as the record of the state before that, not as
the current state.

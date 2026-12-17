# A hosted organization's policy was one file shared by every tenant

**Date:** 2026-12-17.
**Type:** a dated fix record. Found while reading an adopted organization's
manuscript on the live deployment; the fix and its witness are the change.
**Tree:** branch `claude/fix-hosted-policy-scope` over `c7b3f883` (`main`).

## 1. What was wrong

`hosted_policy` and `write_hosted_policy` resolved the policy file as
`workspace_root.parent.parent / ".labcairn" / "policy.json"`. For a hosted
workspace at `<hosted_root>/<organization>/workspace`, that is
`<hosted_root>/.labcairn/policy.json` — **one file shared by every
organization**.

The module's own docstring says the opposite:

> Its workspace uses the same initial rules as `labcairn init` and keeps them
> inside the organization's directory … an operator can edit the
> organization's policy without reaching another tenant.

So a tenant that widened its policy widened every tenant's, and a tenant that
narrowed its policy narrowed every tenant's. That is a tenancy boundary
crossed by configuration rather than by a request.

Measured on the live deployment (`labcairn.mnb-lab.cn`, release `c7b3f883`):
the only policy file on the server was
`/srv/labcairn/hosted/.labcairn/policy.json`, and
`read_review_manuscript` for the adopted organization was refused
`permission_denied … default_deny` because that shared file did not allow
`source.read`.

## 2. The fix

The path is `workspace_root.parent` — the organization's own directory:

```python
def _policy_path(workspace_root: Path) -> Path:
    return workspace_root.parent / ".labcairn" / "policy.json"
```

Both readers use it, and the one shared path is no longer written or read.

## 3. Witnesses

- New: `test_each_organization_has_its_own_policy_file` — two organizations
  get two files; the hosted root holds none; widening the first leaves the
  second on the defaults.
- Mutation: restoring `parent.parent` turns exactly that witness red
  (measured).
- `tests/test_hosted_ingestion.py` wrote its policy at the shared path,
  fixing the defect into a witness; it now writes the organization's own.

| command | exit | result |
|---|---:|---|
| `pytest test_hosted_isolation` | 0 | 26 passed |
| mutation: restore `parent.parent` | 1 | exactly the new witness fails |
| `pytest test_hosted_isolation test_hosted_ingestion test_hosted_stores test_api` | 0 | 146 passed, 1 skipped |
| `pytest test_threat_model test_status_consistency test_external_path_references test_chinese_totals_pin test_ci_shard_coverage` | 0 | 1096 passed |
| `ruff check` / `ruff format --check` | 0 | clean / 708 formatted |

The threat model's write enumeration now names the per-organization path.

## 4. What was not verified

- The fix is not deployed; the server runs `c7b3f883`. Its shared policy file
  was widened in place so the adopted organization could read its manuscript;
  after this change deploys, each organization's file is the one that counts,
  and the shared file is inert.
- No authenticated UI walk was made.

## 5. A note on the deployment's current state

To make the adopted organization readable before this fix, the shared
`/srv/labcairn/hosted/.labcairn/policy.json` was given a `source.read` rule and
the organization's own file was placed at
`/srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3/.labcairn/policy.json`.
With one organization on the server the two paths cannot disagree today; after
this fix deploys, only the per-organization file is read.

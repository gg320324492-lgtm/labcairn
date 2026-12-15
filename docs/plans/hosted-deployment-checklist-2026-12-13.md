# The hosted deployment and the branch-protection checklist — 2026-12-13

**Owner decision:** both proceed (2026-12-13). The owner supplies the
parameters marked *owner*; every step below is the owner's to run. Nothing
here has been run yet.

**Execution plan:** [`hosted-deployment-execution-plan-2026-12-15.md`](hosted-deployment-execution-plan-2026-12-15.md)
stages these steps, states the gates that precede them, and lists what the
owner still supplies. It runs nothing and changes none of the decisions here.

## 1. What the owner supplies

- The domain: the public name the service answers on.
- TLS: the certificate source and renewal mode (`files` or ACME), and the
  proxy policy if a reverse proxy fronts the service.
- SMTP: the provider host and port, the From address, the username and
  password (kept outside the repository, as every key is), and the TLS
  mode.
- The hosted root's location (`LABCAIRN_HOSTED_ROOT`) and the backup
  destination.

## 2. The service's environment

| variable | value |
|---|---|
| `LABCAIRN_HOSTED_ROOT` | owner |
| `LABCAIRN_DOMAIN` | owner |
| `LABCAIRN_TLS_MODE` | owner |
| `LABCAIRN_ALLOWED_ORIGINS` | owner |
| `LABCAIRN_SKILL_OPERATORS` | owner: comma-separated sign-in addresses that may create a Skill; unset means creation is closed (2026-12-14) |

## 3. The steps

1. Create the hosted root outside the repository.
2. Start the service with the environment above; the startup validation
   refuses a malformed value.
3. Adopt the pilot workspace with `labcairn hosted adopt` and check the
   counts and digests it prints.
4. Point the domain at the service and complete the TLS handshake check.
5. Send one verification mail through the real SMTP path and read the
   message; then stop the capturing mailer.
6. Install the backup job (daily) and a restore drill; the retention is
   30 days.
7. A health check (the service's own status route) and the first sign-in
   through the domain.

## 4. Branch protection (GitHub, the owner's act)

Add the four shard legs to the required status checks:

- `python-quality (ubuntu-latest, shard 6)`
- `python-quality (ubuntu-latest, shard 7)`
- `python-quality (windows-latest, shard 6)`
- `python-quality (windows-latest, shard 7)`

Then re-read the protection with the command in `CLAUDE.md` and update
`docs/ci/required-checks-reading.json`'s reading date and context count.

## 5. What this checklist does not claim

- No step has been run. The service continues on the capturing mailer and
  the local single-workspace mode until the owner supplies the parameters.

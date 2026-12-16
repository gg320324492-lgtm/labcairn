# Hosted deployment execution plan — 2026-12-15

**Status:** prepared, not executed. No server has been contacted, no SSH
session has been opened, and nothing in `docs/plans/hosted-deployment-checklist-2026-12-13.md`
has been run. Every command below is a candidate to be re-read and either run
by the owner or run with the owner's explicit authorization.

**Source.** This document converts the checklist of 2026-12-13 into staged
steps. It adds the order the checklist leaves implicit, the gates that must be
opened before a step can run, and the deployment facts the code itself
establishes. Where the checklist and the code disagree, the code wins and the
disagreement is stated.

**Owner decision.** On 2026-12-13 the owner decided that the hosted deployment
and the branch-protection reading both proceed, and that the owner supplies the
parameters marked *owner*. This plan does not authorize itself and does not
authorize a connection to the server.

**Constraint that never relaxes.** No credential, key, password or token is
printed, pasted into a record, committed to the repository, or carried in a
shell argument. Secrets live outside the checkout and are named by path. This
document records paths and field names, never values.

---

## 1. The target shape, read from the code

| Fact | Reading | Source |
|---|---|---|
| The service binds loopback only | any other bind address is refused, not warned about | `src/labcairn/cli/commands.py`, `src/labcairn/api/bind.py` |
| TLS terminates at the owner's proxy | the application reads no certificate and no private key | `src/labcairn/networking.py` |
| Hosted mode starts when the four networking variables are present | a partial configuration is refused, not silently downgraded | `NetworkingConfiguration.from_environment` |
| `LABCAIRN_TLS_MODE` accepts one value: `proxy` | any other value is refused | `src/labcairn/networking.py` |
| `LABCAIRN_DOMAIN` must be a DNS name with a dot, no scheme and no path | the public origin is derived as `https://<domain>` | `src/labcairn/networking.py` |
| `LABCAIRN_ALLOWED_ORIGINS` is a comma-separated list of HTTPS origins | duplicates are refused; the list must contain `https://<domain>` | `src/labcairn/networking.py` |
| `LABCAIRN_HOSTED_ROOT` is an absolute directory outside the checkout | it is resolved before use | `src/labcairn/networking.py` |
| The deployment-wide accounts store and workspace are created under the hosted root | `accounts.db` and `accounts-workspace/`, migrated to head at start-up | `src/labcairn/hosted/service.py` |
| Each organization has one store and one workspace | `<root>/<organization_id>.db` and `<root>/<organization_id>/workspace/` | `src/labcairn/hosted/stores.py` |
| The organization store is migrated on first use | the first tenant request opens and upgrades it | `src/labcairn/hosted/stores.py` |
| `labcairn hosted adopt` copies and verifies one local store | row counts and typed-value digests, then an atomic no-overwrite install | `src/labcairn/hosted/migration.py` |
| A re-run with the same source and destination reports adoption without writing | a different existing destination is refused | `src/labcairn/hosted/migration.py` |
| The deployment model registry is `<hosted_root>/models.json` | read per request in hosted mode; a malformed file answers no models | `src/labcairn/api/routes.py`, `src/labcairn/providers/registry.py` |
| A workspace's providers and authorisations are `<workspace_root>/providers.json` | per organization in hosted mode; the credential is named, never stored there | `src/labcairn/providers/authorisation.py`, `src/labcairn/hosted/extraction.py` |
| Without SMTP settings the service uses a capturing mailer | it keeps messages in memory and sends nothing; no route exposes them | `src/labcairn/accounts/mail.py` |
| The verification code is delivered by mail | sign-up cannot complete without a readable code | `src/labcairn/api/accounts_routes.py`, `src/labcairn/accounts/service.py` |
| The health route is `GET /health` | it is the smoke check the checklist names | `src/labcairn/api/routes.py` |
| The model list is `GET /models` | it reads the hosted root's registry | `src/labcairn/api/routes.py` |
| The event stream is `GET /events/stream` | the response sets `X-Accel-Buffering: no` for the proxy | `src/labcairn/api/routes.py` |
| The static workbench is a directory of built files | a missing directory is refused rather than ignored | `src/labcairn/cli/commands.py`, `_resolve_static_dir` |
| The web build needs Node `>=24.16.0 <25` and pnpm `>=9.15.9 <10` | CI builds `web/dist` and uploads it as the `web-dist` artifact | `web/package.json`, `.github/workflows/web.yml` |
| The project needs Python `>=3.12,<3.13` | Ubuntu 22.04's system Python is 3.10, so a managed 3.12 is required | `pyproject.toml` |
| Startup migrates SQLite stores to head | no downgrade path is implemented | `src/labcairn/db/migrations.py` |

### 1.1 One correction to the checklist's TLS wording

The checklist asks the owner for "the certificate source and renewal mode
(`files` or ACME)". Those are not application variables: the application's
`LABCAIRN_TLS_MODE` must be exactly `proxy`, and the certificate source
(`files` or ACME) is a decision inside the reverse proxy's configuration. The
owner still supplies it; it just does not become an environment variable of the
service.

---

## 2. What the owner supplies

Nothing in this table has been supplied as of 2026-12-15. The server welcome
screen supplies only the internal IPv4 address, disk use, memory use, pending
update count and the restart-required flag; it supplies no public address, no
credential, no domain and no authorization.

| # | Item | Where it lands | Supplied |
|---|---|---|---|
| 1 | Public IPv4 address of the ECS instance | DNS A record; SSH target | no |
| 2 | Public DNS name (the deployment domain) | `LABCAIRN_DOMAIN`; `server_name`; certificate name | no |
| 3 | Control of the DNS zone for that name | an A record pointing at the public IPv4 | no |
| 4 | SSH user, port, and key path or another key-based method | the operator's own SSH client, never the repository | no |
| 5 | Explicit authorization to connect to and modify the server, with a maintenance window | gate for Stage 0 and every later stage | no |
| 6 | TLS certificate source: ACME (certbot) or supplied certificate files; renewal mode; HSTS and minimum TLS version decisions | nginx configuration, not the application | no |
| 7 | Absolute hosted root on the server | `LABCAIRN_HOSTED_ROOT` | no |
| 8 | Allowed origins, including `https://<domain>` | `LABCAIRN_ALLOWED_ORIGINS` | no |
| 9 | Skill-curation operator sign-in addresses, comma-separated; unset means creation is closed | `LABCAIRN_SKILL_OPERATORS` | no |
| 10 | The first account's sign-in address and display name; the organization display name | the sign-up request through the domain | no |
| 11 | A second sign-in address and an invite decision, if the two-account isolation acceptance is to be exercised | the acceptance step, not the first smoke | no |
| 12 | SMTP host, port, From address, username, password, and TLS mode | a JSON file outside the repository, named by `LABCAIRN_SMTP_CONFIG` | no |
| 13 | Model provider protocol, model id, display name, endpoint, output ceiling, and credential path | `<hosted_root>/models.json` and a key file outside the repository | no |
| 14 | Whether claim extraction and the suggestion loop are authorised, and the authorisation record's values | `<organization>/workspace/providers.json` | no |
| 15 | Explicit authorization for one live model request, because it spends money | the model-validation step | no |
| 16 | Backup destination, retention confirmation (30 days), off-site copy and encryption decisions | backup unit or timer and its destination | no |
| 17 | Whether the pilot workspace is adopted, and the transfer method for its copy | `labcairn hosted adopt` and the organization workspace | no |
| 18 | Release revision to deploy (a commit or tag on `main`), and the install method: source checkout at that revision or a built wheel | `/srv/labcairn/releases/<release>` | no |
| 19 | Web build path: build on the server with Node 24.16 and pnpm 9.15.9, or upload a `web-dist` artifact built elsewhere | `/srv/labcairn/releases/<release>/web/dist` | no |
| 20 | Alibaba Cloud security-group changes (ports 22, 80, 443) and any host firewall change | the cloud console, not the application | no |
| 21 | Reboot window for the 35 pending updates, including the restart already required | Stage 1 | no |

The environment variable set is closed. A value not in this table is not read
by the hosted service:

```
LABCAIRN_HOSTED_ROOT
LABCAIRN_DOMAIN
LABCAIRN_TLS_MODE
LABCAIRN_ALLOWED_ORIGINS
LABCAIRN_SKILL_OPERATORS
LABCAIRN_SMTP_CONFIG
```

The service reads no SMTP credential, provider credential or certificate from
its own environment. Those are named by path inside the files above.

---

## 3. Authorization gates

Each stage below begins with a gate. A stage is blocked until its gate is open.
Opening a gate is the owner's act; this document does not open any.

| Gate | Opens | Blocks |
|---|---|---|
| G0 | authorization + SSH method + maintenance window | Stage 0 and every server command |
| G1 | reboot window for the pending updates and the required restart | Stage 1 completion |
| G2 | domain, DNS control, TLS source, security-group change approval | Stages 6 and 7 |
| G3 | hosted root and backup destination chosen | Stages 2, 3 and 12 |
| G4 | SMTP values placed, and an owner-controlled address to read the message at | Stage 9 and first sign-up |
| G5 | model configuration and explicit spend authorization | Stage 10 |
| G6 | pilot-adoption decision and a transfer method for its copy | Stage 8 |
| G7 | the owner signs in through the domain and accepts the smoke result | Stage 11 |

---

## 4. Stage 0 — Safety and access check

**Gate:** G0. **State:** blocked. No SSH attempt is made by this plan.

Preconditions the owner states, not the session:

- the public address and the SSH method are supplied;
- the key file is on the operator's machine, outside the repository, and its
  contents are not read into any command or record;
- the owner authorizes the connection and names the maintenance window;
- the owner states whether the session may act as root or only through `sudo`.

Prepared connection form (key-based; no password on the command line):

```bash
ssh -p <ssh-port> -i <ssh-key-path> <ssh-user>@<public-ip>
```

Read-only baseline, recorded as evidence with no secret in it:

```bash
hostnamectl
uname -a
lsb_release -a
nproc
free -m
df -h
ss -ltnp
systemctl list-units --failed
timedatectl
```

**What must be measured before Stage 1 is planned in detail.** The welcome
screen reports 72% memory use and a restart already required, but it does not
report total RAM, swap, CPU count, or which services hold the memory. The
service, nginx and SQLite are small, but the baseline is measured rather than
assumed. `free -m` and `ps --sort=-rss` settle it. If headroom is insufficient,
the owner decides whether to resize the instance before the deployment, and
that decision is recorded before any install.

**Exit evidence:** a dated note with the host's identity, the measured
resources, the listening ports, any failed units, and the owner's G0
authorization. No credential value appears in it.

---

## 5. Stage 1 — System baseline and dependencies

**Gate:** G0; completion needs G1. **State:** blocked.

```bash
apt update
apt list --upgradable
```

The 35 pending updates and the required restart are the owner's window, not a
session's convenience reboot. Apply them, reboot, and re-read the baseline:

```bash
apt upgrade
reboot
# after the host is back
uptime
free -m
df -h
```

Install the package set the deployment needs:

```bash
apt install -y ca-certificates curl gnupg sqlite3 nginx rsync
```

Python 3.12 is not Ubuntu 22.04's system Python. Install `uv` at the version the
repository pins (`>=0.11.21,<0.12`) and let it provide the interpreter, rather
than replacing the distribution's Python.

The service account is created first, because the interpreter's installation
directory must be reachable by that account. A managed Python under `/root`
would leave the venv pointing at a path the service cannot traverse, which the
unit's `ProtectHome=true` also refuses:

```bash
adduser --system --group --home /srv/labcairn --shell /usr/sbin/nologin labcairn
install -d -o labcairn -g labcairn -m 0750 /srv/labcairn
install -d -o labcairn -g labcairn -m 0750 /srv/labcairn/python
# install uv by the owner's chosen method; then:
runuser -u labcairn -- env HOME=/srv/labcairn UV_PYTHON_INSTALL_DIR=/srv/labcairn/python \
  uv python install 3.12
uv --version
```

Firewall and security group. The owner approves every rule; the session does
not open a port on its own:

- Alibaba Cloud security group: SSH only from the owner's administrative
  address; TCP 80 and 443 from the internet if the domain is public; no
  inbound rule for the service port.
- Host firewall, if enabled: the same three rules, default deny inbound.

Time and logging:

```bash
timedatectl set-timezone <owner-chosen-timezone>
systemctl enable --now systemd-timesyncd
```

**Exit evidence:** package versions, reboot completion, `free -m`, open ports.
The service is not installed yet.

---

## 6. Stage 2 — Deployment directories

**Gate:** G3 for the hosted root and backup destination. **State:** blocked.

One release directory per installed revision, one stable symlink, one hosted
root, one secrets directory, one backup destination:

```bash
install -d -o labcairn -g labcairn -m 0750 /srv/labcairn/releases
install -d -o labcairn -g labcairn -m 0750 /srv/labcairn/hosted
install -d -o root      -g labcairn -m 0750 /srv/labcairn/secrets
install -d -o labcairn -g labcairn -m 0750 /srv/labcairn/backups
install -d -o root      -g labcairn -m 0750 /etc/labcairn
```

| Path | Holds | Rule |
|---|---|---|
| `/srv/labcairn/releases/<release>` | one pinned checkout and its `.venv`, plus `web/dist` | replaced by symlink, never edited in place |
| `/srv/labcairn/current` | symlink to the active release | changed atomically by rollback |
| `/srv/labcairn/hosted` | `accounts.db`, `accounts-workspace/`, `<organization_id>.db`, `<organization_id>/workspace/`, `models.json` | outside every repository; writable by the service |
| `/srv/labcairn/secrets` | `smtp.json`, provider key files | outside every repository; not readable by other users |
| `/srv/labcairn/backups` | dated backups, or the owner's destination | not inside the hosted root |
| `/etc/labcairn/labcairn.env` | the six non-secret environment variables | mode 0640, root:labcairn |

The hosted root must not be inside a checkout, a copied source tree or a
backup directory. The application's own path guard rejects an organization id
that is not a safe file name, but the separation above is a deployment rule,
not something the code can enforce.

**Exit evidence:** `namei -l` on each path and the ownership/mode table.

---

## 7. Stage 3 — Secrets placement

**Gate:** G3 for paths; G4 for SMTP values; the provider credential is supplied
with item 13. **State:** blocked.

SMTP settings file, created on the server by the owner, never in the
repository. Its fields are fixed by `src/labcairn/accounts/mail.py`:

```json
{
  "host": "<smtp-host>",
  "port": 587,
  "from_address": "<from-address>",
  "username": "<username>",
  "password": "<supplied-in-this-file-only>",
  "use_tls": true
}
```

Write it through an editor or `install` from a private file, then:

```bash
chown root:labcairn /srv/labcairn/secrets/smtp.json
chmod 0640 /srv/labcairn/secrets/smtp.json
```

Provider credential, one file per provider, named by path in the model
configuration:

```bash
chown root:labcairn /srv/labcairn/secrets/<provider-name>.key
chmod 0640 /srv/labcairn/secrets/<provider-name>.key
```

Rules that hold for every secret file:

- the value is never echoed, never passed as a command-line argument, and
  never written into this repository;
- an exception from the mail module names the config path and never its
  fields;
- the provider layer never prints a credential; it prints a fingerprint
  derived from the credential, not the value;
- no secret is placed in a `systemd` unit's `Environment=` line or in the
  tracked `.env.example`.

**Exit evidence:** paths, owners and modes. No file content is copied into the
record.

---

## 8. Stage 4 — Release installation and configuration

**Gate:** G0; owner supplies items 18 and 19. **State:** blocked.

Install one pinned revision into its own directory. The repository is public;
whether the server clones over the network or receives an archive is the
owner's choice.

```bash
runuser -u labcairn -- env HOME=/srv/labcairn \
  git clone <repository-url> /srv/labcairn/releases/<release>
runuser -u labcairn -- env HOME=/srv/labcairn \
  git -C /srv/labcairn/releases/<release> checkout <release-commit>
runuser -u labcairn -- env HOME=/srv/labcairn UV_PYTHON_INSTALL_DIR=/srv/labcairn/python \
  uv sync --frozen --no-dev --python 3.12 \
  --project /srv/labcairn/releases/<release>
```

The interpreter lives under `/srv/labcairn/python`, the release and its venv
are owned by the service account, and no venv metadata points into `/root`.
The console script is then at
`/srv/labcairn/releases/<release>/.venv/bin/labcairn`.

### 8.1 The built workbench

The service serves one origin only when `--static-dir` names a built workbench
directory; a missing directory is refused at start-up. Two supported paths:

- **Build on the server** with Node `>=24.16.0 <25` and pnpm `>=9.15.9 <10`:
  `pnpm install --frozen-lockfile` then `pnpm build` in `web/`, producing
  `web/dist/`.
- **Upload a prebuilt artifact** from a run of the `web` workflow at the same
  revision; the artifact is named `web-dist` and carries `web/dist/`. Verify
  it belongs to the pinned revision before installing it.

Place the result at `/srv/labcairn/releases/<release>/web/dist`.

```bash
ln -sfn /srv/labcairn/releases/<release> /srv/labcairn/current
```

### 8.2 The environment file

`/etc/labcairn/labcairn.env`, mode 0640 root:labcairn. Values only; no secret:

```bash
LABCAIRN_HOSTED_ROOT=/srv/labcairn/hosted
LABCAIRN_DOMAIN=<domain>
LABCAIRN_TLS_MODE=proxy
LABCAIRN_ALLOWED_ORIGINS=https://<domain>
LABCAIRN_SKILL_OPERATORS=<address-1>,<address-2>
LABCAIRN_SMTP_CONFIG=/srv/labcairn/secrets/smtp.json
```

`LABCAIRN_SKILL_OPERATORS` may be omitted, in which case Skill creation is
closed. A malformed entry refuses start-up rather than silently running with no
operator.

Read the configuration back with the service's own validator before starting,
so a typo is found before systemd repeats it:

```bash
cd /srv/labcairn/current
set -a; . /etc/labcairn/labcairn.env; set +a
.venv/bin/python - <<'PY'
from labcairn.networking import NetworkingConfiguration
c = NetworkingConfiguration.from_environment()
print({"hosted": c.hosted, "domain": c.domain, "tls_mode": c.tls_mode,
       "hosted_root": str(c.hosted_root), "allowed_origins": c.allowed_origins})
PY
```

This prints the public configuration only. It reads no secret.

### 8.3 The deployment model registry

`<hosted_root>/models.json`. The file's shape is fixed by
`src/labcairn/providers/registry.py`; unknown keys, duplicate ids, an empty
required field, or an entry marked `available` whose credential cannot be
resolved rejects the whole file.

```json
{
  "models": [
    {
      "id": "<registry-id>",
      "display_name": "<display-name>",
      "protocol": "openai",
      "model_id": "<provider-model-id>",
      "base_url": null,
      "timeout_s": 60,
      "max_output_tokens": 4096,
      "available": true,
      "credential_file": "/srv/labcairn/secrets/<provider-name>.key"
    }
  ]
}
```

Accepted protocols are `openai`, `anthropic` and `openai_compatible`; the last
requires `base_url`. The credential is a path or an environment-variable name,
never a value. A registry that fails validation answers `GET /models` with an
empty list and refuses a named model in the layer's own vocabulary.

### 8.4 The organization's provider configuration

Only if claim extraction or the suggestion loop is authorised. The file lives
at `<hosted_root>/<organization_id>/workspace/providers.json`; the
organization id is known only after the first sign-up.

```json
{
  "providers": {
    "<provider-name>": {
      "protocol": "openai",
      "model": "<model-id>",
      "credential_file": "/srv/labcairn/secrets/<provider-name>.key"
    }
  },
  "claim_extraction": {
    "provider": "<provider-name>",
    "destination": "<destination>",
    "subject_ref": "<project-or-subject-reference>",
    "granted_by": "<owner-name>",
    "granted_at": "<ISO-8601-timestamp>"
  }
}
```

The record's fields are closed. A required field left empty, a field still
saying `TBD by owner`, an unknown field, or an unparseable timestamp authorises
nothing; the service starts and refuses the run with its own reason. The record
carries no credential.

**Exit evidence:** the pinned revision, `uv sync` result, the static directory
listing, the validator output, and the registry file's structure. No file
content that holds a secret is recorded.

---

## 9. Stage 5 — systemd service

**Gate:** G0. **State:** blocked; the unit is installed but not started until
Stage 8's preconditions are met.

`/etc/systemd/system/labcairn.service`:

```ini
[Unit]
Description=LabCairn hosted service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=labcairn
Group=labcairn
WorkingDirectory=/srv/labcairn/current
EnvironmentFile=/etc/labcairn/labcairn.env
Environment=HOME=/srv/labcairn
Environment=PYTHONUNBUFFERED=1
ExecStart=/srv/labcairn/current/.venv/bin/labcairn serve \
  --host 127.0.0.1 --port 8000 \
  --static-dir /srv/labcairn/current/web/dist
Restart=on-failure
RestartSec=5
UMask=0027
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/srv/labcairn/hosted
ReadWritePaths=/srv/labcairn/backups

[Install]
WantedBy=multi-user.target
```

The service refuses a non-loopback bind; that refusal is a start-up failure and
the unit will restart it until the operator reads the journal and corrects the
configuration. The unit is deliberately not given write access to the release
directory or the secrets directory.

```bash
systemctl daemon-reload
systemctl enable labcairn
# start only after Stage 8's preconditions:
systemctl start labcairn
systemctl status labcairn --no-pager
journalctl -u labcairn -n 100 --no-pager
```

**Exit evidence:** the unit file, `systemctl show` for the hardening settings,
and a clean start-up log.

---

## 10. Stage 6 — Reverse proxy and TLS

**Gate:** G2. **State:** blocked.

nginx terminates TLS and forwards every request unchanged, including the
`Origin` header, to `127.0.0.1:8000`. The browser sees one origin for both the
page and the API.

Ubuntu 22.04's nginx is 1.18, where HTTP/2 is enabled on the `listen` line
(`listen 443 ssl http2;`); the newer separate `http2 on;` directive is not
recognized there. A proxy installed from a newer package may use the newer
form; the rest of the block is unchanged.

```nginx
server {
    listen 80;
    server_name <domain>;
    # ACME webroot only if the certificate source is certbot:
    location /.well-known/acme-challenge/ { root /var/www/labcairn-acme; }
    location / { return 301 https://$host$request_uri; }
}

server {
    listen 443 ssl http2;
    server_name <domain>;

    ssl_certificate     <certificate-path>;
    ssl_certificate_key <private-key-path>;
    ssl_protocols TLSv1.2 TLSv1.3;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
    }

    location /events/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
    }
}
```

The event-stream response already carries `X-Accel-Buffering: no`; the
`proxy_buffering off` line is the proxy's half of the same guarantee.

Certificate source, owner's choice:

- **ACME.** `certbot` obtains and renews the certificate; port 80 must remain
  reachable for the challenge. The renewal timer is enabled and its result is
  checked once.
- **Supplied files.** The owner places the certificate chain and key under
  `/etc/ssl/labcairn/` with the key readable by nginx only; renewal is the
  owner's process.

The application reads neither file. Do not copy a certificate or key into the
repository, the hosted root or a record.

```bash
nginx -t
systemctl reload nginx
```

**Exit evidence:** `nginx -T` (not pasted in full if it names a path the owner
wants private), the certificate's subject and dates, and the redirect check.

---

## 11. Stage 7 — Domain and DNS validation

**Gate:** G2. **State:** blocked.

The owner points the name at the public IPv4 address. Validate from outside the
server as well as on it:

```bash
dig +short <domain> A
getent hosts <domain>
curl -sS -D - https://<domain>/health
openssl s_client -connect <domain>:443 -servername <domain> </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
curl -sS -D - http://<domain>/health
```

Expected: the A record names the public IPv4; the HTTPS health route answers;
the certificate names the domain and is inside its validity window; the HTTP
request redirects to HTTPS. A redirect check that follows no redirect is the
honest one; use `-D -` and read the `Location` header rather than `curl -L`.

`LABCAIRN_ALLOWED_ORIGINS` must contain `https://<domain>` exactly. A subdomain
is a different origin and is listed separately if it is used. The application
lower-cases and strips a trailing dot from the domain before comparing, so the
owner's DNS spelling and the configured spelling are normalized by the code,
not by memory.

**Exit evidence:** the resolution output, the certificate's dates, and the
`Location` header.

---

## 12. Stage 8 — First start, accounts, and adoption

**Gate:** G6 for adoption; G4 for the first sign-up. **State:** blocked.

### 12.1 Start without SMTP, to prove the service can start

If the SMTP file is not yet placed, the service starts with a capturing mailer:
it accepts a verification request, keeps the message in memory, and sends
nothing. That is the safe first start. Confirm only the service and the
workbench:

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/
```

Do not attempt sign-up in this state: the code exists only in memory and no
route exposes it.

On first start the service creates and migrates `accounts.db` and
`accounts-workspace/` under the hosted root. This is a write; it is the point
of the stage, not an accident.

### 12.2 Place SMTP and restart before the first sign-up

Follow Stage 3 for the file, Stage 9 for the real-mail validation, then restart:

```bash
systemctl restart labcairn
```

### 12.3 Create the first account and organization

Sign-up creates both an account and an organization, or joins an existing one
by invite code. The first account creates the organization and becomes its
owner. Do it through the domain, not through loopback, so the smoke test and
the account creation are one path:

1. request a verification code for the owner's sign-in address;
2. read the message delivered through the real SMTP path;
3. submit the code with the display name, password and organization name;
4. read the organization id from the response and from `GET /accounts/me`.

The organization id is a generated identifier, not something the owner invents.
Record it (it is not a secret) because adoption and the organization workspace
path use it.

### 12.4 Adopt the pilot workspace, if the owner chose to

Adoption copies **the store only**. It is a copy, verified by every table's row
count and typed-value digest, and installed atomically without overwriting a
different destination. Order matters:

- the organization's store is created on its first tenant request; if the
  workbench has already opened the organization and created an empty store, an
  adoption into it is refused as a conflict.
- therefore adopt before the first workbench visit, or, if an empty store
  exists, obtain the owner's explicit authorization to move it aside (after a
  backup) before adopting.

Transfer a copy of the pilot workspace to the server by the owner's chosen
method. Do not commit it, do not place it in the repository, and do not copy
its contents into the record. Then run, as the service user:

```bash
runuser -u labcairn -- env HOME=/srv/labcairn \
  /srv/labcairn/current/.venv/bin/labcairn hosted adopt \
  --organization <organization-id> \
  --workspace <path-to-pilot-workspace-copy> \
  --hosted-root /srv/labcairn/hosted
```

Check the printed `adopted` flag, the per-table counts, and the digest. A
second identical run reports the adoption without writing; a different
destination is refused with `hosted_store_conflict` and is not overwritten.

If the pilot workspace also carries files outside `labcairn.db` that the
organization needs, the owner decides what is copied into
`/srv/labcairn/hosted/<organization-id>/workspace/`. Adoption does not copy
them; the store and the file tree are separate surfaces.

### 12.5 If the pilot is not adopted

Skip 12.4. The organization's store starts empty on first use and is migrated
to head automatically. This is a valid deployment; it simply does not carry the
pilot's history.

**Exit evidence:** the health output, the sign-up's organization id, the
adoption report, and the hosted root's directory listing. No pilot content and
no secret is recorded.

---

## 13. Stage 9 — SMTP validation

**Gate:** G4. **State:** blocked.

The settings file from Stage 3 is in place and `LABCAIRN_SMTP_CONFIG` names it.
Restart the service, then request one verification code for an address the
owner controls:

```bash
curl -sS -X POST https://<domain>/accounts/verifications \
  -H 'Content-Type: application/json' \
  -d '{"destination":"<owner-controlled-address>","purpose":"signup"}'
```

Read the message at that address. Confirm the sender, the subject, the code's
arrival and the TLS connection the mail module made. The module never logs a
field of the settings file; a failure names the config path and the transport
error without the credential.

**What "stop the capturing mailer" means.** There is no switch to turn off: a
service started without a readable settings file constructs the capturing
mailer, and a service started with one constructs the SMTP mailer. Restarting
with `LABCAIRN_SMTP_CONFIG` pointing at a valid file is the whole transition.
The first start in 12.1 deliberately ran without it; this stage is the
transition, and no mail left the machine before it.

**Exit evidence:** the delivery timestamp, the sender and subject, and the
code's arrival. The code itself is not written into the record; it expires and
is consumed by the sign-up.

---

## 14. Stage 10 — Model provider validation

**Gate:** G5, including explicit spend authorization. **State:** blocked.

Place `<hosted_root>/models.json` per 8.3 and the key file per Stage 3. The
registry is read per request in hosted mode, but restart the service after the
file is in place so the start-up log and the first read are one observation.

Non-spending checks first. `GET /models` is read through the signed-in
workbench or an authenticated API request; do not copy a session token into a
shell command or into the record.

```bash
journalctl -u labcairn -n 200 --no-pager
```

`GET /models` renders the registry's public fields only: id, display name,
protocol, model id, availability and note. It does not read or render a
credential. A malformed registry answers an empty list; that is a failure of
this stage, not a shortage of models.

One live request, only with G5 open and only through the configured path:

- the workbench's real-model mode, or
- the service's own model-backed request, which is the path the deployment will
  actually use.

`scripts/provider_smoke.py` exists and spends money, but it takes its key from
its own environment variables and is aimed at the provider, not at this
service. Prefer the service path; if the owner chooses the script, its key is
passed from a file, never typed on the command line, and the script's output
carries a fingerprint rather than the key.

If claim extraction is authorised, place `providers.json` per 8.4 and confirm
that the extraction route either runs under the filled record or refuses with
`claim_extraction_no_provider` when the record is absent. An absent record is
the ordinary unauthorised state, not a deployment failure.

**Exit evidence:** the registry listing, one successful call's fingerprint and
usage fields (no prompt text, no key), and the date of the spend authorization.

---

## 15. Stage 11 — Smoke test and acceptance

**Gate:** G7. **State:** blocked.

Run the checklist's health and first-sign-in checks through the public origin:

```bash
curl -sS -D - https://<domain>/health
curl -sS -D - https://<domain>/
```

Then, in a browser:

1. the workbench loads from `https://<domain>/` with no mixed-content warning;
2. the owner signs in with the first account;
3. the organization's home renders, and the current-task selection works;
4. the event stream stays connected and advances (the proxy's buffering and
   timeouts are the thing under test);
5. the model list, if wired, shows the registry's models and the real mode is
   offered only where an authorisation record exists.

Tenant isolation is an acceptance property, not a first-smoke property. If the
owner supplies a second sign-in address and approves the invite, invite the
second account, accept it, and confirm neither account can read the other's
projects or conversations. Without the second address this row is recorded as
not exercised, not as passed.

The service's own refusal paths are exercised by the suite, not by breaking the
deployment: do not test the address refusal by changing the bind on the live
unit.

**Exit evidence:** the public health headers, a browser screenshot or note, the
sign-in result, the event-stream observation, and the tenant-isolation result
(exercised or explicitly not exercised). The record carries no session token
and no password.

---

## 16. Stage 12 — Backups and restore drill

**Gate:** G3 for the destination. **State:** blocked.

The checklist sets daily backups and a 30-day retention. The store is SQLite;
the safe copy is SQLite's own backup operation, not a file copy of a live WAL
database.

Backup destination is outside the hosted root and, if the owner chooses, off
the host. A daily systemd timer runs a script that, for each database:

```bash
install -d -m 0700 "<destination>/<date>"
sqlite3 <database> ".backup '<destination>/<date>/<name>.db'"
```

and then copies the organization workspace trees with `rsync -a`. Exclude the
secrets directory from the tenant-data backup; the owner decides whether the
SMTP and provider settings get a separate protected backup.

Rules:

- every database under the hosted root is covered: `accounts.db` and each
  `<organization_id>.db`;
- the workspace directories are covered, because the store's relative paths
  are only meaningful beside the files they name;
- the backup is pruned after 30 days, and the pruning is recorded;
- the timer's last result is checked once; a timer that never fired is not a
  backup;
- the backup record contains paths, sizes and checksums, never file contents.

Restore drill, in a maintenance window and with the owner's authorization:

1. stop the service;
2. copy the current hosted root aside as a second safety point;
3. restore one dated backup into `/srv/labcairn/restore-drill`;
4. run `sqlite3 ... "PRAGMA integrity_check;"` on each restored database and
   compare table counts with the backup record;
5. start a second, temporary instance on loopback port 8010 with
   `LABCAIRN_HOSTED_ROOT` pointed at the drill root and the same domain and
   origins, then check `GET /health` and one sign-in read:

   ```bash
   set -a; . /etc/labcairn/labcairn.env; set +a
   LABCAIRN_HOSTED_ROOT=/srv/labcairn/restore-drill \
     /srv/labcairn/current/.venv/bin/labcairn serve --host 127.0.0.1 --port 8010
   ```

   The drill instance writes only under the drill root and opens no public
   port; the real service keeps running on 8000. Do not send mail from it.
6. stop the temporary instance, discard the drill root, and restart the real
   service;
7. record the measured restore time and what the drill did not cover.

A second service on the same origin is acceptable only on loopback and only for
the duration of the drill; the public proxy continues to point at port 8000.

**Exit evidence:** the timer's last-run result, one backup's manifest, the
integrity output, the drill's measured restore time, and the owner's
authorization timestamp.

---

## 17. Stage 13 — Rollback

**Gate:** G0; a rollback during an incident needs the owner's decision, not the
session's initiative. **State:** blocked; no previous release exists on a first
install.

Rollback has two layers, and they are not interchangeable.

**Release rollback, when no database migration has run.** Repoint the symlink
and restart; the previous code runs against the same data:

```bash
ln -sfn /srv/labcairn/releases/<previous-release> /srv/labcairn/current
systemctl restart labcairn
curl -sS http://127.0.0.1:8000/health
```

**Data rollback, after a migration or an adoption.** Start-up migrates every
opened store to head, and no downgrade is implemented. Restoring the old code
is not enough; the store must be restored from the backup taken immediately
before the change:

```bash
systemctl stop labcairn
# restore the pre-change accounts.db and organization stores from the backup
chown labcairn:labcairn <restored-paths>
systemctl start labcairn
curl -sS http://127.0.0.1:8000/health
```

Required safety points at each future change:

- before the first adoption, a backup of the hosted root (it is still empty at
  that point, but the backup proves it);
- before every release upgrade, a backup of every database;
- before every adoption into an organization that already has a store, a
  backup of that organization's store and workspace.

What rollback preserves is the data in the backup. What it loses is everything
written after that backup. The record states which backup was used, and the
window between the backup and the failure is measured rather than glossed over.

**Exit evidence:** the symlink targets before and after, the backup used, the
health result, and the data window that was lost.

---

## 18. Evidence rules and what no step may do

- **No secret in an argument, an environment dump, a screenshot or the record.**
  Commands name paths; files hold values.
- **No credential in the repository, the hosted root, a backup of tenant data,
  or a systemd unit.** The two credential surfaces are the files named by
  `LABCAIRN_SMTP_CONFIG` and by the provider entry's `credential_file`.
- **No server command runs before G0.** A command in this document is a plan,
  not an authorization.
- **No public port for the application.** Only 80 and 443 are public, and only
  the proxy listens on them.
- **No change to the pilot workspace in place.** Adoption reads a snapshot and
  writes the organization's store; the source workspace is not modified.
- **No "green" claim from a command whose status was not read.** The shell's
  status is read separately from any pipeline, as the repository's rule
  requires.
- **No measurement carried forward.** Versions, addresses, counts and sizes in
  this plan are read at execution time; the ones in this document are the
  readings that shaped the plan, not values to trust later.

---

## 19. What remains owner-supplied, stated exactly

As of 2026-12-15, none of the following has been supplied. The deployment is
blocked at G0.

1. The public IPv4 address of the ECS instance.
2. The public DNS name and control of its A record.
3. The SSH user, port and key path (or another key-based method), and the
   maintenance window.
4. Explicit authorization to connect to and modify the server.
5. The TLS certificate source (ACME or supplied files), renewal mode, and the
   minimum TLS version and HSTS decisions.
6. `LABCAIRN_HOSTED_ROOT`.
7. `LABCAIRN_DOMAIN`.
8. `LABCAIRN_ALLOWED_ORIGINS`.
9. `LABCAIRN_SKILL_OPERATORS`.
10. The first account's sign-in address, display name and organization name;
    optionally a second sign-in address and invite approval for the isolation
    acceptance.
11. SMTP host, port, From address, username, password and TLS mode, and the
    server path named by `LABCAIRN_SMTP_CONFIG`.
12. The model registry values and the provider credential's server path; the
    claim-extraction authorisation record if that feature is authorised; and
    explicit authorization for one live request.
13. The backup destination, the 30-day retention confirmation, and any off-site
    or encryption decision.
14. Whether to adopt the pilot workspace, its transfer method, and what
    non-database workspace files belong in the organization workspace.
15. The release revision and install method, and the web build path (server
    build or uploaded artifact).
16. Approval of the security-group and host-firewall changes, and the reboot
    window for the pending updates.

No step in this plan substitutes for any of them.

---

## 20. What this plan does not claim

- No server has been contacted; every server value is a placeholder.
- No certificate, DNS record, firewall rule or account has been created.
- The baseline facts come from the welcome screen of 2026-12-15; they are a
  reading, not a standing state. Memory use, disk use and pending updates are
  re-measured before the plan is executed.
- The command set is prepared against the code at this revision. A different
  revision may read different variables or refuse a different value; the plan
  is re-read against the deployed revision before use.
- The checklist's TLS wording was corrected by the code reading in §1.1; the
  owner still supplies the certificate source, but as a proxy decision.
- No application acceptance is claimed by this plan. The checklist's steps
  become acceptance evidence only when they are run and their outputs are
  recorded.
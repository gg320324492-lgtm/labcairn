# Hosted deployment stages 0–6 on the shared ECS

**Date:** 2026-12-16.
**Type:** a dated acceptance record. Every server reading and command result
below was measured on 2026-12-16 against the instance named `MNBS`.
**Tree:** branch `claude/hungry-rhodes-78260a`, worktree over `00c416b9`.
**Release:** `e985a8d7b85f055f0e922aebc06a908728e0031f` on `origin/main`, with
the `web-dist` artifact from the successful `web` workflow run `49715060318`.
**Status:** executed on a shared production ECS with owner authorization;
stages requiring later owner gates remain open.

## 1. Target and isolation

The owner supplied the Alibaba Cloud ECS `MNBS`:

| Field | Reading at execution |
|---|---|
| Instance id | `1cf43d057a2340a49017cd8a1308439f` |
| Public IPv4 | `60.205.93.8` |
| Private IPv4 | `172.24.55.18` |
| Image | Ubuntu 22.04.5 LTS, kernel `5.15.0-142-generic` |
| Size | 2 vCPU, 3.4 GiB memory, 4.0 GiB swap, 40 GiB root volume |
| Disk use | 35% at Stage 0, 34.5% at the later reading |
| Domain | `labcairn.mnb-lab.cn`, after `labcairn.openoutland.com` was set aside because `openoutland.com` is still in the filing process |

The server already hosts other production sites and services. The deployment
therefore added files and never edited an existing site's configuration:

- `/etc/nginx/conf.d/labcairn.conf` was added;
- `/etc/systemd/system/labcairn.service` was added;
- `/etc/labcairn/labcairn.env` was added;
- `/srv/labcairn/` was added;
- `/etc/letsencrypt/live/labcairn.mnb-lab.cn/` was added by certbot.

`agent.mnb-lab.cn`, `mnb-lab.cn`, `www.mnb-lab.cn`, `openoutland.com`,
`www.openoutland.com`, `releases.mnb-lab.cn`, nginx, frps, Docker, MySQL,
PM2 and the other project trees were left in place. After each nginx reload
their loopback HTTP answers were measured again: `agent.mnb-lab.cn` 200 and
the other named hosts 301, as before the change.

The existing service used `127.0.0.1:8000`; LabCairn was bound to
`127.0.0.1:8100`, which `ss -lntp` showed free. No application port was
published through the security group or the host firewall. UFW was inactive
and the iptables input policy was ACCEPT; no rule was changed.

## 2. Commands and exit statuses

SSH used the operator's existing `~/.ssh/id_ed25519`, which the server's root
account accepts. No password was sent on a command line and no key material
was read into the repository.

The Stage 0 read-only inspection covered identity, resources, listeners,
services, nginx, ACME certificates, users, sshd, firewall, tools, pending
updates, timers and the highest-memory processes. `ss -lntp` showed nginx on
80/443, sshd on 22 and 2222, frps on 7000/19000, PM2 on 3000, MySQL on
3306/33060, and port 8000 held by sshd. Port 8100 was free.

Stage 1 installation and Stage 2 directories:

```
DEBIAN_FRONTEND=noninteractive apt-get update -qq                    # exit 0
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends sqlite3   # exit 0
adduser --system --group --home /srv/labcairn --shell /usr/sbin/nologin labcairn    # exit 0
python3 -m pip install "uv>=0.11.21,<0.12"                          # exit 0
runuser -u labcairn -- env HOME=/srv/labcairn \
  UV_PYTHON_INSTALL_DIR=/srv/labcairn/python uv python install 3.12  # exit 0
```

`uv` initially read an inaccessible `/root/uv.toml` when run through
`runuser`; running the same command from `/srv/labcairn` with
`HOME=/srv/labcairn` and `UV_PYTHON_INSTALL_DIR=/srv/labcairn/python`
installed CPython 3.12.13 successfully. The first service start then failed
with systemd status `226/NAMESPACE` because `/srv/labcairn/hosted` and
`/srv/labcairn/backups` did not yet exist for `ReadWritePaths=`; creating
them and restarting brought the service up. No package upgrade or reboot was
performed: both need the owner's G1 window.

Release installation:

```
git archive --format=tar.gz ... e985a8d7...                          # exit 0
gh run download 49715060318 -n web-dist -D <local deploy dir>        # exit 0
scp <release.tar.gz> <webdist.tar.gz> root@60.205.93.8:/tmp/         # exit 0
runuser -u labcairn -- tar -xzf ... -C /srv/labcairn/releases/e985a8d7  # exit 0
runuser -u labcairn -- env HOME=/srv/labcairn \
  UV_PYTHON_INSTALL_DIR=/srv/labcairn/python uv sync --frozen --no-dev \
  --python 3.12 --project /srv/labcairn/releases/e985a8d7            # exit 0
```

`uv sync` prepared and installed 156 packages. The console script is
`/srv/labcairn/releases/e985a8d7/.venv/bin/labcairn`, and
`/srv/labcairn/current` is a symlink to that release.

The service unit runs the console script as `labcairn` with
`--host 127.0.0.1 --port 8100 --static-dir .../web/dist`, `UMask=0027`,
`NoNewPrivileges=true`, `PrivateTmp=true`, `ProtectSystem=strict` and
`ProtectHome=true`. It is enabled. The service's own validator printed
`hosted=True`, `domain=labcairn.mnb-lab.cn`, `tls_mode=proxy`,
`hosted_root=/srv/labcairn/hosted`, and the single allowed origin
`https://labcairn.mnb-lab.cn`.

TLS and reverse proxy:

```
certbot certonly --webroot -w /var/www/labcairn-acme \
  -d labcairn.mnb-lab.cn --cert-name labcairn.mnb-lab.cn \
  --non-interactive --agree-tos                                     # exit 0
nginx -t                                                            # exit 0
systemctl reload nginx                                              # exit 0
certbot renew --dry-run --cert-name labcairn.mnb-lab.cn \
  --non-interactive                                                 # exit 0
```

The certificate expires 2027-03-16. The dry run printed
`Congratulations, all simulated renewals succeeded` for this certificate.
The HTTPS block uses TLS 1.2/1.3, HSTS, `proxy_set_header Origin
$http_origin`, and a separate `/events/stream` location with buffering and
cache off. The port-80 block serves the ACME webroot and returns 301 to
HTTPS.

## 3. SMTP and the first account

The owner first supplied Alibaba enterprise mail credentials. From the ECS,
`smtp.qiye.aliyun.com:465` and `:587` were reachable and advertised AUTH,
but authentication returned `526 Authentication failure[0]` before and after
the owner disabled the third-party-client access policy, including a retry
more than seven minutes later. No usable Alibaba SMTP credential was
established.

The owner then supplied a QQ mailbox authorization code and confirmed the
address the owner's QQ mailbox address. `/srv/labcairn/secrets/smtp.json` was written
with `smtp.qq.com`, port 465, that address as both `from_address` and
`username`, and `use_tls=true`. Its mode is `0640 root:labcairn`. The
password is never recorded here or in the repository. SMTP login and a test
message both succeeded:

```
SMTP_LOGIN_OK
SMTP_SEND_OK
```

The service was restarted. `systemctl is-active labcairn` and
`systemctl is-active nginx` both returned `active`;
`GET http://127.0.0.1:8100/health` returned
`{"status":"ok",...}`; `GET https://labcairn.mnb-lab.cn/` returned 200.

The deployment session token was used to request a signup verification code.
The owner read the six-digit code from the delivered message and supplied it.
`POST /accounts/signup` answered 201 with:

| Field | Value |
|---|---|
| Account id | `acct_226cbb223a3df76543cd40f2` |
| Display name | The owner's display name |
| Organization id | `org_33b81fc37be7034a0d3478b3` |
| Organization name | The owner's organization name |
| Role | `owner` |

The signup response returned a bearer token to the API caller. That token was
displayed once in the transcript by mistake. It was revoked directly in
`account_sessions` by its SHA-256 hash, and a subsequent
`GET /accounts/me` with it returned 401. A second `accounts/verifications`
request after the account existed produced the product's expected
`account_already_exists` message.

A fresh sign-in with the owner's password was then checked without printing
any token: `POST /accounts/signin` returned 200 and issued a token;
`GET /accounts/me` with `X-Labcairn-Session` returned 200 with the same
account and organization above; `POST /accounts/signout` returned 200; and
the same token then returned 401. The stored state after these checks was
one account, one organization, seven session rows and two revoked sessions.
The owner's password is not recorded in this document.

## 4. Updates, backups and owner smoke

After the record above was first committed, the owner chose to apply the
pending system upgrades immediately. `DEBIAN_FRONTEND=noninteractive apt-get
upgrade -y` upgraded 60 packages and kept `cloud-init` and `fwupd` back, then
the host rebooted. A new reading of `apt list --upgradable` showed only those
two kept-back packages. During the first minute after boot nginx was still
activating; on the next reading it was active and the co-located sites had
their pre-reboot answers again. The final service reading was `active` for
nginx, labcairn, frps, docker, mysql, ssh and pm2-admin. LabCairn's loopback
health was ok, its HTTPS root returned 200, `agent.mnb-lab.cn` returned 200,
and `mnb-lab.cn`, `www.mnb-lab.cn`, `openoutland.com`, `www.openoutland.com`
and `releases.mnb-lab.cn` returned 301 as before.

The owner chose local daily backups with 30 days of retention. A daily
`systemd` timer now runs `/usr/local/sbin/labcairn-backup`, which uses SQLite's
`.backup` for `accounts.db` and each organization database, `rsync` for the
workspace trees, and deletes dated directories older than 30 days. An
immediate run produced `/srv/labcairn/backups/daily/2026-12-16/accounts.db`;
`PRAGMA integrity_check` answered `ok`. A restore drill has not been run.

The owner used the product's forgot-password flow through
`https://labcairn.mnb-lab.cn`, set a new password, signed in successfully,
and instructed that the branch be pushed and a pull request opened. This is
the G7 acceptance. The new password was set by the owner and is not recorded
here.

## 5. What remains unverified

| Gate | State |
|---|---|
| G0 | Owner authorized SSH execution and supplied the instance identity. |
| G1 | Upgrades and reboot completed; two apt-kept-back packages remain. |
| G2 | DNS, certificate, HTTPS and TLS settings are live. HSTS and TLS 1.2/1.3 were applied as proposed defaults, not as a separately stated owner decision. |
| G3 | Local daily backups are configured and one backup passed an integrity check; no restore drill has been run. |
| G4 | SMTP is working. Skill operators were left unset, so Skill creation is closed. |
| G5 | No model registry, provider credential, claim-extraction authorization or live spend authorization was supplied. |
| G6 | Pilot workspace adoption was not authorized; no tenant data was copied. |
| G7 | Owner signed in through the domain and accepted the smoke result. |

The account password and bearer tokens are not written here. Credentials
remain outside the repository, named by path only.

## 6. Follow-up, 2026-12-16: G3 local backup restored and drilled

A dated follow-up is recorded in
`docs/acceptance/hosted-backup-restore-drill-2026-12-16.md`. On 2026-12-16
the server backup script was corrected (flat workspace copies, hosted policy
included, private ownership and modes, same-day replacement) and a fresh
backup was written at 23:21 local time. A restore drill into a separate
temporary path verified both SQLite databases with `PRAGMA integrity_check`
`ok`, zero table-count differences against read-only live snapshots, matching
dump digests, and matching workspace and policy digests; the live store was
not modified. The G3 row above remains the reading at the time it was taken:
the local backup and restore drill are now complete, while an offsite/OSS
copy remains unconfigured and blocked on an owner-supplied target and
credential.

## 7. Follow-up, 2026-12-17: same-host backup decision recorded

On 2026-12-17 the owner clarified that the proposed backup location is the
same current lightweight/ECS server, accepted same-host redundancy for the
initial small trial, and asked that the risk be recorded explicitly. The
decision, what it protects and does not protect against, and the conditions
under which a true offsite target becomes mandatory are recorded in
`docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md`. It is not
an offsite backup; the offsite item stays deferred.

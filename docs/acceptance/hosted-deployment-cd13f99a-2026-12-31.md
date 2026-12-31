# Hosted deployment of `cd13f99a`

**Date:** 2026-12-31 (observations 18:23–18:26 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `cd13f99a` (#410, the handoff and roadmap through PR #409,
carrying the Card Z import-preview fix) to the hosted service and its
read-only verification.
**Base:** `origin/main` `cd13f99abf51f1e71b9d191511060c8bfaf2773e`
(`Bring the handoff and roadmap through PR #409 (#410)`), on branch
`docs/hosted-redeploy-cd13f99a-2026-12-31`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`cd13f99a` is the live release.** The service is `active`, HTTPS
`/health` answers `200` with `status: ok` and `host`, `port`, `origins`
and `task_id` withheld (empty values), unauthenticated `GET /session`
answers `401` with `reason: session_missing` and no token or path,
`GET /favicon.ico` answers `204`, the startup log names
`/srv/labcairn/releases/cd13f99a/web/dist`, a controlled restart shut down
and started without a traceback, the previous `03da0c1d`, `51d28ad1` and
`04de74ea` releases remain on disk for rollback, the deployed `web/dist`
is byte-for-byte the local build of `cd13f99a`, and an existing owner
account signed in through the page still gets `GET /session` `200` and
loads the home workbench.

## 2. Read-only pre-check before deployment

The hosted server was reached over SSH with the operator's existing key
(`BatchMode=yes`). Before the switch:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/03da0c1d` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `/srv/labcairn/releases/cd13f99a` | absent |
| Rollback releases `03da0c1d`, `51d28ad1`, `04de74ea` | present |
| Free disk on the server | `20G` (`48%` used on `/`) |
| Local Node / pnpm | `v24.16.0` / `9.15.9` |

The source archive and dist archive were built locally because the server
has no local pnpm for this web build.

## 3. Build, upload and release preparation

The web workbench was built locally at `cd13f99a`:

```
cd web && pnpm build
```

It completed with exit `0`, produced `dist/index.html`, four assets and
`THIRD-PARTY-NOTICES`, and reported
`third-party-notices: THIRD-PARTY-NOTICES is in order`. The source archive
and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive cd13f99a` tarball | 10,999,839 | `8f60abd49361ba22b403bf4cd96dc5e26befaa9e0c78814711ea126e6c7d3b04` |
| `web/dist` tarball | 178,251 | `3f89da8e79cab05c239b860a2ee92e9a3a7e05ed0ef3e47bf2c1a51e5c2142ba` |

Both were uploaded to `/tmp/` on the server and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/cd13f99a` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `03da0c1d` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/03da0c1d` to
`releases/cd13f99a` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/cd13f99a/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/cd13f99a/.venv/bin/python3`, and the deployed
`web/src/views/ImportView.tsx` sha256
`4cbc976ca830194c2b4d516e9bf6739eb35fe5ab4ff3d58a6b4e09508ec1199b`
matched the local `cd13f99a` file (the Card Z import-preview fix). The
freshly built `web/dist` was extracted into the new release and ownership
was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `cd13f99a`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `99d10696ac6c4dbacf92e87e5b620abe2114a8ff194ab46ac711b6f880c2ad06` |
| `assets/index-BVSeKATO.css` | 128,308 | `8215957d0a541f198b2858f65433a802f8265ddb96776eb58868d67b01a57475` |
| `assets/index-DujV208p.js` | 323,216 | `18d45855a4520310f37ddd46e8c45b265c4f67f991e22f378593f7ea13881835` |
| `assets/Workbench-BQ1jboql.js` | 180,575 | `b797a4275d7a65b4ad1b2e4944957a252c6b1a331d2431f424ca2f55a59f17dc` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `03da0c1d` dist had different entry asset names
(`index-BwEImrCa.js`, `Workbench-BZKAms7S.js`), so the live workbench is
serving the new bundle, not the old one.

## 4. Switch and service readings

The old `03da0c1d` service was stopped at
`2026-12-31T18:24:52+08:00` and reported `inactive`;
`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`, and the service was started at `2026-12-31T18:24:52+08:00`.
The previous releases `/srv/labcairn/releases/03da0c1d`,
`/srv/labcairn/releases/51d28ad1` and
`/srv/labcairn/releases/04de74ea` remain on disk as rollback targets. No
deployment edit was made under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets`; the `secrets` directory mtime remained
2026-12-17, and the `hosted` directory mtime change at 18:25:31 is the
service's own runtime session-state write on startup and the read-only
signed-in check.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/cd13f99a` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /health` (local and server) | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| HTTPS `GET /favicon.ico` | HTTP `204` |
| First startup log after switch | `2026-12-31T18:24:54+08:00`, workbench `/srv/labcairn/releases/cd13f99a/web/dist`, mode hosted, tls proxy |
| Controlled second restart | `2026-12-31T18:25:02+08:00` stop and start; startup log at `18:25:04`, workbench `/srv/labcairn/releases/cd13f99a/web/dist` |
| Journal since `2026-12-31 18:25:02` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Rollback releases `03da0c1d`, `51d28ad1`, `04de74ea` | present |
| Server disk after deployment | `19G` used / `19G` available (`50%`) on `/` |

The `/health` response keeps the model's four fields and withholds their
values in hosted mode: `host` is the empty string, `port` is `0`,
`origins` is the empty list, and `task_id` is the empty string. The
uploaded tarballs were removed from `/tmp/` after extraction.

## 5. Signed-in read-only browser check

The hosted site was opened with headless Edge over CDP, a fresh browser
profile, `--no-proxy-server`, and a `1440 x 900` viewport set by CDP
`Emulation.setDeviceMetricsOverride`. Sign-in went through the page's own
form using the existing owner account credential file outside the
repository; the credential was not printed, stored or quoted here.

| Reading | Value |
|---|---|
| Signed-out sign-in form | present (account and password inputs; 5 buttons) |
| Signed-out `GET /accounts/me` | `401` |
| Signed-out `GET /session` | `401` |
| `GET /favicon.ico` | `204` |
| `POST /accounts/signin` | `200` (the only non-GET request) |
| Signed-in `GET /session` via same-origin page fetch | `200`, keys `path,token` (values not recorded) |
| Signed-in `GET /accounts/me` | `200` |
| Workbench present | `true` |
| Home project cards | `11` |
| Workspaces / filters | `1` / `1` |
| Sample-data banner | `false` |
| Document `scrollWidth` / `clientWidth` | `1440` / `1440` |
| Document `scrollHeight` / `clientHeight` | `900` / `900` |
| Uncaught JavaScript exceptions | `0` |

The browser walk recorded 32 requests with methods `GET` and `POST` and
statuses `200`, `204` and `401`. The only non-GET request was
`POST /accounts/signin` (`200`); the only `4xx` or `5xx` responses were
the signed-out `GET /accounts/me` `401` and `GET /session` `401`. All
other requests answered `200` except `GET /favicon.ico` `204`. The
browser requested the new bundle assets `index-DujV208p.js` and
`Workbench-BQ1jboql.js`. No upload, import, card click, task select,
verdict, suggestion run, apply, approval or sign-out was sent.

## 6. What is not verified

- No rollback was exercised; `releases/03da0c1d`, `releases/51d28ad1` and
  `releases/04de74ea` remain on disk as the rollback targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk was not re-walked on `cd13f99a`;
  the signed-in check covered the home workbench and `/session`.
- No load, concurrency or long-running soak was run; the controlled restart
  was a single clean stop/start reading.
- No packaged Electron shell, native dialog or installer was exercised.
- No real material, provider model call, suggestion, approval or spend was
  exercised.

## 7. Repository checks

The deployment record is the only file added by this branch.
`docs/ci/external-paths.json` was not changed because no new external path
was named. The branch was verified with `scripts/check_external_paths.py`
(`every check passed`), targeted documentation tests, `scripts/preflight.py`
(10 steps OK), the witness ledger from `cd13f99a` to the branch commit
(`LOST -- none`), and `git diff --check`.

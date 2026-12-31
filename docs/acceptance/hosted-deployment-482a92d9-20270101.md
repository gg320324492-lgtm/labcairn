# Hosted deployment of `482a92d9`

**Date:** 2027-01-01 (observations 07:11–07:15 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `482a92d9` (#419, the Card AL stale entered-round fix, carrying
Cards AE, AF, AG, AH, AJ and AK) to the hosted service and its read-only
verification.
**Base:** `origin/main` `482a92d95faacddf654147cf8114048a5e94628b`
(`Fix Card AL stale entered round scoping (#419)`), on branch
`docs/hosted-redeploy-482a92d9-20270101`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`482a92d9` is the live release.** The service is `active`, HTTPS `/health`
answers `200` with `status: ok` and `host`, `port`, `origins` and `task_id`
withheld (empty values), unauthenticated `GET /session` answers `401` with
`reason: session_missing` and no token or path, `GET /favicon.ico` answers
`204`, the startup log names `/srv/labcairn/releases/482a92d9/web/dist`, a
controlled restart shut down and started without a traceback, the previous
`03da0c1d`, `51d28ad1` and `04de74ea` releases remain on disk for rollback,
the deployed `web/dist` is byte-for-byte the local build of `482a92d9`, and
an existing owner account signed in through the page still gets `GET /session`
`200` and loads the home workbench.

## 2. Read-only pre-check before deployment

The hosted server was reached over SSH with the operator's existing key
(`BatchMode=yes`). Before the switch:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/cd13f99a` |
| `systemctl is-active labcairn.service` | `active` |
| `/srv/labcairn/releases/482a92d9` | absent |
| Rollback releases `03da0c1d`, `51d28ad1`, `04de74ea` | present |
| Free disk on the server | `19G` (`50%` used on `/`) |
| `/srv/labcairn/secrets` mtime | `2026-12-17 14:15:00 +0800` |
| Local Node / pnpm | `v24.16.0` / `9.15.9` |

The source archive and dist archive were built locally because the server
has no local pnpm for this web build.

## 3. Build, upload and release preparation

The web workbench was built locally at `482a92d9`:

```
cd web && pnpm install --frozen-lockfile --offline && pnpm build
```

It completed with exit `0`, produced `dist/index.html`, four assets and
`THIRD-PARTY-NOTICES`, and reported
`third-party-notices: THIRD-PARTY-NOTICES is in order`. The source archive
and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 482a92d9` tarball | 11,048,094 | `3769cc972d89fff0b5f4e29474e2ceda579501855f30ea67f10f2611bbd7da90` |
| `web/dist` tarball | 184,428 | `d8456aa9a0c757d633a35ae05b2082d8724cc60b324ef621c9198132b257ecee` |

Both were uploaded to `/tmp/` on the server and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/482a92d9` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `cd13f99a` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/cd13f99a` to
`releases/482a92d9` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/482a92d9/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/482a92d9/.venv/bin/python3`, and the deployed files
matched the local `482a92d9` files (the Card AL `task_id` binding and the
Card AE import preview):

| Deployed file | sha256 (matches local `482a92d9`) |
|---|---|
| `web/src/views/ImportView.tsx` | `a67fd9bdce4ce7f94d9db13fdf709f186885d5a214783a72a129532de4a3678b` |
| `web/src/app/useReviewRound.ts` | `574d744040e48735a823524a3afaf3321fb43c6a2246bacc957b9a540049ab25` |
| `src/labcairn/application/trajectory.py` | `cf681a39a37f71df33675627c0a5efa3c8aac8fe2643219cf263afa9c923a22a` |

The freshly built `web/dist` was extracted into the new release and
ownership was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `482a92d9`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `261a866b4f2bddb9330d273fcab78d86a0d5c91dd5cdc3a02c24d0ca6ae7c1ff` |
| `assets/index-C5W7JL9g.css` | 138,656 | `ffff5b0444b32872d3d458b7a392039c3d19a344e0ae9036f59364ca397a648d` |
| `assets/index-CFRupqQG.js` | 333,271 | `317e62784a4a25835631aa9d05d3ad94d3a439b3624abee1a953381ac5f42854` |
| `assets/Workbench-CzxEcCa-.js` | 188,559 | `c2da52adcb691230ad06d8b10cb845b04fc3af53e0b71ef30ef966be2b1eac1c` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `cd13f99a` dist had different entry asset names
(`index-DujV208p.js`, `Workbench-BQ1jboql.js`, `index-BVSeKATO.css`), so the
live workbench is serving the new bundle, not the old one.

## 4. Switch and service readings

The old `cd13f99a` service was stopped at
`2027-01-01T07:11:42+08:00` and reported `inactive`;
`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`, and the service was started at `2027-01-01T07:11:42+08:00`.
A probe about two seconds after start landed before the service finished
starting (`127.0.0.1:8100` connection refused); once startup finished the
health readings below answered normally. The first startup log at
`2027-01-01T07:11:44+08:00` names the new workbench
`/srv/labcairn/releases/482a92d9/web/dist`.

The previous releases `/srv/labcairn/releases/03da0c1d`,
`/srv/labcairn/releases/51d28ad1` and
`/srv/labcairn/releases/04de74ea` remain on disk as rollback targets. No
deployment edit was made under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets`; the `secrets` directory mtime remained
2026-12-17 14:15:00, and the `hosted` directory mtime change at 07:11:58 is
the service's own runtime session-state write on startup and the read-only
signed-in check.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/482a92d9` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| HTTPS `GET /favicon.ico` | HTTP `204` |
| Controlled second restart | `2027-01-01T07:11:57+08:00` stop and start; startup log at `07:11:59`, workbench `/srv/labcairn/releases/482a92d9/web/dist` |
| Journal since `2027-01-01 07:11:57` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Rollback releases `03da0c1d`, `51d28ad1`, `04de74ea` | present |
| Server disk after deployment | `19G` used / `19G` available (`51%`) on `/` |

The `/health` response keeps the model's four fields and withholds their
values in hosted mode: `host` is the empty string, `port` is `0`,
`origins` is the empty list, and `task_id` is the empty string. The
uploaded tarballs and temporary probe files were removed from `/tmp/` after
extraction.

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

The browser walk recorded 33 requests with methods `GET` and `POST` and
statuses `200`, `204` and `401`. The only non-GET request was
`POST /accounts/signin` (`200`); the only `4xx` or `5xx` responses were
the signed-out `GET /accounts/me` `401` and `GET /session` `401`. All
other requests answered `200` except `GET /favicon.ico` `204`. The
browser requested the new bundle assets `index-CFRupqQG.js`,
`Workbench-CzxEcCa-.js` and `index-C5W7JL9g.css`. No upload, import, card
click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 6. What is not verified

- No rollback was exercised; `releases/03da0c1d`, `releases/51d28ad1` and
  `releases/04de74ea` remain on disk as the rollback targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk was not re-walked on `482a92d9`;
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
(10 steps OK), the witness ledger from `482a92d9` to the branch commit
(`LOST -- none`), and `git diff --check`.

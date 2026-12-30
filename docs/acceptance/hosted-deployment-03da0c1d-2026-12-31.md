# Hosted deployment of `03da0c1d`

**Date:** 2026-12-31 (observations 05:58–06:01 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `03da0c1d` (#402, Card T: apply refresh, remembered sign-in,
stage rail and narrow desk) to the hosted ECS `MNBS`
(`https://labcairn.mnb-lab.cn`) and its read-only verification.
**Base:** `origin/main` `03da0c1d2393bede8d9ec17ddbbc0e3972e13ee6`
(`Fix Card T apply refresh, remembered sign-in, stage rail and narrow desk (#402)`),
on branch `docs/hosted-redeploy-03da0c1d-2026-12-31`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`03da0c1d` is the live release.** The service is `active`, HTTPS
`/health` answers `200` with `status: ok` and `host`, `port`, `origins`
and `task_id` withheld (empty values), unauthenticated `GET /session`
answers `401` with `reason: session_missing` and no token or path, the
startup log names `/srv/labcairn/releases/03da0c1d/web/dist`, a controlled
restart shut down and started without a traceback, the previous `51d28ad1`
and `04de74ea` releases remain on disk for rollback, the deployed
`web/dist` is byte-for-byte the local build of `03da0c1d`, and an existing
owner account signed in through the page still gets `GET /session` `200`
and loads the home workbench.

## 2. Read-only pre-check before deployment

The ECS was reached over SSH with the operator's existing key
(`BatchMode=yes`). Before the switch:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/51d28ad1` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `/srv/labcairn/releases/03da0c1d` | absent |
| `/srv/labcairn/releases/04de74ea` | present |
| `/srv/labcairn/releases/51d28ad1` | present |
| Server Node / pnpm | `v20.20.2` / pnpm missing |
| Local Node / pnpm | `v24.16.0` / `9.15.9` |
| Free disk on the ECS | `7.7G` |

The release carried the `03da0c1d` Card T changes under `src/`, `tests/`,
`web/`, `docs/`, `scripts/`, `shell/`, `.github/`, `pyproject.toml`,
`uv.lock` and `NOTICE` relative to `51d28ad1`. The web workbench was built
locally because the server has Node 20 and no pnpm.

## 3. Build, upload and release preparation

The web workbench was built locally at `03da0c1d`:

```
cd web && pnpm build
```

It completed with exit `0`, produced `dist/index.html` and four assets,
and `third-party-notices: THIRD-PARTY-NOTICES is in order`. The source
archive and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 03da0c1d` tarball | 10,985,186 | `cc93a381dd43e0168fb736391201a34fa4b91de8a9c44ca514d0e493af80f863` |
| `web/dist` tarball | 178,138 | `9b31e7150fd968b1ddbc54eebfe37557763237579e8ef1e024cd49c9cd9e4bb6` |

Both were uploaded to `/tmp/` on the ECS and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/03da0c1d` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `51d28ad1` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/51d28ad1` to
`releases/03da0c1d` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/03da0c1d/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/03da0c1d/.venv/bin/python3`, and the copied source
contained the Card T source witness and the review-desk style witness. The
freshly built `web/dist` was extracted into the new release and ownership
was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `03da0c1d`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `8f1042ad210718ae55c7a21efb50a9e8a998f8fec39dcf614dbf69d8035849c6` |
| `assets/index-BVSeKATO.css` | 128,308 | `8215957d0a541f198b2858f65433a802f8265ddb96776eb58868d67b01a57475` |
| `assets/index-BwEImrCa.js` | 323,216 | `7ddea920ad5c563dd954f98eeb7ee57e1c1a00f4690555e7be3310cbe6ea69de` |
| `assets/Workbench-BZKAms7S.js` | 180,317 | `53bf6fd98380d465f7cdfbb4d7755068a185e530c5ba5757f2bab8dd2c79d6be` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `51d28ad1` dist had different entry asset names
(`index-BfHJ_sTm.js`, `Workbench-BOGEMuSz.js`, `index-CId34wyJ.css`), so
the live workbench is serving the new bundle, not the old one.

## 4. Switch and service readings

The old `51d28ad1` service was stopped at `2026-12-31T05:58:55+08:00`
and reported `inactive`; `/srv/labcairn/current` was repointed atomically
with a new symlink and `mv -Tf`, and the service was started at
`2026-12-31T05:58:56+08:00`. The previous releases
`/srv/labcairn/releases/51d28ad1` and
`/srv/labcairn/releases/04de74ea` remain on disk as rollback targets. No
deployment edit was made under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets`; the `secrets` directory mtime remained
2026-12-17, and the `/srv/labcairn/hosted` directory mtime change at
05:59:08 is the service's own runtime session-state write on startup.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/03da0c1d` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `GET https://labcairn.mnb-lab.cn/health` (local and ECS) | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `GET https://labcairn.mnb-lab.cn/session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| `GET https://labcairn.mnb-lab.cn/favicon.ico` | HTTP `204` |
| First startup log after switch | `2026-12-31T05:58:58+0800`, workbench `/srv/labcairn/releases/03da0c1d/web/dist`, mode hosted, domain `labcairn.mnb-lab.cn`, tls proxy |
| Controlled second restart | `2026-12-31T05:59:07+08:00` stop, `05:59:07+08:00` start; workbench `/srv/labcairn/releases/03da0c1d/web/dist` |
| Journal since `2026-12-31 05:58:50` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Rollback releases `/srv/labcairn/releases/51d28ad1` and `/srv/labcairn/releases/04de74ea` | present |

The `/health` response keeps the model's four fields and withholds their
values in hosted mode: `host` is the empty string, `port` is `0`,
`origins` is the empty list, and `task_id` is the empty string.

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
other requests answered `200` except `GET /favicon.ico` `204`. No upload,
import, card click, task select, verdict, suggestion run, apply, approval
or sign-out was sent.

## 6. What is not verified

- No rollback was exercised; `releases/51d28ad1` and `releases/04de74ea`
  remain on disk as the rollback targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk was not re-walked on `03da0c1d`;
  the signed-in check covered the home workbench and `/session`.
- No load, concurrency or long-running soak was run; the controlled restart
  was a single clean stop/start reading.
- No packaged Electron shell, native dialog or installer was exercised.
- No real material, provider model call, suggestion, approval or spend was
  exercised.

## 7. Repository checks

The deployment record is the only file added by this branch.
`docs/ci/external-paths.json` was not changed because no new external path
was named. The branch was verified with `scripts/preflight.py` (10 steps
OK), the witness ledger from `03da0c1d` to the branch commit (`LOST --
none`), the targeted documentation tests, and `git diff --check`.

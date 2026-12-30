# Hosted deployment of `51d28ad1` and `/session` gate verification

**Date:** 2026-12-30 (observations 22:01–22:06 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `51d28ad1` (#398, Card Q: hosted `/session` requires an
authenticated account session and hosted `/health` withholds its address)
to the hosted ECS `MNBS` (`https://labcairn.mnb-lab.cn`) and the read-only
verification of the gate.
**Base:** `origin/main` `51d28ad1fb571789aa7c80e5b21f52d4e5eee1a8`
(`Require an account session for hosted /session and harden /health (#398)`),
on branch `docs/hosted-redeploy-51d28ad1-2026-12-30`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`51d28ad1` is the live release.** The service is `active`, HTTPS
`/health` answers `200` with `status: ok` and `host`, `port`, `origins`
and `task_id` withheld (empty values), unauthenticated `GET /session`
answers `401` with `reason: session_missing` and no token or path, the
startup log names `/srv/labcairn/releases/51d28ad1/web/dist`, a controlled
restart shut down and started without a traceback, the previous `04de74ea`
release remains on disk for rollback, the deployed `web/dist` is
byte-for-byte the local build of `51d28ad1`, and an existing owner account
signed in through the page still gets `GET /session` `200` and loads the
home workbench.

## 2. Read-only pre-check before deployment

The ECS was reached over SSH with the operator's existing key
(`BatchMode=yes`). Before the switch:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/04de74ea` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok` |
| `/srv/labcairn/releases/51d28ad1` | absent |
| `/srv/labcairn/releases/04de74ea` | present |
| Server Node / pnpm | `v20.20.2` / pnpm missing (corepack `0.34.6`) |
| Local Node / pnpm | `v24.16.0` / `9.15.9` |

`git diff --stat 04de74ea 51d28ad1` showed changes under `src/`,
`tests/`, `web/`, `docs/`, `scripts/`, `shell/`, `.github/`,
`pyproject.toml`, `uv.lock` and `NOTICE`. The card specified reusing and
repointing the `04de74ea` `.venv`; that copied environment contains a
superset of the reduced `pydantic-ai-slim[anthropic,openai]` runtime
dependencies and imported the new release's source path. The web workbench
was built locally because the server has Node 20 and no pnpm.

## 3. Build, upload and release preparation

The web workbench was built locally at `51d28ad1`:

```
pnpm --dir web build
```

It completed with exit `0`, produced `dist/index.html` and four assets,
and `third-party-notices: THIRD-PARTY-NOTICES is in order`. The source
archive and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 51d28ad1` tarball | 10,967,490 | `ef03d86ef99970c637e14cc5cd31955e26f596010ba2262d6768964f94f057c0` |
| `web/dist` tarball | 177,151 | `b673f9111e8715e3b5f73cc24dcd319245f0739bd1dae0114b972cf723c5c5c0` |

Both were uploaded to `/tmp/` on the ECS and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/51d28ad1` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `04de74ea` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/04de74ea` to
`releases/51d28ad1` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/51d28ad1/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/51d28ad1/.venv/bin/python3`, and the copied source
contained `hosted_account`. The freshly built `web/dist` was extracted
into the new release and ownership was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `51d28ad1`
byte-for-byte:

| File | sha256 |
|---|---|
| `index.html` | `11e6ee7830718a6469d3d07c72aea12a43ec02225ab16574559b733df54cfaa0` |
| `assets/index-BfHJ_sTm.js` | `4d2c889d3fc48b73fc8c797accab572382f274e970fc2ab872f0f99a45e3a728` |
| `assets/index-CId34wyJ.css` | `eaa082c94ed0473ad2bc940226c08719b5c22a57375b270e8f8fb74c60a92b6d` |
| `assets/Workbench-BOGEMuSz.js` | `374a47a80a42af6b5736c4a250bd33e6c3602c614096c51e8ba8c01f9648a43b` |
| `assets/reviewFixture-DEGMtDmv.js` | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `04de74ea` dist had different entry asset names
(`index-InGe9kGd.js` and `Workbench-HX5BJf99.js`), so the live workbench
is serving the new bundle, not the old one.

## 4. Switch and service readings

The old `04de74ea` service was stopped at `2026-12-30T22:03:00+08:00`
and reported `inactive`; `/srv/labcairn/current` was repointed atomically
with a new symlink and `mv -Tf`, and the service was started at the same
second. The previous release `/srv/labcairn/releases/04de74ea` remains on
disk as the rollback target. No file under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets` was edited by the deployment.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/51d28ad1` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `GET https://labcairn.mnb-lab.cn/health` (local and ECS) | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| `GET https://labcairn.mnb-lab.cn/session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| First startup log after switch | `2026-12-30T22:03:03+08:00`, workbench `/srv/labcairn/releases/51d28ad1/web/dist` |
| Controlled second restart | `2026-12-30T22:03:52+08:00` stop, `22:03:54+08:00` start; workbench `/srv/labcairn/releases/51d28ad1/web/dist` |
| Journal since `2026-12-30 22:02:50` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Old release `/srv/labcairn/releases/04de74ea` | present |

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
| Signed-out sign-in form | present (account and password inputs) |
| Signed-out `GET /accounts/me` | `401` |
| Signed-out `GET /session` | `401` |
| `GET /favicon.ico` | `404` |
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

All requests after sign-in were `GET` and answered `200`; the only
non-GET request in the whole walk was the sign-in `POST`. No upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 6. What is not verified

- No rollback was exercised; `releases/04de74ea` remains on disk as the
  rollback target.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk was not re-walked on `51d28ad1`;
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
OK), the witness ledger from `51d28ad1` to the branch commit (`LOST --
none`), and the targeted documentation tests.

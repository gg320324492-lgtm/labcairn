# Hosted deployment of `b49ed4f5`

**Date:** 2027-01-01 (observations 15:30–15:33 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `b49ed4f5` (#425, the Card AN2 zero-edit handover truthfulness
fix for Freefall finding N-02, carrying `443d8d0c`, its deployment record and
the `443d8d0c` record) to the hosted service and its read-only verification.
**Base:** `origin/main` `b49ed4f5e2303c38d15c9672c5a072c1d2385015`
(`Fix Card AN2 zero-edit handover truthfulness (#425)`), on branch
`docs/hosted-redeploy-b49ed4f5-20270101`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`b49ed4f5` is the live release.** The service is `active`, HTTPS `/health`
answers `200` with `status: ok` and `host`, `port`, `origins` and `task_id`
withheld (empty values), unauthenticated `GET /session` answers `401` with
`reason: session_missing` and no token or path, `GET /favicon.ico` answers
`204`, the startup log names `/srv/labcairn/releases/b49ed4f5/web/dist`, a
controlled restart shut down and started without a traceback, the previous
`443d8d0c`, `41d7c104`, `482a92d9`, `03da0c1d`, `51d28ad1`, `04de74ea` and
`cd13f99a` releases remain on disk for rollback, the deployed `web/dist` is
byte-for-byte the local build of `b49ed4f5`, and an existing owner account
signed in through the page still gets `GET /session` `200` and loads the
home workbench.

## 2. Pre-check before deployment

The hosted server was reached over SSH with the operator's existing key
(`BatchMode=yes`). The previous release was `443d8d0c`; the new release
directory was created for `b49ed4f5` and its `.venv` was copied from
`443d8d0c`. Releases already on disk before the switch were `03da0c1d`,
`04de74ea`, `41d7c104`, `443d8d0c`, `482a92d9`, `51d28ad1` and
`cd13f99a`. Local Node and pnpm were `v24.16.0` / `9.15.9`. The source
archive and dist archive were built locally because the server has no local
pnpm for this web build.

## 3. Build, upload and release preparation

The web workbench was built locally at `b49ed4f5`:

```
cd web && pnpm install --frozen-lockfile --offline && pnpm build
```

It completed with exit `0`, produced `dist/index.html`, four assets and
`THIRD-PARTY-NOTICES`, and reported
`third-party-notices: THIRD-PARTY-NOTICES is in order`. The source archive
and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive b49ed4f5` tarball | 11,060,165 | `67c10910556784f13b2e31cf5107463e0224b32823b42865d3aa26e30b643af5` |
| `web/dist` tarball | 185,943 | `3e3348da51d250701ccee9f86f36ec40b833870e2e8749c2de98729ddd6cca8e` |

Both were uploaded to `/tmp/` on the server and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/b49ed4f5` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `443d8d0c` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/443d8d0c` to
`releases/b49ed4f5` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/b49ed4f5/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/b49ed4f5/.venv/bin/python3`, and the deployed files
matched the local `b49ed4f5` files (the Card AN2 handover truthfulness and
`edit_delivery` check):

| Deployed file | sha256 (matches local `b49ed4f5`) |
|---|---|
| `src/labcairn/application/review.py` | `b698fb7b4402de41eb2a4baa4f71fdf2ced957a57191a649f3192599017406aa` |
| `src/labcairn/application/quality_checks.py` | `b9cc35fd35edafa00f5ddbb6429e620c942b40a208057b6dfd92f6de523c8861` |
| `web/src/views/DeliveryCenterView.tsx` | `d8d7faf0cf24879f69a06d915963075a685e02a8a0460eff284c4ba50bc4ea2a` |

The freshly built `web/dist` was extracted into the new release and
ownership was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `b49ed4f5`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `3bd39c86d9a136401d5da9d3ce09c03aedbb1943dc45169e6775c782f4cc7ff9` |
| `assets/index-P3-VyX6h.css` | 140,568 | `2b31b96f917998ae3aaeafba2cc9cdb79bcf23f5d9fc49306ac228f9c0cc4afa` |
| `assets/index-CaDLsvWn.js` | 334,898 | `0e7f691e1a51b333fc2c0ed3f800df0c4cc350439df4831ee783560a321758fb` |
| `assets/Workbench-DfY-k4kP.js` | 191,671 | `fd099c5f97e8bb71e8c51bc1c9795da8ea14d3ea415d70514e2ab7e507456180` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `443d8d0c` dist had different entry asset names
(`index-C5W7JL9g.css`, `index-DY38v2LK.js`, `Workbench-BeUC_wpV.js`), so the
live workbench is serving the new bundle, not the old one.

## 4. Switch and service readings

The old `443d8d0c` service was stopped at
`2027-01-01T15:30:08+08:00` and reported `inactive`;
`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`, and the service was started at `2027-01-01T15:30:08+08:00`.
The first startup log at `2027-01-01T15:30:10+08:00` names the new workbench
`/srv/labcairn/releases/b49ed4f5/web/dist`.

The previous releases `/srv/labcairn/releases/443d8d0c`,
`/srv/labcairn/releases/41d7c104`, `/srv/labcairn/releases/482a92d9`,
`/srv/labcairn/releases/03da0c1d`, `/srv/labcairn/releases/51d28ad1`,
`/srv/labcairn/releases/04de74ea` and `/srv/labcairn/releases/cd13f99a`
remain on disk as rollback targets. No deployment edit was made under
`/srv/labcairn/hosted` or `/srv/labcairn/secrets`; the `secrets` directory
mtime remained 2026-12-17 14:15:00, and the `hosted` directory mtime change
at 15:30:20 is the service's own runtime session-state write on startup and
the read-only signed-in check.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/b49ed4f5` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| HTTPS `GET /favicon.ico` | HTTP `204` |
| Controlled second restart | `2027-01-01T15:30:19+08:00` stop and start; startup log at `15:30:21`, workbench `/srv/labcairn/releases/b49ed4f5/web/dist` |
| Journal since `2027-01-01 15:30:19` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Releases on disk after deployment | `03da0c1d`, `04de74ea`, `41d7c104`, `443d8d0c`, `482a92d9`, `51d28ad1`, `b49ed4f5`, `cd13f99a` |
| Server disk after deployment | `21G` used / `17G` available (`56%`) on `/` |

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
browser requested the new bundle assets `index-CaDLsvWn.js`,
`Workbench-DfY-k4kP.js` and `index-P3-VyX6h.css`. No upload, import, card
click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 6. What is not verified

- No rollback was exercised; `releases/443d8d0c`, `releases/41d7c104`,
  `releases/482a92d9`, `releases/03da0c1d`, `releases/51d28ad1`,
  `releases/04de74ea` and `releases/cd13f99a` remain on disk as the rollback
  targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk and zero-edit handover apply flow
  were not re-walked on `b49ed4f5`; the signed-in check covered the home
  workbench and `/session`. The N-02 truthfulness fix is covered by the
  local tests and the Freefall retest.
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
(10 steps OK), the witness ledger from `b49ed4f5` to the branch commit
(`LOST -- none`), and `git diff --check`.

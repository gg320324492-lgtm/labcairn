# Hosted deployment of `443d8d0c`

**Date:** 2027-01-01 (observations 14:52–14:55 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `443d8d0c` (#423, the Card AN1 apply approval window expiry
hotfix for Freefall finding N-01, carrying `41d7c104` and its deployment
record) to the hosted service and its read-only verification.
**Base:** `origin/main` `443d8d0cf623cdaed3e5d4acd7db1fbb0896ac46`
(`Fix Card AN1 apply approval window expiry (#423)`), on branch
`docs/hosted-redeploy-443d8d0c-20270101`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`443d8d0c` is the live release.** The service is `active`, HTTPS `/health`
answers `200` with `status: ok` and `host`, `port`, `origins` and `task_id`
withheld (empty values), unauthenticated `GET /session` answers `401` with
`reason: session_missing` and no token or path, `GET /favicon.ico` answers
`204`, the startup log names `/srv/labcairn/releases/443d8d0c/web/dist`, a
controlled restart shut down and started without a traceback, the previous
`41d7c104`, `482a92d9`, `03da0c1d`, `51d28ad1`, `04de74ea` and `cd13f99a`
releases remain on disk for rollback, the deployed `web/dist` is
byte-for-byte the local build of `443d8d0c`, and an existing owner account
signed in through the page still gets `GET /session` `200` and loads the
home workbench.

## 2. Pre-check before deployment

The hosted server was reached over SSH with the operator's existing key
(`BatchMode=yes`). The previous release was `41d7c104`; the new release
directory was created for `443d8d0c` and its `.venv` was copied from
`41d7c104`. Releases already on disk before the switch were `03da0c1d`,
`04de74ea`, `41d7c104`, `482a92d9`, `51d28ad1` and `cd13f99a`. Local Node
and pnpm were `v24.16.0` / `9.15.9`. The source archive and dist archive were
built locally because the server has no local pnpm for this web build.

## 3. Build, upload and release preparation

The web workbench was built locally at `443d8d0c`:

```
cd web && pnpm install --frozen-lockfile --offline && pnpm build
```

It completed with exit `0`, produced `dist/index.html`, four assets and
`THIRD-PARTY-NOTICES`, and reported
`third-party-notices: THIRD-PARTY-NOTICES is in order`. The source archive
and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 443d8d0c` tarball | 11,053,079 | `f031518db6589492ccb5d5e6c46ebbedc3d7eb4b8e912e41ca8c2b59bb28e2b7` |
| `web/dist` tarball | 184,683 | `4ada7f3ea0368c62f381c8b032eeee1371c8fb37d86cceb05a4808464e886bda` |

Both were uploaded to `/tmp/` on the server and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/443d8d0c` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `41d7c104` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/41d7c104` to
`releases/443d8d0c` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/443d8d0c/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/443d8d0c/.venv/bin/python3`, and the deployed files
matched the local `443d8d0c` files (the Card AN1 dynamic apply window):

| Deployed file | sha256 (matches local `443d8d0c`) |
|---|---|
| `web/src/views/deliveryRound.ts` | `cdd5be3f873600ee62e95cd8411c95eaebaa4f255684610df0b596cc1a77a432` |
| `web/src/views/DeliveryCenterView.tsx` | `8b89e2b723cc3d281736d542c2c4fa822398edca3b5dc92f96d986ee2dd65065` |

The freshly built `web/dist` was extracted into the new release and
ownership was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `443d8d0c`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `40b9bb728d98e13c8df4c9af5a13f54e708150e21646315195abbf5645550a53` |
| `assets/index-C5W7JL9g.css` | 138,656 | `ffff5b0444b32872d3d458b7a392039c3d19a344e0ae9036f59364ca397a648d` |
| `assets/index-DY38v2LK.js` | 333,271 | `3e589a9796fde43bac94da0d460f1707071d01d0ba8a4090c75a961b5f7933fa` |
| `assets/Workbench-BeUC_wpV.js` | 189,510 | `7a0f1f75ad7402c1e5566e4d91b09c7289d4554463f1d34f43fb7f840b823403` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `41d7c104` dist had different entry asset names
(`index-Bt8Tquqm.js`, `Workbench-DDYTyucE.js`), so the live workbench is
serving the new bundle, not the old one.

## 4. Switch and service readings

The old `41d7c104` service was stopped at
`2027-01-01T14:52:52+08:00` and reported `inactive`;
`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`, and the service was started at `2027-01-01T14:52:52+08:00`.
The first startup log at `2027-01-01T14:52:54+08:00` names the new workbench
`/srv/labcairn/releases/443d8d0c/web/dist`.

The previous releases `/srv/labcairn/releases/41d7c104`,
`/srv/labcairn/releases/482a92d9`, `/srv/labcairn/releases/03da0c1d`,
`/srv/labcairn/releases/51d28ad1`, `/srv/labcairn/releases/04de74ea` and
`/srv/labcairn/releases/cd13f99a` remain on disk as rollback targets. No
deployment edit was made under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets`; the `secrets` directory mtime remained
2026-12-17 14:15:00, and the `hosted` directory mtime change at 14:53:04 is
the service's own runtime session-state write on startup and the read-only
signed-in check.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/443d8d0c` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| HTTPS `GET /favicon.ico` | HTTP `204` |
| Controlled second restart | `2027-01-01T14:53:03+08:00` stop and start; startup log at `14:53:05`, workbench `/srv/labcairn/releases/443d8d0c/web/dist` |
| Journal since `2027-01-01 14:53:03` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Releases on disk after deployment | `03da0c1d`, `04de74ea`, `41d7c104`, `443d8d0c`, `482a92d9`, `51d28ad1`, `cd13f99a` |
| Server disk after deployment | `21G` used / `18G` available (`55%`) on `/` |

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
browser requested the new bundle assets `index-DY38v2LK.js`,
`Workbench-BeUC_wpV.js` and `index-C5W7JL9g.css`. No upload, import, card
click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 6. What is not verified

- No rollback was exercised; `releases/41d7c104`, `releases/482a92d9`,
  `releases/03da0c1d`, `releases/51d28ad1`, `releases/04de74ea` and
  `releases/cd13f99a` remain on disk as the rollback targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk and apply flow were not re-walked on
  `443d8d0c`; the signed-in check covered the home workbench and `/session`.
  The N-01 apply window fix itself is covered by the local frozen-clock tests
  and the Freefall retest.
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
(10 steps OK), the witness ledger from `443d8d0c` to the branch commit
(`LOST -- none`), and `git diff --check`.

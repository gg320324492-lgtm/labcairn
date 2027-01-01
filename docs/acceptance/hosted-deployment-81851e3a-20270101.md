# Hosted deployment of `81851e3a`

**Date:** 2027-01-01 (observations 18:14–18:18 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `81851e3a` (#429, the Card AQ cross-task card dossier counts
and corrupt-import detail fix, carrying Card AO #427 and Card AP #428) to
the hosted service and its read-only verification.
**Base:** `origin/main` `81851e3ad58c6d1e6ff38771053937f70b24fac2`
(`Fix Card AQ cross-task card dossier counts and corrupt import detail (#429)`),
on branch `docs/hosted-redeploy-81851e3a-20270101`.
**Status:** deployed and verified. No real material, credential value,
session token or cookie is recorded here. The signed-in browser check's only
non-GET request was the sign-in `POST /accounts/signin`; no upload, import,
card click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 1. Result in one line

**`81851e3a` is the live release.** The service is `active`, HTTPS `/health`
answers `200` with `status: ok` and `host`, `port`, `origins` and `task_id`
withheld (empty values), unauthenticated `GET /session` answers `401` with
`reason: session_missing` and no token or path, `GET /favicon.ico` answers
`204`, the startup log names `/srv/labcairn/releases/81851e3a/web/dist`, a
controlled restart shut down and started without a traceback, the previous
`b49ed4f5`, `443d8d0c`, `41d7c104`, `482a92d9`, `03da0c1d`, `51d28ad1`,
`04de74ea` and `cd13f99a` releases remain on disk for rollback, the deployed
`web/dist` is byte-for-byte the local build of `81851e3a`, and an existing
owner account signed in through the page still gets `GET /session` `200` and
loads the home workbench.

## 2. Pre-check before deployment

The hosted server was reached over SSH with the operator's existing key
(`BatchMode=yes`). The previous release was `b49ed4f5`; the new release
directory was created for `81851e3a` and its `.venv` was copied from
`b49ed4f5`. Releases already on disk before the switch were `03da0c1d`,
`04de74ea`, `41d7c104`, `443d8d0c`, `482a92d9`, `51d28ad1`, `b49ed4f5` and
`cd13f99a`. Local Node and pnpm were `v24.16.0` / `9.15.9`. The source
archive and dist archive were built locally because the server has no local
pnpm for this web build.

## 3. Build, upload and release preparation

The web workbench was built locally at `81851e3a`:

```
cd web && pnpm install --frozen-lockfile --offline && pnpm build
```

It completed with exit `0`, produced `dist/index.html`, four assets and
`THIRD-PARTY-NOTICES`, and reported
`third-party-notices: THIRD-PARTY-NOTICES is in order`. The source archive
and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 81851e3a` tarball | 11,088,124 | `b693b3d04b6f2b9b723ef80583b45089708b8dd6973322b6c73f415149404c0e` |
| `web/dist` tarball | 188,084 | `965ab402fe3b5ddfe9e59e880998fcad3cbcafbbc138c5aceb97731eccc4510f` |

Both were uploaded to `/tmp/` on the server and the remote `sha256sum`
readings matched the local readings exactly. The dist tarball carried the
`dist/` prefix and was extracted into the release's `web/` directory.

The new directory `/srv/labcairn/releases/81851e3a` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `b49ed4f5` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/b49ed4f5` to
`releases/81851e3a` in the copied `.venv` (49 files changed; 0 old
occurrences remained; 49 files named the new path). The new interpreter
reported `/srv/labcairn/releases/81851e3a/src/labcairn/__init__.py`, the
console script shebang named
`/srv/labcairn/releases/81851e3a/.venv/bin/python3`, and the deployed files
matched the local `81851e3a` files (Card AQ cross-task dossier counts and
corrupt-import detail, plus the Card AO/AP changes):

| Deployed file | sha256 (matches local `81851e3a`) |
|---|---|
| `src/labcairn/application/trajectory.py` | `9231057fe5058a866c3c77ccb056623b5f4dd38e3837969bad2a88df1d463b45` |
| `web/src/views/ImportView.tsx` | `2caf2d6db634d88b1221672f44394382eada6f86a269a7386a2cb232036b45d7` |
| `src/labcairn/application/analysis.py` | `d41ff03ac8cccde7c499dc8b8889664d1659cef5fce133c8f295a23039060694` |

The freshly built `web/dist` was extracted into the new release and
ownership was set to `labcairn:labcairn`.

The deployed `web/dist` files match the local build at `81851e3a`
byte-for-byte:

| File | Bytes | sha256 |
|---|---:|---|
| `index.html` | 595 | `6dd3511678a2ef28efede5046111d36bdae0f6f3bce6f2778281cfbf5bc5819d` |
| `assets/index-CQMQSJWT.css` | 142,061 | `1a332a11dd07c9312cfa9667a47c90db2346e39b5d7068144628b5e18d410689` |
| `assets/index-Ci8N_TxZ.js` | 337,333 | `fa20000128e8fdde3a3cc578a4999bf79fc2a4913047e03d333341cab2d4b6cb` |
| `assets/Workbench-B5SgVOtp.js` | 195,824 | `df10c04e98f3dc33b21b3e18cce238cdba4360ed26fe57eb969582740538c525` |
| `assets/reviewFixture-DEGMtDmv.js` | 8,561 | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | 124,241 | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `b49ed4f5` dist had different entry asset names
(`index-P3-VyX6h.css`, `index-CaDLsvWn.js`, `Workbench-DfY-k4kP.js`), so the
live workbench is serving the new bundle, not the old one.

## 4. Switch and service readings

The old `b49ed4f5` service was stopped at
`2027-01-01T18:14:55+08:00` and reported `inactive`;
`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`, and the service was started at `2027-01-01T18:14:55+08:00`.
The first startup log at `2027-01-01T18:14:57+08:00` names the new workbench
`/srv/labcairn/releases/81851e3a/web/dist`.

The previous releases `/srv/labcairn/releases/b49ed4f5`,
`/srv/labcairn/releases/443d8d0c`, `/srv/labcairn/releases/41d7c104`,
`/srv/labcairn/releases/482a92d9`, `/srv/labcairn/releases/03da0c1d`,
`/srv/labcairn/releases/51d28ad1`, `/srv/labcairn/releases/04de74ea` and
`/srv/labcairn/releases/cd13f99a` remain on disk as rollback targets. No
deployment edit was made under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets`; the `secrets` directory mtime remained
2026-12-17 14:15:00, and the `hosted` directory mtime change at 18:15:07 is
the service's own runtime session-state write on startup and the read-only
signed-in check.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/81851e3a` |
| `systemctl is-active labcairn.service` | `active` |
| Loopback `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /health` | HTTP `200`, `status: ok`, `host: ""`, `port: 0`, `origins: []`, `task_id: ""` |
| HTTPS `GET /session` without cookie or header | HTTP `401`, keys `detail,reason`, `reason: session_missing`, `detail: no account session was presented`, no `token`, no `path` |
| HTTPS `GET /favicon.ico` | HTTP `204` |
| Controlled second restart | `2027-01-01T18:15:06+08:00` stop and start; startup log at `18:15:08`, workbench `/srv/labcairn/releases/81851e3a/web/dist` |
| Journal since `2027-01-01 18:15:06` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Releases on disk after deployment | `03da0c1d`, `04de74ea`, `41d7c104`, `443d8d0c`, `482a92d9`, `51d28ad1`, `81851e3a`, `b49ed4f5`, `cd13f99a` |
| Server disk after deployment | `22G` used / `16G` available (`58%`) on `/` |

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
browser requested the new bundle assets `index-Ci8N_TxZ.js`,
`Workbench-B5SgVOtp.js` and `index-CQMQSJWT.css`. No upload, import, card
click, task select, verdict, suggestion run, apply, approval or sign-out
was sent.

## 6. What is not verified

- No rollback was exercised; `releases/b49ed4f5`, `releases/443d8d0c`,
  `releases/41d7c104`, `releases/482a92d9`, `releases/03da0c1d`,
  `releases/51d28ad1`, `releases/04de74ea` and `releases/cd13f99a` remain on
  disk as the rollback targets.
- No hosted data write path was exercised beyond the sign-in request: no
  upload, import, card click, task select, verdict, suggestion run, apply,
  approval or sign-out. The review desk, apply flow, chart flow and CLI
  import were not re-walked on `81851e3a`; the signed-in check covered the
  home workbench and `/session`. The Card AO/AP/AQ fixes are covered by the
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
(10 steps OK), the witness ledger from `81851e3a` to the branch commit
(`LOST -- none`), and `git diff --check`.

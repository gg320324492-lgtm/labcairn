# Hosted deployment of `04de74ea` and read-only 768px re-check

**Date:** 2026-12-30 (observations 10:04–10:08 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `04de74ea` (#386, including #384 and #385) to the hosted ECS
`MNBS` (`https://labcairn.mnb-lab.cn`) and a read-only browser re-check at
`768 x 1024`.
**Base:** `origin/main` `04de74eabe8b54e49868a416c8dfdf5ae348d6f9`
(`Record the local write-path walk on 190959e1 (#386)`), on branch
`docs/hosted-redeploy-04de74ea-2026-12-30`.
**Status:** deployed and verified read-only. No real material, credential
value, session token or cookie is recorded here. No write operation on
existing hosted data was sent.

## 1. Result in one line

**`04de74ea` is the live release.** The service is `active`, HTTPS
`/health` answers `200`, the startup log names
`/srv/labcairn/releases/04de74ea/web/dist`, a controlled restart shut down
and started without a traceback, the previous `bcdd9f60` release remains on
disk for rollback, the hosted home and review desk at `768 x 1024` have no
page horizontal overflow, and the deployed `web/dist` is byte-for-byte the
local build of `04de74ea` whose #384/#385 witnesses pass.

## 2. Read-only pre-check before deployment

The ECS was reached over SSH with the operator's existing key
(`BatchMode=yes`). Before the switch:

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/bcdd9f60` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok` |
| `/srv/labcairn/releases/04de74ea` | absent |
| Server Node / pnpm | `v20.20.2` / pnpm missing (corepack `0.34.6`) |
| Local Node / pnpm | `v24.16.0` / `9.15.9` (the repository's `packageManager` and `engines` values) |

`git diff --stat bcdd9f60 04de74ea` showed changes only under `docs/`,
`scripts/preflight.py` and `web/src/`; `pyproject.toml`, `uv.lock`,
`src/` and `migrations/` were unchanged. The release therefore reused the
documented release pattern: source from `git archive`, `.venv` copied from
`bcdd9f60` and repointed to the new release path, and a freshly built
`web/dist` uploaded from the local build. The local Node and pnpm versions
are exactly the `24.16` and `9.15.9` versions named by the card; building
locally and uploading was the feasible path because the server has Node 20
and no pnpm.

## 3. Build, upload and release preparation

The web workbench was built locally at `04de74ea`:

```
pnpm --dir web build
```

It completed with exit `0`, produced `dist/index.html` and four assets,
and `third-party-notices: THIRD-PARTY-NOTICES is in order`. The source
archive and dist archive were:

| Artifact | Bytes | sha256 |
|---|---:|---|
| `git archive 04de74ea` tarball | 10,973,252 | `8e48157110c944587f777ad42f2cbe5fe082cb9bf67ce6a217acd44e3b034770` |
| `web/dist` tarball | 177,065 | `d3ed470be841df0958b0b5e915505ab914ce85efa68faa60f13007de85d2d76d` |

Both were uploaded to `/tmp/` on the ECS and the remote `sha256sum`
readings matched the local readings exactly.

The new directory `/srv/labcairn/releases/04de74ea` was created
`labcairn:labcairn` mode `755`; the source archive was extracted into it;
`.venv` was copied from `bcdd9f60` with symlinks and ownership preserved.
A path repoint changed every occurrence of `releases/bcdd9f60` to
`releases/04de74ea` in the copied `.venv` (49 files changed; 0
occurrences remained). The new interpreter reported
`/srv/labcairn/releases/04de74ea/src/labcairn/__init__.py`, and the console
script shebang named
`/srv/labcairn/releases/04de74ea/.venv/bin/python3`. The freshly built
`web/dist` was extracted into the new release and ownership was set to
`labcairn:labcairn`. The fix witness files
`web/src/app/importHomeRefresh.test.tsx` and
`web/src/app/reviewDeskStyles.test.ts` are present in the release.

The deployed `web/dist` files match the local build at `04de74ea`
byte-for-byte:

| File | sha256 |
|---|---|
| `index.html` | `030a06cdea33d877d16256133a4dfa3ba8586e94687dfdcbc905bed3d8f7044a` |
| `assets/index-InGe9kGd.js` | `f25272644fe7d66b4bb5f570926f8ff01981f565c3e428a9ecbae65b87ac66be` |
| `assets/index-CId34wyJ.css` | `eaa082c94ed0473ad2bc940226c08719b5c22a57375b270e8f8fb74c60a92b6d` |
| `assets/Workbench-HX5BJf99.js` | `37080e5769315cc21eb3d40323149174b844c5d8c96776bbf6e78a5e28c33451` |
| `assets/reviewFixture-DEGMtDmv.js` | `c0281cd22d8617f453e95efdb7c26e7e8037611597f1c8d41d50712bf352eda1` |
| `THIRD-PARTY-NOTICES` | `0be97df405c235d4b0b960c16a616f7eb9b268c2dc044dd68719c1812a03a211` |

The previous `bcdd9f60` dist had different entry asset names
(`index-DXW6juoR.js`, `Workbench-CJnQgyAV.js`, `index-BMfwHELg.css`), so
the live workbench is serving the new bundle, not the old one.

## 4. Switch and service readings

`/srv/labcairn/current` was repointed atomically with a new symlink and
`mv -Tf`. The previous release `/srv/labcairn/releases/bcdd9f60` remains
on disk as the rollback target. No file under `/srv/labcairn/hosted` or
`/srv/labcairn/secrets` was edited.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/04de74ea` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok` |
| `GET https://labcairn.mnb-lab.cn/health` (local and ECS) | HTTP `200`, `status: ok` |
| First startup log after switch | `2026-12-30T10:05:33+0800`, workbench `/srv/labcairn/releases/04de74ea/web/dist` |
| Controlled second restart | `2026-12-30T10:05:38+0800` stop, `10:05:40+0800` start; workbench `/srv/labcairn/releases/04de74ea/web/dist` |
| Journal since `2026-12-30 10:05:30` matching Traceback, ERROR, CRITICAL, Exception or NameError | **0** |
| Old release `/srv/labcairn/releases/bcdd9f60` | present |

The old `bcdd9f60` process shut down cleanly before the switch; both the
switch restart and the controlled second restart left no traceback.

## 5. Read-only browser re-check at 768 x 1024

The hosted site was opened with headless Edge over CDP, a fresh browser
profile, `--no-proxy-server`, and an exact `768 x 1024` viewport set by
CDP `Emulation.setDeviceMetricsOverride`. Sign-in went through the page's
own form using the existing owner account credential file outside the
repository; the credential was not printed, stored or quoted here. The
signed-out page made the expected `GET /accounts/me` `401` and a
`/favicon.ico` `404`. The only non-GET request in the whole walk was the
sign-in `POST /accounts/signin` (`200`); every later request was `GET`,
and `GET /accounts/me` answered `200`. No upload, import, card click,
task select, verdict, suggestion run, apply, approval or sign-out was sent.

### 5.1 Home at 768 x 1024

| Reading | Value |
|---|---|
| Viewport | `768 x 1024` |
| Document `scrollWidth` / `clientWidth` | `768` / `768` |
| Document `scrollHeight` / `clientHeight` | `1024` / `1024` |
| Elements extending past the viewport | **0** |
| Project cards | 11 |
| Workspaces | 1 |
| Sample-data flags | false |

The home page has no page horizontal overflow at `768 x 1024`. The inner
`.home-projects` grid reports its own `scrollWidth` `405` against
`clientWidth` `401` (a 4px internal protrusion inside the viewport; no
element extends past the viewport and the document does not scroll
horizontally).

### 5.2 Review desk at 768 x 1024

The existing pilot round was addressed read-only through the page's own
browser-local `labcairn.entered-round` entry (no card click, because the
hosted `GET /health` returns an empty `task_id` and a card click would
send `POST /task/select`), followed by a reload.

| Reading | Value |
|---|---|
| Viewport | `768 x 1024` |
| Document `scrollWidth` / `clientWidth` | `768` / `768` |
| Document `scrollHeight` / `clientHeight` | `1024` / `1024` |
| Elements extending past the viewport | **0** |
| Desk class | `review-desk` |
| Columns rendered | 3 |
| Left / manuscript / decision width | `196` / `292` client (`294` rect) / `245` |
| Column right edges | left `204`, manuscript `507`, decision `760` (all inside `768`) |
| Opinion buttons / active opinions | `25` / `1` |
| Paragraph blocks / tables | `95` / `1` |
| Failed / pending / empty round panels | `0` / `0` / `0` |
| Sample-data flags | false |

The review desk at `768 x 1024` renders all three columns inside the
viewport with no page horizontal overflow.

## 6. Import home refresh fix on the deployed release

The fix exists in the deployed bundle by two read-only checks:

1. The deployed `web/dist` file hashes equal the local build of `04de74ea`
   (§3), and `04de74ea` contains #384 (`Workbench.tsx`,
   `SkillsProvider.tsx`, `ImportView.tsx`, `importHomeRefresh.test.tsx`)
   and #385 (`review-desk.css`, `reviewDeskStyles.test.ts`).
2. On `04de74ea`, the witnesses pass:
   `pnpm --dir web test src/app/importHomeRefresh.test.tsx
   src/app/reviewDeskStyles.test.ts` reported **2 files, 4 tests passed**
   (`importHomeRefresh.test.tsx` 1 test: *re-reads the cards and draws the
   new project on the home without a reload*; `reviewDeskStyles.test.ts`
   3 tests).

This is synthetic/static verification against the deployed build and the
source witness; no upload or import was sent to the hosted service.

## 7. What is not verified

- No rollback was exercised; `releases/bcdd9f60` remains on disk as the
  rollback target.
- No hosted write path was exercised: no upload, import, card click, task
  select, verdict, suggestion run, apply, approval or sign-out. The
  post-import home refresh was verified from the deployed build identity and
  the source witness, not by a live hosted import.
- No authenticated browser walk at `1440 x 900` was repeated on
  `04de74ea`; the previous `bcdd9f60` 1440px walk is a different record.
- No load, concurrency or long-running soak was run; the controlled restart
  was a single clean stop/start reading.
- No packaged Electron shell, native dialog or installer was exercised.
- No real material, provider model call, suggestion, approval or spend was
  exercised.

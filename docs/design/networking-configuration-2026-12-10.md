# Networking configuration: running LabCairn behind a hosted domain

**Status:** environment-driven configuration implemented on 2026-12-12; the
original specification was written on 2026-12-10. No live domain, certificate,
reverse proxy or server has been exercised. Placeholder values use the RFC
2606 reserved names `example.com` and `example.invalid`.

**Scope:** the connection configuration for a deployment in which the owner
supplies a domain and configures a server. Example configuration files from
the original specification are saved outside the repository at
`E:/labcairn-local/networking-2026-12-10/`.

**What was implemented.** `src/labcairn/networking.py` reads and validates the
hosted root, public domain, proxy TLS mode and allowed origins as one
configuration. `serve` selects hosted mode only when those variables are
present; with none, the original local-first behaviour is unchanged. The
service still binds loopback and speaks HTTP behind the owner's TLS proxy.
`docs/acceptance/hosted-alignment-2026-12-12.md` records the witnesses and the
local measurements.

**What remains the owner's deployment work.** The domain, certificate source
and renewal, minimum TLS version, HSTS policy, reverse proxy, firewall and
supervisor are not deployed by this change. No certificate or private key is
read, generated or stored by the product.

---

## 0. The shape in one paragraph

The service is started on `127.0.0.1` with the built workbench mounted at its
own root, and it is told to answer the public origin as well. A reverse proxy
on the same host terminates TLS, forwards every request unchanged (including
the `Origin` header) to the loopback port, and authenticates the client. The
browser then sees one origin, `https://<domain>`, for both the page and the
API. The session token continues to be a same-origin secret obtained through
`GET /session` and presented in `Authorization: Bearer` on mutating requests.
No CORS is involved because there is one origin. The token is not user
authentication and was never designed to be; the proxy supplies that.

```
browser  --TLS-->  proxy (auth, TLS)  --HTTP, loopback-->  labcairn serve
https://<domain>                                        http://127.0.0.1:8000
         one origin for page and API                   serves UI + API
```

---

## 1. The deployment shapes

### 1.1 Shape A: one public origin, the proxy in front (supported)

This is the only shape the tree supports end to end today.

* The service binds a loopback address and refuses anything else.
  `src/labcairn/api/bind.py` defines `DEFAULT_BIND_HOST = "127.0.0.1"` and
  `DEFAULT_BIND_PORT = 8000`; `ensure_loopback` raises `BindRefusedError` for
  any address that `ipaddress` does not call loopback. Both the CLI
  (`src/labcairn/cli/commands.py`, `serve`'s `--host` and `_check_host`) and
  `create_app` (`src/labcairn/api/app.py`, the `ensure_loopback(host)` call
  before the app exists) enforce it. There is no override.
* The service serves the built workbench from its own root when
  `--static-dir` names a directory (`create_app(static_dir=...)`,
  `_mount_workbench`; the mount is `StaticFiles(directory=..., html=True)` at
  `/`). Page and API are then one origin, which is the premise the origin
  guard was built on (`src/labcairn/api/app.py`, module docstring).
* A reverse proxy listens on the public address, terminates TLS, and forwards
  to `http://127.0.0.1:8000`. The proxy must run on the same host because the
  service cannot bind anything but loopback.
* The service is told the public origin, e.g.
  `--origin https://labcairn.example.com`. The flag is read in
  `src/labcairn/cli/commands.py` (`serve`, `_resolve_origins`,
  `_check_origin`) and becomes
  `OriginPolicy.for_service(origin, extra_origins)` in
  `src/labcairn/api/app.py`; the policy is
  `src/labcairn/api/guards.py`'s `OriginPolicy`. The value is an origin:
  scheme, host and optional port, with no path, query or fragment. The CLI
  refuses anything else.
* `GET /health` reports the exact allow-list it holds
  (`src/labcairn/api/routes.py`, `get_health`; the contract is `Health` in
  `src/labcairn/api/contracts.py`). A `--json` start prints the same list in
  the `ServiceStarting` model (`src/labcairn/cli/models.py`), which is also
  where the shell reads it.

### 1.2 Shape B: the UI on one origin and the API on another (not supported)

A split deployment (static UI at `https://app.example.com`, API at
`https://api.example.com`) is not supported by this tree, and the reason is
structural rather than a missing flag:

* The client builds every request as a path, never a URL with a host.
  `web/src/api/base.ts` sets `API_BASE` to the empty string in a production
  build and to `DEV_API_BASE` (`/api`) under Vite; `web/src/api/client.ts`'s
  `assertRelativePath` refuses a path that starts with `//`, `\\` or a scheme.
  A production bundle therefore cannot address a second origin at all.
* The service sends no CORS headers. `get_session` in
  `src/labcairn/api/routes.py` names the absence of
  `Access-Control-Allow-Origin` as one of the properties that protects the
  token. Adding CORS would be a new decision, not a configuration value.

The recommended answer to "the owner wants the UI served from the domain while
the service runs behind it" is Shape A with the proxy routing `/` to the
service: the service serves the bundle, and the proxy is a pure pass-through.
If the owner later wants a genuinely split origin, the minimum work is a
build-time API base in `web/`, CORS middleware in the service, the app origin
in `extra_origins`, and a decision that the app origin is trusted with
`GET /session`. Section 3.5 gives the minimum CORS policy that decision would
require. This card does not implement it and does not claim it.

### 1.3 Shape C: the packaged desktop shell (local by decision)

The packaged shell is a client of a local service, not of a configured remote
one. This is an accepted decision, not an accident:

* `shell/src/main.mjs` spawns `labcairn serve` through
  `shell/src/service-supervisor.mjs` (arguments
  `--host 127.0.0.1 --port <chosen> --static-dir <bundle> --json`), waits for
  the `ServiceStarting` line and a `GET /health` 200, then loads
  `${starting.origin}/`.
* The shell's navigation allow-list is the origin the service reported, plus
  the Vite origin in dev (`shell/src/main.mjs`; `shell/src/window-security.mjs`
  is the URL policy).
* The shell's config file (`resources/shell-env.json`, template
  `shell/shell-env.template.json`, reader `shell/src/shell-env.mjs`,
  resolution `shell/src/config.mjs`) carries exactly two fields, `cliPath`
  and `workspace`; the optional `staticDir` and `port` come from the
  environment (`LABCAIRN_SHELL_STATIC_DIR`, `LABCAIRN_SHELL_PORT`) or, for
  `staticDir`, from the packaged bundle's location. It has no
  service-endpoint field, and `config.mjs` refuses a dev page URL in a
  packaged build.
* `docs/adr/ADR-0023-desktop-shell-integration-keeps-the-served-origin.md`
  decides this shape: the window loads the origin the service serves, with no
  `--origin` widening. The acceptance criterion AC-1 asserts that the loaded
  page origin equals the service's own origin.

Pointing the shell at a hosted domain would be a product decision with two
consequences: it would amend ADR-0023 and AC-1, and it would expose the
preload surface (the import bridge in `shell/src/manuscript-import.mjs` and
the guard IPC in `shell/src/live-guard.mjs`) to content served by a remote
host. The shell's window security model assumes that content is the local
service. This card therefore does not add the field and does not change the
shell. It is listed as an owner decision in section 8.

The web UI remains fully usable against the hosted service from a normal
browser; only the packaged window stays local.

### 1.4 The environment-driven configuration

The 2026-12-12 implementation adds the hosted configuration the original
specification said was absent. It is read once at start-up by
`NetworkingConfiguration.from_environment`:

| Variable | Required value | Refusal when absent or invalid |
| --- | --- | --- |
| `LABCAIRN_HOSTED_ROOT` | deployment-owned directory for `accounts.db`, `models.json` and per-organization files | `hosted_root_required`, `hosted_root_invalid` |
| `LABCAIRN_DOMAIN` | DNS name without a scheme, path or port | `hosted_domain_required`, `hosted_domain_invalid` |
| `LABCAIRN_TLS_MODE` | `proxy`; the product does not terminate TLS | `hosted_tls_mode_required`, `hosted_tls_mode_invalid` |
| `LABCAIRN_ALLOWED_ORIGINS` | comma-separated HTTPS origins on the domain or its subdomains, including the exact public origin | `hosted_allowed_origins_required`, `hosted_allowed_origins_duplicate`, `hosted_allowed_origin_invalid`, `hosted_public_origin_required` |

If none of the four variables is set, local-first mode is selected and the
original `serve --host`, `--port`, `--origin` and `--static-dir` behaviour is
unchanged. If any is set, all four are required: a partial hosted
configuration is refused rather than silently downgraded.

The web client still derives its API endpoint from the page origin
(`API_BASE = ''` in production), and the packaged shell still derives it from
`ServiceStarting.origin`. Neither accepts a stored remote endpoint. The
shell remains local by ADR-0023; pointing it at the hosted domain is a separate
product decision.

---

## 2. Where the app points

### 2.1 The value table

| Case | Value | Where it lives | What reads it | Fallback when absent |
| --- | --- | --- | --- | --- |
| UI served by the service | `https://<domain>` appears only in the browser's address bar and in the service's allow-list; the bundle stores no URL | `API_BASE = ''` in `web/src/api/base.ts`; relative paths in `web/src/api/client.ts` | every fetch in `web/src/api/client.ts` | the page origin is whatever served the bundle; with no proxy that is `http://127.0.0.1:8000` |
| Service bind | `127.0.0.1:8000` | defaults in `src/labcairn/api/bind.py`; overridable by `serve --host/--port` | `serve` and `create_app` | `DEFAULT_BIND_HOST`, `DEFAULT_BIND_PORT` |
| Public origin | `https://<domain>` | `serve --origin` (or the service unit that carries it) | `_resolve_origins` -> `OriginPolicy.for_service` | only the service's own origin and the two Vite dev origins are allowed (`DEVELOPMENT_ORIGINS` in `src/labcairn/cli/commands.py`); a request carrying the public origin is refused with `origin_refused` |
| Packaged shell | the local child's origin | `ServiceStarting.origin`, parsed by `shell/src/service-supervisor.mjs` | `shell/src/main.mjs` (`allowedOrigins`, `pageUrl`) | always local: the shell spawns the child; there is no endpoint setting |
| Split-origin future | no value exists | `web/src/api/base.ts` has no production override | n/a | not supported; see 1.2 |

### 2.2 The web UI when the service serves it

The bundle is a static directory. `serve --static-dir web/dist` mounts it at
`/`, and every API path is requested relative to the page. In a built bundle
`import.meta.env.DEV` is false, so `API_BASE` is `''`; in development Vite
serves the page at `http://127.0.0.1:5173` and proxies `/api` to the service,
stripping the prefix and changing nothing else (`web/vite.config.ts`; the
proxy leaves `Origin` untouched by construction, and a test reads those
settings back). The development origins are always in the service's
allow-list because `_resolve_origins` seeds them.

Behind the domain nothing in the bundle changes. The browser loads
`https://<domain>/`, the service (through the proxy) serves `index.html`, and
the page's fetches are same-origin. The proxy must forward paths unchanged;
in particular it must not strip or add a prefix, because the built bundle
addresses the API at the origin root.

### 2.3 The service bind and the public origin

The bind address is a defence, not an inconvenience: `bind.py`'s module
docstring records why a name is refused as well as a non-loopback address
(`localhost` is resolved by something outside the program, and the claim
"reachable from nowhere else" is a claim about an address). Shape A keeps
that defence intact: the service never listens on a public interface, and the
proxy is the only ingress.

In local-first mode, the public origin is a separate fact and `--origin` is
where it is stated. In hosted mode it comes from `LABCAIRN_DOMAIN` and
`LABCAIRN_ALLOWED_ORIGINS` instead. The guard compares the `Origin` header by
exact string equality (`OriginPolicy.permits`). Consequences:

* `https://labcairn.example.com` matches a browser sending
  `Origin: https://labcairn.example.com`. A trailing slash, path, non-HTTPS
  scheme or non-443 port is refused at start-up.
* The service's own origin remains `http://127.0.0.1:<port>`; the public
  origin is an extra origin. `GET /health` lists both, which is how an
  operator confirms the configuration took effect. In hosted mode the health
  response carries an empty `task_id`, because the task is selected per
  organization rather than process-wide.

### 2.4 The packaged shell

The shell points at the origin the child service reports. The value is
produced by `_service_report` in `src/labcairn/cli/commands.py`
(`own_origin(host, port)`), printed as the `ServiceStarting` JSON line, and
consumed by the supervisor and then `main.mjs`. The shell's own configuration
file carries where the backend is (`cliPath`) and which workspace it serves
(`workspace`); the optional `staticDir` and `port` come from the environment,
and `staticDir` may also be derived from the packaged bundle's location. The
file carries no endpoint.

Fallback behaviour, stated exactly: with no `shell-env.json` and no
environment variables, the shell refuses to start (`cliPath` and `workspace`
are required). With them supplied, it always starts a local child; there is
no configuration under which it loads a remote origin. Section 8 records that
as an owner decision.

### 2.5 The future case: UI from the domain, service behind it

There are two readings of this case, and only one is supported:

1. **The domain serves the UI and proxies the API paths to the service.**
   This is Shape A with the proxy also able to serve static files. The service
   can keep `--static-dir` or not; either way the origin is one, and the
   client needs no change. Supported today, although the simplest form is to
   let the service serve the bundle and make the proxy a pass-through.
2. **The UI is on a different origin from the API.** Not supported, for the
   reasons in 1.2. It would require a production API base, CORS, and a
   decision that the UI origin may read the session token. Section 3.5 gives
   the minimum CORS policy if that decision is ever taken.

---

## 3. Authentication over the domain

### 3.1 The guards and the account session

The flow retains the three transport guards in a fixed order:

1. **Bind** - `src/labcairn/api/bind.py`, `ensure_loopback`.
2. **Origin** - `src/labcairn/api/guards.py`, `OriginPolicy`. A request that
   carries an `Origin` not in the allow-list is refused with 403
   `origin_refused`, whatever it asks for. A request with no `Origin` is
   permitted, unless the fetch metadata says it is a cross-site non-navigation
   load, which is refused with 403 `cross_site_refused`.
3. **Service session** - `src/labcairn/api/session.py`. The startup token is
   written beneath the deployment's `accounts-workspace` and required on every
   mutation. It is not the person's session.

Hosted tenant data adds a fourth boundary: the account session. The browser
receives it in an `HttpOnly`, `SameSite=Strict` cookie; a non-browser caller
uses `X-Labcairn-Session`. `AccountsService.authenticate` resolves that token
against the deployment-wide `accounts.db`, validates expiry and revocation, and
reads the account's organization membership. Every route that needs tenant
data then opens only that organization's store. A missing session is refused
with 401 `session_missing`, not answered from the local bootstrap workspace.
`GET /session` still returns only the service token; account sign-in returns
the account session once and never prints it in a service-start report.

### 3.2 What changes when TLS terminates at the proxy

Only one value changes in the service: the public origin must be added to the
allow-list. Everything else is transport:

* The proxy terminates TLS; the service speaks plain HTTP on loopback. The
  token crosses the network only inside the TLS connection between browser
  and proxy. The proxy-to-service hop is loopback and never leaves the host.
* The proxy must forward the `Origin` header unchanged. Nginx and Caddy do
  this by default; an explicit rewrite or a "set Origin to the upstream" rule
  would make the guard vacuous. The Vite proxy documents the same rule for
  development (`web/vite.config.ts`).
* The service does not read `X-Forwarded-For`, `X-Forwarded-Proto` or `Host`;
  it does not need them. Do not rely on the proxy to authenticate by IP
  headers the service never checks.
* The token's file path is unchanged: `<workspace>/.labcairn/session-token`
  on the server. It is a server filesystem secret; the browser never reads
  the file, only the value returned by `GET /session`.

### 3.3 Two secrets, two carriers

The service token and the account session are separate and are not
interchangeable:

| Secret | Carrier | Lifetime and purpose |
| --- | --- | --- |
| Service token | `Authorization: Bearer <token>` | minted at startup; authorizes mutations on the local API door |
| Account session | `X-Labcairn-Session`, or the `labcairn_session` cookie for browsers | idle and absolute expiry from the account rules; identifies the organization for tenant data |

The account cookie is `HttpOnly`, `SameSite=Strict`, same-origin and `Secure`
in hosted mode. It is created only for a request carrying an `Origin`; a
non-browser caller receives
the token once in the sign-in response and sends the header. The service token
never becomes the person's identity. A mutation still needs the service
token, and hosted tenant reads and writes additionally need the account
session. A 401 `session_missing` means the latter was not presented;
`session_required` still means the former was missing.

### 3.4 The origin checks: what the public origin changes

* The service's own origin stays `http://127.0.0.1:<port>`.
* In hosted mode the public origin comes from the validated environment;
  `--origin` is not consulted. Every request with a foreign `Origin` is
  refused, including `GET /session`.
* Same-origin requests from the page may carry no `Origin` at all. Those are
  permitted, subject to the account-session boundary for tenant data. This is
  also why the proxy must not invent an `Origin` for requests that lack one.
* The fetch-metadata strengthening stays in force and is harmless for the
  hosted page: the browser classifies its own requests as `same-origin`.
* The two Vite development origins remain in the local-first allow-list
  because `_resolve_origins` always seeds them. Hosted mode does not seed
  them; only the validated environment's origins are added.

### 3.5 CORS: none in Shape A, and the minimum policy if the split is ever taken

In Shape A the page and the API share one origin, so no CORS header is needed
or sent. The service deliberately sends none (`get_session`'s docstring).

If a future split origin is approved, the minimum policy is:

* `Access-Control-Allow-Origin: https://app.example.com` (the exact origin,
  never `*`), and `Vary: Origin`;
* `Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS`;
* `Access-Control-Allow-Headers: Authorization, Content-Type`;
* `Access-Control-Max-Age: 600`;
* no `Access-Control-Allow-Credentials`, because there are no cookies;
* no `Access-Control-Expose-Headers` beyond the defaults.

The app origin must also be in the service's `extra_origins`, or the guard
refuses the request before CORS is consulted. And the decision includes a
trust statement: any origin that can read `GET /session` holds the token, so
the app origin becomes a holder of the workspace's write credential.

### 3.6 What the token is not, and why no new auth scheme is designed

The token is a same-origin secret that stops a page on another site from
driving the service and stops an origin-less request from mutating it. It is
**not** a user identity and the service has no user model: one service
process serves one workspace, and every client that can reach the origin can
ask `GET /session` and receive the token. Locally that is the point. On a
public domain it means the origin itself is the access boundary.

The card's instruction is to keep the existing scheme unless it cannot work.
It can work, exactly as designed, provided the deployment supplies the
missing layer: **who is allowed to reach the origin at all**. That layer
belongs in front of the service, not inside it, because:

* adding users, sessions and roles to the product is a product decision far
  beyond a connection configuration, and the tree has no user model to extend;
* the proxy is where TLS, client certificates and enterprise SSO already
  live.

So the server checklist requires one of: a cookie-based SSO/forward-auth
session, mutual TLS, a VPN or an IP allow-list. It specifically warns against
HTTP Basic on the same origin: the page's mutating fetches already set
`Authorization: Bearer <token>`, and an explicit `Authorization` header
replaces the browser's cached Basic credentials, so the proxy would see the
app token rather than the user's. Use a cookie-based gate, mTLS, a network
boundary, or a separate hostname for the authenticated entrance.

`docs/THREAT-MODEL.md` states that the current model assumes no network route
reaches the product, and lists the same-machine attacker as not defended
against. A public domain is a new trust boundary and an amendment to that
document; section 8 lists it as an owner decision.

---

## 4. Model providers over the network

### 4.1 The file and its reader

Providers are configured per workspace in `<workspace>/providers.json`, where
`<workspace>` is the selected root the service was started with
(`context.workspace.selected_root`). The constant is `PROVIDERS_FILE_NAME` in
`src/labcairn/providers/authorisation.py`; the loader is
`load_providers_config` in `src/labcairn/providers/credentials.py`. The
top-level shape is:

```json
{
  "providers": {
    "<name>": { "protocol": "...", "model": "...", "...": "..." }
  },
  "model_suggestions": { "provider": "...", "destination": "...", "...": "..." }
}
```

`load_providers_config` is strict: the top level must carry a `providers`
object, and each entry's unknown keys are refused
(`ProviderSettings.from_mapping`), because a misspelled key is a setting that
silently does not apply. A missing file raises `MissingCredentialError`;
malformed JSON raises `ValueError`. The CLI reads the file to wire the real
suggestion backend
(`src/labcairn/cli/commands.py`, `model_suggestion_backend` and
`_real_suggestion_backend`); the API reads the authorisation record to decide
whether the desk may offer real mode
(`GET /review/authorisation`, `src/labcairn/api/routes.py`).

### 4.2 The fields, with defaults

`ProviderSettings` in `src/labcairn/providers/credentials.py`:

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `protocol` | `"anthropic"`, `"openai"`, `"openai_compatible"` | required | the wire dialect (`Protocol`) |
| `model` | string | required, non-blank | the provider's model identifier |
| `base_url` | string | OpenAI and Anthropic have documented defaults (`DEFAULT_BASE_URLS`); required for `openai_compatible` | the endpoint root |
| `credential_env` | string | absent | the **name** of an environment variable holding the key |
| `credential_file` | path | absent | a file holding the key; surrounding whitespace is stripped |
| `timeout_s` | number | `60.0` | per-request timeout handed to the HTTP client |
| `max_output_tokens` | positive integer | absent (provider default) | per-request output ceiling; a non-integer is refused, not coerced |
| `probed` | boolean | `true` | `false` declares the entry unprobed (ADR-0002 override) |

`credential_env` and `credential_file` are tried in that order
(`load_credential`); if neither yields a value, `MissingCredentialError` is
raised. There is no third source: no keyring, no prompt, no OAuth flow.

The endpoint for `openai_compatible` has no default on purpose: the project
does not know the host. `ProviderSettings.__post_init__` refuses an
`openai_compatible` entry without `base_url`.

### 4.3 One example entry per protocol (placeholders)

Anthropic:

```json
"anthropic-main": {
  "protocol": "anthropic",
  "model": "claude-sonnet-5-5",
  "base_url": "https://api.anthropic.com/v1",
  "credential_env": "LABCAIRN_ANTHROPIC_KEY",
  "timeout_s": 90,
  "max_output_tokens": 4096
}
```

OpenAI:

```json
"openai-main": {
  "protocol": "openai",
  "model": "<your-openai-model>",
  "credential_env": "LABCAIRN_OPENAI_KEY",
  "timeout_s": 60,
  "max_output_tokens": 4096
}
```

OpenAI-compatible (the operator's own gateway):

```json
"gateway": {
  "protocol": "openai_compatible",
  "model": "<the-model-the-gateway-serves>",
  "base_url": "https://models.example.com/v1",
  "credential_file": "D:/srv/labcairn/credentials/gateway.key",
  "timeout_s": 60,
  "max_output_tokens": 2048,
  "probed": false
}
```

The complete example is saved outside the repository at
`E:/labcairn-local/networking-2026-12-10/providers.example.json`.

### 4.4 The key never enters the tree, a record, or the UI

The rule, and the mechanisms that hold it:

* **The key is not in `providers.json`.** The file names a variable or a path.
  The value lives in the service environment or in a file outside the
  repository.
* **The value is a `Credential`, not a string.**
  `src/labcairn/providers/credentials.py` gives it a redacted `repr`, hashes
  it on a salted fingerprint and exposes it only through `reveal()`, so an
  accidental format, traceback or validation dump cannot print it.
* **The API never serves it.** `GET /review/authorisation` composes the
  provider name, the model and the expiry, and never reads
  `credential_env`/`credential_file` into the answer.
* **Base URLs are sanitised before logging or fingerprinting.**
  `sanitised_base_url` strips userinfo (`https://user:key@host`) and the
  query string, because both are common places to put a key.
* **No record carries a key.** This document, the example files, commit
  messages and acceptance records carry placeholders only.

The same rule applies to the deployment: `providers.json` may be readable by
the service user, but it should not be group- or world-readable; the
credential file should be mode 0600 and owned by the service user; the
credential directory must not be inside the static bundle, the repository, or
anything the proxy serves.

### 4.5 The authorisation record

Real-model suggestion runs additionally require the `model_suggestions`
record at the top level of `providers.json`. `read_authorisation_record` in
`src/labcairn/providers/authorisation.py` accepts a closed set of fields
(`provider`, `destination`, `subject_ref`, `granted_by`, `granted_at`,
`expires_at`, `scope`, `grant_id`); the first five are required. A record
that is missing, malformed, carries an unknown field, or still says
`"TBD by owner"` authorises nothing. The record names the provider entry; the
key stays in that entry's credential source.

### 4.6 Egress

The service makes outbound HTTPS requests to the provider endpoints named in
`base_url` (or the documented defaults). The server's firewall must allow
outbound 443 to those hosts, and need not allow anything else. If the
provider is reached through an enterprise gateway, that gateway's base URL is
the value in `base_url`; no proxy variable is read by the service, so the
proxy must be configured at the network level.

---

## 5. Server-side checklist

This is a checklist, not a deployment script. Each item names what must be
true and, where it matters, why.

**Host and process**

- [ ] The proxy and the service run on the same host, or the service is
      reached over a loopback tunnel. The service cannot bind a non-loopback
      address; `ensure_loopback` refuses at start-up.
- [ ] The service user is a dedicated account that owns the workspace and the
      credential files and has no interactive login.
- [ ] The workspace directory is initialized (`labcairn init`), has a current
      task (`serve` refuses to start without one), and is writable by the
      service user only.
- [ ] The store `labcairn.db` and its `.labcairn/` directory are on a local
      filesystem with normal permissions; `.labcairn/session-token` is 0600.

**Reverse proxy and TLS**

- [ ] The proxy listens on 443, terminates TLS, and forwards to
      `http://127.0.0.1:8000`. Port 8000 is not reachable from the network.
- [ ] The certificate is valid for the domain, and renewal is automated. The
      TLS terms (certificate source, minimum version, HSTS) are the owner's
      decision (section 8).
- [ ] The proxy forwards the `Origin` header unchanged. It does not add one
      where none was sent and does not rewrite one that was.
- [ ] The proxy does not buffer `/events/stream`. The stream sets
      `X-Accel-Buffering: no`, which nginx honours; other proxies need an
      equivalent setting. A buffered event stream looks like a hung page.
- [ ] The proxy does not strip or add a path prefix. The built bundle
      addresses the API at the origin root.
- [ ] The proxy passes request and response bodies, headers and status codes
      unchanged; timeouts are longer than the longest request the service
      answers, which can include a provider call bounded by `timeout_s`.

**Origin configuration**

- [ ] The service is started with
      `--origin https://<domain>` (the exact origin, no path, no trailing
      slash, default port omitted).
- [ ] `GET /health` lists the public origin, the service's own origin, and
      the two development origins. If the public origin is absent, the flag
      did not reach the service.
- [ ] The proxy does not serve any other hostname that forwards to the same
      service without being in the allow-list.

**Identity and access**

- [ ] The proxy implements authentication, because the product has none:
      cookie-based SSO/forward-auth, mutual TLS, a VPN, or an IP allow-list.
      Do not use HTTP Basic on the same origin: the app's
      `Authorization: Bearer` header replaces the browser's Basic credentials
      on every mutating fetch (section 3.6).
- [ ] The authentication covers every path, including `GET /session`, the UI
      bundle and the event stream. `GET /session` hands out the token to any
      client that reaches it.
- [ ] The proxy passes the app's `Authorization: Bearer <token>` header
      through unchanged. A proxy that consumes `Authorization` for its own
      authentication silently turns every mutation into a 401.
- [ ] The deployment is single-user or otherwise treats every authenticated
      client as the same workspace owner. The product has no per-user
      separation.
- [ ] One service process per workspace. The store is SQLite and the
      workspace is one process's; a second service against the same
      workspace is a second writer.

**Files and secrets**

- [ ] `providers.json` lives at `<workspace>/providers.json`, is readable by
      the service user, and is not served by the proxy.
- [ ] Credential files live outside the repository, outside the static
      bundle, and outside any directory the proxy serves; mode 0600.
- [ ] The workspace tree (`materials/`, `output/`, `.labcairn/`,
      `labcairn.db`) is not served by the proxy and not exposed by any other
      service on the host.
- [ ] Logs do not contain the token or a key. The service's own logging is
      quiet (`uvicorn ... access_log=False` in `src/labcairn/api/app.py`);
      the proxy's log format includes the URL, so no token is ever put in a
      query string (the client never does).

**Backup and recovery**

- [ ] Back up `labcairn.db` (plus `-wal`/`-shm` if present), the workspace
      configuration (`.labcairn/workspace.json`, `policy.json`),
      `providers.json`, `materials/` and `output/`. The session token is
      regenerated at every start and needs no backup.
- [ ] The backup is taken with the service stopped or through SQLite's
      backup mechanism, not by copying a live database file.
- [ ] Credential files are backed up separately under the owner's secret
      policy, or reissued after a restore; they are not part of the workspace
      backup.

**Operational**

- [ ] The service's stdout/stderr is drained to a bounded file. This is the
      same rule the shell follows (`shell/src/service-supervisor.mjs`): a
      writer blocked on a full, unread pipe stops serving.
- [ ] The service is restarted by a supervisor (systemd or equivalent) and
      starts with the same `--workspace`, `--port`, `--origin` and
      `--static-dir` every time.
- [ ] Time is synchronized (TLS validity, `granted_at`/`expires_at`
      comparisons).

---

## 6. What the service exposes, and what must not be exposed

**Reachable through the proxy (and therefore through its authentication):**

| Path | What it is | Notes |
| --- | --- | --- |
| `/` and the bundle's assets | the built workbench (`--static-dir`) | served by `StaticFiles`; only this directory is mounted |
| `GET /health` | liveness and the allow-list | no token, no secret; safe for a probe; it does expose the task id and the origins, so keep it behind the proxy's auth or probe it on loopback |
| `GET /session` | the token and the token file's path | the one response carrying the token; origin-confined, no CORS, `nosniff` |
| the API routes | task, review, events, providers-related reads | reads need no token; mutations need `Authorization: Bearer` |
| `GET /events/stream` | the server-sent event stream | must not be buffered by the proxy |

**Must not be exposed, through the proxy or any other listener:**

- the workspace tree at all, including `materials/` (the material library),
  `output/`, and the workspace root;
- `<workspace>/.labcairn/`, especially `session-token`, `workspace.json` and
  `policy.json`;
- `<workspace>/providers.json`;
- the credential directory and every credential file;
- `labcairn.db` and its journal files;
- backups, service logs, and the proxy configuration (it may contain paths
  and authentication material).

The service does not serve the workspace: the only static mount is
`--static-dir`, and no route reads arbitrary workspace files. The exposure
risk is therefore not in the service; it is in a proxy configured with a
document root, an autoindex, or a path alias that points at the workspace.
Keep the static bundle in its own directory and point the proxy at the
service, not at the filesystem, for everything else.

`GET /health` deserves one sentence: it is deliberately dull and carries no
secret, but it does say which task is served. On a public origin, either put
it behind the proxy's authentication or restrict it to the load balancer's
source address.

---

## 7. The example configuration, outside the repository

Two files are saved at `E:/labcairn-local/networking-2026-12-10/`:

- `providers.example.json` - a complete `providers.json` with one entry per
  protocol and the `model_suggestions` record left as a draft
  (`"TBD by owner"`), so it authorises nothing until filled. It carries no
  key.
- `connection.example.json` - the deployment parameter sheet. It is not read
  by the application; it lists the values the service flags and the proxy
  configuration must carry, so the person configuring the server has one
  place to fill in.

The parameter sheet is retained as the original deployment worksheet. The
hosted implementation maps its values as follows:

| Sheet field | Carried by | Consumed by |
| --- | --- | --- |
| `service.workspace` | local mode only: global `--workspace <dir>` | `_require_workspace`, `ApplicationContext` |
| `service.bind_host` | `serve --host` | `_check_host`, `create_app` (loopback only) |
| `service.bind_port` | `serve --port` | `_check_port`, `own_origin` |
| `service.public_origin` | hosted: `LABCAIRN_DOMAIN` + `LABCAIRN_ALLOWED_ORIGINS`; local: `serve --origin` | `NetworkingConfiguration`, `OriginPolicy` |
| `service.static_dir` | `serve --static-dir` | `_resolve_static_dir`, `_mount_workbench` |
| `service.hosted_root` | `LABCAIRN_HOSTED_ROOT` | `hosted_context`, `HostedStores`, central `models.json` |
| `service.tls_mode` | `LABCAIRN_TLS_MODE=proxy` | `NetworkingConfiguration`; TLS itself is the proxy's |
| `service.providers_path` | hosted: `<hosted-root>/models.json`; local: `<workspace>/providers.json` | model registry and backend wiring |
| `service.token_path` | derived at start-up | `write_token_file`; printed by `serve` |
| `proxy.*` | the proxy's own configuration | the proxy |

The hosted service command, with placeholder values:

```powershell
$env:LABCAIRN_HOSTED_ROOT = '<deployment-root>'
$env:LABCAIRN_DOMAIN = 'labcairn.example.com'
$env:LABCAIRN_TLS_MODE = 'proxy'
$env:LABCAIRN_ALLOWED_ORIGINS = 'https://labcairn.example.com'
labcairn serve --host 127.0.0.1 --port 8000 --static-dir <built-bundle> --json
```

`--workspace` is ignored in hosted mode. The command still binds loopback and
speaks HTTP; the owner's proxy terminates TLS. The local-first command is
unchanged and still uses `--origin`.

---

## 8. Decisions the owner must make

1. **The domain.** Which hostname, and whether it is a subdomain of an
   existing site (for example `labcairn.example.com`).
2. **TLS terms.** Certificate source and renewal (an ACME client, a corporate
   CA, or a purchased certificate), minimum TLS version, HSTS or not.
3. **The identity layer.** Which of cookie-based SSO/forward-auth, mutual TLS,
   VPN, or IP allow-list the proxy will use. This is the decision that
   replaces the product's missing user model; HTTP Basic is not among the
   options for the reason in 3.6.
4. **The CORS origin, only if a split deployment is wanted.** The recommended
   answer is to keep one origin; if the owner wants the UI and API on
   different origins, name the UI origin and accept that it may read the
   session token.
5. **Whether the packaged shell should be able to point at the hosted
   service.** This amends ADR-0023 and AC-1 and exposes the preload surface
   to remote content; it needs a product decision and a separate card, not a
   configuration field.
6. **Whether the public origin is pinned in a service unit file** (the
   supervisor's configuration) or passed on the command line each time. The
   value is the same; the file is the durable form.
7. **The threat-model amendment.** `docs/THREAT-MODEL.md` currently assumes no
   network route reaches the product. Exposing it through a domain changes
   that assumption; the document should be amended before the deployment is
   called accepted.

---

## 9. What this does not claim

- No live domain, certificate, proxy or server was tested. Every statement is
  read from the tree at the commit named at the top, or is a requirement on a
  component that is not in the tree (the proxy).
- No deployment script is provided; the checklist is deliberately prose.
- No key, token value, certificate or credential content appears in this
  record or in the example files. The example files carry placeholders and a
  draft authorisation record that authorises nothing.
- The split-origin shape is not claimed to work; it is described, priced in
  changes, and left as a decision.
- The packaged shell is not claimed to reach a remote service; it is
  explicitly local by ADR-0023, and the change is listed as an owner
  decision.
- The service is not claimed to provide user authentication, multi-user
  separation, or per-user permissions. It provides one workspace and one
  session token, and the deployment supplies the rest.

---

## Appendix A: read-path index

| Value or behaviour | File | Symbol |
| --- | --- | --- |
| loopback defaults and refusal | `src/labcairn/api/bind.py` | `DEFAULT_BIND_HOST`, `DEFAULT_BIND_PORT`, `ensure_loopback`, `own_origin` |
| service construction, token, static mount | `src/labcairn/api/app.py` | `create_app`, `_mount_workbench`, `serve` |
| origin and session guards | `src/labcairn/api/guards.py` | `OriginPolicy`, `GuardRefusal` |
| token mint, file, header parsing | `src/labcairn/api/session.py` | `mint_token`, `write_token_file`, `read_bearer` |
| hosted networking environment | `src/labcairn/networking.py` | `NetworkingConfiguration.from_environment` |
| physical organization stores | `src/labcairn/hosted/stores.py` | `HostedStores.store`, `workspace_root`, `current_task`, `select_task` |
| tenant request resolution | `src/labcairn/api/request_context.py` | account authentication, organization identity, tenant context |
| workspace adoption | `src/labcairn/hosted/migration.py` | `adopt_workspace` |
| health and session responses | `src/labcairn/api/routes.py` | `get_health`, `get_session`, `get_event_stream` |
| serve flags and origin validation | `src/labcairn/cli/commands.py` | `serve`, `_check_host`, `_check_port`, `_resolve_origins`, `_check_origin`, `_resolve_static_dir`, `_service_report` |
| service starting model | `src/labcairn/cli/models.py` | `ServiceStarting` |
| workspace file names | `src/labcairn/cli/workspace.py` | `CONFIG_DIR_NAME`, `CONFIG_FILE_NAME`, `SESSION_TOKEN_FILE_NAME` |
| providers file and loader | `src/labcairn/providers/credentials.py` | `load_providers_config`, `ProviderSettings.from_mapping`, `load_credential` |
| authorisation record | `src/labcairn/providers/authorisation.py` | `PROVIDERS_FILE_NAME`, `MODEL_SUGGESTIONS_KEY`, `read_authorisation_record` |
| web API base and path guard | `web/src/api/base.ts`, `web/src/api/client.ts` | `API_BASE`, `apiUrl`, `assertRelativePath` |
| web token holder | `web/src/api/session.ts` | `holdSessionToken`, `sessionToken`, `forgetSessionToken` |
| dev proxy | `web/vite.config.ts`, `web/src/api/mount.ts` | `DEV_API_BASE`, the `server.proxy` settings |
| shell configuration | `shell/src/config.mjs`, `shell/src/shell-env.mjs`, `shell/shell-env.template.json` | `resolveRunConfig`, `SHELL_ENV_FILE` |
| shell service origin and navigation | `shell/src/main.mjs`, `shell/src/service-supervisor.mjs`, `shell/src/window-security.mjs` | `boot`, `ServiceSupervisor.start`, `isAllowedUrl` |

## Appendix B: proxy behaviour, illustrative fragments

These fragments show the behaviours the checklist requires; they are not a
deployment script. Substituting a real domain and certificate path is the
operator's job.

Caddy:

```
labcairn.example.com {
  tls <certificate-source>
  forward_auth <auth-service> {
    copy_headers Remote-User
  }
  reverse_proxy 127.0.0.1:8000 {
    flush_interval -1
  }
}
```

Nginx:

```
server {
  listen 443 ssl;
  server_name labcairn.example.com;

  # TLS: certificate, key, protocols per the owner's terms.

  location / {
    # auth_request (or an equivalent cookie-based gate) belongs here.
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    # Do not set or rewrite Origin; forward it as received.
    proxy_buffering off;   # for /events/stream in particular
  }
}
```

In both, the upstream is loopback, `Origin` is untouched, and the event
stream is not buffered. The authentication mechanism is whatever decision 3
selects; the fragments show where it goes, not what it is.

## Appendix C: the distinction this record keeps

Three things are easy to conflate and must not be:

1. **The bind address** - `127.0.0.1:8000`. A network fact, enforced by the
   service, unchanged by the deployment.
2. **The public origin** - `https://<domain>`. A browser fact, stated to the
   service with `--origin`, matched exactly against the `Origin` header.
3. **The session token** - a per-start secret, presented as a bearer header
   on mutations. A same-origin capability, not a user identity; the proxy
   supplies the identity layer.

A configuration that names one and assumes another is the failure this record
exists to prevent.
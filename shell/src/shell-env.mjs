/**
 * The packaged shell's own configuration file: the second way a packaged run
 * is told where its backend and its workspace are (T09's supply question,
 * PHASE_3-work-orders.md §17 "Who supplies a packaged run's three environment
 * variables").
 *
 * **The two ways, and why both exist.** Nothing in the installer supplies
 * `LABCAIRN_SHELL_CLI` or `LABCAIRN_SHELL_WORKSPACE` (measured 2026-11-11:
 * the package carries no Python at all, and the variables are read from the
 * environment only). The two candidate supplies are:
 *
 * - **The environment** — a launcher script (or a drilled shortcut) sets the
 *   two variables before the shell starts. `config.mjs` already reads them;
 *   `shell/scripts/labcairn-shell.cmd` is the launcher template.
 * - **The package's own `resources/shell-env.json`** — a file the installer
 *   ships beside the asar, read when the environment names nothing. The
 *   template travels with the build (`shell-env.template.json`); the owner
 *   decides the installed values (O3's supply decision, 2026-11-14, is the
 *   mixed form, and since the frozen backend ships in the package the file
 *   now names both: `cliPath` as `backend/labcairn` — the place
 *   `extraResources` carries the frozen service — and `workspace` in its
 *   installation-relative form).
 *
 * **Precedence is explicit wins.** An environment variable beats the file:
 * the file is the package's default, the environment is the operator's word.
 * A value that is present but neither absolute nor installation-relative is
 * a refusal either way — §4.1's rule ("No cwd guessing") does not bend for a
 * file.
 *
 * **The installation-relative forms.** The file may name its targets
 * relative to the installation itself (`"workspace": "LabCairn-workspace"`
 * means *beside the resources directory, inside the installation*;
 * `"cliPath": "backend/labcairn"` means *under the resources directory*).
 * That is not a working-directory guess: it is anchored to the package's own
 * known location, the same anchoring `resources/web-dist` already uses. In
 * the environment, only absolute paths are accepted.
 *
 * **The workspace may name the user's profile directory** with the `%APPDATA%`
 * prefix (`"%APPDATA%\\@labcairn\\workspace"`). This is the owner's O3
 * decision B (2026-11-15): the workspace lives outside the installation, so
 * an uninstall leaves it behind — the install drill's D17 finding was that
 * an installation-relative workspace is deleted by the uninstaller together
 * with the install directory, which makes "reinstall preserves user data"
 * false for the one directory the product writes its records into. The
 * prefix is the Windows/NSIS convention for *the running user's profile
 * directory*, so the value is absolute in meaning (a different absolute per
 * user, which is what a per-user installer needs) without carrying one
 * machine's path in a shipped file. It is expanded against the `APPDATA`
 * environment variable at resolution time — the same variable the OS sets
 * for every process — and never against a guess.
 *
 * **The frozen backend's installation-relative form.** Since the frozen backend ships
 * inside the package (O3, wired 2026-11-14 at `resources/backend/labcairn`),
 * both fields may name their target the way `resources/web-dist` is named:
 * relative to the installation, never to the working directory. A relative
 * `workspace` resolves beside the resources directory; a relative `cliPath`
 * resolves under the resources directory (`"backend/labcairn"` means
 * `<resources>/backend/labcairn`). Neither form is a cwd guess — §4.1's rule
 * is about the process's working directory, and an installation anchor is
 * derived from where Electron says the package lives, the same anchoring the
 * derived web-bundle path already uses. The *environment* still accepts
 * absolute paths only: the launcher template is copied to the machine and
 * edited there, so its values are machine paths by construction.
 *
 * **Unknown fields are a refusal, not a silent drop.** `parseShellEnv`
 * rejects any field outside the allowlist, and the refusal is
 * deliberate: a mistyped field name (`"cliPath"` spelled `"clipath"`, or a
 * human-note field like the template's former `_comment`) would otherwise
 * be silently ignored, and a packaged run would start with the operator's
 * intended value missing and nothing saying so. Refusing at startup makes
 * the mistake visible where it can be fixed; this is the same
 * "no guessed defaults" posture the rest of the file holds (§4.1). Measured
 * 2026-11-14: `shell-env.template.json` carrying a `_comment` field, if
 * renamed and used as-is, fails startup with `unknown field "_comment"`;
 * the comment was removed from the template the same day.
 *
 * **The hosted service is the third field.** `serviceUrl` names the online
 * service the desktop client loads directly (the owner's 2026-12-26
 * direction: the client is an always-online client like a chat app, and the
 * hosted deployment is where accounts, organizations, projects and material
 * live). When it is present the shell loads that origin and starts no local
 * service; `cliPath` and `workspace` are then optional. The value is an
 * origin — HTTPS for a remote host, HTTP only for loopback — and a path,
 * query, fragment or credential in it is refused rather than guessed at.
 */

import path from 'node:path'

const ALLOWED_FIELDS = ['cliPath', 'serviceUrl', 'workspace']

/**
 * Normalize a service URL to the origin the shell loads.
 *
 * **An origin, not a page.** The shell's navigation guard allows the origin
 * it loaded, and the hosted web app routes itself; a URL with a path would
 * make the allow-list depend on where the page happened to start. A remote
 * host must be HTTPS; plain HTTP is accepted only for loopback, which is the
 * local synthetic hosted service a witness starts.
 */
export function normalizeServiceUrl(value) {
  if (typeof value !== 'string' || value.length === 0) {
    throw new Error('serviceUrl must be a non-empty URL string')
  }
  let parsed
  try {
    parsed = new URL(value)
  } catch {
    throw new Error(`serviceUrl is not a URL: ${JSON.stringify(value)}`)
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    throw new Error(`serviceUrl must be an http(s) URL; got ${parsed.protocol}`)
  }
  if (
    parsed.protocol === 'http:' &&
    parsed.hostname !== '127.0.0.1' &&
    parsed.hostname !== 'localhost'
  ) {
    throw new Error(
      'serviceUrl must use https for a remote host; http is allowed only for loopback',
    )
  }
  if (parsed.username !== '' || parsed.password !== '') {
    throw new Error('serviceUrl must not carry credentials')
  }
  if (parsed.pathname !== '/' && parsed.pathname !== '') {
    throw new Error(`serviceUrl must name an origin, not a path: ${JSON.stringify(value)}`)
  }
  if (parsed.search !== '' || parsed.hash !== '') {
    throw new Error(
      `serviceUrl must name an origin, not a query or fragment: ${JSON.stringify(value)}`,
    )
  }
  return parsed.origin
}

/** The expansion prefix the file's workspace form may name the profile directory by. */
export const APPDATA_PREFIX = '%APPDATA%'

/**
 * Whether a workspace value is the file's profile-relative form: an absolute
 * Windows path written with the `%APPDATA%` prefix the NSIS convention uses.
 * The prefix is expanded against the running user's profile directory, so the
 * value is absolute in meaning — it is a *different* absolute for each user,
 * which is what a per-user installer needs. Case-insensitive on the prefix:
 * NSIS macros and Windows path spellings vary in case, and the convention
 * (`%APPDATA%\@labcairn\workspace`) is a fact about the expansion, not about
 * the letters.
 */
function isProfileRelative(value) {
  return typeof value === 'string'
    && value.length > APPDATA_PREFIX.length
    && value.slice(0, APPDATA_PREFIX.length).toLowerCase() === APPDATA_PREFIX.toLowerCase()
    && /^([\\/][^\\/]|\\)/.test(value.slice(APPDATA_PREFIX.length))
}

function isAbsolutePath(value) {
  return typeof value === 'string' && /^([A-Za-z]:[\\/]|\/)/.test(value)
}

/**
 * Whether a value is the file's installation-relative form: a relative path
 * with at least one directory step, staying inside the installation — never
 * an escape (`..`), never a bare name that could be read as a PATH lookup.
 * `backend/labcairn` is the shape the frozen backend ships as; `labcairn.exe`
 * alone is refused (a PATH lookup is §4.1's guess), and so is anything that
 * climbs out of the installation.
 */
function isInstallationRelative(value) {
  if (typeof value !== 'string' || value.length === 0) return false
  if (isAbsolutePath(value)) return false
  const steps = value.split(/[\\/]/)
  if (steps.includes('..')) return false
  return steps.length >= 2 && steps.every((step) => step.length > 0)
}

/**
 * Parse and validate the contents of a `shell-env.json`.
 *
 * @param text  the file's text
 * @returns {{ cliPath?: string, serviceUrl?: string, workspace?: string }}
 *   only the fields present; `cliPath` is absolute or installation-relative
 *   (resolved by `resolveShellEnvCliPath`), `workspace` may be
 *   installation-relative (resolved by `resolveShellEnvWorkspace`), and
 *   `serviceUrl` is an origin (normalized by `normalizeServiceUrl`).
 */
export function parseShellEnv(text) {
  let parsed
  try {
    parsed = JSON.parse(text)
  } catch (error) {
    throw new Error(`shell-env.json is not valid JSON: ${error.message}`)
  }
  if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('shell-env.json must be a JSON object')
  }
  for (const field of Object.keys(parsed)) {
    if (!ALLOWED_FIELDS.includes(field)) {
      throw new Error(
        `shell-env.json names the unknown field "${field}"; the known fields are ${ALLOWED_FIELDS.join(', ')}. ` +
          'A mistyped field name must be a refusal, not a silent default.',
      )
    }
    if (parsed[field] !== null && typeof parsed[field] !== 'string') {
      throw new Error(
        field === 'serviceUrl'
          ? `shell-env.json's "serviceUrl" must be a URL string or null; ` +
              `got ${JSON.stringify(parsed[field])}.`
          : `shell-env.json's "${field}" must be a path string or null; ` +
              `got ${JSON.stringify(parsed[field])}.`,
      )
    }
    if (field === 'serviceUrl' && typeof parsed[field] === 'string' && parsed[field].length > 0) {
      try {
        normalizeServiceUrl(parsed[field])
      } catch (error) {
        throw new Error(`shell-env.json's "serviceUrl" is not usable: ${error.message}`)
      }
    }
    if (field === 'cliPath' && typeof parsed[field] === 'string'
      && !isAbsolutePath(parsed[field]) && !isInstallationRelative(parsed[field])) {
      throw new Error(
        `shell-env.json's "cliPath" must be an absolute path or an ` +
          `installation-relative path such as "backend/labcairn"; ` +
          `got ${JSON.stringify(parsed[field])}.`,
      )
    }
    // The installation-relative form is one rule for both fields: a workspace
    // that climbs out of the installation (`..`) is the same escape the CLI
    // path refuses, and it is refused here — at the parse every packaged run
    // goes through — rather than at a resolution step a caller could bypass.
    // A single-step name ("LabCairn-workspace") stays legal: the workspace
    // sits beside the resources directory, so it need not name a file. The
    // profile-relative form (`%APPDATA%\...`) is an absolute in meaning, so it
    // passes the same way an absolute path does.
    if (field === 'workspace' && typeof parsed[field] === 'string'
      && !isAbsolutePath(parsed[field]) && !isProfileRelative(parsed[field])
      && parsed[field].split(/[\\/]/).includes('..')) {
      throw new Error(
        `shell-env.json's "workspace" must not climb out of the installation ` +
          `with ".."; got ${JSON.stringify(parsed[field])}.`,
      )
    }
  }
  const result = {}
  for (const field of ALLOWED_FIELDS) {
    if (typeof parsed[field] === 'string' && parsed[field].length > 0) {
      result[field] = parsed[field]
    }
  }
  return result
}

/**
 * Resolve one workspace value, allowing the file's installation-relative
 * form. An absolute value passes through; a relative value is anchored to
 * the installation root (the resources directory's parent), never to the
 * process's working directory.
 *
 * @param value  the workspace string from the file
 * @param resourcesDir  the packaged app's resources directory
 */
export function resolveShellEnvWorkspace(value, resourcesDir, env = {}) {
  if (isAbsolutePath(value)) return value
  if (isProfileRelative(value)) {
    const appData = env.APPDATA
    if (typeof appData !== 'string' || appData.length === 0) {
      throw new Error(
        `shell-env.json's workspace "${value}" names the user's profile directory ` +
          '(%APPDATA%), and no APPDATA value is known to expand it against.',
      )
    }
    // Expand against the APPDATA the environment actually named, with the
    // path module matching that value's own form: the OS gives a Windows
    // path on Windows, and a witness may name a POSIX directory on a POSIX
    // runner. The remainder's separators are normalized to `/` first, which
    // both path modules accept.
    const rest = value.slice(APPDATA_PREFIX.length).replace(/\\/g, '/')
    const anchor = /^[A-Za-z]:[\\/]/.test(appData) ? path.win32 : path.posix
    return anchor.join(appData, rest)
  }
  if (typeof resourcesDir !== 'string' || resourcesDir.length === 0) {
    throw new Error(
      `shell-env.json's workspace "${value}" is relative, and no resources ` +
        'directory is known to anchor it to the installation.',
    )
  }
  // Anchor to the installation root with the path module matching the
  // resources directory's own form: a Windows path resolves as a Windows
  // path even if this code ever runs where `path` is POSIX, so the
  // installation-relative form means the same thing on both.
  const anchor = /^[A-Za-z]:[\\/]/.test(resourcesDir) ? path.win32 : path
  return anchor.resolve(resourcesDir, '..', value)
}

/**
 * Resolve one `cliPath` value, allowing the file's installation-relative
 * form. An absolute value passes through; a relative value is anchored under
 * the resources directory (`"backend/labcairn"` means
 * `<resources>/backend/labcairn`, where the installer carries the frozen
 * backend) — never to the process's working directory.
 *
 * @param value  the cliPath string from the file
 * @param resourcesDir  the packaged app's resources directory
 */
export function resolveShellEnvCliPath(value, resourcesDir) {
  if (isAbsolutePath(value)) return value
  if (typeof resourcesDir !== 'string' || resourcesDir.length === 0) {
    throw new Error(
      `shell-env.json's cliPath "${value}" is installation-relative, and no ` +
        'resources directory is known to anchor it to the installation.',
    )
  }
  const anchor = /^[A-Za-z]:[\\/]/.test(resourcesDir) ? path.win32 : path
  return anchor.resolve(resourcesDir, value)
}

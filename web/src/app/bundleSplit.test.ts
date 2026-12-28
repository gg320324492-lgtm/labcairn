// @vitest-environment node
import { execFileSync } from 'node:child_process'
import { readFileSync, statSync } from 'node:fs'
import { mkdtemp } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, relative } from 'node:path'
import process from 'node:process'
import { gzipSync } from 'node:zlib'

import { describe, expect, it } from 'vitest'

import { filesUnder, packageRoot } from '../test/sourceFiles'

/**
 * The login surface and the workbench are separate chunks.
 *
 * The entry chunk is what an anonymous visitor downloads. The workbench and
 * its views are fetched only after the account gate renders the signed-in
 * child. The budgets are loose enough for ordinary UI growth and tight enough
 * to fail if the workbench is imported back into the entry.
 */
describe('the login/workbench split', () => {
  it('keeps the workbench out of the entry chunk', async () => {
    const outDir = await mkdtemp(join(tmpdir(), 'labcairn-split-'))
    execFileSync(
      process.execPath,
      [join(packageRoot, 'node_modules', 'vite', 'bin', 'vite.js'), 'build', '--outDir', outDir],
      {
        cwd: packageRoot,
        env: { ...process.env, NODE_ENV: 'production' },
        stdio: 'ignore',
      },
    )

    const html = readFileSync(join(outDir, 'index.html'), 'utf-8')
    const entryMatch = html.match(/src="\/assets\/([^"]+\.js)"/)
    expect(entryMatch).not.toBeNull()
    const entryName = entryMatch?.[1] ?? ''
    const entryPath = join(outDir, 'assets', entryName)
    const entry = readFileSync(entryPath)
    const entryGzip = gzipSync(entry)

    const jsFiles = filesUnder(join(outDir, 'assets')).filter((path) => path.endsWith('.js'))
    const workbench = jsFiles.find((path) => /Workbench-[^/]+\.js$/.test(path))
    expect(workbench).toBeDefined()
    expect(relative(outDir, workbench ?? '')).not.toBe(relative(outDir, entryPath))

    // The entry must not carry the workbench's own screens.
    const entryText = entry.toString('utf-8')
    expect(entryText).not.toContain('review-desk')
    expect(entryText).not.toContain('delivery-center')
    expect(entryText).not.toContain('import-desk')

    // The split is what makes the login download smaller than the old single
    // chunk (478,078 B raw / 138,457 B gzip). React's production runtime alone
    // is about 218.8 KB raw / 68.3 KB gzip, so the raw target is a floor plus
    // the login surface, not a 200 KB total.
    expect(entry.byteLength).toBeLessThan(360_000)
    expect(entryGzip.byteLength).toBeLessThan(115_000)
    expect(workbench === undefined ? 0 : statSync(workbench).size).toBeGreaterThan(100_000)
  }, 180_000)
})

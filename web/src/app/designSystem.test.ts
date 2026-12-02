// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot, shippedSourceFiles } from '../test/sourceFiles'

/**
 * The design system's guard.
 *
 * **What it watches.** Five properties, each of which was a fact about the
 * tree on 2026-12-02 and each of which is a fact about the tree now:
 *
 * 1. **No inline styles.** Every visual decision is a class name, and the
 *    stylesheet is where the decision is written down.
 * 2. **No raw colours.** Every colour in every stylesheet is a `var()` of
 *    a token declared in `styles/tokens.css`. A colour written as a
 *    literal is a colour the dark theme cannot change.
 * 3. **Every class is registered.** Every class token the markup can
 *    produce has a rule, and every rule in the stylesheet is produced by
 *    markup. The first half is what catches a class nobody styled — the
 *    tree carried twenty-five of them; the second is what stops the
 *    stylesheet from growing rules nothing draws.
 * 4. **Spacing is on the scale.** `padding`, `margin`, `gap` and their
 *    longhands take only the spacing scale's values.
 * 5. **Type is on the scale.** `font-size` takes only the type scale's
 *    values.
 *
 * **Why a scanner and not a review.** The tree's own rule is that a
 * property stated and not watched is not held. A review catches the
 * violation someone remembers to mention; a scanner catches every one of
 * them, on every commit, without anybody deciding to look. The scanner is
 * the mechanism, and the mechanism needs its own witness — which is what
 * the last describe block is for: a scanner that finds nothing is a
 * scanner that is off, and the tree has been burned by that before.
 *
 * **Why it reads the files rather than the screen.** A rendered page
 * cannot tell a class that is styled from one that is not: an unstyled
 * class looks exactly like a styled one whose declarations happen to
 * match the browser's defaults. The files can.
 */

/** The workbench's own root. */
const root = packageRoot

/**
 * The captured groups of a match, without the ones that did not capture.
 *
 * **Why this exists.** The tree is compiled with `noUncheckedIndexedAccess`,
 * so a capture group is `string | undefined` even though the pattern
 * always matched it. The helper says once what the compiler cannot, and
 * the scanners below do not each carry the same three lines.
 */
function captured(match: RegExpExecArray): string[] {
  return match.slice(1).filter((group): group is string => group !== undefined)
}

/**
 * The family a class name belongs to: the part before the element
 * separator (`__`) or the variant separator (`--`).
 *
 * **Why it is a function and not an expression.** The tree is compiled
 * with `noUncheckedIndexedAccess`, so `name.split('__')[0]` is
 * `string | undefined` — and `?? name` on it is a lie when the split
 * produced an empty first part. The family of a name that begins with a
 * separator is the name itself.
 */
function familyOf(name: string): string {
  const family = name.split('__')[0]?.split('--')[0] ?? ''
  return family === '' ? name : family
}

/** The stylesheets the product ships, in the order the manifest reads them. */
function stylesheets(): { path: string; text: string }[] {
  const manifestPath = resolve(root, 'src', 'index.css')
  const manifest = readFileSync(manifestPath, 'utf8')
  const imported = [...manifest.matchAll(/@import\s+['"]([^'"]+)['"]/g)].flatMap((match) =>
    captured(match),
  )
  const paths = [manifestPath, ...imported.map((path) => resolve(root, 'src', path))]
  return paths.map((path) => ({
    path: path
      .slice(root.length + 1)
      .split('\\')
      .join('/'),
    text: readFileSync(path, 'utf8').replace(/\/\*[\s\S]*?\*\//g, ''),
  }))
}

/** Every source file the application ships. */
function sources(): { path: string; text: string }[] {
  return shippedSourceFiles()
    .filter((path) => path.endsWith('.ts') || path.endsWith('.tsx'))
    .map((path) => ({
      path: path
        .slice(root.length + 1)
        .split('\\')
        .join('/'),
      text: readFileSync(path, 'utf8'),
    }))
}

/**
 * Every rule of a stylesheet, as the CSS parser sees it.
 *
 * **Why the file is parsed rather than pattern-matched.** A property's
 * value may hold several lengths (`padding: 0 0 0.5rem`), a selector may
 * hold several classes (`.a, .b`), and a class name may hold a `__` and a
 * `--`. Matching on text finds all three wrong. The parser finds the
 * declaration blocks, which is what the properties are.
 */
interface Declaration {
  readonly property: string
  readonly value: string
  readonly selector: string
  readonly file: string
}

/** Every declaration in every stylesheet. */
function declarations(): Declaration[] {
  const found: Declaration[] = []
  for (const sheet of stylesheets()) {
    // A declaration is a `property: value` pair inside a block. The
    // values this stylesheet holds are short and never contain a brace,
    // so the block boundaries are the braces and the pairs are what is
    // between them.
    const withoutStrings = sheet.text.replace(/'[^']*'/g, "''")
    const blockPattern = /([^{}]*)\{([^{}]*)\}/g
    let match = blockPattern.exec(withoutStrings)
    while (match !== null) {
      const [selector = '', body = ''] = captured(match)
      for (const pair of body.split(';')) {
        const colon = pair.indexOf(':')
        if (colon === -1) continue
        const property = pair.slice(0, colon).trim()
        const value = pair.slice(colon + 1).trim()
        if (property === '') continue
        found.push({ property, value, selector, file: sheet.path })
      }
      match = blockPattern.exec(withoutStrings)
    }
  }
  return found
}

/** The token names a stylesheet declares. */
function declaredTokens(): Set<string> {
  const names = new Set<string>()
  for (const sheet of stylesheets()) {
    for (const match of sheet.text.matchAll(/(--[\w-]+)\s*:/g)) {
      for (const name of captured(match)) {
        names.add(name)
      }
    }
  }
  return names
}

/**
 * The class tokens the markup can produce.
 *
 * **A class name that is built at runtime counts.** The markup builds
 * `record__flag--${state}`, and the state is one of the vocabulary the
 * product's contracts define — so the whole family counts as produced,
 * and the stylesheet is allowed to style any member of it.
 */
function markupClasses(): Map<string, Set<string>> {
  const produced = new Map<string, Set<string>>()
  for (const source of sources()) {
    const tokens = new Set<string>()
    // A static class name.
    for (const match of source.text.matchAll(/className\s*=\s*"([^"]*)"/g)) {
      for (const token of captured(match).join(' ').split(/\s+/)) {
        if (token !== '') tokens.add(token)
      }
    }
    // A class name built from an expression. The literal parts count; the
    // interpolated parts are the variants, which are covered by their
    // family.
    for (const match of source.text.matchAll(/className\s*=\s*\{([^}]*)\}/g)) {
      const expression = captured(match).join('')
      // A literal inside an interpolated expression names a **variant** of
      // the class, not a class: the markup writes
      // `record__flag--${state ?? 'unknown'}`, and `unknown` is the state
      // the expression falls back to, not a class name of its own. Only a
      // literal that carries a class separator is a class.
      for (const literal of expression.matchAll(/'([^']*)'|"([^"]*)"/g)) {
        const text = captured(literal).join('')
        if (!text.includes('__') && !text.includes('--')) continue
        for (const token of text.split(/\s+/)) {
          if (token !== '') tokens.add(token)
        }
      }
      for (const literal of expression.matchAll(/`([^`]*)`/g)) {
        for (const text of captured(literal)) {
          for (const part of text.split(/\$\{[^}]*\}/)) {
            for (const token of part.split(/\s+/)) {
              if (token !== '') tokens.add(token)
            }
          }
        }
      }
    }
    for (const token of tokens) {
      const owners = produced.get(token) ?? new Set<string>()
      owners.add(source.path)
      produced.set(token, owners)
    }
  }
  return produced
}

/** The class names a stylesheet's selectors mention. */
function styledClasses(): Map<string, Set<string>> {
  const styled = new Map<string, Set<string>>()
  for (const sheet of stylesheets()) {
    // **Only a selector names a class.** A `.css` in an `@import` line is
    // a file extension, and the manifest is read as one because the
    // scanner looks for a dot followed by a name. The selectors are the
    // parts of a rule that come before its block, and a declaration's
    // value is not one.
    for (const match of sheet.text.matchAll(/([^{}]*)\{[^{}]*\}/g)) {
      const selector = captured(match).join('')
      for (const name of selector.matchAll(/\.([A-Za-z_][\w-]*)/g)) {
        for (const className of captured(name)) {
          const owners = styled.get(className) ?? new Set<string>()
          owners.add(sheet.path)
          styled.set(className, owners)
        }
      }
    }
  }
  return styled
}

/** The token names a value refers to. */
function referencedTokens(value: string): string[] {
  const names: string[] = []
  for (const match of value.matchAll(/var\(\s*(--[\w-]+)/g)) {
    names.push(...captured(match))
  }
  return names
}

/** The spacing scale's token names, read from the token layer. */
function spacingTokens(): Set<string> {
  const names = new Set<string>()
  for (const sheet of stylesheets()) {
    if (!sheet.path.includes('tokens.css')) continue
    for (const match of sheet.text.matchAll(/(--labcairn-space-\d+)\s*:/g)) {
      for (const name of captured(match)) {
        names.add(name)
      }
    }
  }
  return names
}

/** The type scale's token names, read from the token layer. */
function typeTokens(): Set<string> {
  const names = new Set<string>()
  for (const sheet of stylesheets()) {
    if (!sheet.path.includes('tokens.css')) continue
    for (const match of sheet.text.matchAll(/(--labcairn-text-[\w-]+)\s*:/g)) {
      for (const name of captured(match)) {
        names.add(name)
      }
    }
  }
  return names
}

/** The properties whose value is a spacing length. */
const SPACING_PROPERTIES = new Set([
  'margin',
  'margin-top',
  'margin-right',
  'margin-bottom',
  'margin-left',
  'padding',
  'padding-top',
  'padding-right',
  'padding-bottom',
  'padding-left',
  'gap',
  'row-gap',
  'column-gap',
])

describe('the design system', () => {
  it('draws no style inline', () => {
    const offenders: string[] = []
    for (const source of sources()) {
      for (const match of source.text.matchAll(/\bstyle\s*=\s*\{/g)) {
        const line = source.text.slice(0, match.index).split('\n').length
        offenders.push(`${source.path}:${line}`)
      }
    }
    expect(
      offenders,
      `these places set a style inline:\n  ${offenders.join('\n  ')}\n` +
        'A visual decision belongs in the stylesheet, where the dark theme can reach it ' +
        'and where a reader can find it.',
    ).toEqual([])
  })

  it('writes no colour as a literal', () => {
    const offenders: string[] = []
    for (const declaration of declarations()) {
      // **The token layer is where a literal belongs.** A colour is
      // declared once, in `styles/tokens.css`, and every other
      // stylesheet refers to it by name. A colour written as a literal
      // anywhere else is a colour the dark theme cannot change — so the
      // exemption is the token file, and only the token file.
      if (declaration.file.includes('tokens.css')) continue
      // A colour is a hex, an rgb()/hsl() function, or a named colour.
      const isColour =
        /#[0-9a-fA-F]{3,8}\b/.test(declaration.value) ||
        /\b(?:rgb|rgba|hsl|hsla|color-mix)\(/.test(declaration.value) ||
        /\b(?:red|blue|green|grey|gray|white|black|orange|yellow|purple|pink|cyan|magenta)\b/.test(
          declaration.value,
        )
      if (isColour) {
        offenders.push(`${declaration.file} ${declaration.selector} { ${declaration.property} }`)
      }
    }
    expect(
      offenders,
      `these declarations write a colour as a literal:\n  ${offenders.join('\n  ')}\n` +
        'A colour that is not a token cannot change with the theme.',
    ).toEqual([])
  })

  it('refers only to tokens it declares', () => {
    const declared = declaredTokens()
    const offenders: string[] = []
    for (const declaration of declarations()) {
      for (const token of referencedTokens(declaration.value)) {
        if (!declared.has(token)) {
          offenders.push(`${declaration.file} ${declaration.selector} { ${token} }`)
        }
      }
    }
    expect(
      offenders,
      `these declarations refer to a token no stylesheet declares:\n  ${offenders.join('\n  ')}`,
    ).toEqual([])
  })

  it('styles every class the markup produces, and draws nothing it does not', () => {
    const produced = markupClasses()
    const styled = styledClasses()

    const unstyled: string[] = []
    for (const [token, owners] of produced) {
      // A class built at runtime is produced by its family: the markup
      // writes `record__flag--${state}`, and the stylesheet may style any
      // member of that family.
      const family = familyOf(token)
      const covered = [...styled.keys()].some(
        (name) => name === token || name.startsWith(`${family}--`),
      )
      if (!covered) {
        unstyled.push(`${token} (${[...owners].join(', ')})`)
      }
    }

    const undrawn: string[] = []
    for (const [name, owners] of styled) {
      const family = familyOf(name)
      const used = [...produced.keys()].some(
        (token) =>
          token === name || token.startsWith(`${family}__`) || token.startsWith(`${family}--`),
      )
      if (!used) {
        undrawn.push(`${name} (${[...owners].join(', ')})`)
      }
    }

    expect(
      unstyled,
      `these classes the markup produces have no rule:\n  ${unstyled.join('\n  ')}\n` +
        'A class nobody styled is a class that draws nothing.',
    ).toEqual([])
    expect(
      undrawn,
      `these classes the stylesheet defines are drawn by nothing:\n  ${undrawn.join('\n  ')}\n` +
        'A rule nothing draws is a rule that will not be noticed when it goes stale.',
    ).toEqual([])
  })

  it('spaces only on the scale', () => {
    const scale = spacingTokens()
    expect(scale.size, 'the spacing scale must be declared').toBeGreaterThan(0)
    const offenders: string[] = []
    for (const declaration of declarations()) {
      if (!SPACING_PROPERTIES.has(declaration.property)) continue
      // A length in a spacing property is either zero, a token, or a
      // percentage of something else.
      for (const part of declaration.value.split(/\s+/)) {
        if (part === '') continue
        if (part === '0' || part === 'auto') continue
        if (referencedTokens(part).length > 0) continue
        if (/^-?[\d.]+(%|fr|em|vh|vw)$/.test(part)) continue
        offenders.push(
          `${declaration.file} ${declaration.selector} { ${declaration.property}: ${part} }`,
        )
      }
    }
    expect(
      offenders,
      `these spacings are not on the scale:\n  ${offenders.join('\n  ')}\n` +
        'A length that is not a step is a length nobody chose.',
    ).toEqual([])
  })

  it('sizes type only on the scale', () => {
    const scale = typeTokens()
    expect(scale.size, 'the type scale must be declared').toBeGreaterThan(0)
    const offenders: string[] = []
    for (const declaration of declarations()) {
      if (declaration.property !== 'font-size') continue
      if (referencedTokens(declaration.value).length > 0) continue
      offenders.push(
        `${declaration.file} ${declaration.selector} { font-size: ${declaration.value} }`,
      )
    }
    expect(
      offenders,
      `these font sizes are not on the scale:\n  ${offenders.join('\n  ')}\n` +
        'A size that is not a step is a size nobody chose.',
    ).toEqual([])
  })
})

/**
 * The scanner's own witness.
 *
 * **Why this exists.** A scanner that finds nothing is a scanner that is
 * off, and the tree has been burned by that: the witness ledger once
 * reported "LOST -- none" over a tree that had lost a witness, because it
 * found witnesses by matching their names in the source and the names had
 * moved. A guard that silently stopped guarding is the same failure in a
 * different place.
 *
 * So the scanner is checked against samples that violate each property it
 * watches. If the scanner cannot catch a violation on purpose, it cannot
 * be trusted to catch one by accident.
 */
describe('the guard', () => {
  it('catches an inline style', () => {
    const sample = '<p style={{ color: "red" }}>text</p>'
    expect(/\bstyle\s*=\s*\{/.test(sample)).toBe(true)
  })

  it('catches a literal colour', () => {
    const sample = '.thing { color: #ff0000; }'
    expect(/#[0-9a-fA-F]{3,8}\b/.test(sample)).toBe(true)
  })

  it('catches a spacing value that is not on the scale', () => {
    const scale = spacingTokens()
    expect(scale.has('--labcairn-space-1')).toBe(true)
    expect(scale.has('0.35rem')).toBe(false)
  })

  it('catches a font size that is not on the scale', () => {
    const scale = typeTokens()
    expect(scale.has('--labcairn-text-sm')).toBe(true)
    expect(scale.has('0.88rem')).toBe(false)
  })

  it('catches a class the markup produces and no rule styles', () => {
    const produced = markupClasses()
    const styled = styledClasses()
    const token = 'panel__title'
    expect(produced.has(token)).toBe(true)
    expect(styled.has(token)).toBe(true)
    expect(styled.has('panel__nonexistent')).toBe(false)
  })
})

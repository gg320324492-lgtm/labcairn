// @vitest-environment node
import { readFileSync } from 'node:fs'
import { relative, resolve } from 'node:path'

import ts from 'typescript'
import { describe, expect, it } from 'vitest'

import { packageRoot, shippedSourceFiles } from '../test/sourceFiles'

/**
 * No screen ships an English sentence in its own markup.
 *
 * **The gap this closes.** `strings.test.ts` holds every string in `TEXT`
 * and `PANELS` to the Chinese-primary rule (ui-spec §8), and it holds it by
 * reading the tables. A sentence written straight into a screen's JSX is in
 * no table, so the rule was green while the packaged build drew `Live data —
 * read from the service's /review routes …` and `Fixture data — …` on
 * `#/review` and `#/apply` (measured 2026-12-08 on the installed app,
 * `docs/acceptance/packaged-ui-2026-12-08.md` §5). A rule about the words a
 * reader sees cannot be held by a test that only reads the file the words
 * were supposed to live in.
 *
 * **How it reads.** Not with a regular expression. The first version of
 * this file matched `>text<`, and on the real tree it matched comparison
 * operators, generics and arrow returns — every `>` and `<` in the code, not
 * only the ones that delimit a text node. So the file is parsed with the
 * TypeScript compiler the build already uses, and the check reads the two
 * places a reader's words can be: a `JsxText` node, and a string literal in
 * a JSX attribute (`aria-label="…"`, which a screen reader speaks).
 *
 * **What counts as a sentence.** Four or more ASCII words with no Han
 * character among them. The threshold is not "any English word": the
 * interface draws ids, hashes, route names and the service's reason codes as
 * they are (ui-spec §8), and a check that refused those would refuse the
 * design. Four words is where a label stops and a sentence begins —
 * `sha256`, `/review`, `arguments_invalid` and `proj-… / ver-…` are one word
 * each under this rule.
 *
 * **The witness must fail for the property.** Restoring the note the
 * packaged build drew is the mutation: it puts English in a text node on a
 * shipped screen, and this file reddens on it. The second case below is the
 * mechanism's own witness — a checker that reads nothing reports nothing.
 */

/** A Han character, by Unicode script rather than by code-point range. */
const HAN = /\p{Script=Han}/u

/** One run of reader-facing text that reads as an English sentence. */
interface Sentence {
  readonly file: string
  readonly line: number
  readonly text: string
}

/**
 * The JSX attributes whose value a reader sees or hears.
 *
 * **A class name is not words.** `className="panel__note review-desk__fixture-note"`
 * is four ASCII tokens and no Han, and the first version of this check
 * called it an English sentence. It is a style hook: nothing renders it, a
 * reader never reads it, and the design system's names are English by
 * definition. So the attribute arm reads only the attributes that reach a
 * reader — the accessible name, the tooltip, the alternative text and the
 * placeholder — and the class name is left to the stylesheet's own tests.
 */
const SPOKEN_ATTRIBUTES = new Set(['aria-label', 'aria-description', 'title', 'alt', 'placeholder'])

/** Whether a run of text reads as an English sentence. */
function readsAsSentence(text: string): boolean {
  const words = text.match(/[A-Za-z][A-Za-z0-9'-]*/g) ?? []
  if (words.length < 4) {
    return false
  }
  // A run that carries Han is a Chinese sentence with an id or a route name
  // in it, which is how the interface draws the service's own names.
  return !HAN.test(text)
}

/** Every reader-facing sentence in one file, with its line. */
function sentencesIn(file: string, source: string): Sentence[] {
  const parsed = ts.createSourceFile(file, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX)
  const found: Sentence[] = []

  const note = (node: ts.Node, raw: string): void => {
    const text = raw.replace(/\s+/g, ' ').trim()
    if (text === '' || !readsAsSentence(text)) {
      return
    }
    const { line } = parsed.getLineAndCharacterOfPosition(node.getStart(parsed))
    found.push({ file, line: line + 1, text })
  }

  const visit = (node: ts.Node): void => {
    if (ts.isJsxText(node)) {
      note(node, node.text)
    } else if (
      ts.isJsxAttribute(node) &&
      SPOKEN_ATTRIBUTES.has(node.name.getText(parsed)) &&
      node.initializer !== undefined &&
      ts.isStringLiteral(node.initializer)
    ) {
      note(node.initializer, node.initializer.text)
    }
    ts.forEachChild(node, visit)
  }

  visit(parsed)
  return found
}

/** One shipped file, read as text. */
function readShipped(path: string): string {
  return readFileSync(resolve(packageRoot, path), 'utf8')
}

describe('the words the screens ship', () => {
  it('carry no English sentence in a screen’s own markup', () => {
    const found = shippedSourceFiles().flatMap((path) =>
      sentencesIn(relative(packageRoot, path).split('\\').join('/'), readShipped(path)),
    )

    expect(found, 'these sentences are drawn in English on a shipped screen').toEqual([])
  })

  it('finds a sentence when one is there', () => {
    // **The detector is a mechanism, and a mechanism needs its own witness.**
    // A checker that reads nothing reports nothing, and a green report over
    // a tree it never looked at is the failure this file exists to prevent.
    const sample = 'const x = <p>Live data — read from the service.</p>\n'
    expect(sentencesIn('sample.tsx', sample)).toHaveLength(1)
    expect(sentencesIn('sample.tsx', 'const x = <p>实时数据</p>\n')).toHaveLength(0)
    // A docstring in English is the repository's language, not a screen's.
    expect(sentencesIn('sample.tsx', '/* Live data — read from the service. */\n')).toHaveLength(0)
    // A code comparison is not a text node, however many `<` and `>` it has.
    expect(sentencesIn('sample.tsx', 'const y = a > b < c ? left : right\n')).toHaveLength(0)
    // An aria-label is spoken to a reader, so it is read too.
    expect(
      sentencesIn('sample.tsx', 'const z = <p aria-label="Read from the service." />\n'),
    ).toHaveLength(1)
  })
})

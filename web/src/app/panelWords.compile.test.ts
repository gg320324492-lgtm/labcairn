// @vitest-environment node
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import ts from 'typescript'
import { describe, expect, it } from 'vitest'

/**
 * A key the English table lacks is a compile error.
 *
 * **Why this is a test and not a type annotation.** `PANELS_EN` is annotated
 * `PanelWords`, and an annotation is a claim about what the compiler will
 * do, not a measurement of it. This file measures it: it takes the real
 * `strings.ts`, removes one key from the English table's object literal,
 * type-checks the result with the real compiler, and expects the compiler
 * to name the missing key. Take the annotation away and the mutated file
 * compiles clean, and this file goes red.
 *
 * **The control is the unmutated file.** The real `strings.ts` is checked
 * first and must produce no diagnostic of its own, so a red second case
 * cannot be the compiler complaining about something else in the file.
 *
 * **Why the compiler is driven in process.** The mutation is made on the
 * syntax tree rather than on the text, so it does not depend on how the
 * table happens to be laid out, and a temporary copy of the source tree is
 * not needed: the program's host answers with the mutated text for this
 * one file and with the real files for everything it imports.
 */

const here = dirname(fileURLToPath(import.meta.url))
const stringsPath = resolve(here, 'strings.ts')
const source = readFileSync(stringsPath, 'utf8')

/** The project's own settings, as far as this one file needs them. */
const OPTIONS: ts.CompilerOptions = {
  target: ts.ScriptTarget.ES2022,
  module: ts.ModuleKind.ESNext,
  moduleResolution: ts.ModuleResolutionKind.Bundler,
  lib: ['lib.es2022.d.ts'],
  strict: true,
  noEmit: true,
  skipLibCheck: true,
  types: [],
  verbatimModuleSyntax: true,
}

/** What the compiler says about `strings.ts` when it is given this text. */
function diagnosticsFor(text: string): string[] {
  const host = ts.createCompilerHost(OPTIONS, true)
  const read = host.getSourceFile.bind(host)
  host.getSourceFile = (fileName, languageVersion, onError, shouldCreate) => {
    if (resolve(fileName) === stringsPath) {
      return ts.createSourceFile(fileName, text, languageVersion, true, ts.ScriptKind.TS)
    }
    return read(fileName, languageVersion, onError, shouldCreate)
  }
  const program = ts.createProgram([stringsPath], OPTIONS, host)
  return ts
    .getPreEmitDiagnostics(program)
    .filter(
      (diagnostic) =>
        diagnostic.file !== undefined && resolve(diagnostic.file.fileName) === stringsPath,
    )
    .map((diagnostic) => ts.flattenDiagnosticMessageText(diagnostic.messageText, '\n'))
}

/** `strings.ts` with the English table's first key removed, and its name. */
function withoutFirstEnglishKey(): { text: string; removed: string } {
  const file = ts.createSourceFile(
    stringsPath,
    source,
    ts.ScriptTarget.ESNext,
    true,
    ts.ScriptKind.TS,
  )
  let literal: ts.ObjectLiteralExpression | undefined
  for (const statement of file.statements) {
    if (!ts.isVariableStatement(statement)) {
      continue
    }
    for (const declaration of statement.declarationList.declarations) {
      if (
        ts.isIdentifier(declaration.name) &&
        declaration.name.text === 'PANELS_EN' &&
        declaration.initializer !== undefined &&
        ts.isObjectLiteralExpression(declaration.initializer)
      ) {
        literal = declaration.initializer
      }
    }
  }
  if (literal === undefined) {
    throw new Error('strings.ts declares no PANELS_EN object literal')
  }
  const [first, ...rest] = literal.properties
  if (first === undefined || !ts.isPropertyAssignment(first)) {
    throw new Error('PANELS_EN carries no property')
  }
  const updated = ts.factory.updateObjectLiteralExpression(literal, rest)
  const transformer: ts.TransformerFactory<ts.SourceFile> = (context) => {
    const visit: ts.Visitor = (node) =>
      node === literal ? updated : ts.visitEachChild(node, visit, context)
    return (root) => ts.visitNode(root, visit) as ts.SourceFile
  }
  const result = ts.transform(file, [transformer])
  const transformed = result.transformed[0]
  result.dispose()
  if (transformed === undefined) {
    throw new Error('the syntax tree was not transformed')
  }
  return { text: ts.createPrinter().printFile(transformed), removed: first.name.getText(file) }
}

describe('the English table', () => {
  it('type-checks as it stands', () => {
    expect(diagnosticsFor(source)).toEqual([])
  })

  it('is a compile error when a key the Chinese table carries is missing', () => {
    const { text, removed } = withoutFirstEnglishKey()

    const messages = diagnosticsFor(text)

    expect(messages.some((message) => message.includes(`Property '${removed}' is missing`))).toBe(
      true,
    )
  })
})

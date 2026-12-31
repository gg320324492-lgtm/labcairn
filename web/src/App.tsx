import { Suspense, lazy, useLayoutEffect } from 'react'
import type { JSX } from 'react'

import { AccountsRoot } from './accounts/AccountsRoot'
import { applyEnglishChoice, readEnglishChoice } from './app/englishState'
import { ErrorBoundary } from './app/ErrorBoundary'
import { TEXT } from './app/strings'

const Workbench = lazy(() =>
  import('./app/Workbench').then((module) => ({ default: module.Workbench })),
)

function WorkbenchLoading(): JSX.Element {
  return (
    <main className="auth-desk" aria-busy="true">
      <div className="auth-stack">
        <div className="auth-sheet">
          <p className="auth-checking" role="status">
            {TEXT.frame.loadingWorkbench}
          </p>
        </div>
      </div>
    </main>
  )
}

/**
 * The workbench.
 *
 * The placeholder that stood here until LC-P1-12 T08 said what the first
 * surface a person actually looks at should be: the local API's answer,
 * drawn.
 *
 * **The workbench is loaded after sign-in.** The login surface is what an
 * anonymous visitor downloads; the workbench and its views are a separate
 * chunk, fetched only when the account gate renders the signed-in child.
 */
export function App(): JSX.Element {
  // **The remembered English layer is restored before the first paint.**
  // Only the settings popover used to write the attribute, so a reload with
  // the choice remembered drew the record panels in Chinese until the
  // popover was opened. Reading the stored choice here puts the page in the
  // state the reader left it in.
  useLayoutEffect(() => {
    const remembered = readEnglishChoice()
    if (remembered !== null) applyEnglishChoice(remembered)
  }, [])

  return (
    <ErrorBoundary>
      <AccountsRoot>
        <Suspense fallback={<WorkbenchLoading />}>
          <Workbench />
        </Suspense>
      </AccountsRoot>
    </ErrorBoundary>
  )
}

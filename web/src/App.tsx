import type { JSX } from 'react'

import { Workbench } from './app/Workbench'
import { AccountsRoot } from './accounts/AccountsRoot'

/**
 * The workbench.
 *
 * The placeholder that stood here until LC-P1-12 T08 said what the first
 * surface a person actually looks at should be: the local API's answer,
 * drawn.
 */
export function App(): JSX.Element {
  return (
    <AccountsRoot>
      <Workbench />
    </AccountsRoot>
  )
}

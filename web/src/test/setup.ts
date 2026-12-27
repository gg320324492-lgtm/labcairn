import { cleanup, configure } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'

// The workbench is a lazy chunk, so the first signed-in render waits for a
// dynamic import; five seconds keeps that wait from being a test of the
// machine while leaving every assertion unchanged.
configure({ asyncUtilTimeout: 5000 })

// `globals: false` in vitest.config.ts, so cleanup must be registered explicitly.
afterEach(() => {
  cleanup()
})

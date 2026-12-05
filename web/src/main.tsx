import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { App } from './App'
import { startThemeSync } from './app/themeState'
import './index.css'

// The page's colour scheme is decided before anything is drawn: the stored
// choice, the shell's published answer and the media query are read here,
// so the first paint is the scheme the reader asked for rather than one the
// page settles into a moment later.
startThemeSync()

const container = document.getElementById('root')

if (container === null) {
  throw new Error('LabCairn web: #root container is missing from index.html')
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

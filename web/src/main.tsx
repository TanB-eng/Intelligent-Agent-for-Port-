import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'

import { AppShell } from './app/AppShell'
import { ErrorBoundary } from './app/ErrorBoundary'
import { discoverRouteDescriptors } from './app/route-registry'

const root = document.getElementById('root')
if (!root) {
  throw new Error('missing #root application mount')
}

createRoot(root).render(
  <StrictMode>
    <ErrorBoundary>
      <BrowserRouter>
        <AppShell routeDescriptors={discoverRouteDescriptors()} />
      </BrowserRouter>
    </ErrorBoundary>
  </StrictMode>,
)

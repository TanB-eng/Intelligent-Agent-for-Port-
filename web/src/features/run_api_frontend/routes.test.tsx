import { describe, expect, it } from 'vitest'

import { routeDescriptors } from './routes'


describe('Module 03 route descriptors', () => {
  it('owns only the approved scenario and overview mounts', () => {
    expect(routeDescriptors.map(({ moduleId, routeId, mountId, path }) => ({ moduleId, routeId, mountId, path }))).toEqual([
      { moduleId: 'module-03-run-api-frontend', routeId: 'run-scenario-console', mountId: 'scenario-console', path: '/scenarios' },
      { moduleId: 'module-03-run-api-frontend', routeId: 'run-port-overview', mountId: 'port-overview', path: '/overview' },
    ])
  })
})

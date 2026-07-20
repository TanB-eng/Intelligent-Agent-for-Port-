import { describe, expect, it } from 'vitest'

import { routeDescriptors } from './routes'


describe('Module 03 route descriptors', () => {
  it('retains only the approved overview mount after scenario handoff', () => {
    expect(routeDescriptors.map(({ moduleId, routeId, mountId, path }) => ({ moduleId, routeId, mountId, path }))).toEqual([
      { moduleId: 'module-03-run-api-frontend', routeId: 'run-port-overview', mountId: 'port-overview', path: '/overview' },
    ])
  })
})

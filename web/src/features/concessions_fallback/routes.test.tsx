import { describe, expect, it } from 'vitest'

import { validateAndSortRouteDescriptors } from '../../app/route-registry'
import { routeDescriptors } from './routes'


describe('Module 06 route descriptors', () => {
  it('is the unique provider for the stable negotiation and report mounts', () => {
    expect(routeDescriptors.map(({ moduleId, mountId, path }) => ({ moduleId, mountId, path }))).toEqual([
      { moduleId: 'module-06-concessions-fallback', mountId: 'negotiation', path: '/negotiation' },
      { moduleId: 'module-06-concessions-fallback', mountId: 'report', path: '/reports' },
    ])
  })

  it('fails deterministically if a legacy provider is reintroduced', () => {
    const legacy = routeDescriptors.map((item) => ({ ...item, moduleId: 'module-05-consensus-selection', routeId: `legacy-${item.routeId}` }))
    expect(() => validateAndSortRouteDescriptors({ module06: { routeDescriptors }, legacy: { routeDescriptors: legacy } })).toThrow(/duplicate mount/)
  })
})

import { describe, expect, it } from 'vitest'

import { validateAndSortRouteDescriptors } from '../../app/route-registry'
import { routeDescriptors as module06 } from '../concessions_fallback/routes'
import { routeDescriptors } from './routes'


describe('Module 08 route handoff', () => {
  it('uniquely supplies both stable mounts while Module 06 supplies none', () => {
    expect(module06).toEqual([])
    expect(routeDescriptors.map(({ moduleId, mountId, path }) => ({ moduleId, mountId, path }))).toEqual([
      { moduleId: 'module-08-reliability', mountId: 'negotiation', path: '/negotiation' },
      { moduleId: 'module-08-reliability', mountId: 'report', path: '/reports' },
    ])
  })

  it('still rejects duplicate providers', () => {
    const duplicate = routeDescriptors.map((item) => ({ ...item, moduleId: 'duplicate', routeId: `duplicate-${item.routeId}` }))
    expect(() => validateAndSortRouteDescriptors({ reliability: { routeDescriptors }, duplicate: { routeDescriptors: duplicate } })).toThrow(/duplicate mount/)
  })
})

import { describe, expect, it } from 'vitest'

import { validateAndSortRouteDescriptors } from '../../app/route-registry'
import { routeDescriptors as module06 } from '../concessions_fallback/routes'
import { routeDescriptors as module09 } from '../evaluation/routes'
import { routeDescriptors } from './routes'


describe('Module 08 route handoff', () => {
  it('retains negotiation while Module 09 uniquely receives reports', () => {
    expect(module06).toEqual([])
    expect(routeDescriptors.map(({ moduleId, mountId, path }) => ({ moduleId, mountId, path }))).toEqual([
      { moduleId: 'module-08-reliability', mountId: 'negotiation', path: '/negotiation' },
    ])
    expect(module09.map(({ moduleId, mountId, path }) => ({ moduleId, mountId, path }))).toEqual([
      { moduleId: 'module-09-evaluation', mountId: 'report', path: '/reports' },
    ])
    expect(validateAndSortRouteDescriptors({ reliability: { routeDescriptors }, evaluation: { routeDescriptors: module09 } })).toHaveLength(2)
  })

  it('still rejects duplicate providers', () => {
    const duplicate = module09.map((item) => ({ ...item, moduleId: 'duplicate', routeId: `duplicate-${item.routeId}` }))
    expect(() => validateAndSortRouteDescriptors({ evaluation: { routeDescriptors: module09 }, duplicate: { routeDescriptors: duplicate } })).toThrow(/duplicate mount/)
  })
})

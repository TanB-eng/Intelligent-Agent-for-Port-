import { describe, expect, it } from 'vitest'

import { validateAndSortRouteDescriptors } from '../../app/route-registry'
import { routeDescriptors } from './routes'


describe('Module 07 route descriptor', () => {
  it('is the unique provider for the stable scenario console mount', () => {
    expect(routeDescriptors.map(({ moduleId, routeId, mountId, path }) => ({ moduleId, routeId, mountId, path }))).toEqual([
      { moduleId: 'module-07-event-parse', routeId: 'event-parse-scenario-console', mountId: 'scenario-console', path: '/scenarios' },
    ])
  })

  it('fails deterministically if the legacy Module 03 provider remains', () => {
    const legacy = routeDescriptors.map((item) => ({ ...item, moduleId: 'module-03-run-api-frontend', routeId: 'legacy-scenario-console' }))
    expect(() => validateAndSortRouteDescriptors({ module07: { routeDescriptors }, legacy: { routeDescriptors: legacy } })).toThrow(/duplicate mount/)
  })
})

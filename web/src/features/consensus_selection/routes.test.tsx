import { describe, expect, it } from 'vitest'

import { routeDescriptors } from './routes'


describe('Module 05 route descriptors', () => {
  it('owns only the negotiation and report mounts', () => {
    expect(routeDescriptors.map(({ mountId, path }) => ({ mountId, path }))).toEqual([
      { mountId: 'negotiation', path: '/negotiation' },
      { mountId: 'report', path: '/reports' },
    ])
    expect(new Set(routeDescriptors.map((item) => item.routeId)).size).toBe(2)
  })
})

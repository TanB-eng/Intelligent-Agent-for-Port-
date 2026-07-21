import { describe, expect, it } from 'vitest'

import { validateAndSortRouteDescriptors } from '../../app/route-registry'
import { routeDescriptors } from './routes'


describe('Module 06 route descriptors', () => {
  it('hands both stable mounts to the later reliability shell', () => {
    expect(routeDescriptors).toEqual([])
  })

  it('does not create a duplicate provider during discovery', () => {
    expect(validateAndSortRouteDescriptors({ module06: { routeDescriptors } })).toEqual([])
  })
})

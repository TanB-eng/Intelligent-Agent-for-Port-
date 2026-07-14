import type { ComponentType } from 'react'
import { describe, expect, it } from 'vitest'

import {
  type RouteDescriptor,
  validateAndSortRouteDescriptors,
} from './route-registry'

const EmptyComponent: ComponentType = () => null

function descriptor(
  moduleId: string,
  routeId: string,
  mountId: RouteDescriptor['mountId'],
  path: RouteDescriptor['path'],
): RouteDescriptor {
  return { moduleId, routeId, mountId, path, Component: EmptyComponent }
}

describe('route descriptor registry', () => {
  it('sorts by module id, route id, and normalized source path', () => {
    const result = validateAndSortRouteDescriptors({
      '..\\features\\zeta\\routes.tsx': {
        routeDescriptors: [
          descriptor('module-zeta', 'route-zeta', 'report', '/reports'),
        ],
      },
      '../features/alpha/routes.tsx': {
        routeDescriptors: [
          descriptor('module-alpha', 'route-alpha', 'scenario-console', '/scenarios'),
        ],
      },
    })

    expect(result.map((item) => item.moduleId)).toEqual([
      'module-alpha',
      'module-zeta',
    ])
  })

  it('rejects duplicate route ids with both modules', () => {
    expect(() =>
      validateAndSortRouteDescriptors({
        'alpha/routes.tsx': {
          routeDescriptors: [
            descriptor('module-alpha', 'shared-route', 'scenario-console', '/scenarios'),
          ],
        },
        'beta/routes.tsx': {
          routeDescriptors: [
            descriptor('module-beta', 'shared-route', 'report', '/reports'),
          ],
        },
      }),
    ).toThrow(/shared-route.*module-alpha.*module-beta/)
  })

  it('rejects two providers for the same mount and path', () => {
    expect(() =>
      validateAndSortRouteDescriptors({
        'alpha/routes.tsx': {
          routeDescriptors: [
            descriptor('module-alpha', 'route-alpha', 'report', '/reports'),
          ],
        },
        'beta/routes.tsx': {
          routeDescriptors: [
            descriptor('module-beta', 'route-beta', 'report', '/reports'),
          ],
        },
      }),
    ).toThrow(/report.*module-alpha.*module-beta/)
  })

  it('rejects a path that does not match its mount', () => {
    expect(() =>
      validateAndSortRouteDescriptors({
        'alpha/routes.tsx': {
          routeDescriptors: [
            descriptor('module-alpha', 'route-alpha', 'report', '/overview'),
          ],
        },
      }),
    ).toThrow(/report.*\/reports.*\/overview/)
  })
})

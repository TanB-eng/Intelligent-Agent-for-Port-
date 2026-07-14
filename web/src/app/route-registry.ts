import type { ComponentType } from 'react'

export const PLATFORM_MOUNTS = [
  { mountId: 'scenario-console', path: '/scenarios', label: '场景控制台' },
  { mountId: 'port-overview', path: '/overview', label: '港区态势' },
  { mountId: 'negotiation', path: '/negotiation', label: '智能体协商' },
  { mountId: 'report', path: '/reports', label: '决策报告' },
] as const

export type PlatformMount = (typeof PLATFORM_MOUNTS)[number]
export type PlatformMountId = PlatformMount['mountId']
export type PlatformMountPath = PlatformMount['path']

export interface RouteDescriptor {
  moduleId: string
  routeId: string
  mountId: PlatformMountId
  path: PlatformMountPath
  Component: ComponentType
}

interface RouteModule {
  routeDescriptors: RouteDescriptor[]
}

interface SourcedDescriptor {
  descriptor: RouteDescriptor
  sourcePath: string
}

const ENTITY_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/
const mountById = new Map(
  PLATFORM_MOUNTS.map((mount) => [mount.mountId, mount] as const),
)

export function validateAndSortRouteDescriptors(
  modules: Record<string, RouteModule>,
): RouteDescriptor[] {
  const sourced = Object.entries(modules).flatMap(([sourcePath, routeModule]) =>
    routeModule.routeDescriptors.map((descriptor) => ({
      descriptor,
      sourcePath: normalizePath(sourcePath),
    })),
  )

  sourced.sort(compareDescriptors)
  const routeIds = new Map<string, SourcedDescriptor>()
  const mountProviders = new Map<string, SourcedDescriptor>()

  for (const item of sourced) {
    const { descriptor } = item
    validateDescriptor(descriptor)

    const existingRoute = routeIds.get(descriptor.routeId)
    if (existingRoute) {
      throw new Error(
        `duplicate routeId ${descriptor.routeId}: ` +
          `${existingRoute.descriptor.moduleId} and ${descriptor.moduleId}`,
      )
    }
    routeIds.set(descriptor.routeId, item)

    const providerKey = `${descriptor.mountId}:${descriptor.path}`
    const existingProvider = mountProviders.get(providerKey)
    if (existingProvider) {
      throw new Error(
        `duplicate mount ${descriptor.mountId} at ${descriptor.path}: ` +
          `${existingProvider.descriptor.moduleId} and ${descriptor.moduleId}`,
      )
    }
    mountProviders.set(providerKey, item)
  }

  return sourced.map((item) => item.descriptor)
}

export function discoverRouteDescriptors(): RouteDescriptor[] {
  const modules = import.meta.glob<RouteModule>('../features/*/routes.tsx', {
    eager: true,
  })
  return validateAndSortRouteDescriptors(modules)
}

function validateDescriptor(descriptor: RouteDescriptor): void {
  if (!ENTITY_ID_PATTERN.test(descriptor.moduleId)) {
    throw new Error(`invalid moduleId: ${descriptor.moduleId}`)
  }
  if (!ENTITY_ID_PATTERN.test(descriptor.routeId)) {
    throw new Error(`invalid routeId: ${descriptor.routeId}`)
  }

  const mount = mountById.get(descriptor.mountId)
  if (!mount) {
    throw new Error(`unknown mountId: ${descriptor.mountId}`)
  }
  if (descriptor.path !== mount.path) {
    throw new Error(
      `mount ${descriptor.mountId} requires ${mount.path}, received ${descriptor.path}`,
    )
  }
}

function compareDescriptors(left: SourcedDescriptor, right: SourcedDescriptor): number {
  return (
    left.descriptor.moduleId.localeCompare(right.descriptor.moduleId) ||
    left.descriptor.routeId.localeCompare(right.descriptor.routeId) ||
    left.sourcePath.localeCompare(right.sourcePath)
  )
}

function normalizePath(path: string): string {
  return path.replaceAll('\\', '/').toLocaleLowerCase()
}

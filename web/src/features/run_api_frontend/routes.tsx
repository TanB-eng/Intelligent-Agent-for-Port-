import type { RouteDescriptor } from '../../app/route-registry'
import { PortOverview } from './PortOverview'


export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-03-run-api-frontend', routeId: 'run-port-overview', mountId: 'port-overview', path: '/overview', Component: PortOverview },
]

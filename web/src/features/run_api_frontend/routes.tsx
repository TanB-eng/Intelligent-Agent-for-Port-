import type { RouteDescriptor } from '../../app/route-registry'
import { PortOverview } from './PortOverview'
import { ScenarioConsole } from './ScenarioConsole'


export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-03-run-api-frontend', routeId: 'run-scenario-console', mountId: 'scenario-console', path: '/scenarios', Component: ScenarioConsole },
  { moduleId: 'module-03-run-api-frontend', routeId: 'run-port-overview', mountId: 'port-overview', path: '/overview', Component: PortOverview },
]

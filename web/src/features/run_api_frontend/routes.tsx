import type { RouteDescriptor } from '../../app/route-registry'
import { ScenarioConsole } from './ScenarioConsole'

function PendingPortOverview() {
  return <section className="run-module loading-panel">港区态势正在接入运行记录…</section>
}

export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-03-run-api-frontend', routeId: 'run-scenario-console', mountId: 'scenario-console', path: '/scenarios', Component: ScenarioConsole },
  { moduleId: 'module-03-run-api-frontend', routeId: 'run-port-overview', mountId: 'port-overview', path: '/overview', Component: PendingPortOverview },
]

import type { RouteDescriptor } from '../../app/route-registry'
import { ScenarioConsole } from '../run_api_frontend/ScenarioConsole'
import { EventParsePanel } from './EventParsePanel'


function EventParseScenarioConsole() {
  return <ScenarioConsole eventExtension={EventParsePanel} />
}

export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-07-event-parse', routeId: 'event-parse-scenario-console', mountId: 'scenario-console', path: '/scenarios', Component: EventParseScenarioConsole },
]

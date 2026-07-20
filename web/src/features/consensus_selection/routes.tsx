import type { RouteDescriptor } from '../../app/route-registry'
import { DecisionReportPage, NegotiationPage } from './ConsensusViews'


export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-05-consensus-selection', routeId: 'consensus-negotiation', mountId: 'negotiation', path: '/negotiation', Component: NegotiationPage },
  { moduleId: 'module-05-consensus-selection', routeId: 'consensus-report', mountId: 'report', path: '/reports', Component: DecisionReportPage },
]

import type { RouteDescriptor } from '../../app/route-registry'
import { ConcessionNegotiationPage, ConcessionReportPage } from './ConcessionViews'


export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-06-concessions-fallback', routeId: 'concessions-negotiation', mountId: 'negotiation', path: '/negotiation', Component: ConcessionNegotiationPage },
  { moduleId: 'module-06-concessions-fallback', routeId: 'concessions-report', mountId: 'report', path: '/reports', Component: ConcessionReportPage },
]

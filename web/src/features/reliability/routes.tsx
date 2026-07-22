import type { RouteDescriptor } from '../../app/route-registry'
import { ReliabilityNegotiationPage } from './ReliabilityPages'


export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-08-reliability', routeId: 'reliability-negotiation', mountId: 'negotiation', path: '/negotiation', Component: ReliabilityNegotiationPage },
]

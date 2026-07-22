import type { RouteDescriptor } from '../../app/route-registry'
import { ReliabilityReportPage } from '../reliability/ReliabilityPages'
import { EvaluationOverview } from './EvaluationOverview'


export function EvaluationReportsPage() {
  return <div className="evaluation-reports-page">
    <ReliabilityReportPage />
    <EvaluationOverview />
  </div>
}

export const routeDescriptors: RouteDescriptor[] = [
  { moduleId: 'module-09-evaluation', routeId: 'evaluation-report', mountId: 'report', path: '/reports', Component: EvaluationReportsPage },
]

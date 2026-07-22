import type { ApiErrorBody } from '../run_api_frontend/types'
import { decodeEvaluationReport, type EvaluationReport } from './types'


export class EvaluationApiError extends Error {
  constructor(public readonly error: ApiErrorBody) { super(error.message); this.name = 'EvaluationApiError' }
}

export async function getLatestEvaluation(signal?: AbortSignal): Promise<EvaluationReport> {
  const response = await fetch('/api/v1/evaluations/latest', { signal })
  const body = await response.json()
  if (!response.ok) {
    if (body && typeof body === 'object' && body.error) throw new EvaluationApiError(body.error as ApiErrorBody)
    if (response.status === 404) throw new EvaluationApiError({ code: 'NOT_FOUND', message: 'evaluation report not found', details: null, trace_id: null })
    throw new EvaluationApiError({ code: 'INTERNAL_ERROR', message: 'evaluation report request failed', details: null, trace_id: null })
  }
  return decodeEvaluationReport(body)
}

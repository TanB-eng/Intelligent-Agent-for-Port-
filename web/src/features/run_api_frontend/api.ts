import type {
  ApiErrorBody,
  CreateRunRequest,
  CreateRunResponse,
  RunDetail,
  RunStatus,
  RunSummary,
  ScenarioSummary,
  ScenarioTemplate,
} from './types'


export class RunApiClientError extends Error {
  code: string
  details: Record<string, unknown> | null
  traceId: string | null

  constructor(error: ApiErrorBody) {
    super(error.message)
    this.name = 'RunApiClientError'
    this.code = error.code
    this.details = error.details
    this.traceId = error.trace_id
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  const body = await response.json()
  if (!response.ok) {
    throw new RunApiClientError(body.error as ApiErrorBody)
  }
  return body as T
}

export function listScenarios(signal?: AbortSignal) {
  return request<{ items: ScenarioSummary[]; total: number }>('/api/v1/scenarios', { signal })
}

export function getScenario(scenarioId: string, signal?: AbortSignal) {
  return request<ScenarioTemplate>(`/api/v1/scenarios/${encodeURIComponent(scenarioId)}`, { signal })
}

export function createRun(payload: CreateRunRequest) {
  return request<CreateRunResponse>('/api/v1/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function listRuns(status?: RunStatus, signal?: AbortSignal) {
  const query = status ? `?status=${encodeURIComponent(status)}` : ''
  return request<{ items: RunSummary[]; total: number; limit: number; offset: number }>(`/api/v1/runs${query}`, { signal })
}

export function getRun(runId: string, signal?: AbortSignal) {
  return request<RunDetail>(`/api/v1/runs/${encodeURIComponent(runId)}`, { signal })
}

export interface RunApiClient {
  listScenarios: typeof listScenarios
  getScenario: typeof getScenario
  createRun: typeof createRun
  listRuns: typeof listRuns
  getRun: typeof getRun
}

export const runApi: RunApiClient = { listScenarios, getScenario, createRun, listRuns, getRun }

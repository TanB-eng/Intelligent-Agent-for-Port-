import type { ApiErrorBody } from '../run_api_frontend/types'
import type { ReplayBundle, ResumeRunResponse } from './types'


export class ReliabilityApiError extends Error {
  constructor(public readonly error: ApiErrorBody) { super(error.message); this.name = 'ReliabilityApiError' }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  const body = await response.json()
  if (!response.ok) throw new ReliabilityApiError(body.error as ApiErrorBody)
  return body as T
}

export async function resumeRun(runId: string, signal?: AbortSignal): Promise<ResumeRunResponse> {
  const value = await request<ResumeRunResponse>(`/api/v1/runs/${encodeURIComponent(runId)}/resume`, { method: 'POST', signal })
  if (value.status !== 'queued' || value.run_id !== runId || value.last_completed_event_seq < 0) throw new Error('invalid resume response')
  return value
}

export async function replayRun(runId: string, signal?: AbortSignal): Promise<ReplayBundle> {
  const value = await request<ReplayBundle>(`/api/v1/runs/${encodeURIComponent(runId)}/replay`, { signal })
  if (value.mode !== 'historical_replay' || value.requested_run_id !== runId || !value.source_run_id) throw new Error('invalid replay response')
  return value
}

export async function streamRunEvents(runId: string, afterSeq: number, signal: AbortSignal): Promise<Response> {
  return fetch(`/api/v1/runs/${encodeURIComponent(runId)}/events`, {
    headers: { 'Last-Event-ID': String(afterSeq) }, signal,
  })
}

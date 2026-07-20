import type { ApiErrorBody, RunSummary } from '../run_api_frontend/types'
import type { ConsensusRunDetail } from './types'


export class ConsensusApiError extends Error {
  constructor(public readonly error: ApiErrorBody) {
    super(error.message)
    this.name = 'ConsensusApiError'
  }
}

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal })
  const body = await response.json()
  if (!response.ok) throw new ConsensusApiError(body.error as ApiErrorBody)
  return body as T
}

export async function getLatestConsensusRun(signal?: AbortSignal): Promise<ConsensusRunDetail | null> {
  const listing = await request<{ items: RunSummary[] }>('/api/v1/runs', signal)
  const latest = listing.items.find((item) => item.strategy === 'multi_agent')
  return latest ? request<ConsensusRunDetail>(`/api/v1/runs/${encodeURIComponent(latest.run_id)}`, signal) : null
}

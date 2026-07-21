import type { ConcessionRunDetail } from '../concessions_fallback/types'
import type { ApiErrorBody } from '../run_api_frontend/types'


export type DegradationReason = 'time_budget' | 'model_unavailable' | 'storage_busy' | 'process_restarted'
export interface ModelCallAudit {
  purpose: string; prompt_version: string; configured_model: string
  actual_model_version: string | null; input_tokens: number; output_tokens: number
  elapsed_ms: number; attempt_kind: 'initial' | 'repair' | 'transport_retry'
  outcome: 'success' | 'validation_error' | 'transport_error' | 'cancelled'
}
export interface ReliabilityFields {
  reliability_stage: string | null
  last_completed_event_seq: number
  elapsed_run_ms: number
  elapsed_model_ms: number
  model_call_count: number
  extra_transport_retry_count: number
  soft_budget_triggered: boolean
  hard_budget_triggered: boolean
  degradation_reason: DegradationReason | null
  replay_available: boolean
  graph_version: string | null
  model_calls: ModelCallAudit[]
}
export type ReliabilityRunDetail = ConcessionRunDetail & ReliabilityFields
export interface ResumeRunResponse { run_id: string; status: 'queued'; resume_from_stage: string; last_completed_event_seq: number }
export interface ReplayBundle { mode: 'historical_replay'; requested_run_id: string; source_run_id: string; source_contract_version: string; run: ReliabilityRunDetail; events: RunEvent[] }
export interface HeartbeatPayload { run_id: string; last_event_seq: number }
export interface RunEvent { run_id: string; seq: number; stage: string; event_type: string; summary: string; payload: Record<string, unknown>; created_at: string }
export interface ReliabilityApiError { error: ApiErrorBody }

const keys = [
  'reliability_stage', 'last_completed_event_seq', 'elapsed_run_ms', 'elapsed_model_ms',
  'model_call_count', 'extra_transport_retry_count', 'soft_budget_triggered',
  'hard_budget_triggered', 'degradation_reason', 'replay_available', 'graph_version', 'model_calls',
] as const

export function decodeReliabilityFields(value: unknown): ReliabilityFields {
  if (!isRecord(value)) throw new Error('reliability fields must be an object')
  const undeclared = Object.keys(value).filter((key) => !keys.includes(key as typeof keys[number]))
  if (undeclared.length) throw new Error(`undeclared reliability field: ${undeclared[0]}`)
  for (const key of ['last_completed_event_seq', 'elapsed_run_ms', 'elapsed_model_ms', 'model_call_count', 'extra_transport_retry_count'] as const) {
    if (!Number.isInteger(value[key]) || (value[key] as number) < 0) throw new Error(`${key} is invalid`)
  }
  if ((value.extra_transport_retry_count as number) > 2) throw new Error('extra_transport_retry_count is invalid')
  if (typeof value.soft_budget_triggered !== 'boolean' || typeof value.hard_budget_triggered !== 'boolean' || typeof value.replay_available !== 'boolean') throw new Error('reliability flags are invalid')
  if (!(value.reliability_stage === null || typeof value.reliability_stage === 'string')) throw new Error('reliability_stage is invalid')
  if (!(value.graph_version === null || typeof value.graph_version === 'string')) throw new Error('graph_version is invalid')
  const reasons = [null, 'time_budget', 'model_unavailable', 'storage_busy', 'process_restarted']
  if (!reasons.includes(value.degradation_reason as string | null)) throw new Error('degradation_reason is invalid')
  if (!Array.isArray(value.model_calls)) throw new Error('model_calls is invalid')
  return value as unknown as ReliabilityFields
}

export function reliabilityFieldsFromDetail(detail: Record<string, unknown>): ReliabilityFields {
  return decodeReliabilityFields(Object.fromEntries(keys.map((key) => [key, detail[key]])))
}

function isRecord(value: unknown): value is Record<string, unknown> { return typeof value === 'object' && value !== null && !Array.isArray(value) }

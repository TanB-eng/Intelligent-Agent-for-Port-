import type { ApiErrorBody, ScenarioOverrides } from '../run_api_frontend/types'
import type { ParsedEvent, ParseEventRequest } from './types'


export class EventParseApiError extends Error {
  code: string
  details: Record<string, unknown> | null
  traceId: string | null

  constructor(error: ApiErrorBody) {
    super(error.message)
    this.name = 'EventParseApiError'
    this.code = error.code
    this.details = error.details
    this.traceId = error.trace_id
  }
}

export async function parseEvent(payload: ParseEventRequest, signal?: AbortSignal): Promise<ParsedEvent> {
  const response = await fetch('/api/v1/events/parse', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
  const body: unknown = await response.json()
  if (!response.ok) {
    if (!isRecord(body) || !isApiErrorBody(body.error)) throw new Error('事件解析错误响应契约无效')
    throw new EventParseApiError(body.error)
  }
  if (!isParsedEvent(body)) throw new Error('事件解析响应契约无效')
  return body
}

export interface EventParseApiClient {
  parseEvent: typeof parseEvent
}

export const eventParseApi: EventParseApiClient = { parseEvent }

function isParsedEvent(value: unknown): value is ParsedEvent {
  if (!hasExactKeys(value, ['event_type', 'model_version', 'prompt_version', 'scenario_id', 'source', 'suggested_overrides', 'warnings'])) return false
  return value.event_type === 'TYPHOON_CLOSURE'
    && value.source === 'model_suggestion'
    && value.prompt_version === 'event-parse-v1'
    && isNonEmptyString(value.scenario_id)
    && isNonEmptyString(value.model_version)
    && value.model_version.length <= 100
    && Array.isArray(value.warnings)
    && value.warnings.length <= 10
    && value.warnings.every((warning) => isNonEmptyString(warning) && warning.length <= 200)
    && isScenarioOverrides(value.suggested_overrides)
}

function isScenarioOverrides(value: unknown): value is ScenarioOverrides {
  if (!hasExactKeys(value, ['available_crane_count', 'closed_berth_ids', 'closure_minutes'])) return false
  return isNullableInteger(value.closure_minutes)
    && (value.closure_minutes === null || (value.closure_minutes >= 0 && value.closure_minutes <= 1440))
    && Array.isArray(value.closed_berth_ids)
    && value.closed_berth_ids.every(isNonEmptyString)
    && new Set(value.closed_berth_ids).size === value.closed_berth_ids.length
    && isNullableInteger(value.available_crane_count)
    && (value.available_crane_count === null || value.available_crane_count >= 1)
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  return hasExactKeys(value, ['code', 'details', 'message', 'trace_id'])
    && isNonEmptyString(value.code)
    && typeof value.message === 'string'
    && (value.details === null || isRecord(value.details))
    && (value.trace_id === null || typeof value.trace_id === 'string')
}

function hasExactKeys(value: unknown, keys: string[]): value is Record<string, unknown> {
  return isRecord(value) && Object.keys(value).sort().join('|') === [...keys].sort().join('|')
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === 'string' && value.length > 0
}

function isNullableInteger(value: unknown): value is number | null {
  return value === null || (typeof value === 'number' && Number.isInteger(value))
}

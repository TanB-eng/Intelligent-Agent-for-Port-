import type { ScenarioOverrides } from '../run_api_frontend/types'


export interface ParseEventRequest {
  scenario_id: string
  event_text: string
}

export interface ParsedEvent {
  scenario_id: string
  event_type: 'TYPHOON_CLOSURE'
  suggested_overrides: ScenarioOverrides
  warnings: string[]
  source: 'model_suggestion'
  model_version: string
  prompt_version: 'event-parse-v1'
}

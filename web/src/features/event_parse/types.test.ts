import { describe, expect, expectTypeOf, it } from 'vitest'

import type { ParseEventRequest, ParsedEvent } from './types'


describe('Module 07 contract types', () => {
  it('matches the closed parse request and response contract', () => {
    const request = {
      scenario_id: 'competition-main',
      event_text: '台风封港8小时',
    } satisfies ParseEventRequest
    const response = {
      scenario_id: 'competition-main',
      event_type: 'TYPHOON_CLOSURE',
      suggested_overrides: {
        closure_minutes: 480,
        closed_berth_ids: [],
        available_crane_count: 4,
      },
      warnings: ['请确认关闭泊位'],
      source: 'model_suggestion',
      model_version: 'deepseek-chat-test',
      prompt_version: 'event-parse-v1',
    } satisfies ParsedEvent

    expect(request.scenario_id).toBe(response.scenario_id)
    expectTypeOf(response.suggested_overrides).toMatchTypeOf<ParsedEvent['suggested_overrides']>()
  })
})

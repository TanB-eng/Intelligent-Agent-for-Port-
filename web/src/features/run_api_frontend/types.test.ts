import { describe, expect, expectTypeOf, it } from 'vitest'

import type { CreateRunRequest, RunDetail, ScenarioTemplate } from './types'


describe('Module 03 contract types', () => {
  it('keeps request strategy and declared template/detail shapes closed at compile time', () => {
    const request = {
      scenario_id: 'competition-main',
      overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
      strategy: 'fcfs',
      reference_preference_set_id: null,
    } satisfies CreateRunRequest

    expect(request.strategy).toBe('fcfs')
    expectTypeOf<ScenarioTemplate>().toHaveProperty('allowed_override_ranges')
    expectTypeOf<RunDetail>().toHaveProperty('last_event_seq')
  })
})

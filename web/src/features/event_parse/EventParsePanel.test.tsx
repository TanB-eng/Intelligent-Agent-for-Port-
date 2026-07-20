import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { EventParsePanel } from './EventParsePanel'
import type { EventParseApiClient } from './api'
import type { ParsedEvent } from './types'
import type { ScenarioTemplate } from '../run_api_frontend/types'


afterEach(cleanup)

const template = {
  scenario_id: 'competition-main',
  scenario_version: '1.0.0',
  snapshot_schema_version: '1.2',
  scenario_start_at: '2026-07-14T00:00:00Z',
  planning_horizon_minutes: 4320,
  overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
  berths: [], crane_capacity_calendar: [], vessels: [], cargo_batches: [], crane_rate_teu_per_hour: 20,
  cost_parameters: { delay_cost_cents_per_minute: 1, miss_penalty_cents_per_teu: 2, berth_change_cost_cents: 3 },
  allowed_override_ranges: {
    closure_minutes: { minimum: 0, maximum: 1440, default: 480 },
    closed_berth_ids: { allowed_values: ['berth-c1'], default: [] },
    available_crane_count: { minimum: 1, maximum: 4, default: 4 },
  },
} satisfies ScenarioTemplate

function parsed(closureMinutes = 480): ParsedEvent {
  return {
    scenario_id: 'competition-main',
    event_type: 'TYPHOON_CLOSURE',
    suggested_overrides: { closure_minutes: closureMinutes, closed_berth_ids: [], available_crane_count: 4 },
    warnings: ['请确认关闭泊位'],
    source: 'model_suggestion',
    model_version: 'deepseek-chat-test',
    prompt_version: 'event-parse-v1',
  }
}

function props(client: EventParseApiClient, applyDraftOverrides = vi.fn()) {
  return {
    client,
    scenarioId: 'competition-main',
    scenarioTemplate: template,
    draftOverrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
    applyDraftOverrides,
  }
}

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((done) => { resolve = done })
  return { promise, resolve }
}

describe('EventParsePanel', () => {
  it('previews attributed model output before explicit application', async () => {
    const applyDraftOverrides = vi.fn()
    const client: EventParseApiClient = { parseEvent: vi.fn().mockResolvedValue(parsed(600)) }
    render(<EventParsePanel {...props(client, applyDraftOverrides)} />)

    fireEvent.change(screen.getByRole('textbox', { name: '自然语言事件' }), { target: { value: '台风封港10小时' } })
    fireEvent.click(screen.getByRole('button', { name: /解析事件/ }))

    expect(await screen.findByText('模型建议')).toBeInTheDocument()
    expect(screen.getByText('600 分钟')).toBeInTheDocument()
    expect(screen.getByText('请确认关闭泊位')).toBeInTheDocument()
    expect(screen.getByText(/deepseek-chat-test/)).toBeInTheDocument()
    expect(applyDraftOverrides).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: '应用建议' }))
    expect(applyDraftOverrides).toHaveBeenCalledWith(parsed(600).suggested_overrides)
  })

  it.each([
    ['MODEL_UNAVAILABLE', '模型服务暂不可用，请直接填写下方结构化表单。'],
    ['NOT_FOUND', '场景已变化，请刷新或重新选择场景。'],
    ['VALIDATION_ERROR', '事件描述或模型建议不符合场景约束，请检查后重试。'],
  ])('branches on %s without parsing message text', async (code, message) => {
    const client: EventParseApiClient = { parseEvent: vi.fn().mockRejectedValue({ code, message: 'untrusted prose' }) }
    render(<EventParsePanel {...props(client)} />)
    fireEvent.change(screen.getByRole('textbox', { name: '自然语言事件' }), { target: { value: '台风' } })
    fireEvent.click(screen.getByRole('button', { name: '解析事件' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(message)
  })

  it('keeps only the latest out-of-order response', async () => {
    const first = deferred<ParsedEvent>()
    const second = deferred<ParsedEvent>()
    const client: EventParseApiClient = { parseEvent: vi.fn().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise) }
    render(<EventParsePanel {...props(client)} />)
    const input = screen.getByRole('textbox', { name: '自然语言事件' })

    fireEvent.change(input, { target: { value: '第一次' } })
    fireEvent.click(screen.getByRole('button', { name: /解析事件/ }))
    fireEvent.change(input, { target: { value: '第二次' } })
    fireEvent.click(screen.getByRole('button', { name: /解析事件/ }))
    second.resolve(parsed(600))
    expect(await screen.findByText('600 分钟')).toBeInTheDocument()
    first.resolve(parsed(300))

    await waitFor(() => expect(screen.queryByText('300 分钟')).not.toBeInTheDocument())
  })

  it('discards an old-scenario response and aborts on unmount', async () => {
    const pending = deferred<ParsedEvent>()
    let capturedSignal: AbortSignal | undefined
    const client: EventParseApiClient = { parseEvent: vi.fn((_payload, signal) => { capturedSignal = signal; return pending.promise }) }
    const view = render(<EventParsePanel {...props(client)} />)
    fireEvent.change(screen.getByRole('textbox', { name: '自然语言事件' }), { target: { value: '台风' } })
    fireEvent.click(screen.getByRole('button', { name: '解析事件' }))

    view.rerender(<EventParsePanel {...props(client)} scenarioId="basic-default" scenarioTemplate={{ ...template, scenario_id: 'basic-default' }} />)
    pending.resolve(parsed())
    await waitFor(() => expect(screen.queryByText('模型建议')).not.toBeInTheDocument())
    view.unmount()
    expect(capturedSignal?.aborted).toBe(true)
  })
})

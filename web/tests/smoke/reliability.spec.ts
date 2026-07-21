import { expect, test } from '@playwright/test'

import { concessionRunDetail } from '../../src/features/concessions_fallback/testFixtures'


function detail(overrides: Record<string, unknown> = {}) {
  return {
    ...concessionRunDetail(),
    reliability_stage: 'round_1_complete', last_completed_event_seq: 0,
    elapsed_run_ms: 1200, elapsed_model_ms: 800, model_call_count: 2,
    extra_transport_retry_count: 0, soft_budget_triggered: false,
    hard_budget_triggered: false, degradation_reason: null,
    replay_available: true, graph_version: 'reliability-1', model_calls: [],
    ...overrides,
  }
}

async function mockRun(page, runDetail) {
  await page.route('**/api/v1/runs', (route) => route.fulfill({ json: { items: [{ run_id: runDetail.run_id, strategy: 'multi_agent' }] } }))
  await page.route(`**/api/v1/runs/${runDetail.run_id}`, (route) => route.fulfill({ json: runDetail }))
}

test('live reliability shell reconnects with the highest committed event seq', async ({ page }) => {
  const run = detail()
  await mockRun(page, run)
  const cursors: string[] = []
  await page.route(`**/api/v1/runs/${run.run_id}/events`, async (route) => {
    const cursor = (await route.request().allHeaders())['last-event-id'] ?? ''
    cursors.push(cursor)
    if (cursor === '0') {
      await route.fulfill({ status: 200, contentType: 'text/event-stream', body: 'id: 1\nevent: run_event\ndata: {"run_id":"run-1","seq":1}\n\n' })
    } else {
      await route.abort()
    }
  })
  await page.goto('/negotiation')
  await expect(page.getByText('RUN FLIGHT RECORDER')).toBeVisible()
  await expect.poll(() => cursors.includes('1')).toBe(true)
  expect(cursors[0]).toBe('0')
})

test('soft and hard budget attribution never claims consensus', async ({ page }) => {
  const run = detail({ soft_budget_triggered: true, degradation_reason: 'time_budget', elapsed_run_ms: 55_100 })
  await mockRun(page, run)
  await page.route(`**/api/v1/runs/${run.run_id}/events`, (route) => route.abort())
  await page.goto('/reports')
  await expect(page.getByText(/时间预算 · 确定性兜底/)).toBeVisible()
  await expect(page.getByText(/时间预算 · 共识/)).not.toBeVisible()
})

test('hard budget is shown as a pause rather than a live completion', async ({ page }) => {
  const run = detail({ hard_budget_triggered: true, degradation_reason: 'time_budget', elapsed_run_ms: 85_000, status: 'paused' })
  await mockRun(page, run)
  await page.route(`**/api/v1/runs/${run.run_id}/events`, (route) => route.abort())
  await page.goto('/negotiation')
  await expect(page.getByText('85s 硬暂停')).toBeVisible()
  await expect(page.getByRole('button', { name: /检查点恢复/ })).toBeVisible()
})

test('paused resume changes to queued only after the accepted response', async ({ page }) => {
  const run = detail({ status: 'paused' })
  await mockRun(page, run)
  await page.route(`**/api/v1/runs/${run.run_id}/events`, (route) => route.abort())
  let resumes = 0
  await page.route(`**/api/v1/runs/${run.run_id}/resume`, (route) => {
    resumes += 1
    return route.fulfill({ status: 202, json: { run_id: run.run_id, status: 'queued', resume_from_stage: 'round_2_candidates', last_completed_event_seq: 4 } })
  })
  await page.goto('/negotiation')
  await page.getByRole('button', { name: /检查点恢复/ }).click()
  await expect(page.getByText('恢复任务已排队')).toBeVisible()
  expect(resumes).toBe(1)
})

test('historical replay is prominent and exposes no live or resume control', async ({ page }) => {
  const run = detail({ replay_mode: true, status: 'paused' })
  await mockRun(page, run)
  await page.goto('/negotiation')
  await expect(page.getByText('历史回放')).toBeVisible()
  await expect(page.getByText(new RegExp(run.run_id))).toBeVisible()
  await expect(page.getByRole('button', { name: /检查点恢复/ })).not.toBeVisible()
  await expect(page.getByText('SSE LIVE')).not.toBeVisible()
})

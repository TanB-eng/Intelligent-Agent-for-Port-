import { expect, test, type Page } from '@playwright/test'

import { concessionRunDetail } from '../../../src/features/concessions_fallback/testFixtures'


function runDetail() {
  return {
    ...concessionRunDetail(),
    reliability_stage: 'round_1_complete',
    last_completed_event_seq: 0,
    elapsed_run_ms: 1200,
    elapsed_model_ms: 800,
    model_call_count: 2,
    extra_transport_retry_count: 0,
    soft_budget_triggered: false,
    hard_budget_triggered: false,
    degradation_reason: null,
    replay_available: true,
    graph_version: 'reliability-1',
    model_calls: [],
  }
}

function evaluationReport() {
  return {
    evaluation: {
      evaluation_id: 'evaluation-browser-1',
      status: 'completed',
      scenario_ids: Array.from({ length: 10 }, (_, index) => `scenario-${index}`),
      fcfs_repeats: 1,
      single_agent_repeats: 3,
      multi_agent_repeats: 3,
      model_name: 'evaluation-fake',
      actual_model_versions: ['evaluation-fake-v1'],
      prompt_versions: { selection: 'selection-v1' },
      engine_version: 'engine-1',
      metrics_version: 'metrics-1',
      evaluation_config_hash: 'a'.repeat(64),
      estimated_model_call_upper_bound: 990,
      estimated_cost_upper_bound_cents: 0,
      real_model_confirmed: false,
      started_at: '2026-07-21T00:00:00Z',
      completed_at: '2026-07-21T00:01:00Z',
    },
    metrics: [{
      metric_name: 'acceptance',
      strategy: 'multi_agent',
      sample_count: 3,
      median_numerator: 2,
      median_denominator: 3,
      q1_numerator: 1,
      q1_denominator: 2,
      q3_numerator: 3,
      q3_denominator: 4,
      paired_delta_median_numerator: null,
      paired_delta_median_denominator: null,
      unit: 'ratio',
    }],
    feasibility_rates: {
      fcfs: { numerator: 3, denominator: 3 },
      single_agent: { numerator: 3, denominator: 3 },
      multi_agent: { numerator: 3, denominator: 3 },
    },
    preference_set_hash_check_passed: true,
    coordination_hypothesis_met: true,
    efficiency_non_inferiority_met: true,
    allowed_claim: 'Browser-only server claim.',
    model_call_count: 0,
    elapsed_ms: 1000,
    estimated_cost_cents: 0,
    audit_artifact_path: 'evaluation/evaluation-browser-1.json',
  }
}

async function mockReliability(page: Page) {
  const detail = runDetail()
  await page.route('**/api/v1/runs', (route) => route.fulfill({
    json: { items: [{ run_id: detail.run_id, strategy: 'multi_agent' }] },
  }))
  await page.route(`**/api/v1/runs/${detail.run_id}`, (route) => route.fulfill({ json: detail }))
  await page.route(`**/api/v1/runs/${detail.run_id}/events`, (route) => route.abort())
}

test('composes reliability with server-owned evaluation evidence', async ({ page }) => {
  await mockReliability(page)
  let latest = evaluationReport()
  await page.route('**/api/v1/evaluations/latest', (route) => route.fulfill({ json: latest }))

  await page.goto('/reports')
  await expect(page.getByText('RUN FLIGHT RECORDER')).toBeVisible()
  await expect(page.getByRole('heading', { name: '三臂同源评测' })).toBeVisible()
  await expect(page.getByText('固定假模型')).toBeVisible()
  await expect(page.getByText('配对差值 N/A')).toBeVisible()
  await expect(page.getByText('Browser-only server claim.')).toBeVisible()
  await expect(page.locator('body')).not.toContainText(/p[-_ ]?value|p 值/i)

  latest = {
    ...latest,
    evaluation: {
      ...latest.evaluation,
      model_name: 'configured-real-model',
      actual_model_versions: ['provider-real-model-v1'],
      estimated_cost_upper_bound_cents: 500,
      real_model_confirmed: true,
    },
    estimated_cost_cents: 320,
  }
  await page.reload()
  await expect(page.getByText('已确认真实模型')).toBeVisible()
  await expect(page.getByText('估算费用 320 分')).toBeVisible()
})

test('keeps reliability visible when no completed evaluation exists', async ({ page }) => {
  await mockReliability(page)
  await page.route('**/api/v1/evaluations/latest', (route) => route.fulfill({
    status: 404,
    json: { error: { code: 'NOT_FOUND', message: 'evaluation report not found', details: null, trace_id: null } },
  }))

  await page.goto('/reports')
  await expect(page.getByText('RUN FLIGHT RECORDER')).toBeVisible()
  await expect(page.getByText('暂无完成的三臂评测')).toBeVisible()
  await expect(page.locator('body')).not.toContainText(/p[-_ ]?value|p 值/i)
})

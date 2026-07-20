import { expect, test } from '@playwright/test'
import { spawn, spawnSync, type ChildProcess } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

let backendOrigin = ''
const projectRoot = path.resolve(process.cwd(), '..')
const serverRoot = path.join(projectRoot, 'server')
const smokeRoot = path.join(projectRoot, 'tests', 'smoke', 'concessions_fallback')
const tempDirectory = mkdtempSync(path.join(tmpdir(), 'module-06-e2e-'))
let backend: ChildProcess
let backendIndex = 0

test.describe.configure({ mode: 'serial' })

test.beforeEach(async ({ page }) => {
  backendIndex += 1
  const backendPort = 8874 + backendIndex
  backendOrigin = `http://127.0.0.1:${backendPort}`
  backend = spawn('uv', ['run', '--project', serverRoot, 'uvicorn', 'support_app:app', '--host', '127.0.0.1', '--port', String(backendPort)], {
    cwd: smokeRoot,
    env: { ...process.env, PYTHONPATH: `${smokeRoot}${path.delimiter}${serverRoot}${path.delimiter}${path.join(projectRoot, 'tests', 'integration', 'proposals_candidates')}${path.delimiter}${path.join(projectRoot, 'tests', 'unit', 'proposals_candidates')}`, PORT_AGENT_APP_DB: path.join(tempDirectory, `app-${backendIndex}.db`) },
    stdio: 'inherit',
  })
  await waitForBackend()
  await page.route('**/api/v1/**', async (route) => {
    const incoming = route.request()
    const url = new URL(incoming.url())
    const contentType = await incoming.headerValue('content-type')
    const upstream = await fetch(`${backendOrigin}${url.pathname}${url.search}`, {
      method: incoming.method(),
      headers: contentType ? { 'content-type': contentType } : undefined,
      body: ['GET', 'HEAD'].includes(incoming.method()) ? undefined : incoming.postData(),
    })
    await route.fulfill({ status: upstream.status, headers: { 'content-type': upstream.headers.get('content-type') ?? 'application/json' }, body: Buffer.from(await upstream.arrayBuffer()) })
  })
})

test.afterEach(async ({ page }) => {
  await page.unrouteAll({ behavior: 'wait' })
  await page.close()
  if (backend?.pid) {
    if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(backend.pid), '/T', '/F'])
    else backend.kill('SIGTERM')
  }
})

test.afterAll(() => rmSync(tempDirectory, { recursive: true, force: true }))

test('shows concession timeline, superseded set and distinct effect labels', async ({ page, request }) => {
  await request.post(`${backendOrigin}/test/concession-mode/second_consensus`)
  const created = await request.post(`${backendOrigin}/api/v1/runs`, { data: competitionPayload() })
  const detail = await waitForRun(request, (await created.json()).run_id)
  expect(detail.two_round_coordination_result.round_count).toBe(2)

  await page.goto('/negotiation')
  await expect(page.getByRole('heading', { name: '让步与候选沿革' })).toBeVisible()
  await expect(page.getByText(/已失效/)).toBeVisible()
  await expect(page.getByText('引擎预估').first()).toBeVisible()
  await expect(page.getByText('重算结果').first()).toBeVisible()
  await expect(page.getByText('已应用').first()).toBeVisible()
})

test('shows a planless infeasible report without consensus or gantt', async ({ page, request }) => {
  const scenario = await (await request.get(`${backendOrigin}/api/v1/scenarios/regression-27`)).json()
  const created = await request.post(`${backendOrigin}/api/v1/runs`, {
    data: {
      scenario_id: 'regression-27',
      overrides: {
        closure_minutes: scenario.allowed_override_ranges.closure_minutes.default,
        closed_berth_ids: scenario.berths.map((item: { berth_id: string }) => item.berth_id),
        available_crane_count: scenario.allowed_override_ranges.available_crane_count.default,
      },
      strategy: 'multi_agent',
      reference_preference_set_id: null,
    },
  })
  const detail = await waitForRun(request, (await created.json()).run_id)
  expect(detail.feasible).toBe(false)
  const reasonCode = detail.result.infeasible_reasons[0].code

  await page.goto('/reports')
  await expect(page.getByText('业务不可行')).toBeVisible()
  await expect(page.getByText(reasonCode).first()).toBeVisible()
  await expect(page.getByLabel('最终恢复调度')).toHaveCount(0)
  await expect(page.getByText('唯一共识')).toHaveCount(0)
})

async function waitForBackend() {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (backend.exitCode !== null) throw new Error(`backend exited with ${backend.exitCode}`)
    try { if ((await fetch(`${backendOrigin}/api/v1/scenarios`)).ok) return } catch { /* starting */ }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error('backend did not become ready')
}

async function waitForRun(request: import('@playwright/test').APIRequestContext, runId: string) {
  for (let attempt = 0; attempt < 300; attempt += 1) {
    const detail = await (await request.get(`${backendOrigin}/api/v1/runs/${runId}`)).json()
    if (['completed', 'failed'].includes(detail.status)) return detail
    await new Promise((resolve) => setTimeout(resolve, 20))
  }
  throw new Error(`run ${runId} did not finish`)
}

function competitionPayload() {
  return {
    scenario_id: 'competition-main',
    overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
    strategy: 'multi_agent',
    reference_preference_set_id: null,
  }
}

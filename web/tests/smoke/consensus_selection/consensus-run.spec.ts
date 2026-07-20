import { expect, test } from '@playwright/test'
import { spawn, spawnSync, type ChildProcess } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

let backendOrigin = ''
const projectRoot = path.resolve(process.cwd(), '..')
const serverRoot = path.join(projectRoot, 'server')
const smokeRoot = path.join(projectRoot, 'tests', 'smoke', 'consensus_selection')
const tempDirectory = mkdtempSync(path.join(tmpdir(), 'module-05-e2e-'))
let backend: ChildProcess
let backendIndex = 0

test.describe.configure({ mode: 'serial' })

test.beforeEach(async ({ page }) => {
  backendIndex += 1
  const backendPort = 8864 + backendIndex
  backendOrigin = `http://127.0.0.1:${backendPort}`
  backend = spawn('uv', ['run', '--project', serverRoot, 'uvicorn', 'support_app:app', '--host', '127.0.0.1', '--port', String(backendPort)], {
    cwd: smokeRoot,
    env: { ...process.env, PYTHONPATH: `${smokeRoot}${path.delimiter}${serverRoot}`, PORT_AGENT_APP_DB: path.join(tempDirectory, `app-${backendIndex}.db`) },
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
    await route.fulfill({
      status: upstream.status,
      headers: { 'content-type': upstream.headers.get('content-type') ?? 'application/json' },
      body: Buffer.from(await upstream.arrayBuffer()),
    })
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

test.afterAll(() => {
  rmSync(tempDirectory, { recursive: true, force: true })
})

test('negotiation and report pages render committed coordinator data responsively', async ({ page, request }) => {
  await request.post(`${backendOrigin}/test/consensus-mode/coordinator`)
  const created = await request.post(`${backendOrigin}/api/v1/runs`, { data: runPayload() })
  expect(created.status()).toBe(202)
  const detail = await waitForRun(request, (await created.json()).run_id)
  expect(detail.status).toBe('completed')
  expect(detail.selection_mode).toBe('coordinator')

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/negotiation')
  await expect(page.getByRole('heading', { name: '单轮协商账本' })).toBeVisible()
  await expect(page.getByText('协调者选择')).toBeVisible()
  await expect(page.getByText('模型输出')).toHaveCount(3)
  await page.goto('/reports')
  await expect(page.getByRole('heading', { name: '决策报告' })).toBeVisible()
  await expect(page.getByText('三哈希重放')).toBeVisible()

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/negotiation')
  await expect(page.getByRole('heading', { name: '单轮协商账本' })).toBeVisible()
  await page.goto('/reports')
  await expect(page.getByRole('heading', { name: '决策报告' })).toBeVisible()
  expect(await page.locator('body').evaluate((element) => element.scrollWidth <= window.innerWidth)).toBe(true)
})

test('report page discloses committed deterministic fallback', async ({ page, request }) => {
  await request.post(`${backendOrigin}/test/consensus-mode/fallback`)
  const created = await request.post(`${backendOrigin}/api/v1/runs`, { data: runPayload() })
  const detail = await waitForRun(request, (await created.json()).run_id)
  expect(detail.status).toBe('completed')
  expect(detail.selection_mode).toBe('deterministic_fallback')

  await page.goto('/reports')
  await expect(page.getByRole('alert')).toContainText('确定性兜底 · 非共识')
  await expect(page.getByRole('alert')).toContainText('触发原因 no_consensus')
  await expect(page.getByText('被覆盖异议')).toBeVisible()
})

async function waitForBackend() {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (backend.exitCode !== null) throw new Error(`backend exited with ${backend.exitCode}`)
    try {
      if ((await fetch(`${backendOrigin}/api/v1/scenarios`)).ok) return
    } catch {
      // Backend is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error('backend did not become ready')
}

async function waitForRun(request: import('@playwright/test').APIRequestContext, runId: string) {
  for (let attempt = 0; attempt < 200; attempt += 1) {
    const response = await request.get(`${backendOrigin}/api/v1/runs/${runId}`)
    const detail = await response.json()
    if (['completed', 'failed'].includes(detail.status)) return detail
    await new Promise((resolve) => setTimeout(resolve, 20))
  }
  throw new Error(`run ${runId} did not finish`)
}

function runPayload() {
  return {
    scenario_id: 'competition-main',
    overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
    strategy: 'multi_agent',
    reference_preference_set_id: null,
  }
}

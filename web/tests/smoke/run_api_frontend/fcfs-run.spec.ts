import { expect, test, type APIRequestContext } from '@playwright/test'
import { spawn, spawnSync, type ChildProcess } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'


const backendOrigin = 'http://127.0.0.1:8765'
const __dirname = path.dirname(fileURLToPath(import.meta.url))
const projectRoot = path.resolve(__dirname, '../../../..')
const serverRoot = path.join(projectRoot, 'server')
const tempDirectory = mkdtempSync(path.join(tmpdir(), 'module-03-e2e-'))
let backend: ChildProcess

const payload = (availableCraneCount = 4) => ({
  scenario_id: 'competition-main',
  overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: availableCraneCount },
  strategy: 'fcfs',
  reference_preference_set_id: null,
})

test.describe.configure({ mode: 'serial' })

test.beforeAll(async () => {
  backend = spawn('uv', ['run', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8765'], {
    cwd: serverRoot,
    env: { ...process.env, PORT_AGENT_APP_DB: path.join(tempDirectory, 'app.db') },
    stdio: 'pipe',
  })
  await waitForBackend()
})

test.afterAll(() => {
  if (backend?.pid) {
    if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(backend.pid), '/T', '/F'])
    else backend.kill('SIGTERM')
  }
  rmSync(tempDirectory, { recursive: true, force: true })
})

test.beforeEach(async ({ page }) => {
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

test('competition-main persists the same Gantt, metrics, and hashes after refresh', async ({ page }) => {
  await page.goto('/scenarios')
  await expect(page.getByRole('heading', { name: '恢复推演控制台' })).toBeVisible()
  await page.getByRole('button', { name: /比赛主场景/ }).click()
  await expect(page.getByRole('heading', { level: 2, name: '比赛主场景' })).toBeVisible()
  await page.getByRole('button', { name: '确认并启动 FCFS' }).click()
  await page.getByRole('link', { name: /进入港区态势/ }).click()

  await expect(page.getByText('约束校验通过')).toBeVisible({ timeout: 10_000 })
  await expect(page.getByRole('heading', { name: 'FCFS 恢复甘特图' })).toBeVisible()
  await expect(page.getByText('100%')).toBeVisible()
  await expect(page.getByText('d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584')).toBeVisible()
  await expect(page.getByText('07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89')).toBeVisible()
  await expect(page.getByText('a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8')).toBeVisible()

  const runId = new URL(page.url()).searchParams.get('run_id')
  await page.reload()
  await expect(page.getByText('约束校验通过')).toBeVisible({ timeout: 10_000 })
  expect(new URL(page.url()).searchParams.get('run_id')).toBe(runId)
  await expect(page.getByText('810 min')).toBeVisible()
})

test('concurrent API-created runs expose the active-run 409 invariant', async ({ request }) => {
  const responses = await Promise.all([
    request.post(`${backendOrigin}/api/v1/runs`, { data: payload() }),
    request.post(`${backendOrigin}/api/v1/runs`, { data: payload() }),
  ])
  expect(responses.map((response) => response.status()).sort()).toEqual([202, 409])
  const conflict = responses.find((response) => response.status() === 409)
  expect((await conflict?.json()).error.code).toBe('RUN_ALREADY_ACTIVE')
  const accepted = responses.find((response) => response.status() === 202)
  await waitForRun(request, (await accepted?.json()).run_id)
})

test('infeasible FCFS shows reasons without Gantt or fabricated metrics', async ({ page }) => {
  await page.goto('/scenarios')
  await page.getByRole('button', { name: /比赛主场景/ }).click()
  await expect(page.getByRole('heading', { level: 2, name: '比赛主场景' })).toBeVisible()
  await page.getByRole('spinbutton', { name: '可用岸桥' }).fill('1')
  await page.getByRole('button', { name: '确认并启动 FCFS' }).click()
  await page.getByRole('link', { name: /进入港区态势/ }).click()

  await expect(page.getByRole('heading', { name: '当前场景无可行 FCFS 计划' })).toBeVisible({ timeout: 10_000 })
  await expect(page.getByRole('heading', { name: 'FCFS 恢复甘特图' })).toHaveCount(0)
  await expect(page.getByText('模拟总损失')).toHaveCount(0)
})

async function waitForBackend() {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (backend.exitCode !== null) throw new Error(`backend exited with ${backend.exitCode}`)
    try {
      const response = await fetch(`${backendOrigin}/api/v1/health`)
      if (response.ok) return
    } catch {
      // The process is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error('backend did not become ready')
}

async function waitForRun(request: APIRequestContext, runId: string) {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    const response = await request.get(`${backendOrigin}/api/v1/runs/${runId}`)
    if (['completed', 'failed'].includes((await response.json()).status)) return
    await new Promise((resolve) => setTimeout(resolve, 20))
  }
  throw new Error(`run ${runId} did not finish`)
}

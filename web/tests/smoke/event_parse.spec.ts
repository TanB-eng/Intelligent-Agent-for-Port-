import { expect, test } from '@playwright/test'
import { spawn, spawnSync, type ChildProcess } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'


const projectRoot = path.resolve(process.cwd(), '..')
const serverRoot = path.join(projectRoot, 'server')
const smokeRoot = path.join(projectRoot, 'tests', 'smoke', 'event_parse')
const tempDirectory = mkdtempSync(path.join(tmpdir(), 'module-07-e2e-'))
let backend: ChildProcess
let backendOrigin = ''
let backendIndex = 0
let runPosts: unknown[] = []

test.describe.configure({ mode: 'serial' })

test.beforeEach(async ({ page }) => {
  backendIndex += 1
  runPosts = []
  const backendPort = 8964 + backendIndex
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
    if (incoming.method() === 'POST' && url.pathname === '/api/v1/runs') {
      runPosts.push(incoming.postDataJSON())
    }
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

test('parse preview apply edit and confirm posts only final explicit overrides once', async ({ page, request }) => {
  await request.post(`${backendOrigin}/test/event-parse-mode/success`)
  await page.goto('/scenarios')
  await expect(page.getByRole('heading', { name: '恢复推演控制台' })).toBeVisible()
  await page.getByRole('button', { name: /比赛主场景/ }).click()
  await expect(page.getByRole('heading', { level: 2, name: '比赛主场景' })).toBeVisible()
  await page.getByRole('textbox', { name: '自然语言事件' }).fill('台风封港6小时，关闭 berth-c1，保留3台岸桥')
  await page.getByRole('button', { name: '解析事件' }).click()

  await expect(page.getByText('模型建议', { exact: true })).toBeVisible()
  await expect(page.getByText('360 分钟')).toBeVisible()
  await page.getByRole('button', { name: '应用建议' }).click()
  await expect(page.getByRole('spinbutton', { name: '封港时长' })).toHaveValue('360')
  await expect(page.getByRole('spinbutton', { name: '可用岸桥' })).toHaveValue('3')
  await page.getByRole('spinbutton', { name: '可用岸桥' }).fill('2')
  await page.getByRole('button', { name: '确认并启动 FCFS' }).click()
  await expect(page.getByText('QUEUED')).toBeVisible()

  expect(runPosts).toEqual([{
    scenario_id: 'competition-main',
    overrides: { closure_minutes: 360, closed_berth_ids: ['berth-c1'], available_crane_count: 2 },
    strategy: 'fcfs',
    reference_preference_set_id: null,
  }])
})

test('model unavailable preserves the manual form and still posts one valid run', async ({ page, request }) => {
  await request.post(`${backendOrigin}/test/event-parse-mode/unavailable`)
  await page.goto('/scenarios')
  await page.getByRole('button', { name: /比赛主场景/ }).click()
  await expect(page.getByRole('heading', { level: 2, name: '比赛主场景' })).toBeVisible()
  await page.getByRole('textbox', { name: '自然语言事件' }).fill('台风导致封港')
  await page.getByRole('button', { name: '解析事件' }).click()

  await expect(page.getByRole('alert')).toContainText('模型服务暂不可用')
  await expect(page.getByRole('button', { name: '应用建议' })).toHaveCount(0)
  await page.getByRole('spinbutton', { name: '封港时长' }).fill('420')
  await page.getByRole('spinbutton', { name: '可用岸桥' }).fill('3')
  await page.getByRole('button', { name: '确认并启动 FCFS' }).click()
  await expect(page.getByText('QUEUED')).toBeVisible()

  expect(runPosts).toEqual([{
    scenario_id: 'competition-main',
    overrides: { closure_minutes: 420, closed_berth_ids: [], available_crane_count: 3 },
    strategy: 'fcfs',
    reference_preference_set_id: null,
  }])
  await expect(page.getByText('运行创建失败')).toHaveCount(0)
  await expect(page.getByText('历史回放')).toHaveCount(0)
})

async function waitForBackend() {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (backend.exitCode !== null) throw new Error(`backend exited with ${backend.exitCode}`)
    try {
      if ((await fetch(`${backendOrigin}/api/v1/health`)).ok) return
    } catch {
      // Backend is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error('backend did not become ready')
}

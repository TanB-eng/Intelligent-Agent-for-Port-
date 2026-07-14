import { defineConfig } from '@playwright/test'

delete process.env.FORCE_COLOR

const noProxyHosts = new Set([
  ...(process.env.NO_PROXY ?? '').split(',').filter(Boolean),
  '127.0.0.1',
  'localhost',
])
process.env.NO_PROXY = [...noProxyHosts].join(',')

export default defineConfig({
  testDir: './tests/smoke',
  use: {
    baseURL: 'http://127.0.0.1:4173',
  },
  webServer: {
    command: 'npm run dev -- --host 127.0.0.1 --port 4173',
    url: 'http://127.0.0.1:4173/scenarios',
    reuseExistingServer: false,
  },
})

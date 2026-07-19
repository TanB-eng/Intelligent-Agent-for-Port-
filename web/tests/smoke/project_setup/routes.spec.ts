import { expect, test } from '@playwright/test'

const mounts = [
  { path: '/scenarios', label: '场景控制台', mounted: true },
  { path: '/overview', label: '港区态势', mounted: true },
  { path: '/negotiation', label: '智能体协商', mounted: false },
  { path: '/reports', label: '决策报告', mounted: false },
] as const

for (const { path, label, mounted } of mounts) {
  test(`${path} exposes the stable ${label} platform mount`, async ({ page }) => {
    await page.goto(path)

    await expect(page.getByRole('heading').first()).toBeVisible()
    await expect(page.getByRole('navigation', { name: '平台主导航' })).toBeVisible()
    if (mounted) {
      await expect(page.getByText('模块尚未挂载')).not.toBeVisible()
    } else {
      await expect(page.getByText('模块尚未挂载')).toBeVisible()
    }
  })
}

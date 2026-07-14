import { expect, test } from '@playwright/test'

const mounts = [
  ['/scenarios', '场景控制台'],
  ['/overview', '港区态势'],
  ['/negotiation', '智能体协商'],
  ['/reports', '决策报告'],
] as const

for (const [path, label] of mounts) {
  test(`${path} exposes the stable platform mount`, async ({ page }) => {
    await page.goto(path)

    await expect(page.getByRole('heading', { name: label })).toBeVisible()
    await expect(page.getByText('模块尚未挂载')).toBeVisible()
    await expect(page.getByRole('navigation', { name: '平台主导航' })).toBeVisible()
  })
}

import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { MemoryRouter } from 'react-router-dom'

import { AppShell } from './AppShell'

afterEach(cleanup)

const mounts = [
  ['/scenarios', '场景控制台'],
  ['/overview', '港区态势'],
  ['/negotiation', '智能体协商'],
  ['/reports', '决策报告'],
] as const

describe('Module 00 application shell', () => {
  it.each(mounts)('renders the neutral fallback at %s', (path, label) => {
    render(
      <MemoryRouter initialEntries={[path]}>
        <AppShell routeDescriptors={[]} />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: label })).toBeInTheDocument()
    expect(screen.getByText('模块尚未挂载')).toBeInTheDocument()
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })
})

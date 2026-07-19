import { describe, expect, it } from 'vitest'


describe('Module 04 frontend boundary', () => {
  it('contains no transport, route, or later-module ownership', () => {
    const modules = import.meta.glob('./*.{ts,tsx}', {
      eager: true,
      import: 'default',
      query: '?raw',
    }) as Record<string, string>
    const source = Object.entries(modules)
      .filter(([name]) => !name.includes('.test.'))
      .map(([, value]) => value)
      .join('\n')
    expect(source).not.toMatch(/routeDescriptors|fetch\(|EventSource|\/negotiation|NegotiationResponse|Concession/)
  })
})

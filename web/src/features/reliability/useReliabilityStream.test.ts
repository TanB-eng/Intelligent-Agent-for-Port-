import { describe, expect, it, vi } from 'vitest'

import { consumeSse } from './useReliabilityStream'


describe('reliability SSE consumer', () => {
  it('accepts ordered higher seq only and treats heartbeat as liveness', async () => {
    const payload = [
      'id: 2\nevent: run_event\ndata: {"run_id":"run-1","seq":2}',
      'id: 2\nevent: run_event\ndata: {"run_id":"run-1","seq":2}',
      'event: heartbeat\ndata: {"run_id":"run-1","last_event_seq":2}',
      'id: 1\nevent: run_event\ndata: {"run_id":"run-1","seq":1}',
      'id: 3\nevent: run_event\ndata: {"run_id":"run-1","seq":3}',
      '',
    ].join('\n\n')
    const events: number[] = []
    const heartbeat = vi.fn()
    const highest = await consumeSse(new Response(payload), 1, (event) => events.push(event.seq), heartbeat)
    expect(events).toEqual([2, 3])
    expect(highest).toBe(3)
    expect(heartbeat).toHaveBeenCalledOnce()
  })
})

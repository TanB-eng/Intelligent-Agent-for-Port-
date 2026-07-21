import { useEffect, useState } from 'react'

import { streamRunEvents } from './api'
import type { RunEvent } from './types'


export type ReliabilityConnection = 'connecting' | 'live' | 'offline'

export async function consumeSse(response: Response, afterSeq: number, onEvent: (event: RunEvent) => void, onHeartbeat: () => void): Promise<number> {
  if (!response.ok || !response.body) throw new Error('SSE connection failed')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let highest = afterSeq
  while (true) {
    const { done, value } = await reader.read()
    buffer += decoder.decode(value, { stream: !done })
    const frames = buffer.split('\n\n')
    buffer = frames.pop() ?? ''
    for (const frame of frames) {
      const type = frame.split('\n').find((line) => line.startsWith('event: '))?.slice(7)
      const data = frame.split('\n').find((line) => line.startsWith('data: '))?.slice(6)
      if (!data) continue
      if (type === 'heartbeat') { onHeartbeat(); continue }
      if (type !== 'run_event') continue
      const event = JSON.parse(data) as RunEvent
      if (!Number.isInteger(event.seq) || event.seq <= highest) continue
      highest = event.seq
      onEvent(event)
    }
    if (done) break
  }
  return highest
}

export function useReliabilityStream(runId: string | null, onEvent: (event: RunEvent) => void) {
  const [connection, setConnection] = useState<ReliabilityConnection>('offline')
  const [lastSeq, setLastSeq] = useState(0)
  useEffect(() => {
    if (!runId) return
    const controller = new AbortController()
    let highest = 0
    async function connect() {
      setConnection('connecting')
      while (!controller.signal.aborted) {
        try {
          const response = await streamRunEvents(runId!, highest, controller.signal)
          setConnection('live')
          highest = await consumeSse(response, highest, (event) => { setLastSeq(event.seq); onEvent(event) }, () => setConnection('live'))
        } catch {
          if (!controller.signal.aborted) {
            setConnection('offline')
            await new Promise((resolve) => setTimeout(resolve, 250))
          }
        }
      }
    }
    void connect()
    return () => controller.abort()
  }, [runId, onEvent])
  return { connection, lastSeq }
}

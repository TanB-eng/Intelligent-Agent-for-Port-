import { useEffect, useState } from 'react'

import { runApi, type RunApiClient } from './api'
import type { RunDetail } from './types'


export function useRunPolling(runId: string, client: RunApiClient = runApi, intervalMs = 1000) {
  const [detail, setDetail] = useState<RunDetail | null>(null)
  const [error, setError] = useState('')
  const [errorCode, setErrorCode] = useState('')
  const [loading, setLoading] = useState(Boolean(runId))

  useEffect(() => {
    if (!runId) { setLoading(false); return }
    const controller = new AbortController()
    let timer: number | undefined
    let disposed = false
    setDetail(null)
    setError('')
    setErrorCode('')
    setLoading(true)
    const poll = async () => {
      try {
        const value = await client.getRun(runId, controller.signal)
        if (disposed) return
        setDetail(value)
        setError('')
        setErrorCode('')
        setLoading(false)
        if (value.status === 'queued' || value.status === 'running') {
          timer = window.setTimeout(poll, intervalMs)
        }
      } catch (reason) {
        if (disposed || (reason as { name?: string }).name === 'AbortError') return
        const code = (reason as { code?: string }).code ?? ''
        setErrorCode(code)
        setError(code === 'NOT_FOUND' ? '运行记录不存在' : '运行状态暂时无法获取，请重试。')
        setLoading(false)
        if (code !== 'NOT_FOUND') timer = window.setTimeout(poll, intervalMs)
      }
    }
    void poll()
    return () => { disposed = true; controller.abort(); if (timer) window.clearTimeout(timer) }
  }, [client, intervalMs, runId])

  return { detail, error, errorCode, loading }
}

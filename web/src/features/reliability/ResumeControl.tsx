import { Alert, Button } from 'antd'
import { useState } from 'react'

import { ReliabilityApiError, resumeRun } from './api'


export function ResumeControl({ runId, paused }: { runId: string; paused: boolean }) {
  const [status, setStatus] = useState<'idle' | 'submitting' | 'queued' | 'error'>('idle')
  const [reason, setReason] = useState<string | null>(null)
  if (!paused) return null
  if (status === 'queued') return <Alert type="success" showIcon title="恢复任务已排队" />
  return <div className="resume-control">
    <Button loading={status === 'submitting'} onClick={async () => {
      setStatus('submitting'); setReason(null)
      try { await resumeRun(runId); setStatus('queued') }
      catch (error) { setReason(error instanceof ReliabilityApiError ? error.error.code : 'INTERNAL_ERROR'); setStatus('error') }
    }}>从检查点恢复</Button>
    {status === 'error' && <Alert type="error" showIcon title="无法恢复" description={reason} />}
  </div>
}

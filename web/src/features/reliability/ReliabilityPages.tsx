import { Alert, Card, Empty, Skeleton } from 'antd'
import { useCallback, useEffect, useState } from 'react'

import { ConcessionNegotiationView, ConcessionReportView, normalizeConcessionDetail } from '../concessions_fallback/ConcessionViews'
import { getLatestConsensusRun } from '../consensus_selection/api'
import type { ReliabilityRunDetail } from './types'
import { reliabilityFieldsFromDetail } from './types'
import { ReliabilityStatusBar } from './ReliabilityStatusBar'
import { ResumeControl } from './ResumeControl'
import { useReliabilityStream } from './useReliabilityStream'


type State = { status: 'loading' } | { status: 'empty' } | { status: 'error'; code: string } | { status: 'ready'; detail: ReliabilityRunDetail }

function useReliabilityRun(): State {
  const [state, setState] = useState<State>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getLatestConsensusRun(controller.signal).then((raw) => {
      if (!raw) return setState({ status: 'empty' })
      try {
        const base = normalizeConcessionDetail(raw)
        const fields = reliabilityFieldsFromDetail(raw as unknown as Record<string, unknown>)
        setState({ status: 'ready', detail: { ...base, ...fields } })
      } catch { setState({ status: 'error', code: 'INVALID_RELIABILITY_CONTRACT' }) }
    }, () => { if (!controller.signal.aborted) setState({ status: 'error', code: 'INTERNAL_ERROR' }) })
    return () => controller.abort()
  }, [])
  return state
}

function Page({ report = false }: { report?: boolean }) {
  const state = useReliabilityRun()
  if (state.status === 'loading') return <Card><Skeleton active /></Card>
  if (state.status === 'empty') return <Empty description="暂无可靠性运行" />
  if (state.status === 'error') return <Alert type="error" showIcon title="可靠性状态读取失败" description={state.code} />
  return <ReadyPage detail={state.detail} report={report} />
}

function ReadyPage({ detail, report }: { detail: ReliabilityRunDetail; report: boolean }) {
  const onEvent = useCallback(() => undefined, [])
  const stream = useReliabilityStream(detail.replay_mode ? null : detail.run_id, onEvent)
  const replay = detail.replay_mode
  return <div className="reliability-shell">
    <ReliabilityStatusBar fields={detail} connection={replay ? 'replay' : stream.connection} sourceRunId={replay ? detail.run_id : undefined} />
    {!replay && <ResumeControl runId={detail.run_id} paused={detail.status === 'paused'} />}
    {report ? <ConcessionReportView detail={detail} /> : <ConcessionNegotiationView detail={detail} />}
  </div>
}

export function ReliabilityNegotiationPage() { return <Page /> }
export function ReliabilityReportPage() { return <Page report /> }

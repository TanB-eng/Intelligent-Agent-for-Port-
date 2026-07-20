import { Alert, Card, Empty, Skeleton, Space, Tag, Typography } from 'antd'
import { useEffect, useState } from 'react'

import { ConsensusApiError, getLatestConsensusRun } from '../consensus_selection/api'
import { DecisionReportView, NegotiationView } from '../consensus_selection/ConsensusViews'
import type { ConsensusRunDetail } from '../consensus_selection/types'
import type { ConcessionRunDetail } from './types'
import './module.css'


const roleLabels = { port: '港口运营', carrier: '船公司', cargo_owner: '货主保障' } as const

export function normalizeConcessionDetail(
  detail: ConsensusRunDetail & Partial<Pick<ConcessionRunDetail, 'concessions' | 'concession_batch_result' | 'two_round_coordination_result'>>,
): ConcessionRunDetail {
  return {
    ...detail,
    concessions: detail.concessions ?? [],
    concession_batch_result: detail.concession_batch_result ?? null,
    two_round_coordination_result: detail.two_round_coordination_result ?? null,
  }
}

export function ConcessionNegotiationView({ detail }: { detail: ConcessionRunDetail }) {
  return <div className="concession-composition">
    <NegotiationView detail={detail} />
    <ConcessionTimeline detail={detail} />
  </div>
}

export function ConcessionTimeline({ detail }: { detail: ConcessionRunDetail }) {
  if (detail.concessions.length === 0 && detail.concession_batch_result === null) {
    return <Card className="concession-panel"><Empty description="本次未进入让步" /></Card>
  }
  const batch = detail.concession_batch_result
  const applied = new Set(batch?.concession_ids ?? [])
  return <section className="concession-panel" aria-label="让步时间线">
    <header><div><Typography.Text className="eyebrow">BOUNDED CONCESSION LEDGER</Typography.Text><Typography.Title level={3}>让步与候选沿革</Typography.Title></div><Tag color={batch?.applied ? 'green' : 'default'}>{batch?.applied ? '整批已提交' : '未应用'}</Tag></header>
    {batch?.result_candidate_set_id && <Card className="lineage-card"><Space wrap><Tag color="default">{batch.source_candidate_set_id} · 已失效</Tag><span>→</span><Tag color="cyan">{batch.result_candidate_set_id} · 当前</Tag></Space></Card>}
    <div className="concession-grid">{detail.concessions.map((item) => <Card key={item.concession_id} title={roleLabels[item.owner_agent]} extra={<Tag color={applied.has(item.concession_id) ? 'green' : 'default'}>{applied.has(item.concession_id) ? '已应用' : '未选择'}</Tag>}>
      <dl><dt>目标动作</dt><dd><code>{item.target_action_id}</code></dd><dt>补丁类型</dt><dd><code>{item.patch_type}</code></dd><dt>来源冲突</dt><dd><code>{item.conflict_id}</code></dd></dl>
      <Effect label="引擎预估" values={item.predicted_effect} />
      {applied.has(item.concession_id) && <Effect label="重算结果" values={batch?.realized_effect ?? {}} />}
    </Card>)}</div>
  </section>
}

export function ConcessionReportView({ detail }: { detail: ConcessionRunDetail }) {
  const terminal = detail.two_round_coordination_result
  if (terminal?.status === 'infeasible') {
    return <section className="concession-panel infeasible-panel">
      <Alert type="warning" showIcon title="业务不可行" description="有限让步后仍无满足硬约束的正式候选" />
      <Card title="确定性诊断">{terminal.result.infeasible_reasons.map((reason) => <div key={`${reason.code}-${reason.entity_type}-${reason.entity_id}`}><code>{reason.code}</code><span>{reason.entity_type} · {reason.entity_id}</span></div>)}</Card>
    </section>
  }
  return <div className="concession-composition">
    <DecisionReportView detail={detail} />
    {detail.concession_batch_result?.applied && <Card className="concession-panel" title={`已应用让步 ${detail.concession_batch_result.concession_ids.length}`}><Space wrap>{detail.concession_batch_result.concession_ids.map((id) => <Tag color="purple" key={id}>{id}</Tag>)}</Space></Card>}
  </div>
}

function Effect({ label, values }: { label: string; values: Record<string, number> }) {
  return <div className="effect-row"><strong>{label}</strong>{Object.entries(values).map(([key, value]) => <span key={key}><code>{key}</code> {value}</span>)}</div>
}

type PageState = { status: 'loading' } | { status: 'empty' } | { status: 'error'; code: string } | { status: 'ready'; detail: ConcessionRunDetail }

function useConcessionRun(): PageState {
  const [state, setState] = useState<PageState>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getLatestConsensusRun(controller.signal).then(
      (detail) => setState(detail ? { status: 'ready', detail: normalizeConcessionDetail(detail) } : { status: 'empty' }),
      (error) => { if (!controller.signal.aborted) setState({ status: 'error', code: error instanceof ConsensusApiError ? error.error.code : 'INTERNAL_ERROR' }) },
    )
    return () => controller.abort()
  }, [])
  return state
}

function CompositionPage({ report = false }: { report?: boolean }) {
  const state = useConcessionRun()
  if (state.status === 'loading') return <Card><Skeleton active /><Typography.Text>读取两轮协调结果</Typography.Text></Card>
  if (state.status === 'empty') return <Empty description="尚无多智能体运行" />
  if (state.status === 'error') return <Alert type="error" showIcon title="运行数据读取失败" description={state.code} />
  return report ? <ConcessionReportView detail={state.detail} /> : <ConcessionNegotiationView detail={state.detail} />
}

export function ConcessionNegotiationPage() { return <CompositionPage /> }
export function ConcessionReportPage() { return <CompositionPage report /> }

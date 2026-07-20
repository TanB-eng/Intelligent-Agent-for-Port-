import { Alert, Card, Empty, Skeleton, Statistic, Tag, Typography } from 'antd'
import type { ReactNode } from 'react'

import { RunGantt } from '../run_api_frontend/RunGantt'
import type { AgentRole, ConsensusRunDetail, RatioCount } from './types'
import { useConsensusRun } from './useConsensusRun'
import './module.css'


const roleLabels: Record<AgentRole, string> = { port: '港口运营', carrier: '船公司', cargo_owner: '货主保障' }
const modeLabels = { consensus: '唯一共识', coordinator: '协调者选择', deterministic_fallback: '确定性兜底 · 非共识' } as const

export function NegotiationView({ detail }: { detail: ConsensusRunDetail }) {
  if (detail.negotiation_responses.length === 0) return <Empty description="等待三方评价" />
  return <section className="consensus-surface">
    <header className="consensus-hero"><div><Typography.Text className="eyebrow">ROUND 01 / DECISION LEDGER</Typography.Text><Typography.Title level={2}>单轮协商账本</Typography.Title></div><Tag color="cyan">系统计算</Tag></header>
    <div className="response-rail">
      {detail.negotiation_responses.map((response, index) => <Card key={response.response_id} className="response-card" data-order={index + 1}>
        <div className="response-heading"><span className="role-index">0{index + 1}</span><div><strong>{roleLabels[response.agent_role]}</strong><Tag color="gold">模型输出</Tag></div></div>
        <div className="classification"><span>接受</span>{response.acceptable_option_ids.map((id) => <Tag color="green" key={id}>{id}</Tag>)}</div>
        <div className="rejection-list">{response.rejections.map((item) => <div key={item.option_id}><Tag color="red">拒绝 {item.option_id}</Tag><code>{item.reason_code}</code><small>{item.blocking_action_ids.join(' · ')}</small></div>)}</div>
      </Card>)}
    </div>
    <Card className="decision-strip"><div><Typography.Text>共同接受集合</Typography.Text><div>{detail.selected_option?.consensus_set_option_ids.map((id) => <Tag color="cyan" key={id}>{id}</Tag>)}</div></div><div><Typography.Text>选择结论</Typography.Text><strong>{detail.selected_option ? modeLabels[detail.selected_option.selection_mode] : '尚未选择'}</strong><p>{detail.selected_option?.rationale}</p></div></Card>
  </section>
}

export function DecisionReportView({ detail }: { detail: ConsensusRunDetail }) {
  if (detail.failure?.code === 'INTEGRITY_CHECK_FAILED') return <Alert type="error" showIcon title="最终候选未通过完整性检查" description={detail.failure.code} />
  const selected = detail.selected_option
  const outcome = detail.coordination_outcome
  if (!selected || !outcome) return <Empty description="等待已验证决策报告" />
  const metrics = detail.result?.efficiency_metrics
  return <section className="consensus-surface report-surface">
    <header className="consensus-hero"><div><Typography.Text className="eyebrow">VERIFIED RECOVERY ORDER</Typography.Text><Typography.Title level={2}>决策报告</Typography.Title></div><Tag color={outcome.forced_selection ? 'volcano' : 'green'}>{modeLabels[selected.selection_mode]}</Tag></header>
    {outcome.forced_selection && <Alert type="warning" showIcon title="确定性兜底 · 非共识" description={`触发原因 ${selected.trigger_reason}；反对方 ${selected.objecting_agents.join('、') || '无'}`} />}
    <div className="report-metrics"><Statistic title="接受方" value={outcome.stakeholder_acceptance_count} suffix="/ 3" /><Statistic title="反对方" value={outcome.objecting_agent_count} /><Statistic title="覆盖异议" value={outcome.overridden_objection_count} /><Statistic title="总延误" value={metrics?.total_vessel_delay_minutes ?? '—'} suffix={metrics ? '分钟' : undefined} /><Statistic title="模拟损失" value={metrics?.simulated_loss_cents ?? '—'} suffix={metrics ? '分' : undefined} /></div>
    <Card title="三方严格偏好保留" className="preference-ledger"><div className="ratio-grid">{(['port', 'carrier', 'cargo_owner'] as AgentRole[]).map((role) => <div key={role}><span>{roleLabels[role]}</span><strong>{formatRatio(outcome.role_preference_satisfaction[role])}</strong></div>)}</div></Card>
    {selected.overridden_objections.length > 0 && <Card title="被覆盖异议" className="objection-ledger">{selected.overridden_objections.map((item) => <div key={`${item.agent_role}-${item.option_id}`}><strong>{item.agent_role}</strong><code>{item.reason_code}</code><span>{item.option_id}</span></div>)}</Card>}
    {detail.result?.plan && <div aria-label="最终恢复调度"><RunGantt snapshot={detail.snapshot} plan={detail.result.plan} /></div>}
    {detail.decision_trace && <Card title="三哈希重放" className="hash-ledger"><HashLine label="POLICY" value={detail.decision_trace.policy_hash} /><HashLine label="PLAN" value={detail.decision_trace.plan_hash} /><HashLine label="METRICS" value={detail.decision_trace.metrics_hash} /></Card>}
  </section>
}

function HashLine({ label, value }: { label: string; value: string }) { return <div><span>{label}</span><code title={value}>{value}</code></div> }
function formatRatio(value: RatioCount | null) { return value === null ? 'N/A' : `${value.numerator}/${value.denominator}` }

function PageState({ report = false }: { report?: boolean }) {
  const state = useConsensusRun()
  const title = report ? '决策报告' : '智能体协商'
  if (state.status === 'loading') return <StateShell title={title}><Card><Skeleton active /><Typography.Text>读取最新多智能体运行</Typography.Text></Card></StateShell>
  if (state.status === 'empty') return <StateShell title={title}><Empty description="尚无多智能体运行" /></StateShell>
  if (state.status === 'error') return <StateShell title={title}><Alert type="error" showIcon title="运行数据读取失败" description={state.code} /></StateShell>
  return report ? <DecisionReportView detail={state.detail} /> : <NegotiationView detail={state.detail} />
}

function StateShell({ title, children }: { title: string; children: ReactNode }) { return <section className="consensus-surface"><header className="consensus-hero"><Typography.Title level={2}>{title}</Typography.Title></header>{children}</section> }

export function NegotiationPage() { return <PageState /> }
export function DecisionReportPage() { return <PageState report /> }

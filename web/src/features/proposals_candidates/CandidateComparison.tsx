import { Alert, Card, Empty, Skeleton, Space, Statistic, Tag, Typography } from 'antd'

import './module.css'
import type { AgentRole, CandidateComparisonItem, CandidateViewState, RatioCount } from './types'


const roles: AgentRole[] = ['port', 'carrier', 'cargo_owner']
const errorLabels: Record<string, string> = {
  VALIDATION_ERROR: '提案校验失败',
  MODEL_UNAVAILABLE: '模型暂不可用',
  INTEGRITY_ERROR: '候选完整性校验失败',
}

export function CandidateComparison({ state }: { state: CandidateViewState }) {
  if (state.status === 'loading') return <Card><Skeleton active title={{ width: '40%' }} /><Typography.Text>候选生成中</Typography.Text></Card>
  if (state.status === 'error') return <Alert type="error" showIcon message={errorLabels[state.error.code] ?? '候选生成失败'} description={state.error.code} />
  if (state.workspace.candidate_set.options.length === 0) return <Empty description="没有可行候选" />
  return <div className="proposal-grid">
    {state.workspace.comparison_items.map((item) => <div key={item.option.option_id}>
      <CandidateCard item={item} />
    </div>)}
  </div>
}

function CandidateCard({ item }: { item: CandidateComparisonItem }) {
  const metrics = item.option.result.efficiency_metrics
  return <Card title={item.option.option_id} extra={<Tag color="green">约束校验通过</Tag>} className="proposal-card">
    <div className="proposal-metrics">
      <Statistic title="紧急货物错失" value={metrics.urgent_missed_teu} suffix="TEU" />
      <Statistic title="总延误" value={metrics.total_vessel_delay_minutes} suffix="分钟" />
      <Statistic title="最大延误" value={metrics.max_vessel_delay_minutes} suffix="分钟" />
      <Statistic title="恢复时长" value={metrics.recovery_minutes} suffix="分钟" />
      <Statistic title="模拟损失" value={metrics.simulated_loss_cents} suffix="分" />
    </div>
    <Space wrap className="proposal-section">
      {roles.map((role) => <Tag key={role}>{role}: {formatRatio(item.role_preference_counts[role])}</Tag>)}
    </Space>
    <Space wrap className="proposal-section">{item.retained_slot_codes.map((code) => <Tag color="purple" key={code}>{code}</Tag>)}</Space>
  </Card>
}

function formatRatio(value: RatioCount | null) {
  return value === null ? 'N/A' : `${value.numerator}/${value.denominator}`
}

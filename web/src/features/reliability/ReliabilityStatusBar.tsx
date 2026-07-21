import { Badge, Tag } from 'antd'

import type { ReliabilityFields } from './types'
import './module.css'


export function ReliabilityStatusBar({ fields, connection, sourceRunId }: { fields: ReliabilityFields; connection: 'connecting' | 'live' | 'offline' | 'replay'; sourceRunId?: string }) {
  const fallback = fields.soft_budget_triggered && !fields.hard_budget_triggered
  return <section className="reliability-rail" aria-label="可靠性状态">
    <div className="reliability-identity"><span className="rail-kicker">RUN FLIGHT RECORDER</span><strong>{connection === 'replay' ? '历史回放' : '可靠执行'}</strong></div>
    <Badge status={connection === 'live' ? 'processing' : connection === 'replay' ? 'warning' : 'default'} text={connection === 'live' ? 'SSE LIVE' : connection.toUpperCase()} />
    <Tag variant="filled">STAGE {fields.reliability_stage ?? '—'}</Tag>
    <Tag variant="filled">SEQ {fields.last_completed_event_seq}</Tag>
    <Tag variant="filled">{Math.round(fields.elapsed_run_ms / 1000)}s ACTIVE</Tag>
    {fallback && <Tag color="gold">时间预算 · 确定性兜底</Tag>}
    {fields.hard_budget_triggered && <Tag color="red">85s 硬暂停</Tag>}
    {fields.degradation_reason && <Tag color="orange">{fields.degradation_reason}</Tag>}
    {connection === 'replay' && sourceRunId && <span className="replay-source">SOURCE <code>{sourceRunId}</code></span>}
  </section>
}

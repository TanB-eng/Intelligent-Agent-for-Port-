import type { EfficiencyMetrics } from './types'


export function MetricCards({ metrics }: { metrics: EfficiencyMetrics }) {
  const ontime = metrics.urgent_total_teu === 0
    ? 'N/A'
    : `${Math.round(metrics.urgent_ontime_teu * 100 / metrics.urgent_total_teu)}%`
  const cards = [
    ['紧急货准时率', ontime],
    ['船舶总延误', `${metrics.total_vessel_delay_minutes} min`],
    ['最大单船延误', `${metrics.max_vessel_delay_minutes} min`],
    ['恢复完成', `${metrics.recovery_minutes} min`],
  ]
  return <div className="metric-zone">{cards.map(([label, value]) => <article className="metric-card" key={label}><span>{label}</span><strong>{value}</strong></article>)}<article className="metric-card loss"><span>模拟总损失</span><strong>¥ {(metrics.simulated_loss_cents / 100).toLocaleString('zh-CN')}</strong><small>基于合成场景参数的估算</small></article></div>
}

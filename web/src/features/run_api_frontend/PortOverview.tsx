import { MetricCards } from './MetricCards'
import { RunGantt } from './RunGantt'
import { runApi, type RunApiClient } from './api'
import { useRunPolling } from './useRunPolling'
import './module.css'


export function PortOverview({ client = runApi, initialRunId }: { client?: RunApiClient; initialRunId?: string }) {
  const runId = initialRunId ?? new URLSearchParams(window.location.search).get('run_id') ?? ''
  const { detail, error, errorCode, loading } = useRunPolling(runId, client)
  if (!runId) return <section className="run-module empty-panel"><p className="signal-label">PORT OVERVIEW</p><h1>尚未选择运行</h1><a href="/scenarios">返回场景控制台</a></section>
  if (loading) return <section className="run-module loading-panel">正在读取运行记录…</section>
  if (error) return <section className="run-module empty-panel" role="alert"><h1>{errorCode === 'NOT_FOUND' ? '运行记录不存在' : '连接暂时中断'}</h1><p>{error}</p></section>
  if (!detail) return null
  const metrics = detail.result?.efficiency_metrics
  const plan = detail.result?.plan
  return <section className="run-module overview-page">
    <header className="overview-header"><div><p className="signal-label">RUN CONTROL · {detail.status.toUpperCase()}</p><h1>港区恢复态势</h1><code>{detail.run_id}</code></div><div className={`status-beacon ${detail.status}`}><span />{detail.status === 'completed' && detail.feasible ? '约束校验通过' : detail.status}</div></header>
    <div className="snapshot-ribbon"><span>场景 <strong>{detail.scenario_id}</strong></span><span>封港 <strong>{detail.snapshot.overrides.closure_minutes} min</strong></span><span>可用岸桥 <strong>{detail.snapshot.overrides.available_crane_count} 台</strong></span><span>泊位 / 船舶 / 货批 <strong>{detail.snapshot.berths.length} / {detail.snapshot.vessels.length} / {detail.snapshot.cargo_batches.length}</strong></span><span>事件序号 <strong>{detail.last_event_seq}</strong></span></div>
    {detail.status === 'failed' && <div className="failure-panel"><h2>运行执行失败</h2><p>{detail.failure?.message}</p>{detail.failure?.trace_id && <code>TRACE · {detail.failure.trace_id}</code>}</div>}
    {detail.status === 'completed' && !detail.feasible && <div className="failure-panel"><h2>当前场景无可行 FCFS 计划</h2>{detail.result?.infeasible_reasons.map((reason) => <p key={`${reason.code}-${reason.entity_id}`}>{reason.code} · {reason.entity_id}</p>)}</div>}
    {plan && <section className="panel"><div className="panel-title"><div><p className="section-kicker">RECOVERY TIMELINE</p><h2>FCFS 恢复甘特图</h2></div><code>{plan.plan_hash.slice(0, 12)}…</code></div><RunGantt snapshot={detail.snapshot} plan={plan} /></section>}
    {metrics && <MetricCards metrics={metrics} />}
    {plan && detail.result && <section className="provenance-panel" aria-label="运行结果溯源"><span>SNAPSHOT<code>{detail.snapshot.snapshot_hash}</code></span><span>POLICY<code>{plan.policy_hash}</code></span><span>PLAN<code>{plan.plan_hash}</code></span><span>METRICS<code>{detail.result.metrics_hash}</code></span></section>}
  </section>
}

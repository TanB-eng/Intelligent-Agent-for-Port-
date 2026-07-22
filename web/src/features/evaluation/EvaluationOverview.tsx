import { Alert, Empty, Skeleton, Tag } from 'antd'
import { useEffect, useState } from 'react'

import { EvaluationApiError, getLatestEvaluation } from './api'
import type { EvaluationMetricSummary, EvaluationReport, Strategy } from './types'
import './module.css'


type State = { status: 'loading' } | { status: 'empty' } | { status: 'error'; code: string } | { status: 'ready'; report: EvaluationReport }
type Loader = (signal?: AbortSignal) => Promise<EvaluationReport>

export function EvaluationOverview({ load = getLatestEvaluation }: { load?: Loader }) {
  const [state, setState] = useState<State>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    setState({ status: 'loading' })
    load(controller.signal).then(
      (report) => setState({ status: 'ready', report }),
      (error) => {
        if (controller.signal.aborted) return
        const code = apiErrorCode(error)
        if (code === 'NOT_FOUND') setState({ status: 'empty' })
        else setState({ status: 'error', code: code ?? 'INTERNAL_ERROR' })
      },
    )
    return () => controller.abort()
  }, [load])
  if (state.status === 'loading') return <section className="evaluation-overview"><Skeleton active /></section>
  if (state.status === 'empty') return <section className="evaluation-overview"><Empty description="暂无完成的三臂评测" /></section>
  if (state.status === 'error') return <section className="evaluation-overview"><Alert type="error" showIcon title="评测报告读取失败" description={state.code} /></section>
  return <EvaluationOverviewContent report={state.report} />
}

const arms: { strategy: Strategy; label: string; code: string }[] = [
  { strategy: 'fcfs', label: 'FCFS', code: 'BASELINE' },
  { strategy: 'single_agent', label: '单智能体', code: 'ISOLATED' },
  { strategy: 'multi_agent', label: '多智能体', code: 'COORDINATED' },
]

export function EvaluationOverviewContent({ report }: { report: EvaluationReport }) {
  const evidence = evidenceLabel(report)
  return <section className="evaluation-overview" aria-labelledby="evaluation-title">
    <header className="evaluation-header">
      <div>
        <span className="evaluation-kicker">EVALUATION / {report.evaluation.evaluation_id}</span>
        <h2 id="evaluation-title">三臂同源评测</h2>
      </div>
      <div className="evaluation-audit-tags">
        <Tag color={report.preference_set_hash_check_passed ? 'success' : 'error'}>{report.preference_set_hash_check_passed ? '同源校验通过' : '同源校验失败'}</Tag>
        <Tag>{evidence}</Tag>
      </div>
    </header>

    <div className="evaluation-arm-grid">
      {arms.map((arm) => <article className={`evaluation-arm evaluation-arm-${arm.strategy}`} key={arm.strategy}>
        <div className="evaluation-arm-title"><span>{arm.code}</span><h3>{arm.label}</h3></div>
        <div className="evaluation-feasibility">可行率 <strong>{formatRatio(report.feasibility_rates[arm.strategy])}</strong></div>
        <div className="evaluation-metrics">
          {report.metrics.filter((metric) => metric.strategy === arm.strategy).map((metric) => <MetricRow metric={metric} key={`${metric.metric_name}-${metric.strategy}`} />)}
          {!report.metrics.some((metric) => metric.strategy === arm.strategy) && <span className="evaluation-na">无注册指标</span>}
        </div>
      </article>)}
    </div>

    <div className="evaluation-decision-band">
      <div><span>预注册结论</span><strong>{report.allowed_claim}</strong></div>
      <dl>
        <div><dt>模型调用</dt><dd>{report.model_call_count}</dd></div>
        <div><dt>总耗时</dt><dd>{report.elapsed_ms} ms</dd></div>
        <div><dt>成本证据</dt><dd>{report.evaluation.real_model_confirmed ? `估算费用 ${report.estimated_cost_cents} 分` : '外部费用 0 分'}</dd></div>
      </dl>
    </div>

    <footer className="evaluation-provenance">
      <code>{report.evaluation.evaluation_config_hash}</code>
      <span>{report.evaluation.engine_version} · {report.evaluation.metrics_version}</span>
      <span>{report.audit_artifact_path}</span>
    </footer>
  </section>
}

function MetricRow({ metric }: { metric: EvaluationMetricSummary }) {
  const paired = metric.paired_delta_median_numerator === null || metric.paired_delta_median_denominator === null
    ? 'N/A'
    : `${metric.paired_delta_median_numerator}/${metric.paired_delta_median_denominator}`
  return <div className="evaluation-metric-row">
    <div><span>{metric.metric_name}</span><small>n={metric.sample_count} · {metric.unit}</small></div>
    <strong>{metric.median_numerator}/{metric.median_denominator}</strong>
    <div className="evaluation-quartiles"><span>Q1 · 展示性 {metric.q1_numerator}/{metric.q1_denominator}</span><span>Q3 · 展示性 {metric.q3_numerator}/{metric.q3_denominator}</span></div>
    <span className="evaluation-paired">配对差值 {paired}</span>
  </div>
}

function evidenceLabel(report: EvaluationReport) {
  if (report.evaluation.real_model_confirmed) return '已确认真实模型'
  if (report.evaluation.actual_model_versions.length === 0) return '真实评测未运行'
  return '固定假模型'
}

function formatRatio(value: { numerator: number; denominator: number }) { return `${value.numerator}/${value.denominator}` }

function apiErrorCode(error: unknown): string | null {
  if (error instanceof EvaluationApiError) return error.error.code
  if (typeof error !== 'object' || error === null || !('error' in error)) return null
  const body = (error as { error?: unknown }).error
  return typeof body === 'object' && body !== null && 'code' in body && typeof (body as { code?: unknown }).code === 'string'
    ? (body as { code: string }).code
    : null
}

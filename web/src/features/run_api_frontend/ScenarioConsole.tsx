import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ComponentType } from 'react'

import { runApi, type RunApiClient } from './api'
import type { CreateRunResponse, ScenarioOverrides, ScenarioSummary, ScenarioTemplate } from './types'
import './module.css'


export interface ScenarioConsoleEventExtensionProps {
  scenarioId: string
  scenarioTemplate: ScenarioTemplate
  draftOverrides: ScenarioOverrides
  applyDraftOverrides: (next: ScenarioOverrides) => void
}

export type ScenarioConsoleEventExtension = ComponentType<ScenarioConsoleEventExtensionProps>

interface ScenarioConsoleProps {
  client?: RunApiClient
  eventExtension?: ScenarioConsoleEventExtension
}

export function ScenarioConsole({ client = runApi, eventExtension: EventExtension }: ScenarioConsoleProps) {
  const [items, setItems] = useState<ScenarioSummary[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [template, setTemplate] = useState<ScenarioTemplate | null>(null)
  const [overrides, setOverrides] = useState<ScenarioOverrides | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [created, setCreated] = useState<CreateRunResponse | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const submittingRef = useRef(false)

  const applyDraftOverrides = useCallback((next: ScenarioOverrides) => {
    setOverrides({ ...next, closed_berth_ids: [...next.closed_berth_ids] })
    setCreated(null)
    setError('')
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setItems([])
    setSelectedId('')
    setTemplate(null)
    client.listScenarios(controller.signal).then((response) => {
      setItems(response.items)
      setSelectedId(response.items[0]?.scenario_id ?? '')
    }).catch((reason) => {
      if (reason.name !== 'AbortError') setError('场景目录加载失败，请重试。')
    }).finally(() => setLoading(false))
    return () => controller.abort()
  }, [client])

  useEffect(() => {
    if (!selectedId) return
    const controller = new AbortController()
    setTemplate(null)
    client.getScenario(selectedId, controller.signal).then((value) => {
      setTemplate(value)
      setOverrides({
        closure_minutes: value.allowed_override_ranges.closure_minutes.default,
        closed_berth_ids: [...value.allowed_override_ranges.closed_berth_ids.default],
        available_crane_count: value.allowed_override_ranges.available_crane_count.default,
      })
    }).catch((reason) => {
      if (reason.name !== 'AbortError') setError('场景模板加载失败，请重试。')
    })
    return () => controller.abort()
  }, [client, selectedId])

  const selected = useMemo(() => items.find((item) => item.scenario_id === selectedId), [items, selectedId])
  const validationError = useMemo(() => {
    if (!template || !overrides) return ''
    const closure = template.allowed_override_ranges.closure_minutes
    if (overrides.closure_minutes === null || overrides.closure_minutes < closure.minimum || overrides.closure_minutes > closure.maximum) {
      return `封港时长须在 ${closure.minimum}–${closure.maximum} 分钟之间。`
    }
    const cranes = template.allowed_override_ranges.available_crane_count
    if (overrides.available_crane_count === null || overrides.available_crane_count < cranes.minimum || overrides.available_crane_count > cranes.maximum) {
      return `可用岸桥须在 ${cranes.minimum}–${cranes.maximum} 台之间。`
    }
    return ''
  }, [overrides, template])

  async function startRun() {
    if (!overrides || !selectedId || validationError || submittingRef.current) return
    submittingRef.current = true
    setSubmitting(true)
    setError('')
    try {
      setCreated(await client.createRun({
        scenario_id: selectedId,
        overrides,
        strategy: 'fcfs',
        reference_preference_set_id: null,
      }))
    } catch (reason) {
      const code = (reason as { code?: string }).code
      setError(code === 'RUN_ALREADY_ACTIVE'
        ? '已有运行正在执行，请稍后再试。'
        : code === 'NOT_FOUND'
          ? '场景已不存在，请刷新目录。'
          : code === 'VALIDATION_ERROR'
            ? '覆盖参数不符合场景约束，请检查后重试。'
            : '运行创建失败，请重试。')
    } finally {
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  if (loading) return <section className="run-module loading-panel">正在校准场景目录…</section>
  if (!items.length) return <section className="run-module empty-panel"><p className="signal-label">SCENARIO CATALOG</p><h1>暂无可用场景</h1></section>

  return (
    <section className="run-module scenario-console">
      <header className="module-hero">
        <div><p className="signal-label">MODULE 03 · LIVE BASELINE</p><h1>恢复推演控制台</h1><p>冻结结构化场景，以确定性 FCFS 建立第一条可追溯运行链。</p></div>
        <div className="strategy-seal"><span>STRATEGY</span><strong>FCFS · 先到先服务</strong><small>ENGINE COMPUTED</small></div>
      </header>

      <div className="console-grid">
        <aside className="scenario-rail" aria-label="场景列表">
          <p className="section-kicker">场景档案 · {items.length}</p>
          {items.map((item) => (
            <button className={item.scenario_id === selectedId ? 'scenario-card active' : 'scenario-card'} key={item.scenario_id} onClick={() => setSelectedId(item.scenario_id)}>
              <span>{item.preset_kind.toUpperCase()}</span><strong>{item.name}</strong><small>{item.berth_count} 泊位 · {item.crane_capacity} 岸桥</small>
            </button>
          ))}
        </aside>

        <div className="scenario-sheet">
          <div className="sheet-heading"><div><p className="section-kicker">已选场景</p><h2>{selected?.name}</h2><p>{selected?.description}</p></div><code>{selectedId}@{selected?.scenario_version}</code></div>
          {template && overrides && EventExtension && (
            <EventExtension
              scenarioId={selectedId}
              scenarioTemplate={template}
              draftOverrides={overrides}
              applyDraftOverrides={applyDraftOverrides}
            />
          )}
          {template && overrides && (
            <div className="override-grid">
              <label>封港时长 / 分钟<input aria-label="封港时长" type="number" min={template.allowed_override_ranges.closure_minutes.minimum} max={template.allowed_override_ranges.closure_minutes.maximum} value={overrides.closure_minutes ?? ''} onChange={(event) => applyDraftOverrides({ ...overrides, closure_minutes: Number(event.target.value) })} /></label>
              <label>可用岸桥 / 台<input aria-label="可用岸桥" type="number" min={template.allowed_override_ranges.available_crane_count.minimum} max={template.allowed_override_ranges.available_crane_count.maximum} value={overrides.available_crane_count ?? ''} onChange={(event) => applyDraftOverrides({ ...overrides, available_crane_count: Number(event.target.value) })} /></label>
              <fieldset><legend>关闭泊位</legend>{template.allowed_override_ranges.closed_berth_ids.allowed_values.map((id) => <label className="check-line" key={id}><input type="checkbox" checked={overrides.closed_berth_ids.includes(id)} onChange={(event) => applyDraftOverrides({ ...overrides, closed_berth_ids: event.target.checked ? [...overrides.closed_berth_ids, id].sort() : overrides.closed_berth_ids.filter((value) => value !== id) })} />{id}</label>)}</fieldset>
            </div>
          )}
          {(validationError || error) && <div className="inline-alert" role="alert">{validationError || error}</div>}
          <div className="launch-strip"><div><span>CONFIRMATION GATE</span><p>提交后请求不可自动重试；运行快照将保持不可变。</p></div><button className="launch-button" disabled={!template || !overrides || Boolean(validationError) || submitting} onClick={startRun}>确认并启动 FCFS</button></div>
          {created && <div className="run-ticket"><span>QUEUED</span><code>{created.run_id}</code><a href={`/overview?run_id=${encodeURIComponent(created.run_id)}`}>进入港区态势 →</a></div>}
        </div>
      </div>
    </section>
  )
}

import { useEffect, useRef, useState } from 'react'
import { Alert, Button, Tag } from 'antd'

import type { ScenarioConsoleEventExtensionProps } from '../run_api_frontend/ScenarioConsole'
import { eventParseApi, type EventParseApiClient } from './api'
import type { ParsedEvent } from './types'
import './module.css'


interface EventParsePanelProps extends ScenarioConsoleEventExtensionProps {
  client?: EventParseApiClient
}

export function EventParsePanel({
  client = eventParseApi,
  scenarioId,
  applyDraftOverrides,
}: EventParsePanelProps) {
  const [eventText, setEventText] = useState('')
  const [preview, setPreview] = useState<ParsedEvent | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const tokenRef = useRef(0)
  const scenarioRef = useRef(scenarioId)
  const controllerRef = useRef<AbortController | null>(null)

  useEffect(() => {
    scenarioRef.current = scenarioId
    tokenRef.current += 1
    controllerRef.current?.abort()
    setPreview(null)
    setError('')
    setLoading(false)
  }, [scenarioId])

  useEffect(() => () => controllerRef.current?.abort(), [])

  async function requestPreview() {
    const trimmed = eventText.trim()
    if (!trimmed) return
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller
    const token = ++tokenRef.current
    const requestedScenario = scenarioId
    setLoading(true)
    setError('')

    try {
      const result = await client.parseEvent(
        { scenario_id: requestedScenario, event_text: trimmed },
        controller.signal,
      )
      if (token !== tokenRef.current || requestedScenario !== scenarioRef.current || result.scenario_id !== scenarioRef.current) return
      setPreview(result)
    } catch (reason) {
      if ((reason as { name?: string }).name === 'AbortError' || token !== tokenRef.current) return
      setPreview(null)
      setError(errorMessage((reason as { code?: string }).code))
    } finally {
      if (token === tokenRef.current) setLoading(false)
    }
  }

  function applySuggestion() {
    if (!preview || preview.scenario_id !== scenarioRef.current) return
    applyDraftOverrides(preview.suggested_overrides)
  }

  return (
    <section className="event-parse-panel" aria-label="事件研判" aria-busy={loading}>
      <div className="event-parse-heading">
        <div><p className="section-kicker">MODULE 07 · EVENT ANALYSIS</p><h3>自然语言事件研判</h3></div>
        <Tag color="cyan" className="model-badge">MODEL SUGGESTION</Tag>
      </div>
      <label className="event-input">自然语言事件<textarea aria-label="自然语言事件" maxLength={1000} value={eventText} onChange={(event) => setEventText(event.target.value)} placeholder="例如：台风导致封港8小时，恢复后开放4台岸桥" rows={3} /></label>
      <div className="event-command-row">
        <Button type="primary" onClick={requestPreview} disabled={!eventText.trim()}>{loading ? '重新解析事件' : '解析事件'}</Button>
        <small>解析结果仅供确认，不会创建运行或改写下方表单。</small>
      </div>
      {error && <Alert className="event-error" type="warning" showIcon message={error} />}
      {preview && (
        <div className="event-preview">
          <div className="event-preview-title"><strong>模型建议</strong><code>{preview.prompt_version} · {preview.model_version}</code></div>
          <dl>
            <div><dt>封港时长</dt><dd>{preview.suggested_overrides.closure_minutes === null ? '待确认' : `${preview.suggested_overrides.closure_minutes} 分钟`}</dd></div>
            <div><dt>可用岸桥</dt><dd>{preview.suggested_overrides.available_crane_count === null ? '待确认' : `${preview.suggested_overrides.available_crane_count} 台`}</dd></div>
            <div><dt>关闭泊位</dt><dd>{preview.suggested_overrides.closed_berth_ids.join('、') || '未指定'}</dd></div>
          </dl>
          {preview.warnings.length > 0 && <ul>{preview.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>}
          <Button type="default" onClick={applySuggestion}>应用建议</Button>
        </div>
      )}
    </section>
  )
}

function errorMessage(code?: string): string {
  if (code === 'MODEL_UNAVAILABLE') return '模型服务暂不可用，请直接填写下方结构化表单。'
  if (code === 'NOT_FOUND') return '场景已变化，请刷新或重新选择场景。'
  if (code === 'VALIDATION_ERROR') return '事件描述或模型建议不符合场景约束，请检查后重试。'
  return '事件解析失败，请重试或直接填写结构化表单。'
}

import { useEffect, useRef } from 'react'
import * as echarts from 'echarts'

import type { RecoveryPlan, ScenarioSnapshot } from './types'


export interface GanttRow { berthId: string; berthName: string; vesselId: string; vesselName: string; start: number; end: number; cranes: number }
export interface CargoMarker { cargoBatchId: string; vesselId: string; vesselName: string; completion: number; metDeadline: boolean | null }

export function buildGanttData(snapshot: ScenarioSnapshot, plan: RecoveryPlan | null): GanttRow[] {
  if (!plan) return []
  const berthNames = new Map(snapshot.berths.map((item) => [item.berth_id, item.name]))
  const vesselNames = new Map(snapshot.vessels.map((item) => [item.vessel_id, item.name]))
  return plan.assignments.map((item) => ({
    berthId: item.berth_id,
    berthName: berthNames.get(item.berth_id) ?? item.berth_id,
    vesselId: item.vessel_id,
    vesselName: vesselNames.get(item.vessel_id) ?? item.vessel_id,
    start: item.start_minute,
    end: item.end_minute,
    cranes: item.crane_count,
  })).sort((left, right) => left.berthId.localeCompare(right.berthId) || left.start - right.start || left.vesselId.localeCompare(right.vesselId))
}

export function buildCargoMarkers(snapshot: ScenarioSnapshot, plan: RecoveryPlan | null): CargoMarker[] {
  if (!plan) return []
  const vesselNames = new Map(snapshot.vessels.map((item) => [item.vessel_id, item.name]))
  return plan.cargo_completions.map((item) => ({
    cargoBatchId: item.cargo_batch_id,
    vesselId: item.vessel_id,
    vesselName: vesselNames.get(item.vessel_id) ?? item.vessel_id,
    completion: item.completion_minute,
    metDeadline: item.met_connection_deadline,
  })).sort((left, right) => left.completion - right.completion || left.cargoBatchId.localeCompare(right.cargoBatchId))
}

export function RunGantt({ snapshot, plan }: { snapshot: ScenarioSnapshot; plan: RecoveryPlan }) {
  const ref = useRef<HTMLDivElement>(null)
  const rows = buildGanttData(snapshot, plan)
  const cargoMarkers = buildCargoMarkers(snapshot, plan)
  useEffect(() => {
    if (!ref.current || typeof ResizeObserver === 'undefined') return
    const chart = echarts.init(ref.current, undefined, { renderer: 'svg' })
    chart.setOption({
      animationDuration: 500,
      grid: { left: 100, right: 28, top: 28, bottom: 42 },
      xAxis: { type: 'value', name: '相对分钟', axisLabel: { color: '#8fa6ad' }, splitLine: { lineStyle: { color: 'rgba(116,148,154,.16)' } } },
      yAxis: { type: 'category', data: rows.map((row) => row.berthName), axisLabel: { color: '#d9e5e7' } },
      series: [{ type: 'bar', data: rows.map((row) => row.end - row.start), barWidth: 20, itemStyle: { color: '#f28b30', borderRadius: 2 }, label: { show: true, position: 'inside', formatter: ({ dataIndex }: { dataIndex: number }) => `${rows[dataIndex]?.vesselName} · ${rows[dataIndex]?.cranes}桥`, color: '#081619' } }],
    })
    const observer = new ResizeObserver(() => chart.resize())
    observer.observe(ref.current)
    return () => { observer.disconnect(); chart.dispose() }
  }, [rows])
  return <div className="gantt-shell"><div className="gantt-chart" ref={ref} aria-hidden="true" /><div className="gantt-ledger" aria-label="FCFS 调度明细">{rows.map((row) => <div key={row.vesselId}><span>{row.berthName}</span><strong>{row.vesselName}</strong><code>{row.start}—{row.end} · {row.cranes}桥</code></div>)}</div>{cargoMarkers.length > 0 && <div className="cargo-ledger" aria-label="货物完成状态">{cargoMarkers.map((marker) => <div key={marker.cargoBatchId}><code>{marker.cargoBatchId}</code><span>{marker.vesselName}</span><strong>{marker.completion} min · {marker.metDeadline === null ? '无联运时限' : marker.metDeadline ? '按时衔接' : '错过衔接'}</strong></div>)}</div>}</div>
}

import { describe, expect, it } from 'vitest'

import { buildCargoMarkers, buildGanttData } from './RunGantt'
import { runDetail } from './testFixtures'


describe('FCFS Gantt transforms', () => {
  it('builds deterministic berth lanes and relative-integer assignment bars', () => {
    const detail = runDetail()
    expect(buildGanttData(detail.snapshot, detail.result?.plan ?? null)).toEqual([
      { berthId: 'berth-c1', berthName: '一号泊位', vesselId: 'vessel-c1', vesselName: '海辰轮', start: 480, end: 510, cranes: 2 },
      { berthId: 'berth-c2', berthName: '二号泊位', vesselId: 'vessel-c2', vesselName: '远洋轮', start: 510, end: 540, cranes: 1 },
    ])
    expect(buildGanttData(detail.snapshot, null)).toEqual([])
  })

  it('builds deterministic cargo completion markers from engine output', () => {
    const detail = runDetail()
    expect(buildCargoMarkers(detail.snapshot, detail.result?.plan ?? null)).toEqual([
      { cargoBatchId: 'cargo-1', vesselId: 'vessel-c1', vesselName: '海辰轮', completion: 505, metDeadline: true },
    ])
  })
})

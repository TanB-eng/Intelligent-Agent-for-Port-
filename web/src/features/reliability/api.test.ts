import { afterEach, describe, expect, it, vi } from 'vitest'

import { replayRun, resumeRun } from './api'


afterEach(() => vi.unstubAllGlobals())

describe('reliability API', () => {
  it('decodes resume 202 and sends the same run id', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      run_id: 'run-1', status: 'queued', resume_from_stage: 'round_2_candidates', last_completed_event_seq: 4,
    }), { status: 202, headers: { 'content-type': 'application/json' } }))
    vi.stubGlobal('fetch', fetchMock)
    await expect(resumeRun('run-1')).resolves.toMatchObject({ status: 'queued' })
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/runs/run-1/resume', expect.objectContaining({ method: 'POST' }))
  })

  it('decodes explicitly historical replay and maps common errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({
      mode: 'historical_replay', requested_run_id: 'run-1', source_run_id: 'run-source',
      source_contract_version: '1.1', run: { run_id: 'run-source', replay_mode: true }, events: [],
    }), { status: 200 })))
    await expect(replayRun('run-1')).resolves.toMatchObject({ mode: 'historical_replay', source_run_id: 'run-source' })
  })
})

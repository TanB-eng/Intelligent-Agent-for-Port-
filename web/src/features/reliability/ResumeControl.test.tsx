import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ResumeControl } from './ResumeControl'


afterEach(() => vi.unstubAllGlobals())

describe('ResumeControl', () => {
  it('is paused-only and shows queued only after success', async () => {
    const { rerender } = render(<ResumeControl runId="run-1" paused={false} />)
    expect(screen.queryByRole('button')).toBeNull()
    rerender(<ResumeControl runId="run-1" paused />)
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({
      run_id: 'run-1', status: 'queued', resume_from_stage: 'round_2_candidates', last_completed_event_seq: 4,
    }), { status: 202 })))
    fireEvent.click(screen.getByRole('button', { name: /检查点恢复/ }))
    await waitFor(() => expect(screen.getByText('恢复任务已排队')).toBeInTheDocument())
  })
})

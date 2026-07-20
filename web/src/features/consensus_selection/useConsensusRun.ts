import { useEffect, useState } from 'react'

import { ConsensusApiError, getLatestConsensusRun } from './api'
import type { ConsensusRunDetail } from './types'


export type ConsensusRunState =
  | { status: 'loading' }
  | { status: 'empty' }
  | { status: 'error'; code: string }
  | { status: 'ready'; detail: ConsensusRunDetail }

export function useConsensusRun(): ConsensusRunState {
  const [state, setState] = useState<ConsensusRunState>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getLatestConsensusRun(controller.signal).then(
      (detail) => setState(detail ? { status: 'ready', detail } : { status: 'empty' }),
      (error) => {
        if (!controller.signal.aborted) setState({ status: 'error', code: error instanceof ConsensusApiError ? error.error.code : 'INTERNAL_ERROR' })
      },
    )
    return () => controller.abort()
  }, [])
  return state
}

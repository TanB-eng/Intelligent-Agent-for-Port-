import { Card, Empty, Space, Tag, Typography } from 'antd'

import './module.css'
import type { AgentProposal, AgentRole } from './types'


const roleLabels: Record<AgentRole, string> = {
  port: '港口运营', carrier: '船公司', cargo_owner: '货主保障',
}

export function ProposalCards({ proposals }: { proposals: AgentProposal[] }) {
  if (proposals.length === 0) return <Empty description="暂无结构化提案" />
  return <div className="proposal-grid">
    {proposals.map((proposal) => <div key={proposal.proposal_id}>
      <Card title={roleLabels[proposal.agent_role]} extra={<Tag color="blue">模型输出</Tag>} className="proposal-card">
        {proposal.actions.length === 0 ? <Typography.Text type="secondary">暂无动作</Typography.Text> : proposal.actions.map((action) => <section key={action.action_id} className="proposal-action">
          <Space wrap><Tag>{action.action_type}</Tag><Typography.Text>{action.rationale}</Typography.Text></Space>
          <div className="proposal-sources">{action.source_refs.map((source) => <Typography.Text code key={source}>{source}</Typography.Text>)}</div>
        </section>)}
      </Card>
    </div>)}
  </div>
}

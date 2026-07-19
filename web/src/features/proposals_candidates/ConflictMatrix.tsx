import { Card, Empty, Space, Tag, Typography } from 'antd'

import './module.css'
import type { Conflict } from './types'


export function ConflictMatrix({ conflicts }: { conflicts: Conflict[] }) {
  if (conflicts.length === 0) return <Empty description="未检测到提案冲突" />
  return <div className="proposal-stack">
    {conflicts.map((conflict) => <Card key={conflict.conflict_id} size="small" title={conflict.description} extra={<Tag color="gold">引擎计算</Tag>}>
      <Space wrap>
        <Tag>{conflict.conflict_type}</Tag>
        {conflict.participant_roles.map((role) => <Tag key={role}>{role}</Tag>)}
        {conflict.resource_ids.map((resource) => <Typography.Text code key={resource}>{resource}</Typography.Text>)}
        {conflict.start_minute !== null && conflict.end_minute !== null && <Typography.Text>{conflict.start_minute}–{conflict.end_minute} 分钟</Typography.Text>}
      </Space>
    </Card>)}
  </div>
}

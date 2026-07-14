# 05-consensus-selection — 单轮共识、协调选择与重放

## 1. 模块目标

实现三方评价、共识交集、直接/协调/兜底选择、冻结快照重放和单轮决策报告闭环。

## 2. 负责功能

NegotiationResponse、共识计算、协调决策智能体、最小遗憾兜底、单轮协商子图、SelectedOption/DecisionTrace、三哈希重放和决策报告。

## 3. 明确不负责

不生成提案/候选，不生成或应用让步，不组装第二轮，不实现 SSE/checkpoint 或评测。

## 4. 用户旅程

三方查看同一候选集 → 各自返回接受/拒绝 → 系统求交集 → 唯一共识直接选、多个共识由协调者选、无共识交给后续让步/兜底 → 重放验证 → 查看报告。

## 5. 前端页面/组件

拥有接受/拒绝标记、单轮协商时间线、选择模式/异议展示、最终甘特图和决策报告；复用 Module 04 候选组件。

## 6. 后端 API

无新增 HTTP 路由；通过 Module 03 运行查询返回结果。选择与响应是内部服务契约。

## 7. 服务/业务逻辑

`ConsensusService`、`CoordinatorSelector`、`DeterministicFallback`、`SingleRoundSubgraph`、`ReplayVerifier`。恰一个共同接受选项不调用协调模型。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `negotiation_responses`、`selected_options`、`decision_traces` 和对应契约类型；计划/指标仍归 Module 02。

## 9. 本模块拥有的文件和目录

`server/app/modules/consensus_selection/`、`web/src/features/consensus_selection/`、`tests/unit/consensus_selection/`、`tests/integration/consensus_selection/`、`tests/smoke/consensus_selection/`。

## 10. 公共契约

实现 `coordination.md` 的 Module 05 类型；消费 `engine.md`、`run-api.md` 和 Module 04 CandidateService。

## 11. 依赖的前序模块

直接依赖 Module 00 结构化模型客户端、Module 02 重放引擎、Module 03 运行服务、Module 04 候选服务。

## 12. 依赖本模块的后续模块

Module 06 复用单轮子图和兜底，Module 08 包装执行，Module 09 读取决策数据。

## 13. 错误和边界情况

过期候选集、集合外 option、响应未覆盖候选、非法协调输出、协调重试失败、哈希篡改和无共识都有确定分支。无冲突不等于自动跳过三方评价。

## 14. 测试方法

假模型覆盖恰一/多/空共识、全接受/部分/全拒绝、协调非法；注入哈希篡改；Playwright 查看时间线/报告；累计 smoke 全跑。

## 15. 验收标准

- 恰一共识不调用协调者；多个共识只在交集内选择；
- 兜底包含 trigger_reason、反对角色和覆盖异议；
- 只有候选集合唯一且评价规则可确定时可直达选中，不能仅凭“无冲突”跳过；
- 重放三哈希一致，篡改进入 failed。

## 16. 实施阶段摘要

OpenSpec change：`module-05-consensus-selection`。阶段：响应/交集 → 选择/兜底 → 单轮子图 → 重放/追踪 → 报告/E2E。

## 17. 当前状态

未开始；依赖 Module 04 已验证归档。

## 18. 开放问题/后续事项

无。让步和第二轮必须由 Module 06 通过公开子图组合，不修改本模块内部节点。

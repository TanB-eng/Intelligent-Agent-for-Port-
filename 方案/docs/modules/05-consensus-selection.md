# 05-consensus-selection — 共识、协调选择与哈希重放（核心模块）

## 1. 模块目标

实现单轮协商闭环:三方评价候选 → 共识集合 → 协调选择/直接选中 → 冻结快照重放核对三哈希 → 决策报告。完成后主场景在假模型下端到端跑通"单轮共识"全流程。

## 2. 负责功能

- `NegotiationResponse` 收集(三方并行评价当前候选,含 `candidate_set_id` 校验);
- 共识判定(交集规则,architecture.md 四):恰一个直接选中(省协调调用)/多个交协调者/为空转让步(让步在 06,本模块先接"无共识且无人让步 → 兜底"分支);
- 协调决策智能体:只能返回共识集合内 `option_id`;未知/越界 option_id 修复一次,仍非法 → 共识集合内确定性兜底并标注(D-011);
- **最小遗憾兜底**(排序见 architecture.md 八)——06 的两轮失败路径复用本实现;
- `replay_selected_option`:冻结快照重放,逐项核对 policy/plan/metrics 三哈希,不一致 → `failed`(D-002/十二);
- LangGraph 主图组装(单轮路径):`freeze_snapshot → … → select_option → replay → finalize_report`,节点结果写库;
- `DecisionTrace` / 三类 Provenance 的落库与查询;
- 前端:协商时间线(提案/冲突/候选/接受/拒绝/选中,状态标签对应 RunEvent)、候选对比视图补每智能体接受/拒绝标记、决策报告页(最终甘特图、责任主体、提案→计划追踪、基准对比)。

## 3. 明确不负责

让步与第二轮(06)、SSE 实时推送(08,本模块沿用轮询)、真实模型运行(09 前只做冒烟)。

## 4. 错误与边界情况（必测清单）

- 恰一个共同接受选项时**不发生**协调模型调用;
- 协调者返回共识集合外/已 superseded 的 option_id → 修复 → 兜底,`selection_mode=deterministic_fallback` 且展示触发原因与异议;
- 无共识且无人让步 → 直接兜底,不重复相同调用;
- 重放哈希被故意篡改时运行进入 `failed`(注入式测试);
- 基础无冲突场景:跳过不必要协商,直达选中。

## 5. 数据结构

`NegotiationResponse`、`SelectedOption`(option_id、selection_mode、理由、异议引用)、`DecisionTrace`。

## 6. 依赖 / 被依赖

依赖 04;被 06/08/09 依赖。

## 7. 测试方法

假模型剧本:全接受/部分接受/全拒绝/协调者非法输出;哈希重放注入测试;Playwright:主场景 → 时间线 → 报告。

## 8. 验收标准

- [ ] 主场景假模型下单轮共识端到端完成,报告页可见提案→计划追踪;
- [ ] 三哈希重放一致;篡改注入测试进入 failed;
- [ ] 兜底路径自我标注完整(D-011);
- [ ] 无冲突场景跳过协商;
- [ ] progress.md 已更新。

## 9. 当前状态 / 待办

未开始。Open Questions:无。

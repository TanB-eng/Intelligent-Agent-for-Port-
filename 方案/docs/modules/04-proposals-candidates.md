# 04-proposals-candidates — 三方提案与候选生成

## 1. 模块目标

实现三个业务智能体的受限提案、确定性校验/冲突检测、候选枚举、Pareto 筛选和六槽位截断。

## 2. 负责功能

港口/船公司/货主提示词与权限、假模型、提案校验、Conflict、候选生成子流程、ReferencePreferenceSet、偏好满足度和候选对比 UI。

## 3. 明确不负责

不判断共识、不调用协调者、不应用让步、不组装完整两轮图、不实现 SSE 或正式评测。

## 4. 用户旅程

运行冻结快照 → 三方并行提交结构化提案 → 引擎拒绝非法动作 → 展示冲突 → 生成最多6个可行、取舍不同的候选供后续评价。

## 5. 前端页面/组件

拥有提案卡、模型/引擎归因徽章、冲突矩阵和候选对比组件；不拥有接受/拒绝、让步或最终报告组件。

## 6. 后端 API

无新增 HTTP 路由。结果通过 Module 03 RunDetail/RunEvent read model 展示。

## 7. 服务/业务逻辑

`ProposalService`、`ProposalValidator`、`ConflictDetector`、`CandidateService`、偏好满足评分与 Module 05 可复用的候选生成子流程。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `agent_proposals`、`conflicts`、`candidate_sets`、`candidate_evaluations`、`reference_preference_sets`，以及对应契约类型。

## 9. 本模块拥有的文件和目录

`server/app/modules/proposals_candidates/`、`web/src/features/proposals_candidates/`、`tests/unit/proposals_candidates/`、`tests/integration/proposals_candidates/`、`tests/smoke/proposals_candidates/`。

## 10. 公共契约

实现 `coordination.md` 的 Module 04 类型；消费 `scenario.md`、`engine.md`、`run-api.md`。发布 CandidateService，后续模块不得直接写候选表。

## 11. 依赖的前序模块

直接依赖 Module 00 结构化模型客户端、Module 01 快照、Module 02 引擎、Module 03 运行服务。

## 12. 依赖本模块的后续模块

Module 05、06、09 直接消费候选/参考偏好；Module 08 包装其图节点。

## 13. 错误和边界情况

未知实体、额外字段、越权动作、范围错误、空提案、模型非法 JSON、空 Pareto 集和重复候选都有确定错误；修复一次仍非法使运行 paused。

## 14. 测试方法

假模型覆盖正常/超时/非法/越权；主场景冲突与至少2候选；六槽位黄金测试；30场景记录 `tests/artifacts/candidate-pareto-sizes.json`；三角色机制消融；累计 smoke 全跑。

## 15. 验收标准

- 主场景至少一个 Conflict、至少两个候选；候选的五项效率向量或三角色偏好向量至少一项不同；
- 平衡候选截断后存活；
- 删除货主提案、修改港口泊位偏好、删除船公司时间窗三项消融均使候选/计划/指标至少一项可解释变化；
- 所有 ResolutionOption 均 feasible=true 且哈希齐全。

## 16. 实施阶段摘要

OpenSpec change：`module-04-proposals-candidates`。阶段：假模型/提案 → 校验/冲突 → 候选/Pareto → 截断/偏好 → UI/消融。

## 17. 当前状态

未开始；依赖 Module 03 已验证归档。

## 18. 开放问题/后续事项

真实 DeepSeek 只做录制回放契约冒烟，不作为本模块关闭条件；正式重复评测归 Module 09。

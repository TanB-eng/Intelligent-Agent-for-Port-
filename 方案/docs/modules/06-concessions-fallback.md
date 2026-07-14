# 06-concessions-fallback — 让步、第二轮与不可行分支

## 1. 模块目标

在前序单轮子图上组合让步、候选重生成、第二轮、最终兜底和业务不可行全部分支。

## 2. 负责功能

五类 Concession、选择/整批校验/原子应用、完整两轮组合图、旧候选失效、空候选分支、predicted/realized effect 和不可行诊断 UI。

## 3. 明确不负责

不重新实现提案/候选服务、单轮共识或兜底排序；不直接写候选/运行表；不实现 SSE、checkpoint、时延预算。

## 4. 用户旅程

第一轮无共识或空候选 → 受影响角色选择引擎提供的让步 → 整批校验并原子应用 → 新候选集 → 第二轮评价 → 共识选择、兜底或不可行诊断。

## 5. 前端页面/组件

拥有让步节点、预估/重算对比、superseded 标记和不可行诊断；复用04候选和05时间线/报告组件。

## 6. 后端 API

无新增 HTTP 路由；完整结果通过 Module 03 查询，后续由 Module 08 SSE 推送。

## 7. 服务/业务逻辑

`ConcessionService`、`ConcessionBatchValidator`、`TwoRoundCoordinationGraph`。调用 Module 04 CandidateService 重生成，调用 Module 05 单轮子图/兜底。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `concessions`、ConcessionChoice/BatchResult；不拥有 candidate_set、selected_option 或 run_event 表。

## 9. 本模块拥有的文件和目录

`server/app/modules/concessions_fallback/`、`web/src/features/concessions_fallback/`、`tests/unit/concessions_fallback/`、`tests/integration/concessions_fallback/`、`tests/smoke/concessions_fallback/`。

## 10. 公共契约

实现 `coordination.md` 的 Module 06 类型；消费 `run-api.md`、Module 04 CandidateService 和 Module 05 ConsensusService/SingleRoundSubgraph。

## 11. 依赖的前序模块

直接依赖 Module 00、03、04、05。

## 12. 依赖本模块的后续模块

Module 08 包装完整图，Module 09 运行多智能体臂，Module 10 使用让步演示路径。

## 13. 错误和边界情况

同动作多让步、恢复已让步偏好、取消紧急保护、第二轮新让步、过期 candidate_set、重生成仍空和无可放宽动作均有确定结果。

## 14. 测试方法

每条状态图边至少一例；让步约束专项；同动作冲突整批失败；空→非空、空→不可行、第二轮无共识→兜底；4个不可行场景；船公司让步消融；累计 smoke 全跑。

## 15. 验收标准

- 同一 action_id 多让步使整批失败，不保留排序第一项；成功批次单事务提交；
- 重生成使用全新 candidate_set/option ID，并重新检查空集合；
- 第二轮必终止；不可行返回 completed+feasible=false 且 plan=null；
- 主场景至少一个动作经让步变化。

## 16. 实施阶段摘要

OpenSpec change：`module-06-concessions-fallback`。阶段：让步类型/校验 → 原子提交 → 重生成/失效 → 两轮图 → 不可行/UI/路径覆盖。

## 17. 当前状态

未开始；依赖 Module 05 已验证归档。

## 18. 开放问题/后续事项

无。55/85秒预算只能由 Module 08 包装完整图，不写入本模块业务节点。

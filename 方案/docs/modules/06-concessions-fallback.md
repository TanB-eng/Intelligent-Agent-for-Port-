# 06-concessions-fallback — 让步、第二轮与不可行分支（核心模块）

## 1. 模块目标

补全协商机制的全部剩余分支:引擎生成让步、原子应用、候选重生成、第二轮、空候选分支、`completed + feasible=false`。完成后主状态图(architecture.md 三)全部路径可达且被测试覆盖。

## 2. 负责功能

- 让步生成器:按五类模板从当前 `Conflict` 派生 `Concession`(约束全集见 architecture.md 五:单向放宽、每动作一次、每智能体每轮一个、emergency 批次不可取消保护、只发给冲突动作所有者、第二轮不再生成);
- `apply_all_concessions`:同轮全部选中让步基于让步前快照校验后**单事务原子应用**;两让步改同一 action_id 时拒绝(确定性规则:按 concession_id 排序保留第一个并记录);
- `regenerate_candidates`:新 `candidate_set_id`、全新 option_id、旧选项 superseded;**重生成路径必须再过空候选检查(D-019)**;
- 空候选分支:`request_concession_choices_without_options`(不做空选项集接受/拒绝调用);
- 第二轮 `collect_option_responses(round=2)` 与终止语义;
- `completed + feasible=false`:输出不可行原因与约束诊断,不生成"可执行的最小损失方案";
- `predicted_effect` / `realized_effect` 分别标注;
- 前端:时间线的让步节点(谁、让了什么、预估 vs 重算)、superseded 候选灰显、不可行诊断页。

## 3. 明确不负责

兜底排序实现(05 已交付,本模块只接线两轮失败路径);时延预算(08)。

## 4. 错误与边界情况（必测清单）

- 同轮多让步原子应用;同一动作不能循环让步;第二轮不生成新让步;
- 让步后单向性:后续轮次不得恢复原偏好;
- 过期 `candidate_set_id` / 旧 option_id 返回领域错误;
- 空候选 → 让步 → 重生成非空 → 正常继续;空候选 → 无让步 → feasible=false;
- 第二轮仍无共识 → 兜底;第二轮候选仍空 → feasible=false;
- infeasible-01..04 场景端到端返回 feasible=false 且无伪造计划;
- 机制消融(D-020):删除船公司让步 → 候选集合或延误变化。

## 5. 数据结构

`Concession`(含 predicted_effect)、candidate_set 版本化结构。

## 6. 依赖 / 被依赖

依赖 05;被 09 依赖。

## 7. 测试方法

假模型剧本覆盖上述全部分支;状态图路径覆盖表(每条边至少一个用例);LangGraph 图级集成测试。

## 8. 验收标准

- [ ] 主状态图全部分支路径覆盖表通过;
- [ ] 主场景假模型下"至少一项动作在让步后改变"断言通过;
- [ ] 4 个不可行场景端到端 feasible=false;
- [ ] 让步约束每条均有专项用例;
- [ ] progress.md 已更新。

## 9. 当前状态 / 待办

未开始。Open Questions:无。

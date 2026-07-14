# 09-evaluation — 三臂评测与消融

## 1. 模块目标

交付 FCFS、单智能体、多智能体同源评测、严格偏好评分、费用闸门、真实模型消融和可追溯报告。

## 2. 负责功能

单智能体臂、评分器、评测 CLI、10场景重复实验、中位数/IQR/配对差值、费用/模型审计、评测 API 和两层消融的真实模型部分。

## 3. 明确不负责

不修改引擎、候选、协商或可靠性规则，不执行 HTTP 单任务锁，不制作最终答辩材料，不报告 p 值。

## 4. 用户旅程

评测操作者查看预计调用/费用 → 明确确认 → 系统按同源场景执行三臂 → 检查 hash 一致性 → 生成预注册判断 → 前端/答辩读取最新报告。

## 5. 前端页面/组件

拥有评测总览、三臂指标/IQR/配对差值、费用/模型版本和允许主张；不拥有比赛讲稿。

## 6. 后端 API

拥有 `GET /api/v1/evaluations/latest`；评测启动使用本地 CLI，不新增远程启动 API。

## 7. 服务/业务逻辑

`EvaluationRunner`、`SingleAgentArm`、`PreferenceScorer`、`ReportBuilder`、费用估算/确认、审计存档；并发最大2。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `evaluation_runs`、`evaluation_results` 和报告记录；只读消费运行/候选/协商数据。

## 9. 本模块拥有的文件和目录

`server/app/modules/evaluation/`、`web/src/features/evaluation/`、`tests/unit/evaluation/`、`tests/integration/evaluation/`、`tests/smoke/evaluation/`、`tests/artifacts/evaluation/`。

## 10. 公共契约

实现 `evaluation.md`，消费 scenario/engine/run-api/coordination/reliability 契约；同源 preference_set_hash 是硬不变量。

## 11. 依赖的前序模块

直接依赖 Module 00、01、02、03、04、05、06、08。

## 12. 依赖本模块的后续模块

Module 10 只使用本模块已存档的真实评测数字和自动判定。

## 13. 错误和边界情况

费用未确认、hash/版本混杂、样本缺失、不可行场景、零分母、模型中途版本变化、局部失败和无完成报告均有明确失败/排除规则。

## 14. 测试方法

假模型零费用全流程；七类动作×保留/让步/覆盖评分黄金用例；同源 hash 注入；费用闸门；无 p 值；真实模型短时间窗运行；累计 smoke 全跑。

## 15. 验收标准

- 10场景×(FCFS1+单3+多3)=70次策略运行完整存档；
- 同一场景/重复三臂使用同一 preference_set_hash；
- n=3 只报告中位数/IQR/配对差值；
- 预注册结论自动输出，数字均能追溯到运行和哈希；
- 无 `--confirm-cost` 不调用模型。

## 16. 实施阶段摘要

OpenSpec change：`module-09-evaluation`。阶段：评分器/单臂 → CLI/费用门 → 假模型评测 → API/UI → 真实评测/消融/审计。

## 17. 当前状态

未开始；依赖 Module 08 已验证归档。

## 18. 开放问题/后续事项

头条场景重复提升至5次仅在预算允许且执行前记录配置时启用；不得混入3次主结果假装显著性。

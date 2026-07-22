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

拥有 `GET /api/v1/evaluations/latest`；评测启动使用本地 CLI，不新增远程启动 API。CLI 只经 Module 03 新发布的 `EvaluationRunPort` 创建/转换/完成策略运行，评测运行全程 `active_slot=null`；既有 HTTP 五个 API、单活动锁、worker 和错误语义不变。

## 7. 服务/业务逻辑

`EvaluationRunner`、`SingleAgentArm`、`PreferenceScorer`、`ReportBuilder`、费用估算/确认、审计存档；并发最大2。Module 06 runtime 只增加可选 `reference/repeat_index` 注入，默认行为逐字节兼容；Module 08 `ReliabilityRunner` 只增加本地 `run_evaluation`，现有 `__call__` 和 router 不变。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `evaluation_runs`、`evaluation_results` 和报告记录；只读消费运行/候选/协商数据。

## 9. 本模块拥有的文件和目录

`server/app/modules/evaluation/`、`web/src/features/evaluation/`、`tests/unit/evaluation/`、`tests/integration/evaluation/`、`tests/smoke/evaluation/`、`tests/artifacts/evaluation/`。

经 D-046 人工批准的受控共享边缘仅限：

- Module 03：`server/app/modules/run_api_frontend/service.py`、`writer.py`、`tests/unit/run_api_frontend/test_service.py`、`test_persistence.py`、`tests/integration/run_api_frontend/test_run_api.py`；
- Module 04（D-046 附录）：`server/app/modules/proposals_candidates/candidate_service.py`、`tests/unit/proposals_candidates/test_candidate_service.py`，只增加纯读 `get_reference_set(id)` 及其存在/缺失/零变更测试；
- Module 06：`server/app/modules/concessions_fallback/runtime.py`、`tests/unit/concessions_fallback/test_runtime.py`；
- Module 08 backend：`server/app/modules/reliability/runner.py`、`__init__.py`、`tests/unit/reliability/test_runner.py`；明确不含 `reliability/router.py`、`test_router.py`；
- Module 08 frontend：`web/src/features/reliability/routes.tsx`、`routes.test.tsx`，只做 `/reports` descriptor 静态交接并保留现有报告视图。
- Playwright（D-046 附录）：只允许新增 `web/tests/smoke/evaluation/evaluation.spec.ts`，不得修改 Playwright 配置或任何既有浏览器测试。

若实施需要任何其他前序生产/测试文件，必须停止并重新申请。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-09-evaluation`，消费第2节平台 descriptor/自动发现规则及第3–6、8节契约；同源 preference_set_hash 是硬不变量。

## 11. 依赖的前序模块

直接依赖 Module 00、01、02、03、04、05、06、08。

## 12. 依赖本模块的后续模块

Module 10 只使用本模块已存档的真实评测数字和自动判定。

## 13. 错误和边界情况

费用未确认、hash/版本混杂、样本缺失、不可行场景、零分母、模型中途版本变化、局部失败和无完成报告均有明确失败/排除规则。真实模式缺少 `LLM_API_KEY` 时在任何运行/调用前明确 skipped/not-run；不伪造、不联网、不以假模型结果冒充。

## 14. 测试方法

假模型零费用全流程；七类动作×保留/让步/覆盖评分黄金用例；同源 hash 注入；费用闸门；无 p 值；Module 03 HTTP 单锁回归；Module 06 默认调用逐字节兼容；Module 08 既有入口签名回归；`/reports` 单 descriptor 且组合现有视图；真实模型短时间窗运行；累计 smoke 全跑。

## 15. 验收标准

- 10场景×(FCFS1+单3+多3)=70次不同策略运行完整存档；FCFS 每场景执行一次并针对三个同源参考集分别评分；
- 同一场景/重复三臂使用同一 preference_set_hash；
- n=3 只报告中位数/IQR/配对差值；
- 预注册结论自动输出，数字均能追溯到运行和哈希；
- 无 `--confirm-cost` 不调用模型。

## 16. 实施阶段摘要

OpenSpec change：`module-09-evaluation`。阶段：评分器/单臂 → CLI/费用门与受控端口 → 假模型评测 → API/UI 与 `/reports` 交接 → 真实评测/消融/审计。真实阶段依赖 `LLM_API_KEY`；缺失则记录 skipped/not-run，不阻塞 CI 假模型验收，但不能宣称真实结果完成。

## 17. 当前状态

实现与累计验证完成；OpenSpec tasks 60/60，当前停在用户验证/归档批准门。默认真实 CLI 已按 D-047 接通显式本地 composition，根 `.env` 只在费用确认后加载且保持 Git ignored。Module 08 已验证归档，D-046 四项受控边缘、Module 04 只读附录及 Playwright add-only 附录均按批准范围落地；未经明确指令不得 sync/archive。

## 18. 开放问题/后续事项

头条场景重复提升至5次仅在预算允许且执行前记录配置时启用；不得混入3次主结果假装显著性。

`/reports` 按 Module 08 的既有静态交接模式由 Module 09 成为唯一 descriptor provider；Module 09 直接组合导出的 Module 08 `ReliabilityReportPage`，不得复制可靠性状态、协商时间线或决策报告。`/negotiation` 仍归 Module 08。

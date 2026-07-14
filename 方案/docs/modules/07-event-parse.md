# 07-event-parse — 事件研判与用户确认

## 1. 模块目标

实现带场景上下文的自然语言事件解析预览，使用户确认后的结构化参数安全进入现有运行 API。

## 2. 负责功能

事件研判智能体、TYPHOON_CLOSURE 闭集、scenario_id 上下文校验、一次修复、解析 API、前端建议预览和表单覆盖。

## 3. 明确不负责

不创建运行、不保存确认状态、不计算影响/冲突、不支持其他事件类型、不修改推演主图。

## 4. 用户旅程

用户选场景并输入事件 → 查看标注“模型建议”的结构化预览/警告 → 修改或确认表单 → POST runs 创建运行；模型不可用时直接使用表单。

## 5. 前端页面/组件

拥有自然语言输入、解析按钮、建议/警告预览和确认状态组件；通过公开插槽接入 Module 03 场景控制台。

## 6. 后端 API

拥有 `POST /api/v1/events/parse`；请求必须包含 `scenario_id` 和 `event_text`。

## 7. 服务/业务逻辑

`EventParseService` 加载场景边界、调用 DeepSeek JSON mode、Pydantic 闭集校验、一次定向修复；不持久化解析结果。

## 8. 本模块拥有的数据表/数据结构

拥有 `ParsedEvent` 类型；无数据库表、无 parse_id、无 confirmed 字段。

## 9. 本模块拥有的文件和目录

`server/app/modules/event_parse/`、`web/src/features/event_parse/`、`tests/unit/event_parse/`、`tests/integration/event_parse/`、`tests/smoke/event_parse/`。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-07-event-parse`，消费第3节场景和第5节运行契约。解析建议不能替代 POST runs 的最终结构化校验。

## 11. 依赖的前序模块

直接依赖 Module 00 结构化模型客户端、Module 01 场景服务和 Module 03 场景控制台/运行 API。

## 12. 依赖本模块的后续模块

Module 10 演示第一拍直接依赖；Module 08 仅提供模型故障基础设施，不构成本模块前置依赖。

## 13. 错误和边界情况

未知场景/泊位、封港负数、岸桥99、额外字段、提示注入、空文本、超时、429和未确认启动均有明确错误/降级。

## 14. 测试方法

假模型正常/幻觉/越界/注入/超时；API 200/404/422/503；Playwright 解析→修改→确认→启动及模型不可用→表单启动；累计 smoke 全跑。

## 15. 验收标准

- scenario_id 能约束泊位与岸桥范围；
- 解析不创建运行、不保存确认；显式表单覆盖建议；
- UI 正确归因“模型建议”，冲突仍归因确定性引擎；
- 云 API 不可用不阻止结构化表单运行。

## 16. 实施阶段摘要

OpenSpec change：`module-07-event-parse`。阶段：契约/提示词 → 服务/修复 → API → 前端预览/确认 → 故障/E2E。

## 17. 当前状态

未开始；依赖 Module 03 已验证归档，按串行顺序在 Module 06 后实施。

## 18. 开放问题/后续事项

无。新增事件类型必须先修改 product、契约和决策，不得在提示词中自由扩展。

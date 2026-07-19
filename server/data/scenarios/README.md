# 合成场景数据

本目录只保存可复现的合成港航场景，不包含 AIS、TOS 或真实港口生产数据。每个 JSON 文件拥有稳定 `scenario_id` 和语义化 `scenario_version`；业务时间统一使用相对整数分钟，`scenario_start_at` 只是固定的 UTC 展示锚点。

三个预设为 `basic-default`、`competition-main`、`pressure-crane-reduction`。`regression-01` 至 `regression-30` 是用于 schema、引用、冻结、哈希与确定性引擎回归的合成场景，按文件保持稳定 ID 和可审计输入差异。

`regression-manifest.json` 是 Module 01 拥有的测试 sidecar，版本为1.0，固定声明10个 conflict、8个 no-conflict、8个 scarcity、4个 infeasible。意图由 Module 02 已交付的 D-036 FCFS harness 验证；Module 01 只负责提供能满足既定判定的场景数据，不重定义可行性、资源等待、总延误或无计划语义。sidecar 不由 `ScenarioService` 加载，不进入 `ScenarioSnapshot`、运行时 API 或任何哈希。

`desired_recovery_window` 与 `desired_crane_count` 是场景侧软需求输入，只用于 Module 01 对比赛主场景执行窗口重叠和整数需求和大于有效容量的结构断言。二者不用于调度，不是硬约束，也不产生可行性或 scarcity 语义。

资源日历必须以半开区间连续覆盖 `[0,4320)`。冻结快照时才把封港时长、关闭泊位和可用岸桥数编译为有效日历；源 JSON 不会被原地修改。

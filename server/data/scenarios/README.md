# 合成场景数据

本目录只保存可复现的合成港航场景，不包含 AIS、TOS 或真实港口生产数据。每个 JSON 文件拥有稳定 `scenario_id` 和语义化 `scenario_version`；业务时间统一使用相对整数分钟，`scenario_start_at` 只是固定的 UTC 展示锚点。

三个预设为 `basic-default`、`competition-main`、`pressure-crane-reduction`。`regression-01` 至 `regression-30` 是用于 schema、引用、冻结与哈希回归的结构骨架；它们不携带可行、不可行或资源紧张结论。

`desired_recovery_window` 与 `desired_crane_count` 是场景侧软需求输入，只用于 Module 01 对比赛主场景执行窗口重叠和整数需求和大于有效容量的结构断言。二者不用于调度，不是硬约束，也不产生可行性或 scarcity 语义。

资源日历必须以半开区间连续覆盖 `[0,4320)`。冻结快照时才把封港时长、关闭泊位和可用岸桥数编译为有效日历；源 JSON 不会被原地修改。

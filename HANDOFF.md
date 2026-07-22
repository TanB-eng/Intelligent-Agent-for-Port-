# HANDOFF.md — 会话交接快照

```text
生成时间: 2026-07-19
生成者: 评审/裁决会话(Claude Code)
用途: 供新会话(--resume/--fork 或全新对话)快速恢复项目全貌。
权威提示: 本文件是快照,不是权威源。执行状态以 方案/docs/progress.md 为准,
裁决以 方案/docs/decisions.md 为准,契约以 方案/docs/contracts/前后端对接文档.md 为准。
```

## 一、项目与当前任务目标

**项目**:港链灵枢——港航突发事件多智能体协同推演平台(比赛项目)。
台风封港后,港口/船公司/货主三方智能体经结构化提案、共同接受集合和有限让步,
由确定性引擎生成可验证、可追溯的联合恢复方案。核心主张:多智能体提高接受度与
偏好平衡,效率作为预注册的非劣约束(不承诺更快更省)。

**开发方式**:单人 + AI 辅助,BoT_eng 文档驱动 + OpenSpec 变更管理,
11 个模块严格串行(00–10),每模块独立对话、批准门、边界审计、测试锁定。

**当前任务**:完成 `module-01-scenario-enrichment`(30 个回归场景真实内容
+ intent manifest),这是进入 Module 03 前的最后一道关卡。

## 二、关键决策(摘要,全文见 decisions.md D-001~D-036)

- **D-005**:参考偏好集对单智能体可见——隔离"协作结构"这一个变量;
- **D-015/D-022**:单人串行,纵向切片固定在 Module 03;时间人数不作约束;
- **D-026**:每模块走 OpenSpec change + 人工审批门,归档前必须用户确认;
- **D-028**:采用本机运行时 Node 24.14.0 / Python 3.11.9(推翻 Node22/Py3.12);
- **D-029**:中文路径下 uv 用 virtual-project 模式(`package=false`);
- **D-030**:场景层只声明结构性软需求(desired_* 字段),不作求解结论;
- **D-032**:规划范围 = 港口重开后 4320 分钟(已由 horizon-fix 落地);
- **D-033~D-035**:FCFS 全字段取值、效率指标公式、协调结果归 Module 05;
- **D-036**:regression-manifest.json v1.0 语义(10/8/8/4 四类意图,
  scarcity 带延误阈值),manifest 归 Module 01 所有,Module 02 只拥有验证 harness。

## 三、已完成内容(全部已归档,openspec/changes/archive/)

| Change | 内容 | 关键产物 |
|---|---|---|
| module-00-project-setup | 前后端骨架、health、ApiError、注册器、双 smoke | 21/21 tasks |
| module-01-scenario-data | 场景契约、ScenarioService、canonical 哈希、33 场景骨架 | 27/27,黄金 snapshot_hash |
| module-01-horizon-fix | 日历覆盖改为 [0, closure+4320),快照哈希更新 | 15/15,提交 4a76f4b |
| module-02-deterministic-engine | 调度/仿真/指标/FCFS/重放引擎,纯函数零 I/O | 51/51,125 测试,三黄金哈希 |
| module-02-harness-test-fix | 解耦"manifest 不存在"断言;新增条件验证测试 | 提交 7b11795/6ec9df2 |

黄金哈希(competition-main FCFS,engine-1/metrics-1):
policy `d9ff3ffc…0584` / plan `07d3d284…f89` / metrics `a90350bb…da8`。
人工推导底稿:`tests/unit/deterministic_engine/fixtures/competition-main-derivation.md`。

累计测试基线:后端 unit+integration 191(00:16 / 01:50 / 02:125)、
backend smoke 3、前端 Vitest 8、Playwright 4、build 通过。

## 四、当前实时状态(生成时实测)

- 分支:`module/01-scenario-enrichment`,HEAD `5520b71`(enrichment proposal);
- Active change:`module-01-scenario-enrichment`(仅 proposal,spec/design/tasks 未生成);
- `server/data/scenarios/regression-manifest.json` **尚不存在**;
- 30 个 regression-*.json 仍为 1泊位/1船/1批次结构骨架,待填充真实内容;
- 工作树遗留(有意不动):两项 superpowers 文档删除、`.codegraph/daemon.pid`、`UI效果图/`;
- **仓库从未推送远端——存在数据丢失风险,建议尽快 push 私有远端。**

## 五、本会话修改过的文件

- `方案/docs/tech-stack.md`:版本适配为 Node 24.14.0/npm 11.9.0/Python 3.11;
- `方案/docs/modules/00-project-setup.md`:4 处版本引用同步(D-028);
- `方案/docs/progress.md`:更正"已装 Volta/Py3.12"不实记录;
- `方案/docs/decisions.md`:新增 D-028。
(更早由本会话创建的 docs 体系已被后续会话按 18 节章程重写,以现行文件为准。)

## 六、下一步(按序)

1. **enrichment 对话继续**:生成 spec/design/tasks(tasks 须含 Module 01 自有的
   manifest 守卫测试:存在性/schema 1.0/intent_counts=10/8/8/4/ID 可解析/阈值为正),
   停审批门 → 用户批准 → 实施(数据密集,按批提交防单轮中断)→ 验收要求
   Module 02 那条条件测试从 skipped 变为 executed+passed(贴 -v 输出)→
   用户确认后归档;
2. **Module 03 新对话**(run-api-frontend,最小纵向切片):
   页面选场景 → POST /runs(FCFS)→ 轮询 → 甘特图/指标;SSE 留给 08;
3. 之后按串行顺序 04→05→06→07→08→09→10。

## 七、流程纪律(每个新会话必读)

- 一模块一对话;只加载五份全局文档 + 当前模块章程 + 其声明的契约章节;
- proposal/tasks 停审批门;**归档前必须等用户确认**(Module 02 曾先斩后奏,已纠正);
- 汇报不可信,磁盘可信:测试要贴原始输出,关键声明用命令实测核验
  (本项目已三次发现"声称已做、实际未做":OpenSpec 初始化、Volta 安装、及早期文档);
- 大模块防单轮超限:按任务组推进,每组 测试→提交→勾选→可续跑;
- 发现全局切分漏洞:停下上浮(D-016),不在当前模块悄悄兜住。

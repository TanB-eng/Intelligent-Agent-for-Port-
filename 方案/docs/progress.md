# progress.md — 执行记忆

```text
Status: 模块01完成、下一步模块02
Version: 1.8
```

## 当前阶段

模块00、模块01均已完成并归档。模块01的场景模型、加载、校验、冻结、override 日历编译与规范化哈希已实现；3个精修预设和30个回归结构骨架均可加载。OpenSpec change `module-01-scenario-data` 已同步三份稳定 specs，并归档到 `openspec/changes/archive/2026-07-14-module-01-scenario-data/`。下一步在新对话启动模块02。

## 已完成

- 2026-07-14：方案 v2.2.1 经四轮评审后拆分为项目级文档体系。
- 2026-07-14：用户确认 `方案/docs/` 为文档根，原方案改为业务参考输入，现行 `decisions.md` 冲突时优先。
- 2026-07-14：将原9份 contracts 内容整合为单一 `contracts/前后端对接文档.md`，保留字段类型、请求/响应、错误、版本、所有者和消费者，并增加接口总览与典型调用流程。
- 2026-07-14：在 architecture 与模块章程中写明数据、契约、文件和产品能力唯一所有者。
- 2026-07-14：修正直接依赖，全部依赖均指向前序模块；消除 Module 01→02 哈希反向引用。
- 2026-07-14：11份模块章程全部改为 BoT_eng 规定的18节，并增加 OpenSpec change、owned paths 和累计 smoke 门。
- 2026-07-14：核实工作树中的 `openspec/` 与 Codex OPSX 集成文件实际缺失后，已使用 OpenSpec 1.3.1 的 core profile 重新初始化，恢复 `openspec/config.yaml` 和 Codex 的4个 OPSX skill；`openspec status` 确认当前没有 active change。
- 2026-07-14：文档基线位于已跟踪远端的 `docs/bot-eng-revision`；Module 00 已切换到本地独立分支 `module/00-project-setup`，未处理工作树中的既有无关删除和 `UI效果图/`。
- 2026-07-14：（更正）此前记录声称已安装 Volta 管理的 Node 22.23.1 与 Python 3.12.13，经 `node -v`/`python --version` 复核该安装并未发生，本机实为 Node 24.14.0/npm 11.9.0/Python 3.11.9。经用户裁决（D-028），改为直接采用本机运行时，tech-stack、Module 00 章程已同步为 Node 24.14.0/Python 3.11.9，`requires-python >=3.11`。
- 2026-07-14：补齐 Module 00 注册器契约、四个稳定前端挂载路径、文件所有权、双 smoke、LLM 密钥延迟校验和可选静态托管边界。
- 2026-07-14：创建 OpenSpec change `module-00-project-setup`，生成 proposal、3份 capability spec、design 和含21项未开始任务的 tasks；`openspec validate --strict` 通过，4/4 artifacts complete。
- 2026-07-14：按任务组提交 Module 00：`704c299` 可复现脚手架、`85e3b14` 后端平台、`7e20b05` 前端应用壳；实现范围仅含章程第9节 owned paths、批准的全局文档和本 OpenSpec change。
- 2026-07-14：完成 health/ApiError/500、延迟密钥校验且零重试的模型传输、后端/前端 descriptor 注册器、可选静态托管、四个固定 URL fallback 与双 smoke。
- 2026-07-14：初始化 CodeGraph 0.9.6；索引状态为 up to date，32 files、210 nodes、347 edges。数据库保留为本机 `.codegraph/codegraph.db`，并由工具生成的 `.codegraph/.gitignore` 排除，不入库。
- 2026-07-14：记录 D-029；Python 3.11 在中文仓库路径下不能读取 uv editable `.pth`，项目改用 uv virtual-project 同步依赖，测试和 uvicorn 显式定位 `server/`。
- 2026-07-14：OpenSpec change `module-00-project-setup` 已同步并归档到 `openspec/changes/archive/2026-07-14-module-00-project-setup/`；`frontend-shell`、`platform-foundation`、`quality-baseline` 已成为 `openspec/specs/` 下的稳定 capability specs，当前无 active change。
- 2026-07-14：模块01章程审查确认现行契约缺少可直接断言的恢复窗口与软性岸桥需求；用户批准在快照增加 `desired_recovery_window`、`desired_crane_count`，补齐原始计划、完整资源日历、override 编译、时间戳哈希排除和无序集合规则。场景契约 Source Contract Version 递增至 1.1；这些字段只证明数据层结构性竞争，不产生调度、可行性或 scarcity 结论。
- 2026-07-14：创建 OpenSpec change `module-01-scenario-data`，生成 `scenario-catalog`、`scenario-snapshot`、`canonical-json-hashing` 三份 capability spec、design 和含27项未开始任务的 tasks；`openspec validate module-01-scenario-data --strict` 通过，4/4 artifacts complete。未运行 apply，未新增生产代码。
- 2026-07-15：用户批准 `/opsx:apply module-01-scenario-data`。按任务组提交 `ec1c698` 场景契约与服务、`cf4dc5b` canonical hash、`97e168c` 冻结与日历、`18a4d68` 33个合成场景、`cf05388` integration/smoke。Module 00 自动发现要求每个业务包提供 router descriptor，因此 Module 01 在 owned 目录提供空 descriptor 以保持应用启动，但没有注册 HTTP endpoint。
- 2026-07-15：边界扫描确认没有 Module 02、SQLAlchemy 或 HTTP method decorator 依赖；实现 diff 只落在章程第9节五个 owned 目录，另有 OpenSpec `tasks.md` 勾选及本次全局文档协调两类治理元数据例外。30个回归场景按用户批准采用最小结构骨架，比赛主场景精修为2泊位、4岸桥、3船、6批次共40 TEU。
- 2026-07-15：用户验收模块01通过。`openspec archive module-01-scenario-data -y` 将 `canonical-json-hashing`、`scenario-catalog`、`scenario-snapshot` 三份 delta spec 同步为主 specs（共新增11项 requirements），并将 change 归档为 `openspec/changes/archive/2026-07-14-module-01-scenario-data/`；当前无 active change。

## 验证结果

```text
global_docs=5
contract_documents=1
contract_owner_sections=9
modules=11
required_sections_per_module=18
dependency_rows=11
forward_dependencies=0
wrong_operational_docs_paths=0
```

Module 00 回测已确认可从全局文档、platform contract 和模块章程确定：目标、技术栈、依赖锁、health schema、拥有文件、测试、非目标、change ID 和审批门。

Module 01 最终验证命令：

```text
uv run --project server pytest tests/unit/scenario_data tests/integration/scenario_data -q
46 passed

uv run --project server pytest tests/smoke -q
2 passed

npm --prefix web test
Test Files  2 passed (2)
Tests       8 passed (8)

npm --prefix web run test:e2e
4 passed
```

```text
uv run --project server pytest tests/unit/project_setup tests/integration/project_setup -q
16 passed in 0.48s

npm --prefix web test
Test Files  2 passed (2)
Tests       8 passed (8)

uv run --project server pytest tests/smoke -q
1 passed in 0.32s

npm --prefix web run test:e2e
4 passed (2.6s)

npm --prefix web run build
vite build completed; 26 modules transformed

openspec validate module-00-project-setup --strict
Change 'module-00-project-setup' is valid
```

边界审计以 `5eb1296..HEAD` 为 Module 00 范围：实现文件均属于章程第9节；其余仅为批准的全局/契约文档、归档 change 和同步后的稳定 specs，越界项为0。工作树中既有两项 superpowers 文档删除和 `UI效果图/` 未被暂存或修改。

## 阻塞项

无实现、测试或边界阻塞。当前项目的 OpenSpec core profile 没有独立 `/opsx:verify` workflow；已逐项对照 proposal/spec/design/tasks 手工核验并运行 strict validation，作为本次 verify 等价证据。

## 下一步

1. 在新对话读取最新全局文档、`modules/02-deterministic-engine.md` 与 Module 01 稳定公共契约；
2. 恢复 Git/OpenSpec 状态并审查 Module 02 边界；
3. 为 Module 02 创建独立 change，不在本对话实现调度或求解语义。

---

### 更新规则

模块开始/结束、测试通过/失败、出现阻塞或下一步变化时更新本文件。产品范围以 `product.md` 为准，系统关系与所有权以 `architecture.md` 为准，公共字段以 `contracts/前后端对接文档.md` 为准，技术约束以 `tech-stack.md` 为准，持久裁决以 `decisions.md` 为准。

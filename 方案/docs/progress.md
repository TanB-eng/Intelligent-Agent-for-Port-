# progress.md — 执行记忆

```text
Status: 模块00完成、下一步模块01
Version: 1.5
```

## 当前阶段

模块00已完成并归档。OpenSpec change `module-00-project-setup` 的21项任务、后端平台、前端应用壳、双 smoke 与 CodeGraph 基线均已验证，三份 capability spec 已同步到主 specs。下一步是在新对话启动模块01；本对话不进入后续模块实施。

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

无实现、测试、边界或 OpenSpec 校验阻塞。浏览器 smoke 输出中的 `FORCE_COLOR`/`NO_COLOR` 提示来自当前 Codex PTY 环境，不影响测试退出码或项目行为。

## 下一步

1. 模块01在新对话中从最新全局文档、模块章程与平台公共契约恢复状态；
2. 为模块01创建独立 OpenSpec change，并继续执行人工审批门；
3. 不在本对话进入模块01实施。

---

### 更新规则

模块开始/结束、测试通过/失败、出现阻塞或下一步变化时更新本文件。产品范围以 `product.md` 为准，系统关系与所有权以 `architecture.md` 为准，公共字段以 `contracts/前后端对接文档.md` 为准，技术约束以 `tech-stack.md` 为准，持久裁决以 `decisions.md` 为准。

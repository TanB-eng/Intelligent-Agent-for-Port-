# progress.md — 执行记忆

```text
Status: Approved for Module 00
Version: 1.3
```

## 当前阶段

Module 00 章程与平台契约缺口已补齐，OpenSpec change `module-00-project-setup` 的 proposal/spec/design/tasks 已生成并通过严格校验。尚未开始生产代码；当前停在人工实施审批门。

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

## 阻塞项

全局文档门和 OpenSpec artifact 门无阻塞。生产代码受人工实施审批门约束：用户明确批准 tasks 前不得运行 `/opsx:apply`、写生产代码或勾选实施任务。

## 下一步

1. 展示 `module-00-project-setup` 的实施摘要、21项 tasks、拥有路径和验证范围；
2. 等待用户明确批准实施；
3. 批准后才执行 `/opsx:apply` 并按任务组提交；
4. 批准前不创建 `web/`/`server/` 生产代码，不勾选 tasks。

---

### 更新规则

模块开始/结束、测试通过/失败、出现阻塞或下一步变化时更新本文件。产品范围以 `product.md` 为准，系统关系与所有权以 `architecture.md` 为准，公共字段以 `contracts/前后端对接文档.md` 为准，技术约束以 `tech-stack.md` 为准，持久裁决以 `decisions.md` 为准。

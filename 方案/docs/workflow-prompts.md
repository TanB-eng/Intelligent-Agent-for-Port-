# workflow-prompts.md — 项目专用 BoT_eng 提示

```text
Status: Active
Version: 1.1
```

本项目经 D-023 批准使用 `方案/docs/`，以下提示替代 BoT_eng 默认 `docs/PRD.md` 路径。

## 1. 全局验证提示

```text
Use $bot-eng. Read 方案/docs/product.md, 方案/docs/architecture.md,
方案/docs/tech-stack.md, 方案/docs/progress.md, 方案/docs/decisions.md,
方案/docs/contracts/前后端对接文档.md and 方案/docs/modules/*.md.
Do not write production code. Validate product ownership, data/file ownership,
field-level contracts, direct one-way dependencies, cross-cutting concerns,
all 18 charter sections, and whether Module 00 can start without hidden context.
```

## 2. 模块启动提示

```text
Use $bot-eng and $openspec. Current context handles only {module-file}.
Read 方案/docs/product.md, 方案/docs/architecture.md,
方案/docs/tech-stack.md, 方案/docs/progress.md, 方案/docs/decisions.md,
方案/docs/modules/{module-file}.md and only the contracts it declares.
Recover Git and OpenSpec status. Refine the module charter before code.
Confirm responsibilities, non-responsibilities, owned data, owned files,
public contracts, direct one-way dependencies, errors, tests, acceptance,
cumulative smoke coverage and module size. Create the explicit change ID
recorded in the charter. Generate proposal/spec/design/tasks, then stop and
wait for explicit user approval before /opsx:apply or production code.
```

## 3. 模块实施提示

```text
Use $bot-eng and $openspec. Continue only the approved change for
{module-file}. Implement through /opsx:apply and modify only module-owned
files, approved contracts and global docs. Keep tasks current; commit each
task group. Run module tests, affected integration tests and all tests/smoke/.
Compare git diff --name-only with the charter ownership list. Then verify,
reconcile 方案/docs/modules/{module-file}.md, 方案/docs/progress.md and any
durable decisions, sync when needed, archive only after all gates pass, and
do not start the next module in the same context.
```

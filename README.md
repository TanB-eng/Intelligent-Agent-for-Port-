# 港航智能体

面向港航突发事件的多智能体协同推演与可追溯评测平台。系统用可复现的合成场景模拟港口恢复调度，比较 FCFS、单智能体和多智能体三种策略，并通过 Web 控制台查看运行过程与评测报告。

> 当前版本面向本机开发、演示和评测，不连接真实 AIS、TOS 或港口生产系统。

## 目录

- [项目概述](#项目概述)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [使用方法](#使用方法)
- [项目结构](#项目结构)
- [测试与验证](#测试与验证)
- [项目文档](#项目文档)
- [路线图](#路线图)
- [贡献](#贡献)
- [许可证](#许可证)

## 项目概述

港口在封港、泊位受限、岸桥降容等突发情况下，需要在多个参与方之间协调恢复计划。本项目提供一套本地可复现的实验平台：

- 用固定场景数据重放港口事件，不依赖外部实时数据；
- 通过确定性引擎执行 FCFS、候选生成、约束校验和恢复调度；
- 对比三种同源策略：FCFS、单智能体、多智能体；
- 保存运行、事件、候选、协商和评测审计记录，支持回放与追溯；
- 通过 React 页面查看场景、港区态势、智能体协商和三臂评测报告。

评测报告只读展示已完成的 CLI 评测结果。真实模型调用必须通过本地 CLI，并经过费用预览和 `--confirm-cost` 闸门。

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 后端 | Python 3.11、FastAPI、Pydantic、SQLAlchemy、SQLite、uv |
| 前端 | Node.js 24.14.0、npm 11.9.0、React、TypeScript、Vite、Ant Design、ECharts |
| 模型接口 | OpenAI-compatible HTTP 接口，可通过 `.env` 配置 URL、模型和 Key |
| 测试 | pytest、Vitest、Playwright |
| 工程工具 | Git、OpenSpec、CodeGraph |

## 快速开始

以下步骤以 Windows PowerShell 为例。所有命令都从仓库根目录执行，即包含 `README.md`、`server` 和 `web` 的目录。

### 1. 安装运行时

请先安装：

- [Git for Windows](https://git-scm.com/download/win)
- [Python 3.11.9](https://www.python.org/downloads/release/python-3119/)
- [Node.js 24.14.0 Windows x64](https://nodejs.org/dist/v24.14.0/node-v24.14.0-x64.msi)
- [uv 安装说明](https://docs.astral.sh/uv/getting-started/installation/)

安装完成后重新打开 PowerShell，确认版本：

```powershell
git --version
python --version
node --version
npm --version
uv --version
```

应满足 Python 3.11.x、Node `v24.14.0`、npm `11.9.0`、uv `0.10.9`。如果命令找不到，先修复对应安装程序的 PATH。

### 2. 获取代码

在准备存放项目的父目录执行：

```powershell
git clone https://github.com/TanB-eng/Intelligent-Agent-for-Port-.git
Set-Location Intelligent-Agent-for-Port-
```

如果需要使用指定开发分支：

```powershell
git fetch --all
git switch <目标分支>
git pull
```

### 3. 安装依赖

```powershell
uv sync --project server
npm --prefix web ci
npm --prefix web exec -- playwright install chromium
```

这会创建 `server/.venv`、安装 `web/node_modules`，并下载 Playwright 的 Chromium 浏览器。不要使用仓库根目录的 `node_modules` 代替 `web/node_modules`。

### 4. 创建本地环境文件

仓库提供 `.env.example`。在仓库根目录执行：

```powershell
Copy-Item .env.example .env
notepad .env
```

将 `.env` 中的模型配置改为自己的 OpenAI-compatible 服务：

```dotenv
LLM_BASE_URL=https://你的接口地址
LLM_MODEL=你的模型名称
LLM_API_KEY=你的Key
```

`.env` 已被 `.gitignore` 忽略，不要提交到 Git。进程环境变量优先于 `.env`。没有 Key 也可以启动网页和运行假模型测试；真实模型调用才需要 Key。

## 使用方法

### 只启动网页进行人工测试

打开两个 PowerShell 终端，当前目录都保持在仓库根目录。

终端一启动后端：

```powershell
uv run --project server uvicorn app.main:app --app-dir server --reload --host 127.0.0.1 --port 8000
```

终端二启动前端：

```powershell
npm --prefix web run dev -- --host 127.0.0.1
```

访问：

- 场景控制台：<http://127.0.0.1:5173/scenarios>
- 港区态势：<http://127.0.0.1:5173/overview>
- 智能体协商：<http://127.0.0.1:5173/negotiation>
- 决策与评测报告：<http://127.0.0.1:5173/reports>
- 后端健康检查：<http://127.0.0.1:8000/api/v1/health>

启动前后端不会自动调用模型，也不会自动生成评测报告。首次打开 `/reports` 没有历史报告时，显示空状态是正常的。

### 生成真实三臂评测报告

评测执行只通过本地 CLI 完成。完整批次会运行 70 次策略运行，因此必须先预览费用，再显式确认。

1. 停止前后端开发服务器。
2. 检查 `tests/artifacts/evaluation/real-evaluation-config.json` 中的场景、并发数和模型费率。
3. 在仓库根目录预览费用：

```powershell
Push-Location server
try {
  uv run python -m app.modules.evaluation.cli `
    --config ../tests/artifacts/evaluation/real-evaluation-config.json
} finally {
  Pop-Location
}
```

预览命令预期以退出码 2 停止，不读取 `.env`，不会创建运行或调用模型。

4. 确认费用后执行：

```powershell
Push-Location server
try {
  uv run python -m app.modules.evaluation.cli `
    --config ../tests/artifacts/evaluation/real-evaluation-config.json `
    --confirm-cost
} finally {
  Pop-Location
}
```

CLI 会加载仓库根目录 `.env`，执行三臂评测并保存评测报告和脱敏审计记录。缺少 `LLM_API_KEY` 时会输出 `skipped/not-run`，不会发起真实模型请求。

5. 重新启动前后端，打开 <http://127.0.0.1:5173/reports> 查看报告。

### 运行假模型评测

评测测试默认使用假模型，不产生外部费用：

```powershell
uv run --project server pytest tests/unit/evaluation tests/integration/evaluation tests/smoke/evaluation -q
```

## 项目结构

```text
server/
  app/
    core/                    配置、模型客户端、公共契约和日志
    modules/                 按业务模块组织的后端能力
      scenario_data/         场景数据
      deterministic_engine/ 确定性调度与指标
      run_api_frontend/      运行 API 与前端基础视图
      proposals_candidates/ 候选生成与比较
      consensus_selection/  共识与选择
      concessions_fallback/ 让步与兜底
      event_parse/           事件解析
      reliability/           SSE、checkpoint、恢复与回放
      evaluation/            三臂评测、费用闸门和报告
web/
  src/
    app/                     路由注册和应用壳
    features/                按模块组织的页面、API 和类型
tests/                       后端单元、集成、smoke 和评测工件
方案/docs/                   产品、架构、契约、决策和模块治理文档
openspec/                    OpenSpec 变更与归档记录
```

## 测试与验证

```powershell
# 后端 smoke
uv run --project server pytest tests/smoke -q

# 前端单元测试与构建
npm --prefix web test
npm --prefix web run build

# Playwright 浏览器 smoke
npm --prefix web run test:e2e
```

完整验证还包括模块级 pytest、后端 API smoke、OpenSpec strict validation 和 CodeGraph 索引检查。提交变更前请先运行与所改模块对应的测试，再运行累计 smoke。

## 项目文档

- [产品说明](方案/docs/product.md)
- [系统架构](方案/docs/architecture.md)
- [技术栈](方案/docs/tech-stack.md)
- [前后端对接契约](方案/docs/contracts/前后端对接文档.md)
- [模块进度](方案/docs/progress.md)
- [决策记录](方案/docs/decisions.md)
- [Module 09 评测章程](方案/docs/modules/09-evaluation.md)

## 路线图

- 完成 Module 09 三臂评测、消融和报告审计闭环。
- 在真实评测数据稳定后推进 Module 10 演示材料。
- 持续补充可回放场景、报告视图和端到端验证。

当前模块状态以 [progress.md](方案/docs/progress.md) 和 `openspec/changes/` 为准。

## 贡献

欢迎通过 Issue 或 Pull Request 报告问题、改进文档和提交代码。涉及模块边界、公共契约或数据所有权的变更，请先更新对应的 `方案/docs/` 文档，并按 OpenSpec 流程创建变更说明。

建议的贡献流程：

1. Fork 仓库并创建功能分支。
2. 修改代码或文档，并补充对应测试。
3. 执行相关测试、构建和 `git diff --check`。
4. 提交 Pull Request，说明变更范围、验证命令和已知限制。

## 许可证

当前仓库未包含 `LICENSE` 文件，因此暂未声明可授予使用者的开源许可证。若要公开分发或允许他人复用，请先由维护者补充合适的许可证文件。

## 联系方式

- 项目仓库：<https://github.com/TanB-eng/Intelligent-Agent-for-Port->
- Issue：<https://github.com/TanB-eng/Intelligent-Agent-for-Port-/issues>

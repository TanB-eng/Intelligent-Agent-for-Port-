# 港链灵枢

Module 00 使用 D-028 锁定的本机运行时：Node 24.14.0、npm 11.9.0、Python 3.11.9、uv 0.10.9。

## 安装

```powershell
uv sync --project server --python "C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe"
npm --prefix web ci
```

## 开发启动

```powershell
uv run --project server uvicorn app.main:app --app-dir server --reload --host 127.0.0.1 --port 8000
npm --prefix web run dev -- --host 127.0.0.1
```

开发期 FastAPI 与 Vite 分开运行。`APP_SERVE_STATIC=true` 时，生产后端从 `APP_WEB_DIST_DIR` 托管构建产物；默认关闭。

`LLM_API_KEY` 不阻塞启动或 health，只在首次真实模型调用时校验。真实密钥只放在后端进程环境或未提交的 `.env` 中。

## 累计 Smoke

```powershell
uv run --project server pytest tests/smoke -q
npm --prefix web run test:e2e
```

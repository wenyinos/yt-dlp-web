# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

yt-dlp-web 是一个基于 Flask 的 yt-dlp Web 界面，支持从 YouTube 等上千个网站下载视频。单文件架构，后端逻辑全部在 `app.py`，前端在 `templates/index.html`（含内联 CSS/JS）。

## Commands

```bash
# 启动（推荐）
./start.sh          # Linux
./start-mac.sh      # macOS
start.bat           # Windows

# 手动启动
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

访问 `http://localhost:5000`，默认监听 `0.0.0.0:5000`，debug 模式开启。

## Architecture

**后端 (`app.py`)**
- Flask 单文件应用，路由 + 业务逻辑全在一起
- 启动时自动检测 yt-dlp 可执行文件（优先 PATH，其次项目目录）、JS 运行时（deno/node/bun/qjs）、ffmpeg
- 下载任务通过 `threading.Thread` + `subprocess.Popen` 在后台执行，用 `queue.Queue` 传递日志
- 实时进度通过 SSE（Server-Sent Events）推送到前端
- 任务状态持久化到 `tasks.json`，支持页面刷新后恢复下载进度
- `build_cmd()` 统一构建 yt-dlp 命令行参数

**前端 (`templates/index.html`)**
- 单 HTML 文件，内联 CSS + JS，无框架无构建工具
- 国际化通过 JS 对象 `i18n` + `data-i18n` 属性实现（中/英）
- 前端设置（代理、语言）通过 `localStorage` 持久化
- 下载进度通过 `EventSource` (SSE) 接收

**API 端点**
- `GET /api/status` — yt-dlp/JS运行时/ffmpeg 状态
- `POST /api/info` — 获取视频/播放列表信息
- `POST /api/download` — 开始下载，返回 task_id
- `GET /api/download-stream/<task_id>` — SSE 流式下载日志
- `POST /api/download/cancel` — 取消下载
- `POST /api/upload-cookies` / `GET /api/cookies` — Cookies 管理
- `GET /api/downloads` / `GET /api/downloads/<filename>` — 文件列表与下载

**关键目录**
- `downloads/` — 下载输出目录（自动创建）
- `cookies/` — 上传的 cookies 文件（自动创建）
- `templates/` — HTML 模板 + favicon

## Dependencies

- Python: Flask 3.0.0（唯一依赖）
- 外部工具: yt-dlp 可执行文件、ffmpeg（强烈推荐）、JS 运行时（YouTube 需要）

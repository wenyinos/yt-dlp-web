# AGENTS.md

本文件给 AI 编码代理提供仓库专属指引。

## 项目概览

yt-dlp-web 是一个基于 Flask 的 yt-dlp Web 界面，支持从 YouTube 等上千个
网站下载视频。单文件架构：后端逻辑全部在 `app.py`（~700 行），前端全部在
`templates/index.html`（~2400 行，内联 CSS + JS，无框架无构建）。

## 启动与命令

```bash
# 启动（推荐，用 uv 自动建 venv、装依赖、给 yt-dlp_linux* 加执行权限）
./start.sh          # Linux
./start-mac.sh      # macOS
start.bat           # Windows

# 手动启动
uv venv venv
source venv/bin/activate
uv pip install -r requirements.txt
python app.py
```

访问 `http://localhost:5000`，默认监听 `0.0.0.0:5000`，debug 模式开启。
改代码会触发 reloader，后台下载线程状态不跨重载保留。

## 架构

**后端 (`app.py`)**
- Flask 单文件应用，路由 + 业务逻辑全在一起
- 启动时自动检测 yt-dlp 可执行文件、JS 运行时（deno/node/bun/qjs）、ffmpeg
- 下载任务通过 `threading.Thread` + `subprocess.Popen` 在后台执行，用
  `queue.Queue` 传递日志
- 实时进度通过 SSE（Server-Sent Events）推送到前端
- 任务状态持久化到 `tasks.json`，支持页面刷新后恢复下载进度
- `build_cmd()`（`app.py:141`）统一构建 yt-dlp 命令行参数

**前端 (`templates/index.html`)**
- 单 HTML 文件，内联 CSS + JS，无框架无构建工具
- 国际化通过 JS 对象 `i18n` + `data-i18n` 属性实现（中/英两套）
- 前端设置（代理、语言、主题）通过 `localStorage` 持久化，后端不持久化这些偏好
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
- `cookies/` — 上传的 cookies 文件（自动创建，上传上限 16MB）
- `templates/` — HTML 模板 + favicon
- `docs/` — yt-dlp 官方文档副本（`README.md`、`supportedsites.md`），
  不是本项目文档，不要在此写项目说明

## 架构红线

- **单文件架构，不要拆分。** 不要为 app.py 创建 services/routes 模块，不要为
  前端引入打包工具或框架。
- **`build_cmd()` 是 yt-dlp 命令行参数的唯一构造点。** 新增/修改下载选项必须
  同时改 `build_cmd()` 和 `templates/index.html` 的表单 + 提交逻辑，单改一处
  会失配。
- **SSE 是实时进度通道。** 下载日志经 `queue.Queue` →
  `/api/download-stream/<task_id>` 推送，前端用 `EventSource` 接收。改进度
  展示要同步前后端的事件格式。
- **i18n 必须中英同步。** 新增 UI 文案必须同时加中英键，否则会显示 undefined。

## 运行环境

- **没有测试套件、没有 lint/typecheck、没有 CI。** 不要假设 `npm test` /
  `pytest` 存在；验证改动靠手动启动 + 端到端走一遍下载流程。
- **唯一 Python 依赖是 `flask==3.0.0`**（见 `requirements.txt`）。不要引入
  新依赖，Flask 已自带 Werkzeug（`secure_filename` 等可直接用）。
- **外部工具**：yt-dlp 可执行文件、ffmpeg（强烈推荐）、JS 运行时（YouTube 需要）。

## 外部工具检测顺序

启动时按以下顺序探测，改检测逻辑要尊重优先级：

- yt-dlp: `yt-dlp` → `yt-dlp_linux` → `yt-dlp_linux_aarch64` → `yt-dlp.exe`
  → `yt-dlp_macos`，项目目录优先于 PATH（优先用项目自带的 yt-dlp）。
- JS 运行时: `deno` → `node` → `bun` → `qjs`（YouTube 解验证需要）。
- ffmpeg/ffprobe 必须同时存在于 PATH。

## YouTube 下载要点

- `build_cmd()` 在检测到 JS 运行时后会自动追加
  `--remote-components ejs:github`，用于下载 YouTube n-challenge 求解脚本；
  缺少该参数时 YouTube 只返回图片格式并报 `Requested format is not available`。
- 需要较新的 yt-dlp（2026.12.12+ 已验证可用）；旧版如 2026.10.21 在
  n-challenge 求解时会报 `a.addOnDisposeCallback is not a function`。
- 遇到 `Sign in to confirm you're not a bot` 时，在 Web 界面「从浏览器加载
  Cookies」中选择 Chrome 等已登录浏览器即可（后端透传 `--cookies-from-browser`）。

## Git 与运行时状态

- **`yt-dlp*`、`venv/`、`downloads/`、`cookies/`、`tasks.json` 均被
  `.gitignore` 忽略。** clone 后必须手动放 yt-dlp 可执行文件到根目录，
  否则 `/api/status` 会报未找到。
- **`tasks.json` 是运行时下载状态**（当前为 `{}`），不要手工编辑或提交。

## Dependencies

- Python: Flask 3.0.0（唯一依赖）
- 外部工具: yt-dlp 可执行文件、ffmpeg（强烈推荐）、JS 运行时（YouTube 需要）

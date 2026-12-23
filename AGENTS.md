# AGENTS.md

本文件给 AI 编码代理提供仓库专属指引。架构与命令的权威说明见
[`CLAUDE.md`](CLAUDE.md)，此处只补充容易踩坑且 CLAUDE.md 未强调的事实。

## 架构红线

- **单文件架构，不要拆分。** 后端逻辑全部在 `app.py`（~700 行），前端
  全部在 `templates/index.html`（~2400 行，内联 CSS + JS，无框架无构建）。
  不要为 app.py 创建 services/routes 模块，不要为前端引入打包工具或框架。
- **`build_cmd()`（`app.py:141`）是 yt-dlp 命令行参数的唯一构造点。**
  新增/修改下载选项必须同时改 `build_cmd()` 和 `templates/index.html` 的
  表单 + 提交逻辑，单改一处会失配。
- **SSE 是实时进度通道。** 下载日志经 `queue.Queue` →
  `/api/download-stream/<task_id>` 推送，前端用 `EventSource` 接收。改进度
  展示要同步前后端的事件格式。

## 运行环境

- **没有测试套件、没有 lint/typecheck、没有 CI。** 不要假设 `npm test` /
  `pytest` 存在；验证改动靠手动启动 + 端到端走一遍下载流程。
- **唯一 Python 依赖是 `flask==3.0.0`**（见 `requirements.txt`）。不要引入
  新依赖，Flask 已自带 Werkzeug（`secure_filename` 等可直接用）。
- **`./start.sh` 是首选启动方式**：用 `uv` 自动建 `venv/`、装依赖、给
  `yt-dlp_linux*` 加执行权限。手动启动需 `uv venv venv`、`source venv/bin/activate`、
  `uv pip install -r requirements.txt` 后 `python app.py`，否则会用系统 Python 缺 Flask。
- **debug 模式默认开启，监听 `0.0.0.0:5000`**（见 `app.py` 末尾）。改代码
  会触发 reloader，后台下载线程状态不跨重载保留。
- **Cookies 上传上限 16MB**（`app.config['MAX_CONTENT_LENGTH']`）。

## 外部工具检测顺序

启动时按以下顺序探测，改检测逻辑要尊重优先级：

- yt-dlp: `yt-dlp` → `yt-dlp_linux` → `yt-dlp_linux_aarch64` → `yt-dlp.exe`
  → `yt-dlp_macos`，PATH 优先于项目目录（优先用系统安装的 yt-dlp）。
- JS 运行时: `deno` → `node` → `bun` → `qjs`（YouTube 解验证需要）。
- ffmpeg/ffprobe 必须同时存在于 PATH。

## Git 与运行时状态

- **`yt-dlp*`、`venv/`、`downloads/`、`cookies/`、`tasks.json` 均被
  `.gitignore` 忽略。** clone 后必须手动放 yt-dlp 可执行文件到根目录，
  否则 `/api/status` 会报未找到。
- **`tasks.json` 是运行时下载状态**（当前为 `{}`），不要手工编辑或提交。
- **`docs/` 是 yt-dlp 官方文档副本**（`README.md`、`supportedsites.md`），
  不是本项目文档，不要在此写项目说明。

## 前端约定

- i18n 通过 JS 对象 `i18n` + 元素 `data-i18n` 属性实现，中/英两套。新增
  UI 文案必须同时加中英键，否则会显示 undefined。
- 用户设置（代理、语言、主题）存 `localStorage`，后端不持久化这些偏好。

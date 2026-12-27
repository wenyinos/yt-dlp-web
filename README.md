# yt-dlp Web 下载器

**中文** | [English](README_en.md)

基于 Flask 的 yt-dlp Web 界面，支持从 YouTube 等上千个网站下载视频。

## 功能特点

### 核心功能
- 自动检测 yt-dlp 可执行文件、JavaScript 运行时和 ffmpeg
- 显示 yt-dlp 版本和系统状态
- 获取视频信息（标题、上传者、时长、播放量、点赞数）
- 支持播放列表，可选择单个视频下载
- 支持取消下载任务
- 页面刷新后自动恢复下载进度
- 中英文界面切换
- 浅色/深色双主题（自动跟随系统偏好，手动切换自动保存）
- 紫色渐变 Hero 头部 + 药丸形按钮设计

### 网络设置
- HTTP/HTTPS/SOCKS5 代理服务器（自动保存设置）
- 超时时间设置
- 模拟浏览器客户端（Chrome/Firefox/Safari/Edge）
- 强制 IPv4/IPv6

### 下载设置
- 并发片段数（加速下载）
- 下载限速
- 重试次数

### Cookies 支持
- 上传 Netscape 格式的 cookies.txt 文件
- 从浏览器自动加载 cookies（Chrome/Firefox/Edge/Safari/Brave/Opera/Vivaldi）
- 拖拽上传支持
- 多 cookies 文件管理

### 格式设置
- 格式排序规则
- 合并输出格式（MP4/MKV/WebM 等）
- 同一分辨率自动去重（只显示最佳质量）

### 字幕设置
- 下载字幕
- 下载自动生成字幕
- 字幕语言选择（支持正则）
- 字幕格式（SRT/ASS/VTT 等）

### 后处理
- 仅提取音频（MP3/AAC/FLAC/Opus 等格式）
- 音频质量设置
- 视频重封装
- 嵌入字幕/缩略图/元数据

### 国际化
- 中英文界面
- 语言选择自动保存

## 支持的网站

支持上千个网站，包括：

| 类别 | 网站 |
|------|------|
| 视频 | YouTube、Bilibili、Vimeo、Dailymotion、Twitch |
| 社交 | Twitter/X、Instagram、TikTok、Facebook、Reddit |
| 音乐 | SoundCloud、Spotify、Apple Music、Bandcamp |
| 新闻 | BBC、CNN、NBC、ABC、Fox News |
| 教育 | Khan Academy、Coursera、Udemy、TED |
| 其他 | NicoNico、WeTV、iQIYI、Youku |

完整支持网站列表请查看：[支持的网站列表](docs/supportedsites.md)

## 使用前提

### 1. yt-dlp 可执行文件

优先从项目根目录按以下文件名查找；若项目目录中没有，再使用系统 PATH 中
已安装的 yt-dlp（如 `pip install` / 包管理器安装）：

| 文件名 | 平台 |
|--------|------|
| `yt-dlp` | 通用（需在 PATH 中） |
| `yt-dlp_linux` | Linux x86_64 |
| `yt-dlp_linux_aarch64` | Linux ARM64 |
| `yt-dlp.exe` | Windows |
| `yt-dlp_macos` | macOS |

**下载地址**：https://github.com/yt-dlp/yt-dlp/releases/latest

### 2. JavaScript 运行时（重要）

YouTube 需要 JavaScript 运行时来解决验证问题（程序会自动追加
`--remote-components ejs:github` 下载 n-challenge 求解脚本，要求 yt-dlp
2026.12.12 及以上版本）：

| 运行时 | 安装方式 |
|--------|----------|
| deno | https://deno.land/#installation |
| node | https://nodejs.org/ |
| bun | https://bun.sh/ |

遇到 `Sign in to confirm you're not a bot` 时，在 Web 界面「从浏览器加载
Cookies」中选择已登录的 Chrome 等浏览器。

### 3. ffmpeg（强烈推荐）

用于合并视频/音频和后处理：

| 平台 | 安装命令 |
|------|----------|
| Ubuntu/Debian | `sudo apt install ffmpeg` |
| CentOS/RHEL | `sudo yum install ffmpeg` |
| macOS | `brew install ffmpeg` |
| Windows | https://github.com/yt-dlp/FFmpeg-Builds/releases |

### 4. 代理服务器（中国大陆用户）

访问 YouTube 需要配置代理服务器，设置会自动保存。

## 快速开始

### 方法 1: 使用启动脚本（推荐）

```bash
# Linux
./start.sh

# macOS
./start-mac.sh

# Windows
start.bat
```

### 方法 2: 手动启动

使用 [uv](https://docs.astral.sh/uv/) 创建并管理虚拟环境：

```bash
uv venv venv
source venv/bin/activate  # Linux/macOS
uv pip install -r requirements.txt
python app.py
```

启动后访问 **http://localhost:5000**

## 使用方法

1. 粘贴视频链接到输入框
2. 根据需要调整下载选项
3. 点击"获取视频信息"查看详情
4. 选择格式和质量
5. 点击"下载视频"开始下载
6. 在命令行输出区域查看进度
7. 在"已下载文件"区域下载文件

## 项目结构

```
yt-dlp-web/
├── AGENTS.md           # AI 编码代理指引
├── app.py              # Flask 后端
├── start.sh            # Linux 启动脚本
├── start-mac.sh        # macOS 启动脚本
├── start.bat           # Windows 启动脚本
├── requirements.txt    # Python 依赖
├── LICENSE             # MITNC-1.0 许可证
├── yt-dlp_linux        # yt-dlp 可执行文件（需用户下载）
├── templates/
│   └── index.html      # 前端（支持 i18n）
├── cookies/            # Cookies 目录（自动创建）
├── downloads/          # 下载目录（自动创建）
└── docs/
    ├── README.md       # yt-dlp 官方文档
    └── supportedsites.md # 完整支持网站列表
```

## 技术栈

- 后端：Python + Flask
- 前端：HTML + CSS + JavaScript
- 下载：yt-dlp
- 实时通信：Server-Sent Events (SSE)
- JavaScript 运行时：deno/node/bun/QuickJS

## 许可证

MITNC-1.0（[MIT + NO CLAUDE License](https://github.com/the-shop/mitnc)） - 详见 [LICENSE](LICENSE)

## 贡献

欢迎贡献代码！请随时提交 Issue 和 Pull Request。

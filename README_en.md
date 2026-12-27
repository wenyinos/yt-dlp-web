# yt-dlp Web Downloader

[中文](README.md) | **English**

A web-based interface for yt-dlp, supporting video downloads from YouTube and 1000+ websites.

## Features

### Core Features
- Auto-detect yt-dlp executable, JavaScript runtime, and ffmpeg
- Display yt-dlp version and system status
- Get video info (title, uploader, duration, views, likes)
- Multiple video format selection with resolution filtering
- Playlist support with video selection
- Download management with cancel support
- Real-time download progress in terminal style
- Light/Dark dual theme (follows system preference, manual toggle auto-saved)
- Purple gradient hero header + pill-shaped button design

### Network Settings
- HTTP/HTTPS/SOCKS5 proxy support (auto-saved)
- Configurable timeout
- Browser impersonation (Chrome/Firefox/Safari/Edge)
- Force IPv4/IPv6

### Download Settings
- Concurrent fragments for faster download
- Rate limiting
- Retry count configuration

### Cookies Support
- Upload Netscape cookies.txt files
- Auto-load cookies from browser (Chrome/Firefox/Edge/Safari/Brave/Opera/Vivaldi)
- Drag-and-drop upload
- Multi-file management

### Format Settings
- Format sorting options
- Merge output format (MP4/MKV/WebM etc.)
- Duplicate resolution filtering (shows best quality only)

### Subtitle Settings
- Download subtitles
- Download auto-generated subtitles
- Language selection with regex support
- Multiple format support (SRT/ASS/VTT etc.)

### Post-Processing
- Extract audio only (MP3/AAC/FLAC/Opus etc.)
- Audio quality settings
- Video remuxing
- Embed subtitles/thumbnails/metadata

### Internationalization
- Chinese and English interface
- Language auto-saved to localStorage

## Supported Sites

Supports 1000+ websites including:

| Category | Sites |
|----------|-------|
| Video | YouTube, Bilibili, Vimeo, Dailymotion, Twitch |
| Social | Twitter/X, Instagram, TikTok, Facebook, Reddit |
| Music | SoundCloud, Spotify, Apple Music, Bandcamp |
| News | BBC, CNN, NBC, ABC, Fox News |
| Education | Khan Academy, Coursera, Udemy, TED |
| Others | Twitch, NicoNico, WeTV, iQIYI, Youku |

For the full list of supported sites, see [Supported Sites](docs/supportedsites.md).

## Prerequisites

### 1. yt-dlp Executable

Prefer the yt-dlp in the project root directory (searched by the following
filenames); if not found there, fall back to a yt-dlp installed in the system
PATH (e.g. via `pip install` or a package manager):

| Filename | Platform |
|----------|----------|
| `yt-dlp` | Universal (must be in PATH) |
| `yt-dlp_linux` | Linux x86_64 |
| `yt-dlp_linux_aarch64` | Linux ARM64 |
| `yt-dlp.exe` | Windows |
| `yt-dlp_macos` | macOS |

**Download**: https://github.com/yt-dlp/yt-dlp/releases/latest

### 2. JavaScript Runtime (Important)

YouTube requires JavaScript runtime for verification (the app automatically
passes `--remote-components ejs:github` to fetch the n-challenge solver
script; requires yt-dlp 2026.12.12 or newer):

| Runtime | Install |
|---------|---------|
| deno | https://deno.land/#installation |
| node | https://nodejs.org/ |
| bun | https://bun.sh/ |

If you see `Sign in to confirm you're not a bot`, select a logged-in browser
(e.g. Chrome) under "Load Cookies from Browser" in the web UI.

### 3. ffmpeg (Highly Recommended)

Required for merging video/audio and post-processing:

| Platform | Install Command |
|----------|-----------------|
| Ubuntu/Debian | `sudo apt install ffmpeg` |
| CentOS/RHEL | `sudo yum install ffmpeg` |
| macOS | `brew install ffmpeg` |
| Windows | https://github.com/yt-dlp/FFmpeg-Builds/releases |

### 4. Proxy (For users in China)

Configure proxy in Network settings to access YouTube.

## Quick Start

### Option 1: Use startup scripts (Recommended)

```bash
# Linux
./start.sh

# macOS
./start-mac.sh

# Windows
start.bat
```

### Option 2: Manual start

Use [uv](https://docs.astral.sh/uv/) to create and manage the virtual environment:

```bash
uv venv venv
source venv/bin/activate  # Linux/macOS
uv pip install -r requirements.txt
python app.py
```

Visit **http://localhost:5000** after starting.

## Usage

1. Paste video URL in input field
2. Adjust download options as needed
3. Click "Get Video Info" to view details
4. Select format and quality
5. Click "Download" to start
6. Monitor progress in terminal output
7. Download files from "Downloaded Files" section

## Project Structure

```
yt-dlp-web/
├── AGENTS.md           # AI coding agent guide
├── app.py              # Flask backend
├── start.sh            # Linux startup script
├── start-mac.sh        # macOS startup script
├── start.bat           # Windows startup script
├── requirements.txt    # Python dependencies
├── LICENSE             # MITNC-1.0 License
├── yt-dlp_linux        # yt-dlp executable (user download)
├── templates/
│   └── index.html      # Frontend with i18n support
├── cookies/            # Cookies directory (auto-created)
├── downloads/          # Downloads directory (auto-created)
└── docs/
    ├── README.md       # yt-dlp official documentation
    └── supportedsites.md # Full list of supported sites
```

## Tech Stack

- Backend: Python + Flask
- Frontend: HTML + CSS + JavaScript
- Download: yt-dlp
- Real-time: Server-Sent Events (SSE)
- JS Runtime: deno/node/bun/QuickJS

## License

MITNC-1.0 ([MIT + NO CLAUDE License](https://github.com/the-shop/mitnc)) - See [LICENSE](LICENSE) for details.

## Contributing

Welcome contributions! Please feel free to submit issues and pull requests.

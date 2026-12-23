@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   yt-dlp Web 下载器
echo ========================================
echo.

:: 检查 uv 是否安装
where uv >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 uv，请先安装 uv
    echo 安装方式: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 ^| iex"
    echo 或参考: https://docs.astral.sh/uv/getting-started/installation/
    echo.
    pause
    exit /b 1
)

:: 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: 检查 yt-dlp 是否存在
if not exist "yt-dlp.exe" (
    if not exist "yt-dlp_linux.exe" (
        echo [警告] 未找到 yt-dlp 可执行文件
        echo 请从以下地址下载并放在当前目录:
        echo https://github.com/yt-dlp/yt-dlp/releases/latest
        echo.
    )
)

:: 检查 ffmpeg 是否安装
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 未找到 ffmpeg，部分功能可能受限
    echo 下载地址: https://github.com/yt-dlp/FFmpeg-Builds/releases
    echo.
)

:: 使用 uv 创建虚拟环境（如果不存在）
if not exist "venv" (
    echo [信息] 正在使用 uv 创建虚拟环境...
    uv venv venv
    if %errorlevel% neq 0 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
)

:: 激活虚拟环境并安装依赖
echo [信息] 正在激活虚拟环境...
call venv\Scripts\activate.bat

echo [信息] 正在检查依赖...
uv pip install -r requirements.txt -q

echo.
echo ========================================
echo   启动 yt-dlp Web 下载器...
echo   访问地址: http://localhost:5000
echo ========================================
echo.
echo 按 Ctrl+C 停止服务
echo.

:: 启动应用
python app.py

pause

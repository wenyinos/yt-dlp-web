#!/bin/bash

# 切换到脚本所在目录
cd "$(dirname "$0")"

echo "========================================"
echo "  yt-dlp Web 下载器"
echo "========================================"
echo ""

# 检查 uv 是否安装
if ! command -v uv &> /dev/null; then
    echo "[错误] 未找到 uv，请先安装 uv"
    echo "安装方式: curl -LsSf https://astral.sh/uv/install.sh | sh"
    echo "或参考: https://docs.astral.sh/uv/getting-started/installation/"
    echo ""
    exit 1
fi

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到 Python3，请先安装 Python 3.10+"
    echo "Ubuntu/Debian: sudo apt install python3"
    echo "CentOS/RHEL: sudo yum install python3"
    echo ""
    exit 1
fi

# 检查并设置 yt-dlp 执行权限
YT_DLP_FOUND=false
for yt_dlp_name in yt-dlp yt-dlp_linux yt-dlp_linux_aarch64; do
    if [ -f "$yt_dlp_name" ]; then
        YT_DLP_FOUND=true
        if [ ! -x "$yt_dlp_name" ]; then
            echo "[信息] 正在设置 $yt_dlp_name 执行权限..."
            chmod +x "$yt_dlp_name"
        fi
        break
    fi
done

if [ "$YT_DLP_FOUND" = false ]; then
    echo "[警告] 未找到 yt-dlp 可执行文件"
    echo "请从以下地址下载并放在当前目录:"
    echo "https://github.com/yt-dlp/yt-dlp/releases/latest"
    echo "推荐下载: yt-dlp_linux (x86_64) 或 yt-dlp_linux_aarch64 (ARM64)"
    echo ""
fi

# 检查 ffmpeg 是否安装
if ! command -v ffmpeg &> /dev/null; then
    echo "[提示] 未找到 ffmpeg，部分功能可能受限"
    echo "Ubuntu/Debian: sudo apt install ffmpeg"
    echo "CentOS/RHEL: sudo yum install ffmpeg"
    echo ""
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "[信息] 正在使用 uv 创建虚拟环境..."
    uv venv venv
    if [ $? -ne 0 ]; then
        echo "[错误] 创建虚拟环境失败"
        exit 1
    fi
fi

# 激活虚拟环境
echo "[信息] 正在激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "[信息] 正在检查依赖..."
uv pip install -r requirements.txt -q

echo ""
echo "========================================"
echo "  启动 yt-dlp Web 下载器..."
echo "  访问地址: http://localhost:5000"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

# 启动应用
python3 app.py

#!/usr/bin/env bash
# 国内镜像源一键配置 HyperFrames CLI 所需的 FFmpeg / FFprobe / chrome-headless-shell
# 用法: bash setup_env_mirror.sh [工具根目录，默认 ./tools]
set -euo pipefail

TOOLS="${1:-${AI_VIDEO_TOOLS:-./tools}}"
MIRROR="https://registry.npmmirror.com/-/binary"
FF_VERSION="b6.1.1"
CHROME_VERSION="158.0.8127.107"

mkdir -p "$TOOLS/ffmpeg/bin" "$TOOLS/browser"

echo "[1/4] 下载 ffmpeg / ffprobe 6.1.1 (npmmirror)"
curl -sL "$MIRROR/ffmpeg-static/$FF_VERSION/ffmpeg-win32-x64.gz" -o "$TOOLS/ffmpeg/bin/ffmpeg.exe.gz"
gunzip -f "$TOOLS/ffmpeg/bin/ffmpeg.exe.gz"
curl -sL "$MIRROR/ffmpeg-static/$FF_VERSION/ffprobe-win32-x64.gz" -o "$TOOLS/ffmpeg/bin/ffprobe.exe.gz"
gunzip -f "$TOOLS/ffmpeg/bin/ffprobe.exe.gz"

echo "[2/4] 下载 chrome-headless-shell $CHROME_VERSION (npmmirror)"
curl -sL "$MIRROR/chrome-for-testing/$CHROME_VERSION/win64/chrome-headless-shell-win64.zip" \
  -o "$TOOLS/browser/chrome-headless-shell-win64.zip"
unzip -q -o "$TOOLS/browser/chrome-headless-shell-win64.zip" -d "$TOOLS/browser"

echo "[3/4] 写入用户级环境变量 (HKCU\\Environment, REG_EXPAND_SZ)"
python - "$TOOLS" <<'PY'
import sys, winreg
tools = sys.argv[1].replace('/', '\\')
entries = {
    "HYPERFRAMES_FFMPEG_PATH":  tools + "\\ffmpeg\\bin\\ffmpeg.exe",
    "HYPERFRAMES_FFPROBE_PATH": tools + "\\ffmpeg\\bin\\ffprobe.exe",
    "HYPERFRAMES_BROWSER_PATH": tools + "\\browser\\chrome-headless-shell-win64\\chrome-headless-shell.exe",
}
key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE)
for name, value in entries.items():
    winreg.SetValueEx(key, name, 0, winreg.REG_EXPAND_SZ, value)
    print("  ", name, "=", value)
winreg.CloseKey(key)
PY

echo "[4/4] 当前进程导出并体检"
export HYPERFRAMES_FFMPEG_PATH="$TOOLS/ffmpeg/bin/ffmpeg.exe"
export HYPERFRAMES_FFPROBE_PATH="$TOOLS/ffmpeg/bin/ffprobe.exe"
export HYPERFRAMES_BROWSER_PATH="$TOOLS/browser/chrome-headless-shell-win64/chrome-headless-shell.exe"
npx hyperframes doctor

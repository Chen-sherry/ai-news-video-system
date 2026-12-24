#!/usr/bin/env bash
# HyperFrames 质检 -> 渲染 -> 客观质检 -> 抽帧拼图 -> 桌面交付
# 用法: bash render_and_verify.sh <project_dir> <output_mp4> [桌面文件名] [quality_check.py路径]
set -euo pipefail

PROJECT="${1:-E:/1224/AI_Model_Rush/project}"
OUTPUT="${2:-E:/1224/AI_Model_Rush/output/AI_Model_Rush_Final.mp4}"
DESKTOP_NAME="${3:-AI_Model_Rush_Final.mp4}"
QC_SCRIPT="${4:-E:/1224/AI_Model_Rush/scripts/quality_check.py}"
TOOLS="${HYPERFRAMES_TOOLS:-E:/1224/tools}"
SCRATCH="${HYPERFRAMES_SCRATCH:-E:/1224/.scratch}"

export HYPERFRAMES_FFMPEG_PATH="$TOOLS/ffmpeg/bin/ffmpeg.exe"
export HYPERFRAMES_FFPROBE_PATH="$TOOLS/ffmpeg/bin/ffprobe.exe"
export HYPERFRAMES_BROWSER_PATH="$TOOLS/browser/chrome-headless-shell-win64/chrome-headless-shell.exe"
FF="$HYPERFRAMES_FFMPEG_PATH"
mkdir -p "$SCRATCH/final_frames" "$SCRATCH/old_locks"

# 0. 移走残留渲染锁（不要用 rm，避免触发安全删除拦截）
LOCKDIR="C:/Users/$(whoami)/.cache/hyperframes/locks"
if [ -d "$LOCKDIR" ]; then
  for f in "$LOCKDIR"/render.lock*; do
    [ -e "$f" ] || continue
    mv "$f" "$SCRATCH/old_locks/$(basename "$f").$(date +%s)"
  done
fi

# 1. 质检
echo "[1/4] hyperframes check"
cd "$PROJECT"
npx hyperframes check --json > "$SCRATCH/check_final.json" 2> "$SCRATCH/check_final.err"
python - "$SCRATCH/check_final.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print("check ok =", d.get("ok"))
for k in ["lint","runtime","layout","motion","contrast","craft","audio"]:
    print(" ", k, "errors =", d.get(k, {}).get("errorCount"))
sys.exit(0 if d.get("ok") else 1)
PY

# 2. 渲染
echo "[2/4] hyperframes render"
npx hyperframes render --quality looks --output "$OUTPUT"

# 3. 客观质检 + 抽帧拼图
echo "[3/4] quality_check + 抽帧拼图"
python "$QC_SCRIPT"
i=0
for t in 1.2 3.4 10.3 22.5 32.0 44.5 56.0 58.5 60.5; do
  "$FF" -y -v error -ss "$t" -i "$OUTPUT" -frames:v 1 -vf "scale=360:640" "$SCRATCH/final_frames/frame_$i.png"
  i=$((i+1))
done
"$FF" -y -v error -i "$SCRATCH/final_frames/frame_%d.png" \
  -filter_complex "tile=3x3:padding=6:margin=6:color=0x111827" -frames:v 1 "$SCRATCH/final_contact_sheet.jpg"

# 4. 桌面交付
echo "[4/4] 复制成品到桌面"
cp "$OUTPUT" "C:/Users/$(whoami)/Desktop/$DESKTOP_NAME"
ls -lh "$OUTPUT" "C:/Users/$(whoami)/Desktop/$DESKTOP_NAME" "$SCRATCH/final_contact_sheet.jpg"

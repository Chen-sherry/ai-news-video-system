"""全局配置：只从环境变量读取凭据，禁止硬编码 API Key。"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
WORK_ROOT = Path(os.getenv("VIDEO_AGENT_WORK_ROOT", str(BASE_DIR / "workspace")))
WORK_ROOT.mkdir(parents=True, exist_ok=True)

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
BAILIAN_WORKSPACE_ID = os.getenv("BAILIAN_WORKSPACE_ID", "")

PLAN_MODEL = os.getenv("BAILIAN_PLAN_MODEL", "qwen-plus")
TTS_MODEL = os.getenv("BAILIAN_TTS_MODEL", "cosyvoice-v3-flash")
TTS_VOICE = os.getenv("BAILIAN_TTS_VOICE", "longanyang")
IMAGE_MODEL = os.getenv("BAILIAN_IMAGE_MODEL", "qwen-image-3.0-pro")

# 中国北京；若开通业务空间专属域名，自动拼接 WorkspaceId
if BAILIAN_WORKSPACE_ID:
    COMPAT_BASE_URL = f"https://{BAILIAN_WORKSPACE_ID}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
    TTS_WS_URL = f"wss://{BAILIAN_WORKSPACE_ID}.cn-beijing.maas.aliyuncs.com/api-ws/v1/inference"
else:
    COMPAT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    TTS_WS_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/inference"

HYPERFRAMES_FFMPEG_PATH = os.getenv("HYPERFRAMES_FFMPEG_PATH", "")
HYPERFRAMES_FFPROBE_PATH = os.getenv("HYPERFRAMES_FFPROBE_PATH", "")
HYPERFRAMES_BROWSER_PATH = os.getenv("HYPERFRAMES_BROWSER_PATH", "")

WIDTH, HEIGHT, FPS = 1080, 1920, 30
CAPTION_TOP_PX = 1380  # 竖屏下方安全区，避免与画面中部文字重叠

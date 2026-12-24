"""阿里云百炼（DashScope）API 封装：规划、CosyVoice 配音、文生图。"""
from __future__ import annotations

import json
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

import urllib.request
import websocket
from openai import OpenAI
from pydantic import BaseModel, Field, field_validator

import config


class Visual(BaseModel):
    type: str = Field(pattern="^(card|image|official_footage)$")
    asset: str = ""
    image_prompt: str = ""
    ai_generated: bool = False


class Scene(BaseModel):
    id: str
    role: str = "body"
    headline: str
    voiceover: str
    visual: Visual
    start_hint_sec: float = 0.0


class VideoPlan(BaseModel):
    title: str
    aspect_ratio: str = "9:16"
    duration_target_sec: int = Field(default=60, ge=30, le=180)
    voice_style: str = "balanced"
    scenes: list[Scene] = Field(min_length=2)
    sources: list[str] = Field(default_factory=list)

    @field_validator("scenes")
    @classmethod
    def unique_ids(cls, v: list[Scene]) -> list[Scene]:
        ids = [s.id for s in v]
        if len(ids) != len(set(ids)):
            raise ValueError("scene id 必须唯一")
        return v


PLAN_RULES = """你是视频策划智能体。根据输入素材输出严格 JSON 格式的执行计划，不输出解释文字。
规则：
1. 只输出 JSON，字段包含 title, aspect_ratio(固定 9:16), duration_target_sec, voice_style, scenes, sources。
2. scenes 每个元素包含 id(s1,s2,...), role(hook/body/ending), headline, voiceover, visual{type,asset,image_prompt,ai_generated}, start_hint_sec。
3. visual.type 只能是 card / image / official_footage；ai_generated=true 时必须给出 image_prompt 且 asset 留空。
4. 配音稿为简体中文口语，客观平衡，不编造数字与引语；每场景 15-45 字。
5. sources 列出素材来源，AI 生成画面在片尾统一标注。"""


class BailianClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or config.DASHSCOPE_API_KEY
        if not self.api_key:
            raise RuntimeError("请设置环境变量 DASHSCOPE_API_KEY")
        self.chat = OpenAI(api_key=self.api_key, base_url=config.COMPAT_BASE_URL, timeout=600.0)

    # ---------- 1. 规划节点 ----------
    def plan(self, materials: dict[str, Any], retry: int = 2) -> VideoPlan:
        """调用百炼 qwen 的 Structured Output 能力生成执行计划。"""
        last_err: Exception | None = None
        for attempt in range(retry + 1):
            try:
                resp = self.chat.chat.completions.create(
                    model=config.PLAN_MODEL,
                    messages=[
                        {"role": "system", "content": PLAN_RULES},
                        {"role": "user", "content": json.dumps(materials, ensure_ascii=False)},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.3,
                )
                return VideoPlan.model_validate_json(resp.choices[0].message.content)
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                if "429" in str(exc):
                    time.sleep(2 ** attempt)
                    continue
        raise RuntimeError(f"规划失败（已重试 {retry} 次）：{last_err}")

    # ---------- 2. 配音节点 ----------
    def tts(self, sentences: list[str], out_dir: Path) -> dict[str, Any]:
        """CosyVoice WebSocket 流式合成，逐句落盘并收集时间戳事件。"""
        out_dir.mkdir(parents=True, exist_ok=True)
        audio_path = out_dir / "voiceover.mp3"
        task_id = str(uuid.uuid4())
        events: list[dict[str, Any]] = []
        done = {"finished": False, "failed": ""}

        def on_message(ws, message):
            if isinstance(message, bytes):
                with audio_path.open("ab") as f:
                    f.write(message)
                return
            data = json.loads(message)
            event = data.get("header", {}).get("event")
            events.append(data)
            if event == "task-started":
                for sentence in sentences:
                    ws.send(json.dumps({
                        "header": {"action": "continue-task", "task_id": task_id},
                        "payload": {"input": {"text": sentence}},
                    }, ensure_ascii=False))
                ws.send(json.dumps({
                    "header": {"action": "finish-task", "task_id": task_id},
                    "payload": {"input": {}},
                }))
            elif event == "task-finished":
                done["finished"] = True
            elif event == "task-failed":
                done["failed"] = data.get("header", {}).get("status_text", "unknown")

        def on_error(ws, error):
            done["failed"] = str(error)

        audio_path.write_bytes(b"")
        ws = websocket.WebSocketApp(
            config.TTS_WS_URL,
            header=[f"Authorization: Bearer {self.api_key}"],
            on_message=on_message,
            on_error=on_error,
        )
        ws.on_open = lambda sock: sock.send(json.dumps({
            "header": {"action": "run-task", "task_id": task_id, "streaming": "duplex"},
            "payload": {
                "task_group": "audio",
                "task": "tts",
                "function": "SpeechSynthesizer",
                "model": config.TTS_MODEL,
                "parameters": {
                    "text_type": "PlainText",
                    "voice": config.TTS_VOICE,
                    "format": "mp3",
                    "sample_rate": 22050,
                    "enable_subtitle": True,
                },
                "input": {},
            },
        }, ensure_ascii=False))

        ws.run_forever(ping_interval=15, ping_timeout=10)
        if done["failed"] or not done["finished"]:
            raise RuntimeError(f"CosyVoice 合成失败：{done['failed'] or '连接提前结束'}")
        (out_dir / "tts_events.json").write_text(
            json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"audio": str(audio_path), "events": len(events), "task_id": task_id}

    # ---------- 3. 配图节点 ----------
    def generate_image(self, prompt: str, out_dir: Path, name: str) -> str:
        """OpenAI 兼容文生图接口；返回 URL 必须立即下载落盘（通常仅保留 24 小时）。"""
        out_dir.mkdir(parents=True, exist_ok=True)
        resp = self.chat.images.generate(
            model=config.IMAGE_MODEL,
            prompt=prompt,
            size="1024x1024",
            n=1,
        )
        url = resp.data[0].url
        dest = out_dir / f"{name}.png"
        with urllib.request.urlopen(url, timeout=120.0) as resp, dest.open("wb") as f:
            shutil.copyfileobj(resp, f)
        return str(dest)

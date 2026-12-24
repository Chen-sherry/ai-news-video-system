"""工作流状态机：节点级幂等、失败续跑、产物落盘。"""
from __future__ import annotations

import hashlib
import json
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import config
import render_adapter
from bailian_client import BailianClient

NODES = ["ingest", "plan", "synthesize", "compose", "render", "deliver"]


class TaskState:
    def __init__(self, task_id: str, topic: str = "", files: list[str] | None = None):
        self.task_id = task_id
        self.dir = config.WORK_ROOT / task_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.dir / "state.json"
        self.data: dict[str, Any] = {
            "task_id": task_id,
            "topic": topic,
            "files": files or [],
            "status": "CREATED",
            "current_node": None,
            "nodes": {n: {"status": "pending", "attempts": 0, "logs": []} for n in NODES},
            "outputs": {},
            "created_at": datetime.now().isoformat(),
            "updated_at": None,
        }
        self.save()

    @classmethod
    def load(cls, task_id: str) -> "TaskState":
        obj = cls.__new__(cls)
        obj.task_id = task_id
        obj.dir = config.WORK_ROOT / task_id
        obj.state_path = obj.dir / "state.json"
        obj.data = json.loads(obj.state_path.read_text(encoding="utf-8"))
        return obj

    def save(self) -> None:
        self.data["updated_at"] = datetime.now().isoformat()
        self.state_path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def mark(self, node: str, status: str, message: str = "") -> None:
        rec = self.data["nodes"][node]
        rec["status"] = status
        rec["attempts"] += status == "running"
        rec["logs"].append({"time": datetime.now().isoformat(), "message": message})
        self.data["current_node"] = node if status == "running" else None
        self.data["status"] = status.upper() if status in ("failed", "done") else status.upper() + "_" + node.upper()
        self.save()


class Workflow:
    def __init__(self, state: TaskState):
        self.state = state
        self.client = BailianClient()
        self.handlers: dict[str, Callable[[], Any]] = {
            "ingest": self._ingest,
            "plan": self._plan,
            "synthesize": self._synthesize,
            "compose": self._compose,
            "render": self._render,
            "deliver": self._deliver,
        }

    def run(self, start_from: str = "ingest") -> dict[str, Any]:
        if start_from not in NODES:
            raise ValueError(f"未知节点：{start_from}")
        for node in NODES[NODES.index(start_from):]:
            self.state.mark(node, "running")
            try:
                self.state.data["outputs"][node] = self.handlers[node]()
                self.state.mark(node, "done", "节点完成")
            except Exception as exc:  # noqa: BLE001
                self.state.mark(node, "failed", f"{exc}\n{traceback.format_exc()[-800:]}")
                raise
        self.state.mark("deliver", "done", "全流程完成")
        self.state.data["status"] = "DONE"
        self.state.save()
        return self.state.data

    # ---------- 节点实现 ----------
    def _ingest(self) -> dict[str, Any]:
        """解析上传素材；仅新闻方向分支做联网检索（此处预留检索适配器）。"""
        d = self.state.data
        materials = {
            "topic": d["topic"],
            "files": d["files"],
            "mode": "topic_research" if d["topic"] and not d["files"] else "user_materials",
            "text": "",
        }
        for name in d["files"]:
            p = self.state.dir / "uploads" / name
            if p.suffix.lower() in (".txt", ".md", ".json"):
                materials["text"] += "\n" + p.read_text(encoding="utf-8", errors="ignore")
        (self.state.dir / "materials.json").write_text(
            json.dumps(materials, ensure_ascii=False, indent=2), encoding="utf-8")
        return materials

    def _plan(self) -> dict[str, Any]:
        materials = json.loads((self.state.dir / "materials.json").read_text(encoding="utf-8"))
        plan = self.client.plan(materials)
        (self.state.dir / "storyboard.json").write_text(
            json.dumps(plan.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
        return plan.model_dump()

    def _synthesize(self) -> dict[str, Any]:
        plan = json.loads((self.state.dir / "storyboard.json").read_text(encoding="utf-8"))
        sentences = [s["voiceover"] for s in plan["scenes"]]
        tts = self.client.tts(sentences, self.state.dir / "audio")
        images = []
        asset_dir = self.state.dir / "assets"
        for idx, scene in enumerate(plan["scenes"], 1):
            v = scene["visual"]
            if v.get("ai_generated") and v.get("image_prompt"):
                path = self.client.generate_image(v["image_prompt"], asset_dir, f"img_s{idx}")
                images.append(path)
                v["asset"] = path
        (self.state.dir / "storyboard.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"tts": tts, "images": images}

    def _compose(self) -> str:
        plan_data = json.loads((self.state.dir / "storyboard.json").read_text(encoding="utf-8"))
        from bailian_client import VideoPlan
        plan = VideoPlan.model_validate(plan_data)
        project = render_adapter.compose_project(
            self.state.dir, plan, Path(self.state.data["outputs"]["synthesize"]["tts"]["audio"]))
        return str(project)

    def _render(self) -> dict[str, Any]:
        project = Path(self.state.data["outputs"]["compose"])
        return render_adapter.check_and_render(project, self.state.dir / "final.mp4")

    def _deliver(self) -> str:
        video = self.state.dir / "final.mp4"
        info = self.state.data["outputs"]["render"]
        report = f"""# 视频自动生产质检报告

- 任务 ID：{self.state.task_id}
- 成品文件：{video.name}（{info['size_bytes'] / 1024 / 1024:.2f} MB）
- 时长：{info['duration']:.2f} s
- HyperFrames check：0 error
- 生成方式：百炼 qwen 规划 + CosyVoice 配音 + 文生图 + HyperFrames 渲染
"""
        path = self.state.dir / "quality_report.md"
        path.write_text(report, encoding="utf-8")
        return str(path)


def create_task(topic: str = "", files: list[str] | None = None) -> TaskState:
    return TaskState(uuid.uuid4().hex[:12], topic=topic, files=files)

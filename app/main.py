"""FastAPI 入口：输入素材或新闻方向，自动输出成品视频。"""
from __future__ import annotations

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

import config
from workflow import NODES, Workflow, create_task

app = FastAPI(title="百炼智能体视频生成应用", version="1.0")
pool = ThreadPoolExecutor(max_workers=2)


def _submit(task_id: str, start_from: str = "ingest") -> None:
    def job():
        from workflow import TaskState
        try:
            Workflow(TaskState.load(task_id)).run(start_from)
        except Exception as exc:  # noqa: BLE001
            # 错误已写入 state.json，这里仅防止线程异常静默
            print(f"[task {task_id}] failed: {exc}")
    pool.submit(job)


@app.post("/tasks")
async def create(
    topic: str = Form(""),
    files: list[UploadFile] = File(default=[]),
):
    """两种输入：只填 topic（新闻方向），或上传素材文件，或两者兼有。"""
    if not topic.strip() and not files:
        raise HTTPException(400, "请提供新闻方向 topic 或上传素材文件")
    task = create_task(topic.strip())
    upload_dir = task.dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for f in files:
        safe = f"{uuid.uuid4().hex[:8]}_{Path(f.filename or 'file').name}"
        (upload_dir / safe).write_bytes(await f.read())
        names.append(safe)
    task.data["files"] = names
    task.save()
    _submit(task.task_id)
    return {"task_id": task.task_id, "status": "CREATED"}


@app.get("/tasks/{task_id}")
def status(task_id: str):
    state_file = config.WORK_ROOT / task_id / "state.json"
    if not state_file.exists():
        raise HTTPException(404, "任务不存在")
    return JSONResponse(json.loads(state_file.read_text(encoding="utf-8")))


@app.post("/tasks/{task_id}/retry")
def retry(task_id: str, start_from: str = "synthesize"):
    if start_from not in NODES:
        raise HTTPException(400, f"start_from 必须是 {NODES} 之一")
    state_file = config.WORK_ROOT / task_id / "state.json"
    if not state_file.exists():
        raise HTTPException(404, "任务不存在")
    _submit(task_id, start_from)
    return {"task_id": task_id, "retry_from": start_from}


@app.get("/tasks/{task_id}/video")
def video(task_id: str):
    path = config.WORK_ROOT / task_id / "final.mp4"
    if not path.exists():
        raise HTTPException(404, "成品尚未生成")
    return FileResponse(path, media_type="video/mp4", filename=f"{task_id}.mp4")


@app.get("/tasks/{task_id}/report")
def report(task_id: str):
    path = config.WORK_ROOT / task_id / "quality_report.md"
    if not path.exists():
        raise HTTPException(404, "质检报告尚未生成")
    return FileResponse(path, media_type="text/markdown", filename=f"{task_id}_report.md")

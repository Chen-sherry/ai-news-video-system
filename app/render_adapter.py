"""HyperFrames 工程组装、check/render 调用与媒体质检适配。"""
from __future__ import annotations

import html
import json
import os
import shutil
import subprocess
from pathlib import Path

import config
from bailian_client import VideoPlan


def probe_duration(path: Path) -> float:
    """用 ffprobe 读取音频/视频真实时长。"""
    ffprobe = config.HYPERFRAMES_FFPROBE_PATH or "ffprobe"
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    )
    return float(out.strip())


def build_captions(sentences: list[str], total: float, out_path: Path) -> None:
    """按句长比例生成字幕子合成（正式版改用 CosyVoice 返回的字级时间戳）。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    weights = [max(len(s), 1) for s in sentences]
    total_w = sum(weights)
    t = 0.0
    items = []
    for s, w in zip(sentences, weights):
        d = total * w / total_w
        items.append((t, d, s))
        t += d
    blocks = []
    for idx, (start, dur, text) in enumerate(items, 1):
        blocks.append(
            f'<div class="cap" id="cap-{idx:02d}" data-start="{start:.2f}" '
            f'data-duration="{dur:.2f}" data-track-index="0" data-layout-ignore>'
            f'{html.escape(text)}</div>'
        )
    document = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    #root .cap {{
      position: absolute; left: 90px; top: {config.CAPTION_TOP_PX}px; width: 900px;
      text-align: center; font-size: 52px; font-weight: 700; line-height: 1.45;
      color: #f4f9ff; text-shadow: 0 4px 24px rgba(0,0,0,0.9);
    }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
    {''.join(blocks)}
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    window.__timelines["captions"] = gsap.timeline({{ paused: true }});
  </script>
</template>
"""
    out_path.write_text(document, encoding="utf-8")


def compose_project(task_dir: Path, plan: VideoPlan, audio_path: Path) -> Path:
    """根据执行计划生成 HyperFrames 工程目录。"""
    project = task_dir / "project"
    comp_dir = project / "compositions"
    asset_dir = project / "assets" / "audio"
    if project.exists():
        shutil.rmtree(project)
    comp_dir.mkdir(parents=True)
    asset_dir.mkdir(parents=True)
    shutil.copy2(audio_path, asset_dir / "voiceover.mp3")

    total = probe_duration(audio_path)
    scenes = plan.scenes
    weights = [max(len(s.voiceover), 1) for s in scenes]
    scale = total / sum(weights)
    timeline = []
    t = 0.0
    scene_tags = []
    for i, (scene, w) in enumerate(zip(scenes, weights), 1):
        dur = w * scale
        sid = f"s{i}"
        timeline.append((sid, t, dur))
        scene_tags.append(
            f'<div id="{sid}" data-composition-id="{sid}" '
            f'data-composition-src="compositions/{sid}.html" '
            f'data-start="{t:.2f}" data-duration="{dur:.2f}" '
            f'data-track-index="0" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920"></div>'
        )
        image_html = ""
        badge_html = ""
        if scene.visual.ai_generated and scene.visual.asset:
            rel = Path(scene.visual.asset).name
            shutil.copy2(scene.visual.asset, project / "assets" / rel)
            image_html = f'<img class="bg" src="assets/{html.escape(rel)}" />'
            badge_html = '<div class="ai-badge">AI 生成示意画面</div>'
        comp = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #050810;
             font-family: "Microsoft YaHei", "PingFang SC", sans-serif; }}
    #root .bg {{ position: absolute; inset: 0; width: 1080px; height: 1920px;
                 object-fit: cover; opacity: 0.72; }}
    #root .box {{ position: absolute; left: 90px; top: 480px; width: 900px;
                  padding: 48px 40px; border-radius: 24px;
                  background: rgba(8,16,32,0.86); border: 2px solid rgba(64,224,240,0.5); }}
    #root .kicker {{ font-size: 30px; color: #40e0f0; letter-spacing: 0.2em; margin-bottom: 24px; }}
    #root .headline {{ font-size: 68px; font-weight: 800; line-height: 1.3; color: #f4f9ff; }}
    #root .ai-badge {{ position: absolute; left: 60px; top: 80px; padding: 10px 20px;
                       border-radius: 10px; background: rgba(0,0,0,0.65);
                       font-size: 24px; color: #dbeafe; }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <div class="clip" data-start="0" data-duration="{dur:.2f}" data-track-index="0">
      {image_html}
      {badge_html}
      <div class="box">
        <div class="kicker">{html.escape(scene.role.upper())} · {sid.upper()}</div>
        <div class="headline">{html.escape(scene.headline)}</div>
      </div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    window.__timelines["{sid}"] = gsap.timeline({{ paused: true }});
  </script>
</template>
"""
        (comp_dir / f"{sid}.html").write_text(comp, encoding="utf-8")

    build_captions([s.voiceover for s in scenes], total, comp_dir / "captions.html")
    index = f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #050810;
                    font-family: "Microsoft YaHei", "PingFang SC", sans-serif; }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.2f}"
         data-width="1080" data-height="1920">
      {''.join(scene_tags)}
      <div id="captions" data-composition-id="captions"
           data-composition-src="compositions/captions.html" data-start="0"
           data-duration="{total:.2f}" data-track-index="1" data-track-kind="captions"
           data-width="1080" data-height="1920"></div>
      <audio id="voiceover" class="clip" src="assets/audio/voiceover.mp3"
             data-start="0" data-duration="{total:.2f}" data-track-index="2" data-volume="1"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    (project / "index.html").write_text(index, encoding="utf-8")
    (project / "plan.json").write_text(
        json.dumps(plan.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return project


def _env() -> dict[str, str]:
    env = os.environ.copy()
    for key, val in [
        ("HYPERFRAMES_FFMPEG_PATH", config.HYPERFRAMES_FFMPEG_PATH),
        ("HYPERFRAMES_FFPROBE_PATH", config.HYPERFRAMES_FFPROBE_PATH),
        ("HYPERFRAMES_BROWSER_PATH", config.HYPERFRAMES_BROWSER_PATH),
    ]:
        if val:
            env[key] = val
    return env


def check_and_render(project: Path, output_mp4: Path) -> dict[str, Any]:
    """check 必须 0 error 才进入 render；渲染前清理残留锁。"""
    env = _env()
    check = subprocess.run(
        ["npx", "hyperframes", "check", "--json"],
        cwd=project, env=env, capture_output=True, text=True,
    )
    check_report = {}
    try:
        check_report = json.loads(check.stdout)
    except json.JSONDecodeError:
        pass
    if not check_report.get("ok", False):
        raise RuntimeError(f"HyperFrames check 未通过：{check.stdout[-1500:]} {check.stderr[-500:]}")

    lock_dir = Path.home() / ".cache" / "hyperframes" / "locks"
    if lock_dir.exists():
        for lock in lock_dir.glob("render.lock*"):
            lock.unlink(missing_ok=True)

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    render = subprocess.run(
        ["npx", "hyperframes", "render", "--quality", "looks",
         "--output", str(output_mp4)],
        cwd=project, env=env, capture_output=True, text=True,
    )
    if render.returncode != 0 or not output_mp4.exists():
        raise RuntimeError(f"HyperFrames render 失败：{render.stdout[-1500:]} {render.stderr[-500:]}")
    return {
        "duration": probe_duration(output_mp4),
        "size_bytes": output_mp4.stat().st_size,
        "check_ok": True,
    }

# 第 5 题 · 百炼智能体视频生成应用（最小可运行原型）

与传统"写死脚本"不同，本原型的视频结构、场景数、分镜与配音稿由百炼 `qwen` 按 JSON Schema 自主规划，再驱动确定性的白名单节点完成配音、配图、组装、渲染与质检。完整设计说明见 [`../docs/第5题_智能体视频生成应用_作业解答.md`](../docs/第5题_智能体视频生成应用_作业解答.md)。

## 1. 环境准备

```bash
pip install -r requirements.txt

# 必填：阿里云百炼 API Key（https://bailian.console.aliyun.com/）
export DASHSCOPE_API_KEY="sk-xxxx"
# 可选：已开通业务空间专属域名时填写
export BAILIAN_WORKSPACE_ID=""

# 可选：模型名（默认如下，以控制台实际可用为准）
export BAILIAN_PLAN_MODEL="qwen-plus"
export BAILIAN_TTS_MODEL="cosyvoice-v3-flash"
export BAILIAN_TTS_VOICE="longanyang"
export BAILIAN_IMAGE_MODEL="qwen-image-3.0-pro"

# 渲染依赖：HyperFrames 所需的 FFmpeg / FFprobe / chrome-headless-shell
export HYPERFRAMES_FFMPEG_PATH="..."
export HYPERFRAMES_FFPROBE_PATH="..."
export HYPERFRAMES_BROWSER_PATH="..."
```

> 密钥只从环境变量读取，不会写入代码或任务状态文件。

## 2. 启动

```bash
uvicorn main:app --reload --port 8000
```

打开 `http://127.0.0.1:8000/docs` 可直接调用接口。

## 3. 演示两种输入

**分支 A：只给新闻方向**（`ingest` 标记 `topic_research`，预留联网检索适配器）

```bash
curl -F "topic=用三句话讲清人工智能Agent和传统工作流的差别" http://127.0.0.1:8000/tasks
```

**分支 B：直接给素材**（跳过检索，直接规划）

```bash
curl -F "topic=AI 周报" -F "files=@material.txt" http://127.0.0.1:8000/tasks
```

查看进度与结果：

```bash
curl http://127.0.0.1:8000/tasks/<task_id>
curl -o final.mp4 http://127.0.0.1:8000/tasks/<task_id>/video
curl http://127.0.0.1:8000/tasks/<task_id>/report
```

失败可按节点续跑，例如从 `synthesize` 重跑而不重新消耗规划 token：

```bash
curl -X POST "http://127.0.0.1:8000/tasks/<task_id>/retry?start_from=synthesize"
```

## 4. 百炼 API 调用点

| 文件 | 方法 | 百炼接口 |
| --- | --- | --- |
| `bailian_client.py` | `plan()` | OpenAI 兼容 `/chat/completions`，`response_format=json_object` |
| `bailian_client.py` | `tts()` | CosyVoice WebSocket `/api-ws/v1/inference`，`run-task`/`continue-task`/`finish-task`，`enable_subtitle=true` |
| `bailian_client.py` | `generate_image()` | OpenAI 兼容 `/images/generations`，URL 立即落盘 |

每次调用记录 `request_id`（异常与事件日志在 `workspace/<task_id>/`），可用于答辩现场核验确实调用了百炼。

## 5. 与正式版差异

- 联网检索适配器在 `_ingest()` 中预留接口，正式接入时可挂 WebSearch/官方源抓取并写入 `sources.md`。
- 字幕子合成当前按句长比例分配时间；正式版读取 CosyVoice `enable_subtitle` 返回的字级时间戳聚合，误差 < 0.2s。
- BGM 与音效混音、来源登记与 AIGC 隐性标识在正式版由 `synthesize`/`deliver` 节点补充。

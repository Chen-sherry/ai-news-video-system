---
name: news-to-hyperframes-video
description: 端到端新闻/资讯短视频生产流水线。用户只给一个新闻方向时，AI 自动联网检索并核实素材；用户直接提供素材时跳过检索。随后调用 HyperFrames 官方 skills 生成分镜脚本与工程，用 TTS 生成中文配音与同步字幕，质检渲染出成品 MP4 并交付桌面。触发词：新闻做视频 / 按这个方向出个视频 / 用 hyperframes 生成视频 / 给素材做配音视频。
---

# 新闻方向 → HyperFrames 成品视频（端到端流水线）

一条从「输入」到「成品 MP4」的完整自动化流程，源自实战项目《AI 为什么突然开始疯狂发布新模型？》（60 秒竖屏 9:16、1080×1920、30fps、中文配音+字幕，68.3 MB）。

## 总流程

```text
用户输入
 ├─ 只给「新闻方向」→ 阶段 1A：自动联网搜索 + 核实 + 下载官方素材
 └─ 直接给「素材」  → 阶段 1B：解析素材，跳过联网搜索
        ↓
阶段 2：加载 HyperFrames 官方 skills → 生成分镜脚本 storyboard.md + 配音稿
        ↓
阶段 3：TTS 生成配音 → 句级时间戳对齐 → 字幕 + BGM/音效
        ↓
阶段 4：按分镜搭建 HyperFrames 工程 → lint / check → 修复至 0 error
        ↓
阶段 5：render 成品 MP4 → 客观质检 + 抽帧目视核对 → 交付桌面
```

## 阶段 0：输入判定（第一步）

| 用户输入 | 分支 | 是否需要联网 |
|---|---|---|
| 新闻方向 / 主题 / 关键词（如"AI 模型密集发布"） | 阶段 1A | 是，自动检索 |
| 直接提供素材（文稿、图片、视频、链接、配音稿） | 阶段 1B | 否 |

同时确认规格（未指定则默认）：9:16 竖屏 1080×1920、30fps、约 60 秒、简体中文配音 + 字幕、成品保存到桌面。

## 阶段 1A：自动联网搜索素材（仅方向模式）

1. **检索事实**：用联网搜索查该方向的最新动态、官方发布页、时间线、关键型号/日期/数据；用网页抓取读取官方一手页面。
2. **口径核对**：逐条核对日期、型号、数字、限定条件；保持平衡表述，不把邀请制/前沿预览说成全面开放，不虚构 benchmark 数字。
3. **获取素材**：
   - 优先官方页面 CDN 的一手图片与视频（YouTube 不通时直接从官方页面取 MP4）；
   - 没有真实对应物的抽象概念，用 ImageGen 生成示意静帧，右下角带"AI生成"角标，画面另标注"AI 生成示意画面"；
   - 竖屏裁切只调整取景、不调色。
4. **登记来源**：写 `sources.md`，逐条记录本地文件名、场景编号、来源页 URL、类型（真实 / AI 生成示意）、获取日期、许可状态（统一"需人工确认"，不擅自写"可商用"）、二次编辑方式。

## 阶段 1B：用户提供素材（跳过检索）

1. 解析用户给的文稿 / 图片 / 视频 / 链接，抽取核心事实、时间线与可用镜头。
2. 同样建立 `sources.md`，标注"用户提供"；AI 补充生成的示意画面仍按阶段 1A 的标注规则登记。
3. **不再联网搜索**，直接进入阶段 2。

## 阶段 2：调用 HyperFrames skills 生成分镜脚本

先按 `references/hyperframes-skills-map.md` 加载官方 skills（位于 `E:/1224/.workbuddy/skills/`，可复制到项目级 `.workbuddy/skills/`）：

- `hyperframes`（渲染契约与 Work loop，必读）
- `hyperframes-cli`（`init` / `lint` / `check` / `snapshot` / `render`）
- `media-use`（素材与音频获取路径）
- `captions-overlay`（字幕模型与叠加法则）
- `hyperframes-registry`（手写特效/卡片/图表前先查现成组件）

产出两份脚本（模板见 `templates/storyboard.md`）：

1. **`storyboard.md`**：分镜表（场景编号、预估时间、画面内容、对应配音/字幕、素材文件、动效与转场）+ 核心观点与事实口径。
2. **`voiceover_script.txt`**：与分镜逐句对应的中文口播稿；约 220–260 字对应 60 秒，每句对应一组字幕和至少一个画面节拍。

> 原则：先脚本后合成；优先展示真实事物（官方截图、真实视频、真实数据），没有真实对应物才用 AI 生成示意并明确标注。

## 阶段 3：TTS 配音 + 字幕 + 音轨

复用本 skill `scripts/` 下已验证的 Python 脚本（拷贝到项目 `scripts/` 后按实际路径调整）：

```bash
python scripts/generate_tts.py              # edge-tts zh-CN-YunxiNeural +12%，整段生成，裁尾静音得精确时长 T
python scripts/generate_subtitles.py        # 句级时间戳 + 静音边界 → SRT / ASS / word_boundaries.json
python scripts/generate_audio.py            # 纯 Python 合成免版税 BGM + pop/scan/whoosh/impact/servo 五种音效
python scripts/generate_captions_comp.py    # 生成与字幕同源的 compositions/captions.html
```

- 配音时长 T 确定后，把分镜表的预估时间按配音句边界回填为精确时间轴，写入 `project/index.html` 与子合成的 `data-start` / `data-duration`。
- 字幕相邻组留 0.02s 间隙，避免切换瞬间叠字。
- 也可用 HyperFrames 自带的 `npx hyperframes tts`（Kokoro 本地）或 `media-use` 路径替代 edge-tts。

## 阶段 4：搭建工程并质检

按 `hyperframes` 契约搭建 `project/`：

- `index.html` 挂载 `compositions/s1.html … sN.html` + `captions.html` + `<audio>` 音轨；
- 每个子合成用 `<template>` 包裹，CSS 选择器**以 `#root` 开头**，动画用 `gsap.timeline({ paused: true })` 并注册 `window.__timelines["<id>"] = tl`；
- `<video>` 必须是直接定时 clip（有 id / data-start / data-duration / data-track-index）；
- **字幕安全区 y=1380px，场景文字控制在 y=300–1250px**，避免字幕条（会被视为不透明遮挡层）与场景文字重叠。

```bash
cd project
npx hyperframes lint --json
npx hyperframes check --json > ../../.scratch/check.json 2> ../../.scratch/check.err
npx hyperframes snapshot --at 1.2,3.4,10,22.5,32,44.5,56,60
```

逐项确认 `errorCount == 0`（lint / runtime / layout / motion / contrast / craft / audio），并查看 snapshot PNG 目视确认。常见 `text_occluded` / `content_overlap` 看 findings 的 `containerSelector` 定位遮挡源，优先用分区解决；详见 `references/authoring-rules.md`。

## 阶段 5：渲染、核验与交付

```bash
bash scripts/render_and_verify.sh <project_dir> <output_mp4> <桌面文件名> <quality_check.py路径>
```

脚本依次完成：清理残留渲染锁（`mv` 移走，不删除）→ check → `hyperframes render --quality looks` → `quality_check.py` 生成 `quality_report.md` → ffmpeg 抽 9 帧拼 3×3 contact sheet → 复制成品到桌面。

验收标准：时长 58–62s、1080×1920、30/1、H.264 + AAC 48kHz、解码无错误、黑帧 0 段、字幕与场景文字无遮挡、卡片文字不换行溢出。最后用文件呈现工具展示成品 MP4、质检报告与分镜脚本。

## 资源索引

| 文件 | 用途 |
|---|---|
| `templates/storyboard.md` | 分镜脚本 + 配音稿模板 |
| `scripts/setup_env_mirror.sh` | 国内镜像（npmmirror）一键安装 FFmpeg 6.1.1 / FFprobe / chrome-headless-shell 并写环境变量 |
| `scripts/generate_*.py` | 配音、字幕、BGM/音效、字幕子合成脚本模板 |
| `scripts/quality_check.py` | ffprobe/ffmpeg 客观质检并生成 `quality_report.md` |
| `scripts/render_and_verify.sh` | check → render → 质检 → 抽帧 → 桌面交付 |
| `references/hyperframes-skills-map.md` | HyperFrames 官方 skills 职责与调用顺序 |
| `references/authoring-rules.md` | 合成编写硬规则、布局标记与排错对照表 |

## 环境要点（国内镜像）

工作前先运行 `bash scripts/setup_env_mirror.sh`：从 npmmirror 下载 FFmpeg/FFprobe 6.1.1 与 chrome-headless-shell 158.0.8127.107，通过 `winreg` 写入 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH` / `HYPERFRAMES_BROWSER_PATH`，再以 `npx hyperframes doctor` 验证关键项全通过。这样后续流水线无需再处理网络与路径问题。

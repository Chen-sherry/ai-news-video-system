# 《AI 为什么突然开始疯狂发布新模型？》

60 秒 AI 科技科普竖屏短视频制作包（Work Buddy × HyperFrames CLI）。

## 成品规格

- 路径：`output/AI_Model_Rush_Final.mp4`
- 画幅：9:16，1080×1920，30 FPS，MP4
- 时长：以配音为准，约 61.56s（目标 58–62s）
- 语言：简体中文（配音 + 字幕）

## 目录结构

```text
AI_Model_Rush/
├── assets/
│   ├── official_video/      官方真实视频源（OpenAI Voyager / Anthropic Claude）
│   ├── official_images/     官方发布图与封面
│   ├── logos/               （预留）
│   ├── generated_video/     （预留）
│   ├── generated_images/    AI 生成示意静帧（G01–G06，含"AI生成"角标）
│   ├── backgrounds/         （预留）
│   └── sound_effects/       自制音效（pop / scan / whoosh / impact / servo）
├── audio/
│   ├── voiceover.mp3 / .wav   edge-tts 完整中文配音
│   ├── voiceover_raw.mp3      原始未裁静音配音
│   ├── voiceover_script.txt   配音稿
│   └── music_mix.wav          自制免版税 BGM
├── subtitles/
│   ├── subtitles.srt
│   ├── subtitles.ass
│   └── word_boundaries.json   句级时间戳与对齐结果
├── project/                  HyperFrames 可编辑工程
│   ├── index.html            主合成（6 场景 + 字幕 + 音轨）
│   ├── compositions/
│   │   ├── s1.html … s6.html  6 个场景子合成
│   │   └── captions.html      字幕子合成（21 组）
│   └── assets/               工程内媒体与字体
├── scripts/
│   ├── generate_tts.py         配音生成
│   ├── generate_subtitles.py   字幕对齐
│   ├── generate_audio.py       BGM 与音效合成
│   ├── generate_captions_comp.py 字幕子合成生成
│   └── prepare_media.py       竖屏裁切与资源整理
├── output/AI_Model_Rush_Final.mp4
├── sources.md                素材来源与许可登记
└── README.md
```

## 分镜与时长（以实际配音为准）

| 场景 | 时间 | 内容 | 素材 |
|---|---|---|---|
| s1 开场钩子 | 0–8.85s | 黑屏闪光、模型卡片弹出、新闻层叠、推近数字大脑 | G01（AI 生成背景）+ 官方发布卡片 |
| s2 新闻盘点 | 8.85–21.11s | Astra、GPT-Live-1.2、Claude Opus/Sonnet 5.6 卡片与日期轴 | 官方发布图 + Claude 官方视频 |
| s3 产品矩阵化 | 21.11–30.05s | 核心分裂为旗舰推理/快速响应/专业任务三分支 | G02 + HyperFrames 原生图形 |
| s4 Agent 执行 | 30.05–39.46s | 代码/操作软件/工作流节点，光标轨迹 | G03（标注示意）+ Claude 官方工作流演示 |
| s5 具身智能高潮 | 39.46–49.90s | 双臂机器人实操 + HUD 识别框/坐标/轨迹，GPT-Ada/Voyager 标题与邀请制限定 | OpenAI Voyager 官方真实机器人视频 |
| s6 总结收束 | 49.90–61.56s | "会回答 → 会做事 → 能感知和行动"与观点定格 | G06（AI 生成背景）+ 原生动效 |

## 核心观点（平衡口径）

1. **产品矩阵化**：不同任务对智能、速度、成本、延迟的要求不同，能力被做成不同档位/用途。
2. **从回答到执行**：AI Agent 调用工具、写代码、操作软件、处理工作流。
3. **多模态与现实世界**：实时音视频、空间理解、机器人走向物理环境；GPT-Ada/Voyager 是有限、邀请制的前沿预览，不代表通用家用机器人已普及。

平衡观点：发布更频繁不等于每次都是同等级突破——有旗舰升级、实时多模态、垂直专业模型，也有面向特定合作伙伴的前沿预览。

## 复现与编辑

```bash
# 1. 配音
python scripts/generate_tts.py
# 2. 字幕（SRT/ASS + 句级时间戳）
python scripts/generate_subtitles.py
# 3. 音乐与音效
python scripts/generate_audio.py
# 4. 竖屏素材裁切与工程资源整理
python scripts/prepare_media.py
# 5. 字幕子合成
python scripts/generate_captions_comp.py
# 6. HyperFrames 校验与渲染（在 project/ 下）
hyperframes check --json
hyperframes render --quality looks -o ../output/AI_Model_Rush_Final.mp4
```

工程可在 HyperFrames 桌面应用中继续编辑：所有字幕、文案、配色与媒体均按场景与图层组织，关键文案与媒体为可替换变量/独立元素。

## 素材与许可声明

详见 `sources.md`。所有官方素材的来源页与二次编辑方式均已登记，许可状态统一标注"需人工确认"（未擅自写"可商用"）。AI 生成示意素材均含"AI生成"角标，并在画面中明确标注"AI 生成示意画面"，与官方真实演示严格区分。

# AI 视频智能体 · 作业提交仓库

本仓库对应作业第 5 题：**开发一个智能体应用，输入素材，自动输出视频，调用阿里云百炼 API**。

提交三件套：成品视频（单独文件提交）、本公开仓库链接、可复用 skill（本仓库）。

> 成品视频不纳入 Git 仓库，随作业单独提交；本仓库承载可复用 skill、智能体应用原型与案例证据。

## 目录导航

| 路径 | 内容 | 作用 |
| --- | --- | --- |
| `skill/news-to-hyperframes-video/` | 端到端内容生产流水线 skill | 作业要求的可复用 skill |
| `app/` | FastAPI + 阿里云百炼 API 最小可运行原型 | 第 5 题"开发智能体应用"的代码实现 |
| `case/` | 案例证据：README、分镜/配音稿、字幕、来源登记、质检报告 | 证明 skill 真实产出过成品视频 |
| `docs/` | 第 5 题完整作业解答（方案选型、架构、API 设计、验收与答辩问答） | 方案与实现说明 |

## 案例视频说明

《AI 为什么突然开始疯狂发布新模型？》——60 秒竖屏 AI 科普视频，讲述 2026 年 12 月多家厂商密集发布新模型背后的三个趋势（产品矩阵化、从回答到执行、走向物理世界），口径平衡、不夸大。

- 规格：1080×1920 / 30fps / 61.567s / H.264 + AAC 48kHz
- 质检：HyperFrames `check` 全项 0 error；全片解码无错、黑帧 0 段
- 详情见 `case/quality_report.md` 与 `case/sources.md`

## 可复用 skill：`news-to-hyperframes-video`

```text
用户输入
 ├─ 只给新闻方向 → 阶段 1A：自动联网搜索、核实口径、抓官方一手素材
 └─ 直接给素材   → 阶段 1B：解析素材，跳过联网搜索
        ↓
阶段 2：加载 HyperFrames 官方 skills，生成 storyboard.md 分镜脚本与配音稿
        ↓
阶段 3：TTS 生成配音 → 句级时间戳对齐生成同源字幕 → BGM/音效
        ↓
阶段 4：按配音时长回填时间轴、搭建工程 → lint / check 0 error
        ↓
阶段 5：render 成品 MP4 → 客观质检 + 抽帧目视核对 → 桌面交付
```

包含 `SKILL.md`、`templates/storyboard.md`、`references/`（HyperFrames skills 映射与合成硬规则）、`scripts/`（已实战验证的 TTS、字幕、音频、字幕子合成、质检脚本与国内镜像环境配置脚本）。安装到 WorkBuddy 项目级 `.workbuddy/skills/` 即可直接调用。

## 百炼智能体应用原型：`app/`

方案选型采用「skill 驱动的确定性工作流 + 薄规划器」：规划层由百炼 `qwen` 输出受 JSON Schema 约束的执行计划，执行层由白名单节点完成 CosyVoice 配音（含字级时间戳）、文生图、HyperFrames 渲染与质检。完整设计说明见 `app/README.md` 顶部的作业解答引用。

```bash
cd app
pip install -r requirements.txt
export DASHSCOPE_API_KEY="sk-xxxx"
uvicorn main:app --reload --port 8000
```

打开 `http://127.0.0.1:8000/docs` 即可提交新闻方向或上传素材，自动产出 MP4。

## 说明

- 仓库未包含第三方原始素材、字体、FFmpeg/Chrome 二进制与 API 密钥，避免体积膨胀与版权/安全问题。
- 示例画面中的 AI 生成静帧均带"AI 生成"角标并在片尾标注；外部素材来源逐条登记于 `case/sources.md`。

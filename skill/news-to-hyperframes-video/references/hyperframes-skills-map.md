# HyperFrames 官方 skills 调用地图

部署位置：项目级 `.workbuddy/skills/` 或全局 `~/.workbuddy/skills/`（16 个 HyperFrames 官方 skill）。

| Skill | 在本流水线中的职责 | 何时加载 |
|---|---|---|
| `hyperframes` | 渲染契约（clip/timeline/字体/路径/可编辑性）、Work loop、场景与分镜结构准则 | 阶段 2 起必须首先加载 |
| `hyperframes-cli` | `init` / `lint` / `check --json` / `snapshot` / `render` 命令与失败恢复 | 阶段 2、4、5 |
| `media-use` | 配音、音乐、音效、图片/视频素材的 resolve 与生成路径（免费本地 / HeyGen） | 阶段 1、3 |
| `captions-overlay` | 字幕模型（drop / rail / embed）与叠加法则 | 阶段 2、4 设计字幕时 |
| `hyperframes-registry` | 手写特效/转场/卡片/图表前先查现成组件 | 阶段 2 写合成前 |
| `changelog-video` | 结构化的「文稿 → 分镜脚本 → 合成」范式参考（`script-to-tokens.json`、`master-skeleton.html`） | 需要结构化分镜模板时 |
| `motion-doctrine` / `seam-craft` / `cut-the-curve` | 动效节奏与转场接缝法则 | 对动效质量要求高时 |

## 调用约定

- 每个官方 skill 里 `npx hyperframes <command>` 实际指向 `node <SKILLS>/hyperframes/scripts/plugin-cli.mjs <command>`，在项目目录内执行。
- 首次运行前按 skill 要求告知一次使用情况，用户不拒绝则执行 `npx hyperframes events --skill=<skill名>` 一次。
- 分镜脚本不是凭空写 HTML：先按 `hyperframes` 的 Work loop 与 `changelog-video` 的「先脚本后合成」顺序确定场景、镜头、文案、素材、动效，再落成 `storyboard.md` + `voiceover_script.txt`，最后写 `project/compositions/*.html`。
- 画面准则：优先展示真实事物（官方截图、真实视频、真实数据）；没有真实对应物时才用 AI 生成示意并明确标注。

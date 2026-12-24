# HyperFrames 合成编写规则与排错速查

版本基准：hyperframes 0.10.68，Node v22.23.4，chrome-headless-shell 158.0.8127.107，FFmpeg 6.1.1。

## 1. 主合成与子合成

- 主合成根元素 `#root` 带 `data-composition-id="main"`、`data-start`、`data-duration`、`data-width="1080"`、`data-height="1920"`。
- 子合成挂载：`<div id="s1" data-composition-id="s1" data-composition-src="compositions/s1.html" data-start="0" data-duration="8.85" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>`。
- 子合成模板结构：`<template><style>...</style><div id="root" data-composition-id="s1" ...>...</div><script>...</script></template>`。
- 场景时间轴首尾相接，累加总时长与主合成、配音、字幕一致（本例 61.56s）。

## 2. CSS 与选择器

| 规则 | 说明 |
|---|---|
| 所有选择器以 `#root` 开头 | 如 `#root .card`。写成 `#s1 .card` 不生效，文字会全部消失 |
| 绝对定位 | `#root { position: absolute; inset: 0; overflow: hidden; background: #050810; }` |
| 字体 | `@font-face` 加载 `assets/fonts/NotoSansSC.ttf`，`font-display: block` |
| 竖屏安全区 | 场景文字 y=300–1250；字幕条 y=1380（单行/双行底约 1548，距底部装饰 1650 留 100px） |
| 长文案卡片 | 单独设 `font-size` 与 `white-space: nowrap`，核对 `padding + dot + gap + cname + cdate <= 卡片宽` |

## 3. 定时 clip 与视频

- 时间控制属性：`data-start`、`data-duration`、`data-track-index`，可选 `data-track-kind`、`data-volume`。
- `<video>` 必须是**直接定时 clip**：`<video class="clip robot" id="s5-r1" src="assets/video/robot_01.mp4" data-start="0" data-duration="3.6" data-track-index="0" muted playsinline></video>`；不能放在带 `data-start` 的祖先里。
- 装饰与遮罩层（闪光、扫描线、暗角）加 `data-layout-ignore`，不参与布局审核。

## 4. GSAP 动画

每个子合成末尾：
```js
const tl = gsap.timeline({ paused: true });
tl.fromTo("#s1-card1", { opacity: 0, x: -260, scale: 0.92 },
                       { opacity: 1, x: 0, scale: 1, duration: 0.38, ease: "back.out(1.5)" }, 1.95);
window.__timelines["s1"] = tl;
```
`window.__timelines` 在主合成中初始化：`window.__timelines = window.__timelines || {};`。

## 5. 布局标记的正确用法

| 标记 | 用途 |
|---|---|
| `data-layout-ignore` | 纯装饰元素，不参与审核 |
| `data-layout-allow-occlusion` | 允许字幕等元素自身被上层遮挡；**不能**阻止该元素遮挡别的文字 |
| `data-layout-allow-overlap` | 允许容器内有意为之的图形叠加（如 HUD 框与视频） |

`check` 的 `text_occluded` / `content_overlap` findings 中：
- `selector` + `text`：被遮挡/重叠的文字
- `containerSelector`：盖在上面的元素（本次 6 个错误全部为字幕 `#cap-*`）

## 6. 排错对照表

| 现象 | 原因 | 修复 |
|---|---|---|
| 子合成文字全丢 | CSS 选择器没以 `#root` 开头 | 全部改为 `#root ...` |
| 视频不播放/黑屏 | `<video>` 有定时祖先或编码不被 Chrome 解码 | 改为直接定时 clip；`hyperframes check` 自动生成代理 |
| 6 处 text_occluded / content_overlap | 字幕条与场景文字在 y 上重叠 | 字幕 `.caption { top: 1380px }`，场景文字控制在 1250px 以内 |
| 字幕切换瞬间叠字 | 相邻字幕组时间重叠 | 结束时间与下一组开始时间留 0.02s 间隙 |
| 卡片文字换行压日期 | 卡片可用宽度不足 | 单独缩小卡片 `.cname` 字号并 `white-space: nowrap` |
| 渲染启动 `RENDER_FAILED` + `safe-delete` | `~/.cache/hyperframes/locks/render.lock*` 残留 | 用 `mv` 移走锁文件后重跑 |
| 渲染成功但报 `Post-render step 'recordRenderSuccess' failed` | 渲染后清理锁被安全策略拦截，误报 | 以输出文件存在 + ffprobe 结果为准 |
| `ffmpeg -pattern_type glob` 不支持 | 本机 gyan 构建未启用 glob | 顺序命名 `frame_%d.png` 后输入 |

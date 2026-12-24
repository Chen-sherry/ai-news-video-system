# -*- coding: utf-8 -*-
"""Generate word-boundary aligned Chinese subtitles (SRT + ASS) from the TTS script."""
import asyncio
import json
import os
import re
import sys
import edge_tts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_tts import SCRIPT, VOICE, RATE

BASE = os.environ.get("AI_VIDEO_PROJECT_ROOT", os.getcwd())

# Semantic caption groups in exact script order (max 16 Chinese chars per line, <=2 lines)
GROUPS = [
    "最近你有没有发现，",
    "AI 圈突然变得特别热闹？",
    "GPT 和 Claude 接连推出新模型，",
    "这背后到底发生了什么？",
    "十二月，OpenAI 发布 GPT-6.3 Astra，",
    "随后带来实时视频模型 GPT-Live-1.2；",
    "Anthropic 也在同一天推出",
    "Claude Opus 5.6 和 Sonnet 5.6。",
    "第一个原因，是模型正在产品矩阵化。",
    "复杂推理、快速响应、专业任务，",
    "需要不同的能力和成本组合。",
    "第二个原因，是竞争从聊天转向执行。",
    "现在比的不只是回答得好不好，",
    "而是谁能写代码、操作软件、完成真实工作。",
    "更值得关注的是，AI 正在走向物理世界。",
    "OpenAI 的 Voyager 项目向部分合作机构提供 GPT-Ada，",
    "探索包括机器人在内的前沿任务。",
    "所以，模型发布变密集，",
    "不代表每次都是同等级突破。",
    "它说明 AI 公司正在争夺下一代入口：",
    "从会回答，到会做事，再到能感知和行动。",
]

# Keywords highlighted in cyan
KEYWORDS = ["产品矩阵", "Agent", "物理世界", "GPT-Ada", "Voyager", "Astra", "GPT-Live-1.2", "Opus 5.6", "Sonnet 5.6", "会回答", "会做事", "能感知和行动"]


def norm(s):
    return re.sub(r"\s+", "", s).lower()


# Silence boundaries detected by ffmpeg silencedetect (-35dB, d>=0.25) on voiceover_raw.mp3
SILENCES = [
    (1.145, 1.709), (3.305, 3.953), (5.017, 5.321), (6.422, 6.994),
    (8.215, 8.849), (9.301, 9.702), (12.468, 12.893), (15.812, 16.243),
    (16.820, 17.094), (19.348, 19.619), (20.490, 21.105), (21.741, 22.032),
    (23.969, 24.627), (25.238, 25.595), (26.189, 26.597), (27.190, 27.561),
    (29.442, 30.055), (30.728, 31.021), (33.110, 33.732), (35.254, 35.834),
    (36.660, 37.064), (37.681, 37.990), (38.789, 39.460), (40.353, 40.810),
    (42.348, 42.959), (46.912, 47.365), (49.205, 49.896), (50.201, 50.704),
    (51.862, 52.310), (54.057, 54.675), (57.557, 58.035), (58.719, 59.091),
    (59.755, 60.026), (61.278, 62.064),
]


async def collect_boundaries():
    """edge-tts Chinese emits SentenceBoundary events instead of WordBoundary."""
    comm = edge_tts.Communicate(SCRIPT, VOICE, rate=RATE)
    sentences = []
    async for chunk in comm.stream():
        if chunk["type"] == "SentenceBoundary":
            sentences.append({
                "text": chunk["text"],
                "start": chunk["offset"] / 1e7,
                "end": (chunk["offset"] + chunk["duration"]) / 1e7,
            })
    return sentences


def snap_to_silence(t, prefer="start", tol=0.62):
    """Snap a time to the nearest silence edge within tolerance, preferring a direction."""
    best, best_d = None, tol
    for a, b in SILENCES:
        for cand, kind in ((a, "start"), (b, "end")):
            d = abs(cand - t)
            if kind != prefer:
                d += 0.02  # slight bias, still eligible
            if d < best_d:
                best, best_d = cand, d
    return best if best is not None else t


def find_group_times(sentences, groups):
    """Map semantic groups onto sentence boundaries by character position, snapped to silences."""
    # build global char -> sentence time mapping
    char_times = []
    cursor = 0
    for s in sentences:
        n = len(norm(s["text"]))
        for i in range(n):
            frac = i / max(1, n)
            char_times.append(s["start"] + frac * (s["end"] - s["start"]))
        cursor += n

    result = []
    pos = 0
    for g in groups:
        gn = norm(g)
        st = char_times[min(pos, len(char_times) - 1)]
        en = char_times[min(pos + len(gn) - 1, len(char_times) - 1)]
        # expand end by small amount to cover last character
        en = min(en + 0.18, 61.40)
        # snap to silence edges for natural phrasing
        st_snap = snap_to_silence(st, prefer="end", tol=0.62)
        en_snap = snap_to_silence(en, prefer="start", tol=0.62)
        st = st_snap if st_snap is not None else st
        en = en_snap if en_snap is not None else en
        result.append({"text": g, "start": round(st, 3), "end": round(en, 3)})
        pos += len(gn)

    # enforce monotonic, non-overlapping windows
    for i in range(1, len(result)):
        if result[i]["start"] < result[i - 1]["end"]:
            result[i]["start"] = result[i - 1]["end"]
        if result[i]["end"] <= result[i]["start"]:
            result[i]["end"] = result[i]["start"] + 0.4
    return result


def fmt_ts(t, ass=False):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    if ass:
        return f"{h}:{m:02d}:{s:05.2f}"
    ms = int(round((s - int(s)) * 1000))
    return f"{h:02d}:{m:02d}:{int(s):02d},{ms:03d}"


def split_two_lines(text, max_chars=16):
    """Split into at most two lines, each <= max_chars (Chinese char count approximation)."""
    def width(s):
        return sum(1 if ord(c) > 127 else 0.55 for c in s)
    if width(text) <= max_chars:
        return [text]
    # prefer split at punctuation
    best = None
    for i, c in enumerate(text):
        if c in "，；：、。？！" and 0.25 * len(text) < i < 0.8 * len(text):
            a, b = text[:i + 1], text[i + 1:]
            if width(a) <= max_chars + 1 and width(b) <= max_chars + 1:
                best = [a.strip(), b.strip()]
                break
    if best:
        return best
    # split at space near middle
    parts = text.split(" ")
    if len(parts) > 1:
        acc = ""
        lines = []
        for p in parts:
            cand = (acc + " " + p).strip()
            if width(cand) > max_chars and acc:
                lines.append(acc)
                acc = p
            else:
                acc = cand
        if acc:
            lines.append(acc)
        if len(lines) <= 2:
            return [l.strip() for l in lines]
    # hard split near middle
    mid = len(text) // 2
    return [text[:mid].strip(), text[mid:].strip()]


def highlight_ass(text):
    out = text
    for kw in KEYWORDS:
        out = re.sub(re.escape(kw), lambda m: "{\\c&H40E0F0&}" + m.group(0) + "{\\c&HFFFFFF&}", out)
    return out


async def main():
    sentences = await collect_boundaries()
    groups = find_group_times(sentences, GROUPS)
    with open(os.path.join(BASE, "subtitles", "word_boundaries.json"), "w", encoding="utf-8") as f:
        json.dump({"sentences": sentences, "groups": groups, "silences": SILENCES}, f, ensure_ascii=False, indent=2)

    srt_lines = []
    ass_events = []
    for i, g in enumerate(groups, 1):
        st = max(0.1, g["start"])
        en = min(61.4, g["end"] + 0.12)
        lines = split_two_lines(g["text"])
        srt_lines.append(f"{i}\n{fmt_ts(st)} --> {fmt_ts(en)}\n" + "\n".join(lines) + "\n")
        ass_text = "\\N".join(highlight_ass(l) for l in lines)
        ass_events.append(
            f"Dialogue: 0,{fmt_ts(st, True)},{fmt_ts(en, True)},Main,,0,0,0,,{ass_text}"
        )

    with open(os.path.join(BASE, "subtitles", "subtitles.srt"), "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))

    ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,58,&H00FFFFFF,&H00FFFFFF,&H80000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,90,90,660,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ass_events) + "\n"
    with open(os.path.join(BASE, "subtitles", "subtitles.ass"), "w", encoding="utf-8") as f:
        f.write(ass)

    print(f"Sentences: {len(sentences)}, Groups: {len(groups)}")
    for g in groups:
        print(f"  {g['start']:6.2f} - {g['end']:6.2f}  {g['text']}")


if __name__ == "__main__":
    asyncio.run(main())

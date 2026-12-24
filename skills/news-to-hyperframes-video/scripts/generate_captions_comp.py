# -*- coding: utf-8 -*-
"""Generate the HyperFrames captions sub-composition from the same aligned groups as subtitles.srt."""
import json
import os
import re
import html

BASE = os.environ.get("AI_VIDEO_PROJECT_ROOT", os.getcwd())
data = json.load(open(os.path.join(BASE, "subtitles", "word_boundaries.json"), encoding="utf-8"))
groups = data["groups"]

KEYWORDS = ["产品矩阵", "物理世界", "GPT-Ada", "Voyager", "Astra", "GPT-Live-1.2", "Opus 5.6", "Sonnet 5.6", "会回答", "会做事", "能感知和行动", "执行", "矩阵化"]


def split_two_lines(text, max_chars=16):
    def width(s):
        return sum(1 if ord(c) > 127 else 0.55 for c in s)
    if width(text) <= max_chars:
        return [text]
    best = None
    for i, c in enumerate(text):
        if c in "，；：、。？！" and 0.25 * len(text) < i < 0.85 * len(text):
            a, b = text[:i + 1], text[i + 1:]
            if width(a) <= max_chars + 1 and width(b) <= max_chars + 1:
                best = [a.strip(), b.strip()]
                break
    if best:
        return best
    parts = text.split(" ")
    if len(parts) > 1:
        acc, lines = "", []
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
    mid = len(text) // 2
    return [text[:mid].strip(), text[mid:].strip()]


def highlight(text):
    out = html.escape(text)
    for kw in KEYWORDS:
        k = html.escape(kw)
        out = out.replace(k, f'<span class="kw">{k}</span>')
    return out


clips = []
tweens = []
for i, g in enumerate(groups, 1):
    st = max(0.1, g["start"])
    en = min(61.4, g["end"] - 0.02)
    dur = round(en - st, 3)
    lines = split_two_lines(g["text"], 16)
    inner = "<br/>".join(highlight(l) for l in lines)
    cid = f"cap-{i}"
    clips.append(
        f'    <div class="clip" data-start="{st:.3f}" data-duration="{dur:.3f}" data-track-index="0" data-layout-allow-occlusion>\n'
        f'      <div class="caption" id="{cid}">{inner}</div>\n'
        f'    </div>'
    )
    # entrance and hard kill
    tweens.append(f'    tl.fromTo("#{cid}", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.14, ease: "power3.out" }}, {st:.3f});')
    if dur > 0.2:
        tweens.append(f'    tl.to("#{cid}", {{ opacity: 0, duration: 0.10, ease: "power2.in" }}, {en - 0.10:.3f});')
    tweens.append(f'    tl.set("#{cid}", {{ opacity: 0, visibility: "hidden" }}, {en:.3f});')

doc = """<template>
  <style>
    #root { position: absolute; inset: 0; pointer-events: none; }
    #root .caption {
      position: absolute; left: 110px; top: 1110px; width: 860px;
      padding: 18px 26px; border-radius: 18px;
      background: rgba(3, 7, 15, 0.78);
      font-size: 50px; font-weight: 900; line-height: 1.32;
      text-align: center; color: #ffffff;
      -webkit-text-stroke: 1.5px rgba(0,0,0,0.85);
      text-shadow: 0 3px 12px rgba(0,0,0,0.95);
      letter-spacing: 0.01em;
    }
    #root .kw { color: #5ce8f5; }
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
""" + "\n".join(clips) + "\n  </div>\n  <script>\n    const tl = gsap.timeline({ paused: true });\n" + "\n".join(tweens) + '\n    window.__timelines["captions"] = tl;\n  </script>\n</template>\n'

out = os.path.join(BASE, "project", "compositions", "captions.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(doc)
print("Wrote", out, "groups:", len(groups))

# -*- coding: utf-8 -*-
"""Generate the complete Chinese voiceover with edge-tts (single pass)."""
import asyncio
import edge_tts
import os

BASE = os.environ.get("AI_VIDEO_PROJECT_ROOT", os.getcwd())

SCRIPT = """最近你有没有发现，AI 圈突然变得特别热闹？GPT 和 Claude 接连推出新模型，这背后到底发生了什么？

十二月，OpenAI 发布 GPT-6.3 Astra，随后带来实时视频模型 GPT-Live-1.2；Anthropic 也在同一天推出 Claude Opus 5.6 和 Sonnet 5.6。

第一个原因，是模型正在产品矩阵化。复杂推理、快速响应、专业任务，需要不同的能力和成本组合。

第二个原因，是竞争从聊天转向执行。现在比的不只是回答得好不好，而是谁能写代码、操作软件、完成真实工作。

更值得关注的是，AI 正在走向物理世界。OpenAI 的 Voyager 项目向部分合作机构提供 GPT-Ada，探索包括机器人在内的前沿任务。

所以，模型发布变密集，不代表每次都是同等级突破。它说明 AI 公司正在争夺下一代入口：从会回答，到会做事，再到能感知和行动。"""

VOICE = "zh-CN-YunxiNeural"
RATE = "+12%"

async def main():
    out_mp3 = os.path.join(BASE, "audio", "voiceover.mp3")
    out_txt = os.path.join(BASE, "audio", "voiceover_script.txt")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write(SCRIPT)
    communicate = edge_tts.Communicate(SCRIPT, VOICE, rate=RATE)
    await communicate.save(out_mp3)
    print("Saved:", out_mp3, os.path.getsize(out_mp3), "bytes")

if __name__ == "__main__":
    asyncio.run(main())

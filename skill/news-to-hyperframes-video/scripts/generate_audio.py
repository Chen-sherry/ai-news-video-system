# -*- coding: utf-8 -*-
"""Synthesize royalty-free electronic BGM and short SFX using only the Python stdlib."""
import math
import os
import wave
import array
import random

BASE = os.environ.get("AI_VIDEO_PROJECT_ROOT", os.getcwd())
SR = 22050
DUR = 61.56


def add_tone(buf, start, dur, freq, amp, attack=0.01, release=0.2, wave_type="sine", detune=0.0):
    i0 = int(start * SR)
    n = int(dur * SR)
    for i in range(n):
        idx = i0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SR
        env = min(1.0, t / max(attack, 1e-4)) * min(1.0, (dur - t) / max(release, 1e-4))
        env = max(0.0, env)
        ph = 2 * math.pi * freq * t
        if wave_type == "sine":
            v = math.sin(ph)
        elif wave_type == "tri":
            v = 2 / math.pi * math.asin(math.sin(ph))
        elif wave_type == "saw":
            v = 2 * ((freq * t) % 1.0) - 1
        elif wave_type == "square":
            v = 1.0 if math.sin(ph) >= 0 else -1.0
        else:
            v = math.sin(ph)
        if detune:
            v = 0.6 * v + 0.4 * math.sin(2 * math.pi * (freq + detune) * t)
        buf[idx] += amp * env * v


def add_noise_sweep(buf, start, dur, amp, f0, f1, seed=1):
    """Filtered-ish noise burst for whoosh / scan / impact."""
    rng = random.Random(seed)
    i0 = int(start * SR)
    n = int(dur * SR)
    lp = 0.0
    for i in range(n):
        idx = i0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SR
        frac = t / max(dur, 1e-4)
        cutoff = f0 + (f1 - f0) * frac
        alpha = min(0.9, max(0.02, cutoff / (SR / 2) * 0.5))
        lp = lp + alpha * (rng.uniform(-1, 1) - lp)
        env = math.sin(math.pi * frac) ** 1.4
        buf[idx] += amp * env * lp


def build_bgm():
    n = int(DUR * SR)
    buf = array.array("f", [0.0]) * n
    # Chord progression (minor, futuristic): Am - F - C - G, 4 s each
    chords = [
        (220.00, 261.63, 329.63),  # Am
        (174.61, 220.00, 261.63),  # F
        (261.63, 329.63, 392.00),  # C
        (196.00, 246.94, 293.66),  # G
    ]
    beat = 0.5  # 120 BPM

    # Pad chords
    t = 0.0
    ci = 0
    while t < DUR:
        chord = chords[ci % len(chords)]
        for f in chord:
            add_tone(buf, t, 4.2, f, 0.045, attack=0.6, release=0.9, wave_type="sine", detune=0.7)
        add_tone(buf, t, 4.2, chord[0] / 2, 0.06, attack=0.5, release=0.8, wave_type="tri")
        t += 4.0
        ci += 1

    # Pulse bass on beats, light electronic
    steps = int(DUR / beat)
    for s in range(steps):
        t = s * beat
        chord = chords[(int(t // 4.0)) % len(chords)]
        root = chord[0] / 2
        # accent pattern
        amp = 0.11 if s % 4 == 0 else (0.065 if s % 2 == 0 else 0.035)
        add_tone(buf, t, 0.24, root, amp, attack=0.005, release=0.18, wave_type="tri")
        # sub click
        if s % 2 == 0:
            add_tone(buf, t, 0.06, root * 2, 0.025, attack=0.002, release=0.04, wave_type="sine")

    # Arpeggio / pluck, sparse, brighter in the robotics climax (39-51s)
    arp_steps = int(DUR / 0.25)
    for s in range(arp_steps):
        t = s * 0.25
        chord = chords[(int(t // 4.0)) % len(chords)]
        climax = 39.0 <= t <= 51.0
        if climax or (s % 4 == 0) or (s % 7 == 0):
            f = chord[s % 3] * (2 if climax else 1)
            amp = 0.038 if climax else 0.022
            add_tone(buf, t, 0.22, f, amp, attack=0.004, release=0.18, wave_type="sine")
            if climax:
                add_tone(buf, t, 0.14, f * 1.5, 0.014, attack=0.004, release=0.10, wave_type="sine")

    # Climax low-end swell at 39s
    add_tone(buf, 39.0, 1.2, 55.0, 0.09, attack=0.35, release=0.7, wave_type="sine")
    add_tone(buf, 39.0, 0.9, 82.4, 0.04, attack=0.2, release=0.6, wave_type="tri")

    # Global fade in/out
    for i in range(n):
        t = i / SR
        g = min(1.0, t / 0.8) * min(1.0, (DUR - t) / 2.2)
        buf[i] *= max(0.0, g)

    peak = max(abs(x) for x in buf) or 1.0
    scale = 0.72 / peak
    pcm = array.array("h", (int(max(-1, min(1, x * scale)) * 32767) for x in buf))
    out = os.path.join(BASE, "audio", "music_mix.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("BGM:", out, os.path.getsize(out), "bytes")


def make_sfx():
    d = os.path.join(BASE, "assets", "sound_effects")
    os.makedirs(d, exist_ok=True)
    # pop: digital card appear
    b = array.array("f", [0.0]) * int(0.18 * SR)
    add_tone(b, 0.0, 0.16, 880, 0.5, 0.002, 0.13, "sine")
    add_tone(b, 0.0, 0.12, 1320, 0.25, 0.002, 0.10, "sine")
    save_sfx(os.path.join(d, "sfx_pop.wav"), b)
    # scan: HUD / timeline
    b = array.array("f", [0.0]) * int(0.45 * SR)
    add_noise_sweep(b, 0.0, 0.45, 0.55, 1800, 5200, seed=7)
    add_tone(b, 0.0, 0.40, 1400, 0.05, 0.01, 0.30, "sine")
    save_sfx(os.path.join(d, "sfx_scan.wav"), b)
    # whoosh: transition
    b = array.array("f", [0.0]) * int(0.42 * SR)
    add_noise_sweep(b, 0.0, 0.42, 0.75, 300, 3200, seed=11)
    save_sfx(os.path.join(d, "sfx_whoosh.wav"), b)
    # impact: low-frequency hit for robotics cut
    b = array.array("f", [0.0]) * int(0.75 * SR)
    add_tone(b, 0.0, 0.7, 62, 0.85, 0.002, 0.65, "sine")
    add_tone(b, 0.0, 0.35, 124, 0.35, 0.002, 0.30, "tri")
    add_noise_sweep(b, 0.0, 0.20, 0.35, 900, 120, seed=3)
    save_sfx(os.path.join(d, "sfx_impact.wav"), b)
    # servo: mechanical (only on robot shots / clearly illustrative)
    b = array.array("f", [0.0]) * int(0.55 * SR)
    for k in range(6):
        add_tone(b, k * 0.08, 0.09, 320 + k * 45, 0.16, 0.005, 0.07, "tri")
    add_noise_sweep(b, 0.0, 0.55, 0.18, 1200, 700, seed=19)
    save_sfx(os.path.join(d, "sfx_servo.wav"), b)


def save_sfx(path, buf):
    peak = max(abs(x) for x in buf) or 1.0
    scale = 0.78 / peak
    pcm = array.array("h", (int(max(-1, min(1, x * scale)) * 32767) for x in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("SFX:", os.path.basename(path), os.path.getsize(path), "bytes")


if __name__ == "__main__":
    build_bgm()
    make_sfx()

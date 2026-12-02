"""ساخت موسیقی‌ی زمینه‌ی ملایم (بدون وابستگی خارجی) با دستگاه‌های ایرانی‌وار.

برای هر «حال‌وهوا» یک فایل WAV تکرارشونده ساخته می‌شود که زیر صدای آواز پخش می‌شود.
"""
import math
import os
import random
import threading
import wave
from array import array
from pathlib import Path

from django.conf import settings

SR = 22050
_lock = threading.Lock()

# مقیاس‌ها بر حسب نیم‌پرده از تونیک (شور، حجاز، پنتاتونیک ماژور)
SHUR = [0, 1, 3, 5, 7, 8, 10]
HIJAZ = [0, 1, 4, 5, 7, 8, 10]
PENTA = [0, 2, 4, 7, 9]

STYLES = {
    # base = نیم‌پرده نسبت به A4 برای تونیک
    "calm":       dict(bpm=66,  beats=64, scale=SHUR,  base=-7,  durs=[1, 1, 2, 2, 3], rest=0.10, decay=1.6, amp=0.30, drone=True,  drum=False, seed=11),
    "joyful":     dict(bpm=116, beats=64, scale=PENTA, base=-2,  durs=[0.5, 0.5, 1, 1, 1.5], rest=0.05, decay=4.5, amp=0.30, drone=False, drum=False, seed=23),
    "epic":       dict(bpm=76,  beats=64, scale=SHUR,  base=-19, durs=[1, 2, 2, 3, 4], rest=0.05, decay=1.2, amp=0.34, drone=True,  drum=True,  seed=37),
    "mysterious": dict(bpm=56,  beats=64, scale=HIJAZ, base=-12, durs=[2, 2, 3, 4], rest=0.30, decay=0.9, amp=0.26, drone=True,  drum=False, seed=41),
}


def music_dir() -> Path:
    return Path(settings.MEDIA_ROOT) / "music"


def music_path(style: str) -> Path:
    return music_dir() / f"{style}.wav"


def _add_note(buf, total, start, length, freq, amp, decay, attack=0.012):
    n = int(length * SR)
    w = 2 * math.pi * freq / SR
    att = max(1, int(attack * SR))
    sin = math.sin
    exp = math.exp
    for i in range(n):
        env = (i / att if i < att else 1.0) * exp(-decay * i / SR)
        if i > att and env < 0.0008:
            break
        p = w * i
        v = sin(p) + 0.38 * sin(2 * p) + 0.14 * sin(3 * p)
        buf[(start + i) % total] += amp * env * v


def _add_pad(buf, total, start, length, freq, amp):
    """نت کشیده‌ی نرم (درون) با پوشش سینوسی بدون کلیک."""
    n = int(length * SR)
    w = 2 * math.pi * freq / SR
    sin = math.sin
    pi_n = math.pi / n
    for i in range(n):
        env = sin(pi_n * i) ** 1.5
        buf[(start + i) % total] += amp * env * (sin(w * i) + 0.25 * sin(2 * w * i))


def _add_drum(buf, total, start, amp):
    n = int(0.45 * SR)
    sin = math.sin
    exp = math.exp
    phase = 0.0
    for i in range(n):
        t = i / SR
        f = 48 + 60 * exp(-t * 14)
        phase += 2 * math.pi * f / SR
        buf[(start + i) % total] += amp * exp(-t * 7) * sin(phase)


def render(style: str) -> array:
    cfg = STYLES[style]
    spb = 60.0 / cfg["bpm"]
    total = int(cfg["beats"] * spb * SR)
    buf = [0.0] * total
    rnd = random.Random(cfg["seed"])
    scale = cfg["scale"]
    hz = lambda semis: 440.0 * 2 ** (semis / 12.0)  # noqa: E731

    # ملودی
    idx = len(scale)  # از اکتاو بالاتر شروع کنیم
    beat = 0.0
    last_beat = cfg["beats"] - 2
    while beat < last_beat:
        dur = rnd.choice(cfg["durs"])
        idx = min(max(idx + rnd.choice([-2, -1, -1, 0, 1, 1, 2]), 0), len(scale) * 2 - 1)
        semis = cfg["base"] + scale[idx % len(scale)] + 12 * (idx // len(scale))
        if rnd.random() >= cfg["rest"]:
            _add_note(buf, total, int(beat * spb * SR), min(dur * spb * 1.8, 3.0), hz(semis), cfg["amp"], cfg["decay"])
        beat += dur

    # درون (دورن) روی تونیک و پنجم
    if cfg["drone"]:
        bar = 4
        for b in range(0, cfg["beats"], bar):
            start = int(b * spb * SR)
            _add_pad(buf, total, start, bar * spb * 1.06, hz(cfg["base"] - 12), 0.11)
            _add_pad(buf, total, start, bar * spb * 1.06, hz(cfg["base"] - 12 + 7), 0.07)

    # ضرب طبل برای حالت حماسی
    if cfg["drum"]:
        for b in range(0, cfg["beats"], 2):
            _add_drum(buf, total, int(b * spb * SR), 0.55 if b % 4 == 0 else 0.32)

    peak = max(max(buf), -min(buf)) or 1.0
    scale_factor = 0.82 * 32767 / peak
    return array("h", (int(v * scale_factor) for v in buf))


def ensure(style: str) -> Path:
    """فایل موسیقی را (اگر نبود) می‌سازد و مسیرش را برمی‌گرداند."""
    if style not in STYLES:
        style = "calm"
    path = music_path(style)
    if path.exists() and path.stat().st_size > 10_000:
        return path
    with _lock:
        if path.exists() and path.stat().st_size > 10_000:
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        samples = render(style)
        with wave.open(str(tmp), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(samples.tobytes())
        os.replace(tmp, path)
    return path

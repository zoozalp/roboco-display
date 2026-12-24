"""Redraw the README's GIFs of each view in docs/screenshots, with made-up stats.

Doesn't need the display. Run it after changing screens.py:
.venv/bin/python docs/make_gifs.py
"""
import datetime
import math
import os
import random
import sys

from PIL import Image

DOCS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(DOCS))
import screens

FOLDER = os.path.join(DOCS, "screenshots")
FPS = 10
SCALE = 3
PALETTE = [4, 6, 10, 207, 232, 255]  # unlit, lit


def wave(t, period, low, high, shift=0.0):
    return low + (high - low) * (0.5 + 0.5 * math.sin(2 * math.pi * (t / period + shift)))


def usage(t):
    """CPU and GPU use, repeating every 15 seconds."""
    return (wave(t, 15, 25, 60) + wave(t, 5, 0, 14, 0.3), wave(t, 15, 35, 80, 0.4) + wave(t, 7.5, 0, 12))


def stats_at(t, **changes):
    cpu, gpu = usage(t)
    return {"ip": "WiFi 192.168.1.42", "wifi": "192.168.1.42", "ethernet": "192.168.1.43",
            "internet": "203.0.113.7", "disk": 38.0, "disk_free": 291.0,
            "cpu": cpu, "gpu": gpu, "ram": wave(t, 15, 44, 48),
            "cpu_temp": wave(t, 15, 56, 59), "gpu_temp": wave(t, 15, 57, 61, 0.3),
            "fan": wave(t, 15, 1900, 2400), "fan_duty": wave(t, 15, 48, 60),
            "power": wave(t, 15, 11, 16, 0.2), **changes}


def workload(second):
    """Less regular CPU and GPU use, for the graphs."""
    jitter = random.Random(second)
    busy = second % 47 in range(12, 30)
    return ((55 if busy else 18) + wave(second, 11, 0, 18) + jitter.uniform(-6, 6),
            (72 if second % 61 in range(20, 45) else 12) + wave(second, 17, 0, 14) + jitter.uniform(-4, 4))


def cards(t, fan):
    return screens.cards(stats_at(t, gpu_temp=72.0), None, t, fan, 0, seconds=27)


def gauges(t, fan):
    return screens.gauges(stats_at(t), None, t, fan, 0)


def graphs(t, fan):
    now = int(t) + 100
    samples = [workload(s) for s in range(now - screens.HISTORY_LENGTH + 1, now + 1)]
    history = {"cpu": [s[0] for s in samples], "gpu": [s[1] for s in samples]}
    return screens.graphs(stats_at(t, cpu=samples[-1][0], gpu=samples[-1][1]), history, t, fan, 0)


def clock(t, fan):  # 12-hour, then 24-hour time
    now = datetime.datetime(2026, 12, 24, 22, 38)
    return screens.clock(None, None, t, fan, 0, hours_24=t >= 3, now=now)


def face(t, fan):  # normal, then busy, then idle
    if t < 7.5:
        changes = {"cpu": wave(t, 7.5, 30, 45), "gpu": wave(t, 7.5, 40, 55)}
    elif t < 11.25:
        changes = {"cpu": 96.0, "gpu": 91.0, "power": 23.0, "ram": 71.0}
    else:
        changes = {"cpu": 4.0, "gpu": 0.0}
    return screens.face(stats_at(t, **changes), None, t, fan, 0)


SECONDS = {cards: 27, gauges: 15, graphs: 15, clock: 6, face: 15}


def main():
    os.makedirs(FOLDER, exist_ok=True)
    for view, seconds in SECONDS.items():
        frames, fan = [], 0
        for i in range(seconds * FPS):
            fan += 2200 / 500 / FPS
            small = view(i / FPS, fan).convert("L").point(lambda v: 1 if v else 0)
            frame = small.resize((screens.WIDTH * SCALE, screens.HEIGHT * SCALE), Image.Resampling.NEAREST)
            frame = Image.frombytes("P", frame.size, frame.tobytes())
            frame.putpalette(PALETTE)
            frames.append(frame)
        path = os.path.join(FOLDER, f"{view.__name__}.gif")
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
        print(f"{path}: {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main()

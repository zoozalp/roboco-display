"""Write the still visuals (cover, feature cards, closing card) as scene pages in visuals/.

Render each with render.mjs --at 3: data-skip picks the clip moment shown (3 s + skip)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="../assets/stage.css"><link rel="stylesheet" href="../assets/brand.css">
<style>.lede{{font-size:1.6em}}</style></head><body>
<div class="glow" style="left:{gx};top:{gy};opacity:.16;animation:none"></div><div class="grid-bg"></div>
"""
FOOT = """<script src="../assets/stage.js"></script><script src="../assets/oled.js"></script></body></html>"""

def oled(view, moment, width):
    return f'<div class="oled" style="--w:{width}px"><div class="px" data-view="{view}" data-on="0" data-skip="{moment - 3}"></div></div>'

CARDS = [
    ("cards", 1.0, "Icon cards", 'One big stat <span class="hl">at a time.</span>', "CPU, GPU, RAM, disk, fan, power and IP addresses."),
    ("gauges", 2.0, "Gauges", 'Everything <span class="hl">at a glance.</span>', "CPU, GPU and RAM dials, with temperature, fan and power."),
    ("graphs", 10.0, "Live graphs", 'The last minute, <span class="hl">live.</span>', "CPU and GPU use over time, with temperatures, RAM, fan and power."),
    ("clock", 1.0, "Clock", 'A clock <span class="hl">between the stats.</span>', "Time, weekday and date, in 12&#8209;hour or 24&#8209;hour time."),
    ("hot", 1.0, "Robot face", 'It sweats when <span class="hl2">it runs hot.</span>', "Eyes that doze off when idle and get angry under load. At 80°C it takes over the screen."),
]

def write(name, body, gx="55vw", gy="-10vh"):
    with open(os.path.join(HERE, "visuals", name), "w") as f:
        f.write(HEAD.format(gx=gx, gy=gy) + body + FOOT)

os.makedirs(os.path.join(HERE, "visuals"), exist_ok=True)
write("00-cover.html", f"""<div class="stage" style="gap:5vw">
  <div class="text">
    <span class="eyebrow">Jetson Orin Nano · Roboco case</span>
    <h1 class="title xl">roboco<span class="hl">-display</span></h1>
    <div class="bar"></div>
    <p class="lede">Live, animated system stats on a tiny 128 × 64 OLED.</p>
  </div>
  {oled("face", 9.0, 880)}
</div>
""")
for i, (view, moment, eyebrow, title, lede) in enumerate(CARDS, 1):
    write(f"{i:02d}-{view}.html", f"""<div class="stage" style="gap:5vw">
  <div class="text">
    <span class="eyebrow">{i:02d} / {len(CARDS):02d} · {eyebrow}</span>
    <h1 class="title">{title}</h1>
    <p class="lede">{lede}</p>
  </div>
  {oled(view, moment, 900)}
</div>
""", gx="-15vw" if i % 2 else "60vw", gy="30vh" if i % 2 else "-20vh")
write("06-end.html", f"""<div class="stage" style="flex-direction:column;gap:3.6vh;text-align:center">
  {oled("face", 2.0, 560)}
  <h1 class="title xl">roboco<span class="hl">-display</span></h1>
  <p class="lede" style="max-width:none">Settings apply live, no restart. Runs at boot as a service.</p>
  <div><span class="cta mono" style="font-weight:500">github.com/zoozalp/roboco-display</span></div>
</div>
""", gx="30vw", gy="10vh")

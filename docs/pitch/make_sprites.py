"""Draw each view as a sprite sheet for the pitch video, with the made-up stats of docs/make_gifs.py.

Frames are the display's own 128x64 pixels at 10 fps, 10 per row; the scenes scale them up.
Needs Pillow and the DejaVu fonts. On a Mac, matplotlib ships those fonts:
python docs/pitch/make_sprites.py
"""
import json
import os
import sys

from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# screens.py loads its fonts from the Jetson's font folder; find them elsewhere if that's missing.
if not os.path.isdir("/usr/share/fonts/truetype/dejavu"):
    import matplotlib
    fonts = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    truetype = ImageFont.truetype
    ImageFont.truetype = lambda path, *a, **k: truetype(os.path.join(fonts, os.path.basename(str(path))), *a, **k)

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "docs"))
import make_gifs  # noqa: E402
import screens  # noqa: E402

COLUMNS = 10
FPS = make_gifs.FPS
LIT = (207, 232, 255)
UNLIT = (4, 6, 10)


def hot(t, fan):
    """The sweating face that takes over at 80°C."""
    return screens.face(make_gifs.stats_at(t, cpu=88.0, gpu=93.0, cpu_temp=82.0, gpu_temp=84.0, power=24.0),
                        None, t, fan, 0, hot=True)


VIEWS = {**{view.__name__: (view, seconds) for view, seconds in make_gifs.SECONDS.items()}, "hot": (hot, 10)}


def main():
    folder = os.path.join(HERE, "shots")
    os.makedirs(folder, exist_ok=True)
    info = {}
    for name, (view, seconds) in VIEWS.items():
        count, fan = seconds * FPS, 0
        rows = -(-count // COLUMNS)
        sheet = Image.new("RGB", (screens.WIDTH * COLUMNS, screens.HEIGHT * rows), UNLIT)
        for i in range(count):
            fan += 2200 / 500 / FPS
            mask = view(i / FPS, fan).convert("L").point(lambda v: 255 if v else 0)
            frame = Image.new("RGB", mask.size, UNLIT)
            frame.paste(LIT, mask=mask)
            sheet.paste(frame, ((i % COLUMNS) * screens.WIDTH, (i // COLUMNS) * screens.HEIGHT))
        sheet.save(os.path.join(folder, f"{name}.png"))
        info[name] = {"frames": count, "rows": rows}
        print(name, count, "frames")
    with open(os.path.join(folder, "sprites.json"), "w") as f:
        json.dump({"columns": COLUMNS, "fps": FPS, "views": info}, f, indent=1)


if __name__ == "__main__":
    main()

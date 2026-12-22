"""The animated screens: each draws one 128x64 1-bit frame from the stats.

Stats are a dict; a value is None when its sensor can't be read.
"""
import math

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 128, 64
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
BUSY_PERCENT = 75  # the face gets angry above this CPU or GPU use
IDLE_PERCENT = 15  # and dozes off when both are below this
MAX_WATTS = 25     # full power bar


def load_font(name, size):
    try:
        return ImageFont.truetype(f"{FONT_DIR}{name}.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


SMALL = load_font("DejaVuSans", 8)
LABEL = load_font("DejaVuSans", 9)
TEXT = load_font("DejaVuSans", 10)
BOLD = load_font("DejaVuSans-Bold", 12)
BOLD_SMALL = load_font("DejaVuSans-Bold", 10)
HUGE = load_font("DejaVuSans-Bold", 26)


# --- helpers ---
def blank():
    image = Image.new("1", (WIDTH, HEIGHT))
    return image, ImageDraw.Draw(image)


def fmt(value, unit="", digits=0):
    return "N/A" if value is None else f"{value:.{digits}f}{unit}"


def fraction(value, full=100):
    return 0 if value is None else max(0, min(value / full, 1))


def fit(text, *fonts):
    """The first font in which text fits the screen width."""
    return next((f for f in fonts if f.getlength(text) <= WIDTH), fonts[-1])


def center(draw, x, y, text, font, fill=1):
    draw.text((x - font.getlength(text) / 2, y), text, font=font, fill=fill)


def right(draw, x, y, text, font):
    draw.text((x - font.getlength(text), y), text, font=font, fill=1)


def draw_fan(draw, cx, cy, r, angle):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=1)
    for blade in range(3):
        a = angle + blade * 2 * math.pi / 3
        tips = [(cx + (r - 2) * math.cos(a + o), cy + (r - 2) * math.sin(a + o))
                for o in (0, 0.35, 0.7)]
        draw.polygon([(cx, cy), *tips], fill=1)
    draw.ellipse((cx - 1, cy - 1, cx + 1, cy + 1), fill=0)


def draw_thermometer(draw, x, y, height, level):
    draw.rounded_rectangle((x + 2, y, x + 6, y + height - 5), 2, outline=1)
    draw.ellipse((x, y + height - 8, x + 8, y + height), fill=1)
    top = y + height - 6 - int((height - 10) * level)
    draw.line((x + 4, top, x + 4, y + height - 5), fill=1)


# --- A: gauges ---
GAUGE_START, GAUGE_SWEEP = 135, 270  # degrees, clockwise from the right


def gauge_bar():
    """The full bar's pixels, 3 thick: (degrees along the gauge, x, y) from its center."""
    pixels = []
    for y in range(-19, 20):
        for x in range(-19, 20):
            along = (math.degrees(math.atan2(y, x)) - GAUGE_START) % 360
            if 16 <= math.hypot(x, y) <= 18.5 and along <= GAUGE_SWEEP:
                pixels.append((along, x, y))
    return pixels


GAUGE_BAR = gauge_bar()


def gauges(stats, history, t, fan_angle, turn):
    image, draw = blank()
    for i, name in enumerate(("cpu", "gpu", "ram")):
        cx, cy = 21 + i * 43, 20
        level = fraction(stats[name])
        for tick in range(28):
            if level > 0 and tick / 27 <= level:
                continue  # covered by the bar
            a = math.radians(GAUGE_START + GAUGE_SWEEP * tick / 27)
            draw.line((cx + 17 * math.cos(a), cy + 17 * math.sin(a),
                       cx + 18 * math.cos(a), cy + 18 * math.sin(a)), fill=1)
        if level > 0:
            draw.point([(cx + x, cy + y) for along, x, y in GAUGE_BAR
                        if along <= GAUGE_SWEEP * level], fill=1)
        text = fmt(stats[name])
        center(draw, cx, cy - 7, text, BOLD if text != "N/A" else LABEL)
        center(draw, cx, cy + 11, name.upper(), SMALL)
    draw.line((0, 45, 127, 45), fill=1)
    if t % 7.5 >= 5:
        center(draw, 64, 50, stats["ip"], fit(stats["ip"], TEXT, LABEL, SMALL))
        return image
    draw_thermometer(draw, 1, 48, 15, fraction(stats["cpu_temp"]))
    draw.text((13, 50), fmt(stats["cpu_temp"], "°"), font=TEXT, fill=1)
    draw_fan(draw, 51, 55, 7, fan_angle)
    fan = stats["fan"]
    draw.text((62, 50), "N/A" if fan is None else f"{fan / 1000:.1f}k", font=TEXT, fill=1)
    draw.polygon([(99, 50), (94, 56), (97, 56), (95, 61), (101, 54), (98, 54)], fill=1)
    draw.text((104, 50), fmt(stats["power"], "W"), font=TEXT, fill=1)
    return image


# --- B: robot face ---
def face(stats, history, t, fan_angle, turn, hot=False):
    image, draw = blank()
    load = max(stats["cpu"] or 0, stats["gpu"] or 0)
    angry = hot or load > BUSY_PERCENT
    idle = not angry and load < IDLE_PERCENT
    look = int(7 * math.sin(t * 1.05))
    bob = int(1.5 * math.sin(t * 3.1))
    blink = t % 4
    height = 10 if idle else 28
    if blink < 0.3:
        height = 2 if 0.1 <= blink < 0.2 else 8
    for side, cx in ((-1, 40), (1, 88)):
        x, y = cx + look, 22 + bob
        draw.rounded_rectangle((x - 14, y - height // 2, x + 14, y + height // 2),
                               min(8, height // 2), fill=1)
        if angry and height == 28:  # cut the inner corner off: a frown
            draw.polygon([(x - 15, y - 16), (x + 15, y - 16), (x - side * 15, y - 3)], fill=0)
    if angry:
        for i in range(2):  # sweat drops
            x, y = 122 - i * 113, 4 + (t * 20 + i * 17) % 30
            draw.ellipse((x - 2, y + 2, x + 2, y + 6), fill=1)
            draw.line((x, y, x, y + 3), fill=1)
    if idle:
        for i in range(3):
            rise = int(t * 10 + i * 10) % 30
            draw.text((104 + rise // 3, 26 - rise), "z", font=LABEL, fill=1)
    lines = (
        f"CPU {fmt(stats['cpu'], '%')}  {fmt(stats['cpu_temp'], '°C')}",
        f"GPU {fmt(stats['gpu'], '%')}  {fmt(stats['gpu_temp'], '°C')}",
        f"RAM {fmt(stats['ram'], '%')}  {fmt(stats['power'], 'W')}",
        stats["ip"],
    )
    line = lines[int(t / 3.75) % len(lines)]
    center(draw, 64, 51, line, fit(line, TEXT, LABEL, SMALL))
    return image


# --- C: live graphs ---
GRAPH_LEFT, GRAPH_RIGHT, GRAPH_HEIGHT = 40, 102, 22
HISTORY_LENGTH = GRAPH_RIGHT - GRAPH_LEFT + 1  # one sample per pixel


def graphs(stats, history, t, fan_angle, turn):
    image, draw = blank()
    for row, name in enumerate(("cpu", "gpu")):
        y = row * 27
        base = y + 23
        draw.text((0, y), name.upper(), font=LABEL, fill=1)
        value = fmt(stats[name], "%")
        draw.text((0, y + 9), value, font=BOLD_SMALL if len(value) > 3 else BOLD, fill=1)
        right(draw, 127, y + 7, fmt(stats[f"{name}_temp"], "°"), TEXT)
        for x in range(GRAPH_LEFT, GRAPH_RIGHT + 1, 4):  # 50% line
            draw.point((x, base - GRAPH_HEIGHT // 2), fill=1)
        samples = list(history[name])
        previous = None
        for x, sample in enumerate(samples, GRAPH_RIGHT + 1 - len(samples)):
            if sample is None:
                previous = None
                continue
            top = base - round(fraction(sample) * GRAPH_HEIGHT)
            for dot in range(top + (x + top) % 2, base, 2):
                draw.point((x, dot), fill=1)
            draw.line((x if previous is None else x - 1,
                       top if previous is None else previous, x, top), fill=1)
            previous = top
        draw.line((GRAPH_LEFT, base, GRAPH_RIGHT, base), fill=1)
    draw.text((0, 53), f"RAM {fmt(stats['ram'], '%')}", font=LABEL, fill=1)
    center(draw, 76, 53, fmt(stats["fan"], "rpm"), LABEL)
    right(draw, 127, 53, fmt(stats["power"], "W"), LABEL)
    return image


# --- D: big icon cards ---
def card(name, stats, t, fan_angle):
    image, draw = blank()
    if name == "ip":
        for i in range(int(t / 0.4) % 4):
            r = 8 + i * 8
            draw.arc((64 - r, 34 - r, 64 + r, 34 + r), 225, 315, fill=1, width=3)
        draw.ellipse((61, 30, 67, 36), fill=1)
        center(draw, 64, 44, stats["ip"], fit(stats["ip"], BOLD, BOLD_SMALL, LABEL, SMALL))
        return image
    if name == "cpu":
        draw.rounded_rectangle((8, 12, 38, 42), 3, outline=1, width=2)
        draw.rectangle((15, 19, 31, 35), fill=1)
        for i in range(13, 36, 5):
            draw.line((i, 8, i, 11), fill=1)
            draw.line((i, 43, i, 46), fill=1)
            draw.line((4, i + 4, 7, i + 4), fill=1)
            draw.line((39, i + 4, 42, i + 4), fill=1)
        big, small = fmt(stats["cpu"], "%"), f"CPU  {fmt(stats['cpu_temp'], '°C')}"
        level = fraction(stats["cpu"])
    elif name == "fan":
        draw_fan(draw, 24, 27, 19, fan_angle)
        big, small, level = fmt(stats["fan"]), "FAN RPM", fraction(stats["fan_duty"])
    elif name == "gpu":
        for x in (14, 15):
            draw_thermometer(draw, x, 6, 42, fraction(stats["gpu_temp"]))
        for y in range(10, 34, 5):
            draw.line((26, y, 30, y), fill=1)
        big, small = fmt(stats["gpu_temp"], "°"), f"GPU  {fmt(stats['gpu'], '%')} load"
        level = fraction(stats["gpu_temp"])
    elif name == "ram":
        draw.rectangle((3, 14, 45, 36), outline=1)
        for x in range(7, 40, 9):
            draw.rectangle((x, 18, x + 6, 29), fill=1)
        for x in range(5, 45, 4):
            draw.line((x, 36, x, 41), fill=1)
        big, small, level = fmt(stats["ram"], "%"), "RAM", fraction(stats["ram"])
    else:
        if t % 1 < 0.8:
            draw.polygon([(30, 5), (9, 29), (22, 29), (16, 48), (39, 21), (26, 21)], fill=1)
        big, small, level = fmt(stats["power"], "W"), "POWER", fraction(stats["power"], MAX_WATTS)
    font = HUGE
    while font.getlength(big) > WIDTH - 50 and font.size > 12:
        font = load_font("DejaVuSans-Bold", font.size - 2)
    draw.text((50, 4 + (26 - font.size) // 2), big, font=font, fill=1)
    draw.text((51, 34), small, font=LABEL, fill=1)
    draw.rounded_rectangle((0, 53, 127, 62), 4, outline=1)
    if level > 0:
        draw.rounded_rectangle((2, 55, 2 + max(5, int(123 * level)), 60), 2, fill=1)
    return image


CARD_TURNS = (("cpu", "fan", "gpu"), ("ram", "power", "ip"))
SLIDE_SECONDS = 0.6
MIN_CARD_SECONDS = 3  # with less time per card, show half of them each turn


def cards(stats, history, t, fan_angle, turn, seconds=60):
    names = CARD_TURNS[0] + CARD_TURNS[1]
    if seconds / len(names) < MIN_CARD_SECONDS:
        names = CARD_TURNS[turn % len(CARD_TURNS)]
    each = seconds / len(names)
    i = min(int(t / each), len(names) - 1)
    image = card(names[i], stats, t, fan_angle)
    left = (i + 1) * each - t
    if i == len(names) - 1 or left >= SLIDE_SECONDS:
        return image
    offset = int(WIDTH * (1 - left / SLIDE_SECONDS) ** 1.5)
    sliding = Image.new("1", (WIDTH, HEIGHT))
    sliding.paste(image, (-offset, 0))
    sliding.paste(card(names[i + 1], stats, t, fan_angle), (WIDTH - offset, 0))
    return sliding


VIEWS = {"gauges": gauges, "face": face, "graphs": graphs, "cards": cards}

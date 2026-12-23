"""The animated screens: each draws one 128x64 1-bit frame from the stats.

Stats are a dict; a value is None when its sensor can't be read.
"""
import datetime
import math
import random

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
MONTH = load_font("DejaVuSans-Bold", 11)
BOLD_SMALL = load_font("DejaVuSans-Bold", 10)
HUGE = load_font("DejaVuSans-Bold", 26)
ADDRESS_FONTS = [load_font("DejaVuSans-Bold", size) for size in range(17, 8, -1)]


# --- helpers ---
def blank():
    image = Image.new("1", (WIDTH, HEIGHT))
    return image, ImageDraw.Draw(image)


def fmt(value, unit="", digits=0):
    return "N/A" if value is None else f"{value:.{digits}f}{unit}"


def fraction(value, full=100):
    return 0 if value is None else max(0, min(value / full, 1))


def fit(text, *fonts, width=WIDTH):
    """The first font in which text fits the width."""
    return next((f for f in fonts if f.getlength(text) <= width), fonts[-1])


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
        for i in range(4):  # sweat drops, two on each side, falling off the bottom
            count, fallen = divmod(t * 20 + i % 2 * 17 + i // 2 * 32, 64)
            spot = random.Random(count * 4 + i)  # each drop starts somewhere slightly different
            x = 13 + i % 2 * 102 + spot.randint(-3, 3) + look
            y = 2 + spot.randint(0, 8) + fallen + bob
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
    font = fit(line, TEXT, LABEL, SMALL)
    half = font.getlength(line) / 2 + 1
    draw.rectangle((64 - half, 51, 64 + half, 63), fill=0)  # drops pass behind the text
    center(draw, 64, 51, line, font)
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
def draw_chip(draw, letter):
    draw.rounded_rectangle((8, 12, 38, 42), 3, outline=1, width=2)
    draw.rectangle((14, 18, 32, 36), fill=1)
    for i in range(13, 36, 5):
        draw.line((i, 8, i, 11), fill=1)
        draw.line((i, 43, i, 46), fill=1)
        draw.line((4, i + 4, 7, i + 4), fill=1)
        draw.line((39, i + 4, 42, i + 4), fill=1)
    center(draw, 23.5, 20, letter, BOLD, 0)


def draw_big_thermometer(draw, level):
    for x in (17, 18):
        draw_thermometer(draw, x, 6, 42, level)
    for y in range(10, 34, 5):
        draw.line((30, y, 34, y), fill=1)


def draw_drum(draw):
    draw.rectangle((8, 12, 38, 40), fill=1)
    draw.ellipse((8, 35, 38, 46), fill=1)
    draw.ellipse((8, 6, 38, 17), fill=1)
    for y in (17, 26):
        draw.arc((8, y - 5, 38, y + 6), 0, 180, fill=0, width=2)
    draw.ellipse((11, 8, 35, 15), fill=0)


def draw_wifi(draw, t):
    for i in range(int(t / 0.4) % 4):
        r = 8 + i * 8
        draw.arc((64 - r, 32 - r, 64 + r, 32 + r), 225, 315, fill=1, width=3)
    draw.ellipse((61, 28, 67, 34), fill=1)


def draw_socket(draw):
    draw.rectangle((49, 9, 79, 32), outline=1, width=2)
    draw.rectangle((59, 27, 69, 32), fill=1)
    for x in range(55, 74, 3):
        draw.line((x, 13, x, 19), fill=1)


def draw_globe(draw):
    draw.ellipse((47, 3, 81, 37), outline=1, width=2)
    draw.ellipse((56, 3, 72, 37), outline=1)
    draw.line((64, 3, 64, 37), fill=1)
    draw.line((47, 20, 81, 20), fill=1)
    for y in (13, 27):
        draw.line((50, y, 78, y), fill=1)


def network_card(name, stats, t):
    image, draw = blank()
    text = stats[name]
    if name == "wifi":
        draw_wifi(draw, t)
    elif name == "ethernet":
        draw_socket(draw)
    else:
        draw_globe(draw)
        text = text or "No internet"
    # Words look too heavy at the size of a short address
    font = fit(text, *ADDRESS_FONTS[0 if text[0].isdigit() else 3:], width=WIDTH - 2)
    _, top, _, bottom = font.getbbox(text)
    center(draw, 64, 54 - (top + bottom) / 2, text, font)
    return image


def card(name, stats, t, fan_angle, warm=70):
    if name in ("wifi", "ethernet", "internet"):
        return network_card(name, stats, t)
    image, draw = blank()
    if name in ("cpu", "gpu"):
        temp = stats[f"{name}_temp"]
        if temp is not None and temp >= warm and t % 2 >= 1:
            draw_big_thermometer(draw, fraction(temp))  # takes turns with the chip
        else:
            draw_chip(draw, name[0].upper())
        big, small = fmt(stats[name], "%"), f"{name.upper()}  {fmt(temp, '°C')}"
        level = fraction(stats[name])
    elif name == "fan":
        draw_fan(draw, 24, 27, 19, fan_angle)
        big, small, level = fmt(stats["fan"]), "FAN RPM", fraction(stats["fan_duty"])
    elif name == "ram":
        draw.rectangle((3, 14, 45, 36), outline=1)
        for x in range(7, 40, 9):
            draw.rectangle((x, 18, x + 6, 29), fill=1)
        for x in range(5, 45, 4):
            draw.line((x, 36, x, 41), fill=1)
        big, small, level = fmt(stats["ram"], "%"), "RAM", fraction(stats["ram"])
    elif name == "disk":
        draw_drum(draw)
        free = stats["disk_free"]
        size = fmt(free, "G") if free is None or free < 1000 else f"{free / 1000:.1f}T"
        big, small, level = fmt(stats["disk"], "%"), f"DISK  {size} free", fraction(stats["disk"])
    else:
        if t % 1 < 0.8:
            draw.polygon([(30, 5), (9, 29), (22, 29), (16, 48), (39, 21), (26, 21)], fill=1)
        big, small, level = fmt(stats["power"], "W"), "POWER", fraction(stats["power"], MAX_WATTS)
    font = HUGE
    while font.getlength(big) > WIDTH - 50 and font.size > 12:
        font = load_font("DejaVuSans-Bold", font.size - 2)
    draw.text((50, 4 + (26 - font.size) // 2), big, font=font, fill=1)
    draw.text((51, 34), small, font=fit(small, LABEL, SMALL, width=WIDTH - 51), fill=1)
    draw.rounded_rectangle((0, 53, 127, 62), 4, outline=1)
    if level > 0:
        draw.rounded_rectangle((2, 55, 2 + max(5, int(123 * level)), 60), 2, fill=1)
    return image


CARDS = ("cpu", "gpu", "ram", "disk", "fan", "power", "wifi", "ethernet", "internet")
SLIDE_SECONDS = 0.6
MIN_CARD_SECONDS = 3  # with less time per card, split them over several turns


def cards_for(stats, turn, seconds):
    """The cards to show this turn, leaving out networks that aren't connected."""
    names = [n for n in CARDS if n not in ("wifi", "ethernet") or stats[n]]
    turns = math.ceil(len(names) / max(1, int(seconds / MIN_CARD_SECONDS)))
    i = turn % turns
    return names[len(names) * i // turns:len(names) * (i + 1) // turns]


def cards(stats, history, t, fan_angle, turn, seconds=60, warm=70):
    names = cards_for(stats, turn, seconds)
    each = seconds / len(names)
    i = min(int(t / each), len(names) - 1)
    image = card(names[i], stats, t, fan_angle, warm)
    left = (i + 1) * each - t
    if i == len(names) - 1 or left >= SLIDE_SECONDS:
        return image
    offset = int(WIDTH * (1 - left / SLIDE_SECONDS) ** 1.5)
    sliding = Image.new("1", (WIDTH, HEIGHT))
    sliding.paste(image, (-offset, 0))
    sliding.paste(card(names[i + 1], stats, t, fan_angle, warm), (WIDTH - offset, 0))
    return sliding


# --- E: clock ---
CLOCK_LEFT, CLOCK_WIDTH = 48, 79  # the space beside the calendar page
TIME_FONTS = [load_font("DejaVuSans-Bold", size) for size in range(26, 11, -1)]
DAY_FONTS = [load_font("DejaVuSans", size) for size in (13, 12, 11)]


def clock(stats, history, t, fan_angle, turn, hours_24=False, now=None):
    now = now or datetime.datetime.now()
    image, draw = blank()
    draw.rounded_rectangle((2, 6, 44, 60), 4, outline=1, width=2)
    draw.rectangle((3, 7, 43, 21), fill=1)
    for x in (13, 33):
        draw.rectangle((x - 1, 2, x + 1, 9), fill=1)
    draw.text((23, 19), f"{now:%b}".upper(), font=MONTH, fill=0, anchor="ms")
    draw.text((23.5, 49), str(now.day), font=HUGE, fill=1, anchor="ms")

    time, half = f"{now:%H:%M}", ""
    if not hours_24:
        time, half = f"{now.hour % 12 or 12}:{now:%M}", f"{now:%p}"
    half_width = BOLD_SMALL.getlength(half) + 2 if half else 0
    font = fit(time, *TIME_FONTS, width=CLOCK_WIDTH - half_width)
    x = CLOCK_LEFT + (CLOCK_WIDTH - font.getlength(time) - half_width) / 2
    draw.text((x, 31), time, font=font, fill=1, anchor="ls")
    draw.text((x + font.getlength(time) + 2, 31), half, font=BOLD_SMALL, fill=1, anchor="ls")
    day = f"{now:%A}"
    draw.text((CLOCK_LEFT + CLOCK_WIDTH / 2, 52), day, font=fit(day, *DAY_FONTS, width=CLOCK_WIDTH),
              fill=1, anchor="ms")
    return image


# In the order they're shown
VIEWS = {"cards": cards, "gauges": gauges, "graphs": graphs, "clock": clock, "face": face}

"""Show Jetson Orin Nano system stats on a 128x64 SSD1306 OLED (pins 3/5)."""
import glob
import signal
import socket
import sys
import time

import psutil
from PIL import Image, ImageDraw, ImageFont

# --- settings ---
OLED_ADDR = 0x3C
WIDTH, HEIGHT = 128, 64
LINE_HEIGHT = 16
REFRESH_SECONDS = 1
PAGE_SECONDS = 5
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_SIZES = (12, 11, 10, 9)  # largest size that fits the line is used
VIRTUAL_IFACES = ("docker", "br-", "veth", "virbr")


# --- sensor lookup: by name, since zone/hwmon numbers can change on reboot ---
def read(path):
    with open(path) as f:
        return f.read().strip()


def find_by_name(pattern, name):
    """Directory of the first file matching pattern whose content is name."""
    for path in sorted(glob.glob(pattern)):
        try:
            if read(path) == name:
                return path.rsplit("/", 1)[0]
        except OSError:
            continue
    return None


def thermal_zone(name):
    return find_by_name("/sys/class/thermal/thermal_zone*/type", name)


def hwmon(name):
    return find_by_name("/sys/class/hwmon/hwmon*/name", name)


CPU_ZONE = thermal_zone("cpu-thermal")
GPU_ZONE = thermal_zone("gpu-thermal")
FAN_DIR = hwmon("pwm_tach")
POWER_DIR = hwmon("ina3221")
GPU_LOAD_PATH = "/sys/class/devfreq/17000000.gpu/device/load"


# --- stats ---
def stat(label, getter):
    """Format one line, showing N/A if its sensor can't be read."""
    try:
        return f"{label} {getter()}"
    except (OSError, ValueError):
        return f"{label} N/A"


def get_ip_address():
    """Prefer Wi-Fi, then Ethernet, then any other non-virtual interface."""
    found = []
    for iface, addrs in psutil.net_if_addrs().items():
        if iface.startswith(VIRTUAL_IFACES):
            continue
        for addr in addrs:
            if addr.family != socket.AF_INET or addr.address.startswith("127."):
                continue
            if iface.startswith("wl"):
                found.append((0, "WiFi", addr.address))
            elif iface.startswith(("eth", "en")):
                found.append((1, "ETH", addr.address))
            else:
                found.append((2, "IP", addr.address))
    if not found:
        return "IP: Not found"
    _, label, ip = min(found, key=lambda item: item[0])
    return f"{label} {ip}"


def temperature(zone):
    return f"{int(read(f'{zone}/temp')) / 1000:.1f}°C"


def gpu_load():
    return f"{int(read(GPU_LOAD_PATH)) / 10:.1f}%"  # reported in 0.1% steps


def power():
    # Channel 1 is VDD_IN, the whole board: mV * mA = uW
    millivolts = int(read(f"{POWER_DIR}/in1_input"))
    milliamps = int(read(f"{POWER_DIR}/curr1_input"))
    return f"{millivolts * milliamps / 1e6:.1f}W"


def system_page():
    return [
        get_ip_address(),
        stat("CPU Temp:", lambda: temperature(CPU_ZONE)),
        stat("CPU Use:", lambda: f"{psutil.cpu_percent():.1f}%"),
        stat("RAM Use:", lambda: f"{psutil.virtual_memory().percent:.1f}%"),
    ]


def hardware_page():
    return [
        stat("GPU Temp:", lambda: temperature(GPU_ZONE)),
        stat("GPU Use:", gpu_load),
        stat("Fan:", lambda: f"{int(read(f'{FAN_DIR}/rpm'))} RPM"),
        stat("Power:", power),
    ]


PAGES = (system_page, hardware_page)


# --- drawing ---
def load_fonts():
    try:
        return [ImageFont.truetype(FONT_PATH, size) for size in FONT_SIZES]
    except OSError:
        return [ImageFont.load_default()]


def render(lines, fonts):
    image = Image.new("1", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    for row, text in enumerate(lines):
        font = next((f for f in fonts if f.getlength(text) <= WIDTH), fonts[-1])
        draw.text((0, row * LINE_HEIGHT), text, font=font, fill=255)
    return image


def open_display():
    import adafruit_ssd1306
    import board
    import busio

    i2c = busio.I2C(board.SCL, board.SDA)
    return adafruit_ssd1306.SSD1306_I2C(WIDTH, HEIGHT, i2c, addr=OLED_ADDR)


def main():
    try:
        display = open_display()
    except Exception as e:
        sys.exit(f"Error initializing I2C or OLED: {e}")

    # Make a service stop (SIGTERM) exit through the cleanup below.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    fonts = load_fonts()
    psutil.cpu_percent()  # first call only sets the baseline
    print("OLED system monitor running. Press Ctrl+C to exit.", flush=True)
    start = time.monotonic()
    try:
        while True:
            time.sleep(REFRESH_SECONDS)
            page = int((time.monotonic() - start) / PAGE_SECONDS) % len(PAGES)
            try:
                display.image(render(PAGES[page](), fonts))
                display.show()
            except OSError as e:  # e.g. a brief I2C glitch
                print(f"Display update failed: {e}", file=sys.stderr, flush=True)
                time.sleep(5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            display.fill(0)
            display.show()
        except OSError:
            pass


if __name__ == "__main__":
    main()

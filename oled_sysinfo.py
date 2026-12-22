"""Show animated Jetson Orin Nano stats on a 128x64 SSD1306 OLED (pins 3/5)."""
import glob
import os
import signal
import socket
import sys
import time
import tomllib
from collections import deque

import psutil
from PIL import Image

import screens

# --- settings (view times, frame rate and which views to show are in config.toml) ---
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.toml")
OLED_ADDR = 0x3C
REFRESH_SECONDS = 1   # how often the sensors are read
HOT_CELSIUS = 80      # the sweating face takes over at this CPU or GPU temperature
COOL_CELSIUS = 75     # and the cycle resumes below this one
VIRTUAL_IFACES = ("docker", "br-", "veth", "virbr")


# --- config file ---
class Config:
    """The settings in config.toml, re-read whenever the file changes."""

    def __init__(self, path=CONFIG_PATH):
        self.path = path
        self.seconds = 60
        self.fps = 6
        self.views = list(screens.VIEWS)
        self.stamp = None  # identifies the version of the file last read

    def reload(self):
        """Read the file if it changed; True if there are new settings.

        A file with a mistake in it is reported and the old settings stay.
        """
        try:
            info = os.stat(self.path)
            stamp = (info.st_mtime_ns, info.st_size, info.st_ino)
        except OSError:
            stamp = "missing"
        if stamp == self.stamp:
            return False
        self.stamp = stamp
        try:
            with open(self.path, "rb") as f:
                self.seconds, self.fps, self.views = self.parse(tomllib.load(f))
        except (OSError, ValueError) as e:
            print(f"Ignoring {self.path}: {e}", file=sys.stderr, flush=True)
            return False
        print(f"Showing {', '.join(self.views)} for {self.seconds} s each at {self.fps} fps", flush=True)
        return True

    @staticmethod
    def parse(data):
        unknown = set(data) - {"seconds", "fps", "views"}
        if unknown:
            raise ValueError(f"unknown setting: {', '.join(sorted(unknown))}")
        seconds = data.get("seconds", 60)
        if type(seconds) not in (int, float) or not 1 <= seconds < float("inf"):
            raise ValueError("seconds must be a number, 1 or more")
        fps = data.get("fps", 6)
        if type(fps) not in (int, float) or not 1 <= fps <= 20:
            raise ValueError("fps must be a number from 1 to 20")
        views = data.get("views", {})
        if not isinstance(views, dict):
            raise ValueError("views must be a [views] section")
        unknown = set(views) - set(screens.VIEWS)
        if unknown:
            raise ValueError(f"unknown view: {', '.join(sorted(unknown))}")
        if not all(isinstance(on, bool) for on in views.values()):
            raise ValueError("each view must be true or false")
        enabled = [name for name in screens.VIEWS if views.get(name, True)]
        if not enabled:
            raise ValueError("at least one view must be true")
        return seconds, fps, enabled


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
PWM_DIR = hwmon("pwmfan")
POWER_DIR = hwmon("ina3221")
GPU_LOAD_PATH = "/sys/class/devfreq/17000000.gpu/device/load"


# --- stats ---
def sensor(getter):
    """The sensor's value, or None if it can't be read."""
    try:
        return getter()
    except (OSError, ValueError):
        return None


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
        return "No network"
    _, label, ip = min(found, key=lambda item: item[0])
    return f"{label} {ip}"


def temperature(zone):
    return int(read(f"{zone}/temp")) / 1000


def power():
    # Channel 1 is VDD_IN, the whole board: mV * mA = uW
    millivolts = int(read(f"{POWER_DIR}/in1_input"))
    milliamps = int(read(f"{POWER_DIR}/curr1_input"))
    return millivolts * milliamps / 1e6


def read_stats():
    return {
        "ip": sensor(get_ip_address) or "N/A",
        "cpu": sensor(psutil.cpu_percent),
        "gpu": sensor(lambda: int(read(GPU_LOAD_PATH)) / 10),  # in 0.1% steps
        "ram": sensor(lambda: psutil.virtual_memory().percent),
        "cpu_temp": sensor(lambda: temperature(CPU_ZONE)),
        "gpu_temp": sensor(lambda: temperature(GPU_ZONE)),
        "fan": sensor(lambda: int(read(f"{FAN_DIR}/rpm"))),
        "fan_duty": sensor(lambda: int(read(f"{PWM_DIR}/pwm1")) / 255 * 100),
        "power": sensor(power),
    }


# --- animation ---
class Animator:
    """Picks the screen for each moment and draws its next frame."""

    def __init__(self, config):
        self.config = config
        self.stats = None  # latest readings
        self.shown = {}    # what's drawn, gliding towards the readings
        self.history = {name: deque(maxlen=screens.HISTORY_LENGTH) for name in ("cpu", "gpu")}
        self.fan_angle = 0
        self.cycle_time = 0  # stands still while the board is hot
        self.hot_time = 0
        self.hot = False

    def update(self, stats):
        if self.config.reload():
            self.cycle_time = 0
        self.stats = stats
        for name, samples in self.history.items():
            samples.append(stats[name])
        temps = [t for t in (stats["cpu_temp"], stats["gpu_temp"]) if t is not None]
        hot = bool(temps) and max(temps) >= (COOL_CELSIUS if self.hot else HOT_CELSIUS)
        if hot and not self.hot:
            self.hot_time = 0
        self.hot = hot

    def glide(self, elapsed):
        # By time, not by frame, so the pace is the same at any frame rate
        step = 1 - 0.03 ** elapsed
        for name, value in self.stats.items():
            old = self.shown.get(name)
            if isinstance(value, (int, float)) and isinstance(old, (int, float)):
                value = old + (value - old) * step
            self.shown[name] = value

    def frame(self, elapsed):
        self.glide(elapsed)
        # Under a third of a turn between frames, or the blades seem to go backwards
        self.fan_angle += min((self.shown["fan"] or 0) / 500 * elapsed, 0.8)
        if self.hot and "face" in self.config.views:
            self.hot_time += elapsed
            return screens.face(self.shown, self.history, self.hot_time, self.fan_angle, 0, hot=True)
        self.cycle_time += elapsed
        number, t = divmod(self.cycle_time, self.config.seconds)
        turn, index = divmod(int(number), len(self.config.views))
        name = self.config.views[index]
        extra = {"seconds": self.config.seconds} if name == "cards" else {}
        return screens.VIEWS[name](self.shown, self.history, t, self.fan_angle, turn, **extra)


# --- display ---
def open_display():
    import adafruit_ssd1306
    import board
    import busio

    i2c = busio.I2C(board.SCL, board.SDA)
    return adafruit_ssd1306.SSD1306_I2C(screens.WIDTH, screens.HEIGHT, i2c, addr=OLED_ADDR)


def pack(image):
    """The image in the SSD1306's layout: rows of bytes, each 8 pixels tall.

    Does what display.image() does, without its slow loop over every pixel.
    """
    columns = image.transpose(Image.Transpose.TRANSPOSE).tobytes("raw", "1;R")
    pages = screens.HEIGHT // 8
    return b"".join(columns[page::pages] for page in range(pages))


def main():
    try:
        display = open_display()
    except Exception as e:
        sys.exit(f"Error initializing I2C or OLED: {e}")

    # Make a service stop (SIGTERM) exit through the cleanup below.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    psutil.cpu_percent()  # first call only sets the baseline
    print("OLED system monitor running. Press Ctrl+C to exit.", flush=True)
    animator = Animator(Config())
    last = time.monotonic()
    next_read = 0
    try:
        while True:
            time.sleep(max(0, last + 1 / animator.config.fps - time.monotonic()))
            now = time.monotonic()
            if now >= next_read:
                animator.update(read_stats())
                next_read = now + REFRESH_SECONDS
            image = animator.frame(now - last)
            last = now
            try:
                display.buffer[1:] = pack(image)  # byte 0 is the I2C data marker
                display.show()
            except OSError as e:  # e.g. a brief I2C glitch
                print(f"Display update failed: {e}", file=sys.stderr, flush=True)
                time.sleep(5)
                last = time.monotonic()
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

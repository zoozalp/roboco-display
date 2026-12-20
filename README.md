# roboco-display

Shows live system stats from a Jetson Orin Nano on the 128x64 SSD1306 OLED of a
Roboco case. The screen alternates between two pages every 5 seconds:

| Page 1 | Page 2 |
|---|---|
| IP address (Wi-Fi, then Ethernet) | GPU temperature |
| CPU temperature | GPU usage |
| CPU usage | Fan speed |
| RAM usage | Power draw (whole board) |

A sensor that can't be read shows `N/A`.

## Wiring

The display uses I2C on the 40-pin header:

| OLED | Jetson pin |
|---|---|
| VCC | 1 (3.3V) |
| SDA | 3 |
| SCL | 5 |
| GND | 6 |

Check that it responds; `3c` should appear in the output:

```
sudo apt install i2c-tools
i2cdetect -y -r 7
```

If you get a permission error, add yourself to the `i2c` group with
`sudo usermod -aG i2c $USER`, then log out and back in.

## Install

```
sudo apt install python3-venv python3-dev build-essential fonts-dejavu-core
git clone https://github.com/zoozalp/roboco-display.git
cd roboco-display
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python oled_sysinfo.py
```

Press Ctrl+C to stop; this also clears the screen.

## Start at boot

Edit `User`, `WorkingDirectory` and `ExecStart` in `roboco-display.service` to
match your username and folder, then:

```
sudo install -m 644 roboco-display.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now roboco-display
```

Don't run the script by hand while the service is running, as both would write
to the same screen.

```
systemctl status roboco-display         # status
journalctl -u roboco-display -f         # logs
sudo systemctl restart roboco-display   # apply changes to the script
```

## Settings

Edit the constants at the top of `oled_sysinfo.py`, such as `PAGE_SECONDS`,
`REFRESH_SECONDS` and `OLED_ADDR`.

Tested on a Jetson Orin Nano Developer Kit Super with Python 3.12.

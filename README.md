# roboco-display

Shows live, animated system stats from a Jetson Orin Nano on the 128x64 SSD1306
OLED of a Roboco case. It cycles through five views in this order, by default
120 seconds for the cards and 60 for each of the others:

<table>
<tr><th>View</th><th>Shows</th></tr>
<tr>
<td width="410"><img src="docs/screenshots/cards.gif" width="384" alt="Icon cards view"></td>
<td><b>Icon cards</b><br>One big stat at a time: CPU, GPU, RAM, disk, fan, power, and the Wi-Fi, Ethernet and public IP addresses. On the CPU and GPU cards, the chip takes turns with a thermometer from 70°C (adjustable)</td>
</tr>
<tr>
<td width="410"><img src="docs/screenshots/gauges.gif" width="384" alt="Gauges view"></td>
<td><b>Gauges</b><br>CPU, GPU and RAM dials; CPU temperature, fan speed and power, taking turns with the IP address</td>
</tr>
<tr>
<td width="410"><img src="docs/screenshots/graphs.gif" width="384" alt="Live graphs view"></td>
<td><b>Live graphs</b><br>The last minute of CPU and GPU usage; temperatures, RAM, fan speed and power</td>
</tr>
<tr>
<td width="410"><img src="docs/screenshots/clock.gif" width="384" alt="Clock view"></td>
<td><b>Clock</b><br>The time, weekday and date, in 12-hour or 24-hour time</td>
</tr>
<tr>
<td width="410"><img src="docs/screenshots/face.gif" width="384" alt="Robot face view"></td>
<td><b>Robot face</b><br>Eyes that doze off when idle and get angry under load; one line of stats at a time</td>
</tr>
</table>

The stats and addresses in these pictures are made up.

When the CPU or GPU reaches 80°C, the sweating face takes over until both are
below 75°C, unless that view is turned off. On the gauges and face, the IP address
is Wi-Fi if connected, then Ethernet. Power is for the whole board.

The Wi-Fi and Ethernet cards are left out when not connected. If there would be less
than 3 seconds per card, the cards are split over several rounds. For the public IP
address, the board asks `checkip.amazonaws.com` every 10 minutes while the cards view
is on.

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

Edit `config.toml` to set how long each view lasts, how many times longer the cards
get, the animation speed (1 to 20 frames per second), the temperature warning on the
CPU and GPU cards, 12-hour or 24-hour time, and which views are shown:

```
seconds = 60
cards_times = 2
fps = 10
warm_celsius = 70
clock_24h = false

[views]
cards = true
gauges = true
graphs = true
clock = true
face = true
```

Saved changes apply within a second or two, without a restart. If the file has a
mistake, the display keeps its previous settings and the log says what's wrong.

Less common settings, such as `HOT_CELSIUS` and `OLED_ADDR`, are at the top of
`oled_sysinfo.py`. The views themselves are in `screens.py`; after changing
one, redraw the pictures above with `.venv/bin/python docs/make_gifs.py`.

Tested on a Jetson Orin Nano Developer Kit Super with Python 3.12.

# ZabPrint

Prints a daily report on an 80 mm thermal printer from a Raspberry Pi: weather,
alerts, news, launches, ISS passes, aurora forecast, a puzzle and more. A full
report is about 70 cm of paper.

Errors never go on the paper. A section that fails is left out and named in one
line at the bottom; the details go to `out/report.log`.

## Set up

Needs Python 3.9 or newer.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config.example.ini config.ini      # then edit: printer, location, sections
```

For a USB printer, find its ID with `lsusb` and put it in `config.ini`. If you
get "Access denied", let your user use it (with your own printer's ID), then
unplug it and plug it back in:

```
echo 'SUBSYSTEM=="usb", ATTRS{idVendor}=="0416", ATTRS{idProduct}=="5011", MODE="0666"' \
  | sudo tee /etc/udev/rules.d/99-printer.rules
sudo udevadm control --reload
```

## Use

Run these in order the first time. Only the last two use paper.

```
.venv/bin/python print_daily.py --check          # try every feed
.venv/bin/python print_daily.py --dry-run        # picture of the report: out/report.png
.venv/bin/python print_daily.py --test-printer   # 10 cm test page
.venv/bin/python print_daily.py                  # print the report
```

`--only weather,iss` limits any of these to some sections. If pictures print as
garbage or stripes, change `image_mode` in `config.ini`.

To print every morning at 7, run `crontab -e` and add:

```
0 7 * * * /home/pi/ZabPrint/.venv/bin/python /home/pi/ZabPrint/print_daily.py
```

## Sections

| Name | Source |
|---|---|
| `weather` | Open-Meteo |
| `weather_alerts`, `air_quality` | Environment Canada |
| `transit` | OC Transpo |
| `world_news` | BBC |
| `defense_news` | Defense News, then Breaking Defense |
| `space_news` | Spaceflight Now, then SpaceNews |
| `hacker_news` | Hacker News |
| `launches` | The Space Devs |
| `iss` | NASA trajectory file |
| `aurora` | NOAA SWPC |
| `earthquakes` | USGS |
| `on_this_day` | Wikipedia |
| `astronomy`, `puzzle` | computed on the Pi |

None of them needs an account or key.

To add one, create `zabprint/sections/<name>.py` with `TITLE`, `fetch(cfg)` and
`build(page, data, now, cfg)`, and list it in `zabprint/sections/__init__.py`
and `config.example.ini`.

## Tests

```
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

They run offline on recorded feed responses. `tests/record.py` records new ones.

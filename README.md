# ZabPrint

Prints a daily report on an 80 mm thermal printer from a Raspberry Pi: weather,
alerts, news, launches, ISS passes, aurora forecast, a puzzle and more. No
accounts or keys needed.

![A full report, shown in three columns](docs/report.png)

*A real report from 22 December 2026, cut into three columns to fit here. It
prints as one strip about 70 cm long.*

- **Errors stay off the paper.** A section that fails is left out and named in
  one line at the bottom. The details go to `out/report.log`.
- **Paper is limited.** A report stops at 1 m unless you change the limit.
- **You can look before you print.** `--dry-run` saves a picture made from the
  same data the printer would get, which is how the pictures here were made.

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

`--only weather,iss` limits any of these to some sections. 
The test page should look like this:

<img src="docs/test-page.png" alt="Test page: a line of digits, a bold line and a crossed box, all as wide as the paper" width="400">

| If you see | Try |
|---|---|
| `can't open usb printer` | Check the cable, and the ID from `lsusb` in `config.ini` |
| `Access denied` | The udev rule above |
| Garbage or stripes instead of the box | `image_mode = bitImageRaster` in `config.ini` |
| "Not available today" on the report | `--check` shows the reason for each section |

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

The puzzle changes daily between these four:

![Sudoku, word search, maze and cryptogram](docs/puzzles.png)

To add a section, create `zabprint/sections/<name>.py` with `TITLE`, `fetch(cfg)` and
`build(page, data, now, cfg)`, and list it in `zabprint/sections/__init__.py`
and `config.example.ini`.

## Upgrading from version 1

Printer settings used to be at the top of `print_daily.py`. Note any you
changed, update, then put them in `config.ini` and run
`pip install -r requirements.txt` again. Some sections have new names, which
matters if you use `--only`; `--check` lists them.

Gas prices, markets, emergency alerts, satellite conjunctions and the mini
crossword are gone. **Weather alerts don't include Amber or civil emergency
alerts**, so don't rely on this report for those.

## Tests

```
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

They run offline on recorded feed responses. `tests/record.py` records new ones.

"""Everything here runs offline, on real feed responses recorded with
tests/record.py. Run with: python -m pytest"""

import importlib
import json
import os
import random
import socket
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import print_daily  # noqa: E402
from zabprint import charts, config, net, output, preview, report, sections, sky  # noqa: E402
from zabprint.page import COLS, Page, clean, shorten  # noqa: E402
from zabprint.sections import iss, launches, puzzle  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
CFG = config.load(Path("/nonexistent"))
NOW = datetime(2026, 12, 22, 12, 6, tzinfo=CFG.tz)
FEEDS = [n for n in sections.NAMES if n not in ("astronomy", "puzzle")]


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def built(name, data=None, now=NOW, **kw):
    page = Page()
    if data is None and name in FEEDS:
        data = fixture(name)
    sections.load(name).build(page, data, now, CFG, **kw)
    return page


def printed(page, mode="bitImageColumn"):
    return preview.decode(output.to_escpos(page, mode))


@pytest.fixture
def app(monkeypatch, tmp_path):
    """The command line with recorded feeds and a throwaway output folder.
    Returns (run, feeds, sent); set feeds[name] to an exception to break one."""
    feeds = {n: fixture(n) for n in FEEDS}
    sent = []
    for n in FEEDS:
        def fetch(cfg, n=n):
            if isinstance(feeds[n], Exception):
                raise feeds[n]
            return feeds[n]
        monkeypatch.setattr(sections.load(n), "fetch", fetch)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    monkeypatch.setattr(print_daily, "datetime", Clock)
    monkeypatch.setattr(print_daily, "OUT", tmp_path)
    monkeypatch.setattr(config, "CONFIG", tmp_path / "config.ini")
    monkeypatch.setattr(config.load, "__defaults__", (tmp_path / "config.ini",))
    monkeypatch.setattr(output, "send", lambda data, cfg: sent.append(data))
    return (lambda *a: print_daily.main(list(a))), feeds, sent


# --- each section on real data --------------------------------------------

@pytest.mark.parametrize("name", sections.NAMES)
def test_section_prints(name):
    paper = printed(built(name))
    assert paper.text.strip()
    assert all(len(line) <= COLS for line in paper.lines)


@pytest.mark.parametrize("name, expected", [
    ("weather", "Now "), ("weather", "Today"),
    ("weather_alerts", "None in effect for Ottawa."),
    ("air_quality", "Health index 2, low risk (Ottawa"),
    ("transit", "Elevator: Billings Bridge Station"),
    ("launches", "Starlink Group 15-21"), ("launches", "Vandenberg"),
    ("aurora", "no storm"), ("earthquakes", "Atka, Alaska"),
    ("astronomy", "Sunrise 07:40   Sunset 16:22"),
    ("astronomy", "Waxing gibbous, 97% lit."),
    ("astronomy", "Full moon Wed 23 Dec"),
])
def test_section_content(name, expected):
    assert expected in printed(built(name)).text


def test_alerts_active_shown_and_ended_hidden():
    text = printed(built("weather_alerts", fixture("weather_alerts_active"))).text
    assert "SPECIAL WEATHER STATEMENT" in text and "(yellow)" in text
    assert "WINTER STORM WARNING" not in text       # this one has ended
    assert text.index("(yellow)") < text.index("STATEMENT")


def test_old_data_is_refused_not_printed_as_current():
    for name in ("air_quality", "iss", "aurora"):
        with pytest.raises(net.FeedError):
            built(name, now=NOW + timedelta(days=30))


def test_aurora_does_not_call_estimates_measured(monkeypatch):
    """NOAA fills the rest of today with "estimated" values."""
    drawn = []
    real = charts.kp_bars
    monkeypatch.setattr(charts, "kp_bars", lambda b: drawn.extend(b) or real(b))
    data = fixture("aurora")
    text = printed(built("aurora", data)).text
    observed = [r["kp"] for r in data if r["observed"] == "observed"]
    assert any(r["observed"] == "estimated" for r in data)
    assert f"Latest Kp {observed[-1]:.1f}," in text
    solid = [kp for _, kp, forecast in drawn if not forecast]
    assert solid == observed[-len(solid):]


def test_launch_times_are_only_as_precise_as_the_source():
    t = datetime.fromisoformat("2026-12-23T01:45:00+00:00")
    assert launches.when(t, "MIN", CFG.tz) == "Tue 22 Dec, 20:45"
    assert launches.when(t, "HR", CFG.tz) == "Tue 22 Dec, about 20:45"
    assert launches.when(t, "DAY", CFG.tz) == "Wed 23 Dec, time not set"
    assert launches.when(t, "M", CFG.tz) == "December 2026, date not set"


@pytest.mark.parametrize("temps, rain", [
    ([-30 + i for i in range(24)], [0] * 24),
    ([5.0] * 24, [0] * 23 + [12.5]),
    ([0.2] * 6, [0.1] * 6),
])
def test_weather_chart_extremes(temps, rain):
    img = charts.hourly([f"{i}h" for i in range(len(temps))], temps, rain)
    assert img.width == 576 and img.height < 300


# --- sky ------------------------------------------------------------------

def test_iss_passes_match_independent_sources():
    """Expected values: astropy on the NASA file, and SGP4 on a Celestrak TLE
    fetched the same day. Both agree to within 10 s and half a degree."""
    start = datetime.fromisoformat("2026-12-22T17:00:00+00:00")
    end = start + timedelta(hours=24)
    found = iss.passes(iss.parse(fixture("iss"), start, end), start, end,
                       45.4215, -75.6972)
    expected = [(47720, 47870, 11.9), (53370, 53770, 76.1), (59210, 59570, 32.0),
                (65060, 65400, 28.8), (70860, 71250, 76.9), (76710, 76970, 17.4)]
    assert len(found) == len(expected)
    for p, (rise, set_, peak) in zip(found, expected):
        assert abs(p["rise"] - rise) <= 10 and abs(p["set"] - set_) <= 10
        assert abs(p["peak"] - peak) < 0.5


def test_moon_phase_on_known_dates():
    # Eclipses happen exactly at full or new moon.
    lit, angle = sky.moon(datetime.fromisoformat("2025-03-14T06:55:00+00:00"))
    assert lit > 0.999 and abs(angle - 180) < 1
    lit, angle = sky.moon(datetime.fromisoformat("2024-04-08T18:21:00+00:00"))
    assert lit < 0.001 and min(angle, 360 - angle) < 1


# --- puzzles can be solved ------------------------------------------------

@pytest.mark.parametrize("seed", range(8))
def test_sudoku_has_one_solution(seed):
    grid = puzzle.make_sudoku(random.Random(seed))
    assert puzzle.solutions(grid) == 1
    assert 30 <= sum(map(bool, grid)) < 40


def test_solver_spots_ambiguous_grids():
    assert puzzle.solutions([0] * 81) == 2


@pytest.mark.parametrize("theme", puzzle.WORDS)
def test_word_search_contains_every_word(theme):
    words = puzzle.WORDS[theme].split()
    for seed in range(20):
        grid, placed = puzzle.make_word_search(random.Random(seed), words)
        for w in words:
            r, c, dr, dc = placed[w]
            assert "".join(grid[r + dr * k][c + dc * k] for k in range(len(w))) == w


def test_maze_connects_in_to_out():
    doors = puzzle.make_maze(random.Random(1), 19)
    seen, todo = {(0, 0)}, [(0, 0)]
    while todo:
        cell = todo.pop()
        for a, b in doors:
            for x, y in ((a, b), (b, a)):
                if x == cell and y not in seen:
                    seen.add(y)
                    todo.append(y)
    assert len(seen) == 19 * 19


def test_cipher_is_reversible():
    cipher = puzzle.make_cipher(random.Random(3))
    assert sorted(cipher) == sorted(cipher.values())
    assert all(a != b for a, b in cipher.items())


@pytest.mark.parametrize("kind", range(4))
def test_every_puzzle_prints(kind):
    assert built("puzzle", kind=kind).mm < 100


# --- errors stay off the paper --------------------------------------------

BAD_WORDS = ("Error", "Traceback", "FAILED", "http", "File \"", "Exception")


def test_full_report(app):
    run, _, sent = app
    assert run() == 0
    paper = preview.decode(sent[0])
    assert paper.cuts == 1
    assert "Not available" not in paper.text
    assert paper.image().height / 8 < 1000


def test_broken_sections_become_one_line(app, tmp_path):
    run, feeds, sent = app
    feeds["transit"] = net.FeedError("www.octranspo.com: HTTP 403")
    feeds["aurora"] = RuntimeError("x" * 5000)      # a bug, not a feed error
    feeds["weather"] = {"unexpected": "shape"}      # feed changed format
    assert run() == 0
    text = preview.decode(sent[0]).text
    assert "Not available today: Weather, OC Transpo, Aurora" in text
    assert not any(w in text for w in BAD_WORDS) and "xxxx" not in text
    log = (tmp_path / "report.log").read_text()
    assert "HTTP 403" in log and "KeyError" in log


def test_no_internet_prints_a_short_report(app):
    run, feeds, sent = app
    for n in feeds:
        feeds[n] = net.FeedError("offline")
    assert run() == 0
    paper = preview.decode(sent[0])
    assert "SUN AND MOON" in paper.text and "PUZZLE" in paper.text
    assert paper.image().height / 8 < 200


def test_nothing_works_prints_nothing(app):
    run, feeds, sent = app
    feeds["iss"] = net.FeedError("offline")
    assert run("--only", "iss") == 1
    assert sent == []


def test_hostile_feed_text(app):
    run, feeds, sent = app
    nasty = "\x1bp\x00 \x1d!\xff\n<b>\u4f60\u597d</b> caf\u00e9 \U0001f680 &amp; " + "W" * 9000
    feeds["world_news"] = [{"title": nasty, "summary": nasty * 5}] * 5
    assert run("--only", "world_news") == 0
    paper = preview.decode(sent[0])     # raises on any stray printer command
    assert "cafe & WWW" in paper.text
    assert "(cut short)" in paper.text
    assert paper.image().height / 8 < 260


def test_paper_limit(app, tmp_path):
    (tmp_path / "config.ini").write_text("[report]\nmax_length_mm = 300\n")
    run, _, sent = app
    assert run() == 0
    paper = preview.decode(sent[0])
    assert "Left out to save paper" in paper.text
    assert paper.image().height / 8 < 330


# --- text -----------------------------------------------------------------

def test_clean_and_shorten():
    assert clean("<p>It\u2019s  \u201cfine\u201d \u2013 5&nbsp;\u00b0C</p>") == "It's \"fine\" - 5 degC"
    assert shorten("One two. Three four five six.", 14) == "One two."
    assert shorten("One two. Three four five six.", 17) == "One two..."
    assert shorten("Onetwo three four five", 15) == "Onetwo..."


# --- network --------------------------------------------------------------

class Reply:
    def __init__(self, status, headers=None):
        self.status_code, self.ok, self.headers = status, status < 400, headers or {}


@pytest.mark.parametrize("replies, calls, works", [
    ([Reply(503), Reply(200)], 2, True),
    ([Reply(429, {"Retry-After": "3"}), Reply(200)], 2, True),
    ([Reply(429, {"Retry-After": "9999"})], 1, False),
    ([Reply(404)], 1, False),
    ([net.requests.ConnectionError("long " * 99)] * 3, 3, False),
])
def test_retries(monkeypatch, replies, calls, works):
    made, left = [], list(replies)

    def fake(url, **kw):
        made.append(url)
        r = left.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(net.requests, "get", fake)
    monkeypatch.setattr(net.time, "sleep", lambda s: None)
    if works:
        assert net.get("https://example.com/x").ok
    else:
        with pytest.raises(net.FeedError) as e:
            net.get("https://example.com/x")
        assert len(str(e.value)) < 60
    assert len(made) == calls


# --- printer connections --------------------------------------------------

def printer(**kw):
    return {**CFG.printer, **kw}


@pytest.mark.parametrize("mode", ["bitImageColumn", "bitImageRaster"])
def test_pictures_survive_the_trip(mode):
    page = report.printer_test_page()
    original = page.items[-2].image
    paper = printed(page, mode)
    pic = paper.image().crop((0, 0, 576, paper.image().height))
    ink = original.convert("L").point(lambda v: 255 - v).getbbox()
    assert ink == (0, 0, 576, 240)
    y = sum(h for _, h in paper.strips[:6])
    assert pic.crop((0, y, 576, y + 240)).tobytes() == original.tobytes()


def test_network_printer():
    job = output.to_escpos(report.printer_test_page())
    got = bytearray()
    with socket.create_server(("127.0.0.1", 0)) as srv:
        def listen():
            conn, _ = srv.accept()
            with conn:
                while chunk := conn.recv(65536):
                    got.extend(chunk)
        t = threading.Thread(target=listen)
        t.start()
        output.send(job, printer(kind="network", host="127.0.0.1",
                                 port=srv.getsockname()[1]))
        t.join(10)
    assert bytes(got) == job


def test_file_printer(tmp_path):
    job = output.to_escpos(report.printer_test_page())
    dev = tmp_path / "lp0"
    dev.touch()
    output.send(job, printer(kind="file", file_device=str(dev)))
    assert dev.read_bytes() == job


@pytest.mark.skipif(not hasattr(os, "openpty"), reason="needs a pty")
def test_serial_printer():
    pytest.importorskip("serial")
    import tty
    job = output.to_escpos(report.printer_test_page())
    master, slave = os.openpty()
    tty.setraw(slave)
    got = bytearray()

    def listen():
        while len(got) < len(job):
            got.extend(os.read(master, 65536))
    t = threading.Thread(target=listen, daemon=True)
    t.start()
    output.send(job, printer(kind="serial", serial_device=os.ttyname(slave),
                             baudrate=115200))
    t.join(20)
    os.close(master)
    os.close(slave)
    assert bytes(got) == job


@pytest.mark.parametrize("kw", [
    {"kind": "usb", "usb_vendor": 0xDEAD, "usb_product": 0xBEEF},
    {"kind": "network", "host": "127.0.0.1", "port": 1},
    {"kind": "file", "file_device": "/nonexistent/lp0"},
    {"kind": "serial", "serial_device": "/nonexistent/tty"},
])
def test_missing_printer_is_one_clear_line(kw):
    with pytest.raises(output.PrinterError) as e:
        output.send(b"x", printer(**kw))
    assert str(e.value).startswith(f"can't open {kw['kind']} printer")
    assert "\n" not in str(e.value)


# --- settings -------------------------------------------------------------

def test_defaults_cover_every_section():
    assert sorted(CFG.sections) == sorted(sections.NAMES)
    for name in sections.NAMES:
        mod = importlib.import_module(f"zabprint.sections.{name}")
        assert mod.TITLE and mod.fetch and mod.build


@pytest.mark.parametrize("text", [
    "[printer]\nkind = laser\n", "[printer]\nusb_vendor = zz\n",
    "[location]\ntimezone = Mars/Base\n", "[location]\nlatitude = north\n", "junk",
])
def test_bad_config_is_explained(app, tmp_path, capsys, text):
    (tmp_path / "config.ini").write_text(text)
    assert app[0]() == 2
    assert capsys.readouterr().err.startswith("config.ini: ")


def test_unknown_section_name(app, capsys):
    assert app[0]("--only", "gas_prices") == 2
    assert "Unknown section: gas_prices" in capsys.readouterr().err

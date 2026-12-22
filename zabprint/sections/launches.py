"""Next rocket launches, from The Space Devs."""

from datetime import datetime, timedelta

from .. import net
from ..page import shorten

TITLE = "Rocket launches"
URL = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/"


def fetch(cfg):
    return net.get_json(URL, {"limit": 10, "mode": "normal",
                              "hide_recent_previous": "true"})["results"]


def when(net_time, precision, tz):
    t = net_time.astimezone(tz)
    day = f"{t:%a} {t.day} {t:%b}"
    if precision in ("SEC", "MIN"):
        return f"{day}, {t:%H:%M}"
    if precision == "HR":
        return f"{day}, about {t:%H:%M}"
    if precision == "DAY":
        # A date with no time is a UTC date; don't shift it to the evening before.
        return f"{net_time:%a} {net_time.day} {net_time:%b}, time not set"
    return f"{net_time:%B %Y}, date not set"


def build(page, data, now, cfg):
    shown = 0
    for r in data:
        t = datetime.fromisoformat(r["net"].replace("Z", "+00:00"))
        precision = (r.get("net_precision") or {}).get("abbrev", "")
        grace = timedelta(0) if precision in ("SEC", "MIN", "HR") else timedelta(days=1)
        if t + grace < now:
            continue
        page.para(shorten(r["name"].replace(" | ", ": "), 90), bold=True)
        page.para(when(t, precision, cfg.tz), first="  ")
        page.para(shorten(r["pad"]["location"]["name"], 90), first="  ")
        shown += 1
        if shown == 5:
            break
    if not shown:
        page.para("None scheduled.")

"""Last 24 hours of earthquakes, from the USGS."""

import math
from datetime import datetime, timezone

from .. import net

TITLE = "Earthquakes"
URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson"
BIG = 5.5
NEAR_KM = 500


def fetch(cfg):
    return net.get_json(URL)["features"]


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2)
         * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def build(page, data, now, cfg):
    big, near = [], []
    for f in data:
        p, (lon, lat) = f["properties"], f["geometry"]["coordinates"][:2]
        if p.get("mag") is None:
            continue
        t = datetime.fromtimestamp(p["time"] / 1000, timezone.utc).astimezone(cfg.tz)
        km = distance_km(cfg.lat, cfg.lon, lat, lon)
        text = f"{p.get('place') or 'unknown place'}, {t:%a %H:%M}"
        if km <= NEAR_KM:
            near.append((-p["mag"], f"{text} ({km:.0f} km from {cfg.place})"))
        elif p["mag"] >= BIG:
            big.append((-p["mag"], text))
    for mag, text in sorted(near)[:4] + sorted(big)[:4]:
        page.para(text, first=f"M{-mag:.1f} ")
    if not near and not big:
        page.para(f"Past 24 h: none of M{BIG} or more worldwide, and none of "
                  f"M2.5 or more within {NEAR_KM} km of {cfg.place}.")

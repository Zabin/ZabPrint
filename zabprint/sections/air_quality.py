"""Environment Canada Air Quality Health Index, nearest station."""

from datetime import datetime, timedelta

from .. import net

TITLE = "Air quality"
URL = "https://api.weather.gc.ca/collections/aqhi-observations-realtime/items"


def fetch(cfg):
    d = 0.5
    return net.get_json(URL, {
        "f": "json", "limit": 50, "latest": "true",
        "bbox": f"{cfg.lon - d:.2f},{cfg.lat - d:.2f},"
                f"{cfg.lon + d:.2f},{cfg.lat + d:.2f}",
    })["features"]


def risk(aqhi):
    n = round(aqhi)
    return ("low risk" if n <= 3 else "moderate risk" if n <= 6
            else "high risk" if n <= 10 else "very high risk")


def build(page, data, now, cfg):
    fresh = []
    for f in data:
        p, (lon, lat) = f["properties"], f["geometry"]["coordinates"][:2]
        seen = datetime.fromisoformat(p["observation_datetime"].replace("Z", "+00:00"))
        if p.get("aqhi") is not None and now - seen < timedelta(hours=6):
            distance = (lat - cfg.lat) ** 2 + (lon - cfg.lon) ** 2
            fresh.append((-seen.timestamp(), distance, seen, p))
    if not fresh:
        raise net.FeedError("no recent AQHI reading nearby")
    _, _, seen, p = min(fresh, key=lambda r: r[:2])
    page.para(f"Health index {round(p['aqhi'])}, {risk(p['aqhi'])} "
              f"({p['location_name_en']}, {seen.astimezone(cfg.tz):%H:%M}).")

"""Active Environment Canada alerts covering the configured spot."""

from .. import net
from ..page import shorten

TITLE = "Weather alerts"
URL = "https://api.weather.gc.ca/collections/weather-alerts/items"
RANK = {"warning": 0, "watch": 1, "advisory": 2, "statement": 3}


def fetch(cfg):
    d = 0.005
    return net.get_json(URL, {
        "f": "json", "limit": 50,
        "bbox": f"{cfg.lon - d:.3f},{cfg.lat - d:.3f},"
                f"{cfg.lon + d:.3f},{cfg.lat + d:.3f}",
    })["features"]


def build(page, data, now, cfg):
    alerts = {}
    for f in data:
        p = f["properties"]
        if p.get("status_en") != "ended":
            alerts.setdefault(p["alert_name_en"], p)
    if not alerts:
        page.para(f"None in effect for {cfg.place}.")
        return
    ranked = sorted(alerts.values(), key=lambda p: RANK.get(p.get("alert_type"), 9))
    for i, p in enumerate(ranked[:4]):
        if i:
            page.gap()
        colour = p.get("risk_colour_en")
        page.para(p["alert_name_en"].upper() + (f" ({colour})" if colour else ""),
                  bold=True)
        page.para(shorten(p.get("alert_text_en"), 400))

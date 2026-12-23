"""Planetary K index, measured and forecast, from NOAA SWPC."""

from datetime import datetime, timedelta, timezone

from .. import charts, net

TITLE = "Aurora / Kp index"
URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"


def fetch(cfg):
    return net.get_json(URL)


def scale(kp):
    """NOAA storm level. Kp comes in thirds, so 4.67 is '5-', which is G1."""
    names = {5: "G1 minor", 6: "G2 moderate", 7: "G3 strong", 8: "G4 severe"}
    n = int(kp + 0.34)
    return "no storm" if n < 5 else names.get(n, "G5 extreme") + " storm"


def build(page, data, now, cfg):
    rows = []
    for r in data:
        t = datetime.fromisoformat(r["time_tag"]).replace(tzinfo=timezone.utc)
        # "estimated" fills in the rest of today, so it's a forecast too.
        rows.append((t, float(r["kp"]), r["observed"] != "observed"))
    measured = [r for r in rows if not r[2]]
    ahead = [r for r in rows if r[2]
             and now - timedelta(hours=3) < r[0] < now + timedelta(hours=24)]
    if not measured or not ahead or now - measured[-1][0] > timedelta(hours=12):
        raise net.FeedError("Kp data is out of date")
    kp, peak = measured[-1][1], max(r[1] for r in ahead)
    page.para(f"Latest Kp {kp:.1f}, {scale(kp)}.")
    page.para(f"Next 24 h: up to {peak:.1f}, {scale(peak)}.")
    page.gap()
    bars, day = [], None
    for t, value, predicted in rows:
        if t < now - timedelta(days=3):
            continue
        local = t.astimezone(cfg.tz)
        label = f"{local:%a}" if day and local.date() != day else ""
        day = local.date()
        bars.append((label, value, predicted))
    page.picture(charts.kp_bars(bars))

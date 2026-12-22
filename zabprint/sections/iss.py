"""ISS passes in the next 24 hours, from NASA's published trajectory.

A pass is marked "look!" when the station is sunlit and the sky is dark."""

from bisect import bisect_right
from datetime import datetime, timedelta, timezone

from .. import net, sky

TITLE = "ISS passes"
URL = ("https://nasa-public-data.s3.amazonaws.com/iss-coords/current/"
       "ISS_OEM/ISS.OEM_J2K_EPH.txt")
MIN_ELEVATION = 10
STEP = 10                   # seconds


def fetch(cfg):
    return net.get(URL).text


def parse(text, start, end):
    """State vectors [(seconds after start, position, velocity)] over a window."""
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 7 or not parts[0][:1].isdigit():
            continue
        t = datetime.fromisoformat(parts[0][:19]).replace(tzinfo=timezone.utc)
        if start - timedelta(minutes=10) <= t <= end + timedelta(minutes=10):
            frac = float("0" + parts[0][19:] if parts[0][19:] else 0)
            s = (t - start).total_seconds() + frac
            v = [float(x) for x in parts[1:]]
            if not rows or s > rows[-1][0]:
                rows.append((s, v[:3], v[3:]))
    return rows


def position(rows, times, s):
    """Cubic Hermite between the two nearest state vectors."""
    i = min(max(bisect_right(times, s) - 1, 0), len(rows) - 2)
    t0, p0, v0 = rows[i]
    t1, p1, v1 = rows[i + 1]
    h = t1 - t0
    u = (s - t0) / h
    a, b = (1 + 2 * u) * (1 - u) ** 2, u * (1 - u) ** 2 * h
    c, d = u * u * (3 - 2 * u), u * u * (u - 1) * h
    return [a * p0[k] + b * v0[k] + c * p1[k] + d * v1[k] for k in range(3)]


def passes(rows, start, end, lat, lon):
    here = sky.Observer(lat, lon)
    times = [r[0] for r in rows]
    d0 = sky.days(start)
    found, cur = [], None
    for s in range(0, int((end - start).total_seconds()) + 1, STEP):
        d = d0 + s / 86400
        v = sky.precess(position(rows, times, s), d)
        elev, bearing = here.look(sky.to_earth_fixed(v, d))
        if elev < MIN_ELEVATION:
            if cur:
                found.append(cur)
                cur = None
            continue
        if cur is None:
            cur = {"rise": s, "from": bearing, "peak": elev, "visible": False}
        cur.update(set=s, to=bearing, peak=max(cur["peak"], elev))
        if not cur["visible"] and here.sun_elevation(d) < -6:
            cur["visible"] = sky.in_sunlight(v, d)
    if cur:
        found.append(cur)
    return found


def build(page, data, now, cfg):
    end = now + timedelta(hours=24)
    rows = parse(data, now, end)
    if len(rows) < 2 or rows[0][0] > 0 or rows[-1][0] < 86400:
        raise net.FeedError("NASA trajectory doesn't cover the next 24 h")
    found = passes(rows, now, end, cfg.lat, cfg.lon)
    if not found:
        page.para("None in the next 24 hours.")
        return
    page.line(f"{'Rises':10}{'Lasts':>6}{'Peak':>9}  Path", bold=True)
    for p in found[:7]:
        t = (now + timedelta(seconds=p["rise"])).astimezone(cfg.tz)
        path = f"{sky.compass(p['from'])} to {sky.compass(p['to'])}"
        page.line(f"{t:%a %H:%M} {(p['set'] - p['rise']) / 60:>5.0f}m"
                  f"{p['peak']:>5.0f} deg  {path:9}"
                  f"{'  look!' if p['visible'] else ''}", bold=p["visible"])
    if not any(p["visible"] for p in found):
        page.para("None will be visible: daylight, or ISS in shadow.")

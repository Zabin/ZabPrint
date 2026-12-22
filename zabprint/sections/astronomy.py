"""Sun and moon. Computed here, no network."""

from datetime import timedelta

from astral import Observer
from astral.sun import sun

from .. import sky

TITLE = "Sun and moon"
PHASES = ("New moon", "Waxing crescent", "First quarter", "Waxing gibbous",
          "Full moon", "Waning gibbous", "Last quarter", "Waning crescent")


def fetch(cfg):
    return None


def phase_name(angle):
    """New, full and the quarters are moments, so only use those names within
    about 14 hours of them."""
    nearest = round(angle / 90) * 90
    if abs(angle - nearest) <= 7:
        return PHASES[nearest // 45 % 8]
    return PHASES[int(angle // 90) * 2 + 1]


def next_phase(now, target):
    """When the moon's phase angle next passes `target` degrees."""
    def before(t):
        return (sky.moon(t)[1] - target) % 360 > 180
    t = now
    for _ in range(31 * 24):
        after = t + timedelta(hours=1)
        if before(t) and not before(after):
            return after
        t = after
    raise ValueError("no such phase within a month")


def build(page, data, now, cfg):
    here = Observer(cfg.lat, cfg.lon)

    def length(day):
        s = sun(here, date=day, tzinfo=cfg.tz)
        return s, (s["sunset"] - s["sunrise"]).total_seconds()

    try:
        s, today = length(now.date())
        change = round(today - length(now.date() - timedelta(days=1))[1])
        page.line(f"Sunrise {s['sunrise']:%H:%M}   Sunset {s['sunset']:%H:%M}")
        size = (f"{abs(change) // 60}m {abs(change) % 60}s" if abs(change) >= 60
                else f"{abs(change)}s")
        page.para(f"Daylight {int(today // 3600)}h {int(today % 3600 // 60):02}m, "
                  + (f"{size} {'longer' if change > 0 else 'shorter'} than yesterday."
                     if change else "same as yesterday."))
    except ValueError:      # astral: polar day or night
        page.para("The sun does not both rise and set today.")
    lit, angle = sky.moon(now)
    page.para(f"{phase_name(angle)}, {lit * 100:.0f}% lit.")
    full, new = (next_phase(now, a).astimezone(cfg.tz) for a in (180, 0))
    first, second = sorted([(full, "Full"), (new, "New")])
    page.para(f"{first[1]} moon {first[0]:%a} {first[0].day} {first[0]:%b}, "
              f"{second[1].lower()} moon {second[0]:%a} {second[0].day} {second[0]:%b}.")

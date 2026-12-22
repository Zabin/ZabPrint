"""Small charts drawn straight in black dots, no greys to dither."""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from .page import WIDTH, font


def _canvas(height):
    img = Image.new("1", (WIDTH, height), 1)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    return img, draw


def _dotted(draw, x0, x1, y):
    for x in range(int(x0), int(x1), 6):
        draw.point((x, y), fill=0)
        draw.point((x + 1, y), fill=0)


def hourly(hours, temps, precip) -> Image.Image:
    """Temperature line above, precipitation bars below, one shared clock.
    `hours` are labels such as "15h", one per value."""
    n = len(temps)
    wet = max(precip) >= 0.1
    left, right, top, plot_h = 54, WIDTH - 24, 34, 130
    rain_top = top + plot_h + 38
    rain_h = 54 if wet else 0
    axis_y = rain_top + rain_h if wet else top + plot_h + 8
    img, d = _canvas(axis_y + 26)
    small, label = font(18), font(18, True)
    step = (right - left) / max(n - 1, 1)
    xs = [left + i * step for i in range(n)]

    lo, hi = min(temps), max(temps)
    tick = next(t for t in (1, 2, 5, 10, 20) if (hi - lo) / t <= 4)
    y_lo = math.floor(lo / tick) * tick
    y_hi = max(math.ceil(hi / tick) * tick, y_lo + tick)

    def y_of(v):
        return top + plot_h * (y_hi - v) / (y_hi - y_lo)

    d.text((0, 0), "Temperature, C", font=label, fill=0)
    for v in range(y_lo, y_hi + 1, tick):
        _dotted(d, left, right, y_of(v))
        d.text((left - 8, y_of(v)), str(v), font=small, fill=0, anchor="rm")
    pts = [(x, y_of(v)) for x, v in zip(xs, temps)]
    d.line(pts, fill=0, width=4, joint="curve")

    if wet:
        d.text((0, rain_top - 30), "Precipitation, mm/h", font=label, fill=0)
        most = max(precip)
        for i, v in enumerate(precip):
            h = round((rain_h - 4) * v / most)
            if h:
                x0 = max(xs[i] - step / 2 + 1, left)
                d.rectangle((x0, axis_y - h, xs[i] + step / 2 - 1, axis_y), fill=0)
        d.text((left - 8, rain_top + 8), f"{most:.1f}", font=small, fill=0, anchor="rm")
    d.line((left, axis_y, right, axis_y), fill=0, width=2)
    for i in range(0, n, 4):
        d.line((xs[i], axis_y, xs[i], axis_y + 5), fill=0, width=2)
        d.text((xs[i], axis_y + 7), hours[i], font=small, fill=0, anchor="ma")
    return img


def kp_bars(bars) -> Image.Image:
    """`bars` is [(day label or "", kp, is_forecast)], one per 3 hours."""
    left, right, top, plot_h = 34, WIDTH - 4, 30, 126
    base = top + plot_h
    img, d = _canvas(base + 28)
    small, label = font(18), font(18, True)
    step = (right - left) / len(bars)

    def y_of(v):
        return base - plot_h * v / 9

    for v in (0, 3, 6, 9):
        d.text((left - 8, y_of(v)), str(v), font=small, fill=0, anchor="rm")
    for v in (3, 6, 9):
        _dotted(d, left, right, y_of(v))
    for i, (day, kp, forecast) in enumerate(bars):
        x0, x1 = left + i * step + 1, left + (i + 1) * step - 2
        if forecast:
            d.rectangle((x0, y_of(kp), x1, base), outline=0, fill=1, width=2)
        else:
            d.rectangle((x0, y_of(kp), x1, base), fill=0)
        if day:
            d.line((x0 - 1, base, x0 - 1, base + 6), fill=0, width=2)
            d.text((x0 + 3, base + 6), day, font=small, fill=0)
    d.line((left, base, right, base), fill=0, width=2)
    # Legend: solid = measured, outline = forecast
    d.rectangle((left, 4, left + 14, 18), fill=0)
    d.text((left + 22, 0), "measured", font=label, fill=0)
    d.rectangle((left + 150, 4, left + 164, 18), outline=0, width=2)
    d.text((left + 172, 0), "forecast", font=label, fill=0)
    return img

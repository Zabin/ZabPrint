"""Sun, moon and ISS geometry. Plain math, good to a small fraction of a
degree, which is far finer than anything printed. Vectors are kilometres."""

from __future__ import annotations

import math
from datetime import datetime, timezone

EARTH_R = 6378.137
EARTH_F = 1 / 298.257223563
J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def days(t: datetime) -> float:
    """Days since J2000."""
    return (t - J2000).total_seconds() / 86400


def gmst(d: float) -> float:
    """Greenwich sidereal angle, radians."""
    return math.radians((280.46061837 + 360.98564736629 * d) % 360)


def precess(v, d: float):
    """J2000 axes to the equator and equinox of date (IAU 1976)."""
    t = d / 36525
    zeta = math.radians((2306.2181 * t + 0.30188 * t * t) / 3600)
    z = math.radians((2306.2181 * t + 1.09468 * t * t) / 3600)
    theta = math.radians((2004.3109 * t - 0.42665 * t * t) / 3600)
    x, y, w = v
    c, s = math.cos(zeta), math.sin(zeta)
    x, y = c * x - s * y, s * x + c * y
    c, s = math.cos(theta), math.sin(theta)
    x, w = c * x - s * w, s * x + c * w
    c, s = math.cos(z), math.sin(z)
    return c * x - s * y, s * x + c * y, w


def to_earth_fixed(v, d: float):
    c, s = math.cos(gmst(d)), math.sin(gmst(d))
    x, y, z = v
    return c * x + s * y, -s * x + c * y, z


def sun_direction(d: float):
    """Unit vector to the sun, equator of date."""
    g = math.radians(357.529 + 0.98560028 * d)
    lon = math.radians(280.459 + 0.98564736 * d
                       + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    tilt = math.radians(23.439 - 0.00000036 * d)
    return (math.cos(lon), math.cos(tilt) * math.sin(lon),
            math.sin(tilt) * math.sin(lon))


class Observer:
    def __init__(self, lat: float, lon: float):
        self.lat, self.lon = math.radians(lat), math.radians(lon)
        sl, cl = math.sin(self.lat), math.cos(self.lat)
        so, co = math.sin(self.lon), math.cos(self.lon)
        e2 = EARTH_F * (2 - EARTH_F)
        n = EARTH_R / math.sqrt(1 - e2 * sl * sl)
        self.pos = (n * cl * co, n * cl * so, n * (1 - e2) * sl)
        self.east = (-so, co, 0.0)
        self.north = (-sl * co, -sl * so, cl)
        self.up = (cl * co, cl * so, sl)

    def look(self, target):
        """Elevation and compass bearing (degrees) of an earth-fixed point."""
        v = [a - b for a, b in zip(target, self.pos)]
        r = math.sqrt(sum(a * a for a in v))
        e, n, u = (sum(a * b for a, b in zip(v, axis))
                   for axis in (self.east, self.north, self.up))
        return math.degrees(math.asin(u / r)), math.degrees(math.atan2(e, n)) % 360

    def sun_elevation(self, d: float) -> float:
        s = to_earth_fixed(sun_direction(d), d)
        return math.degrees(math.asin(sum(a * b for a, b in zip(s, self.up))))


def in_sunlight(v, d: float) -> bool:
    """Is a point (equator of date) outside the earth's shadow?"""
    s = sun_direction(d)
    along = sum(a * b for a, b in zip(v, s))
    if along >= 0:
        return True
    return sum(a * a for a in v) - along * along > EARTH_R ** 2


def compass(bearing: float) -> str:
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[round(bearing / 45) % 8]


def moon(t: datetime):
    """(lit fraction 0..1, phase angle 0..360 where 0 = new, 180 = full).
    Meeus, Astronomical Algorithms, ch. 48."""
    c = days(t) / 36525
    elong = 297.8501921 + 445267.1114034 * c
    sun_m = math.radians(357.5291092 + 35999.0502909 * c)
    moon_m = math.radians(134.9633964 + 477198.8675055 * c)
    e = math.radians(elong)
    # Same series gives the phase angle i; 180 - i is the true elongation.
    true = (elong + 6.289 * math.sin(moon_m) - 2.100 * math.sin(sun_m)
            + 1.274 * math.sin(2 * e - moon_m) + 0.658 * math.sin(2 * e)
            + 0.214 * math.sin(2 * moon_m) + 0.110 * math.sin(e)) % 360
    return (1 - math.cos(math.radians(true))) / 2, true

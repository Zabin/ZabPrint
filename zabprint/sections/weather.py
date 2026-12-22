"""Forecast from Open-Meteo."""

from datetime import date, datetime

from .. import charts, net

TITLE = "Weather"
URL = "https://api.open-meteo.com/v1/forecast"

CODES = {
    0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Freezing fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Heavy snow shwrs",
    95: "Thunderstorm", 96: "Storm with hail", 99: "Storm with hail",
}


def fetch(cfg):
    return net.get_json(URL, {
        "latitude": cfg.lat, "longitude": cfg.lon, "timezone": cfg.tz.key,
        "current": "temperature_2m,apparent_temperature,weather_code,"
                   "wind_speed_10m,wind_gusts_10m",
        "hourly": "temperature_2m,precipitation",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "precipitation_sum",
        "forecast_days": 7, "forecast_hours": 24,
    })


def build(page, data, now, cfg):
    cur, daily, hourly = data["current"], data["daily"], data["hourly"]
    page.para(f"Now {cur['temperature_2m']:.0f}C, feels like "
              f"{cur['apparent_temperature']:.0f}C. "
              f"{CODES.get(cur['weather_code'], 'Unknown')}. "
              f"Wind {cur['wind_speed_10m']:.0f} km/h, "
              f"gusts {cur['wind_gusts_10m']:.0f}.")
    page.gap()

    hours = [(datetime.fromisoformat(t), c, p) for t, c, p in
             zip(hourly["time"], hourly["temperature_2m"], hourly["precipitation"])
             if c is not None and p is not None]
    if len(hours) >= 6:
        page.picture(charts.hourly([f"{t.hour}h" for t, _, _ in hours],
                                   [c for _, c, _ in hours],
                                   [p for _, _, p in hours]))
        page.gap()

    page.line(f"{'':11}{'High':>5}{'Low':>5}{'mm':>7}", bold=True)
    for day, code, hi, lo, mm in zip(
            daily["time"], daily["weather_code"], daily["temperature_2m_max"],
            daily["temperature_2m_min"], daily["precipitation_sum"]):
        if None in (code, hi, lo, mm):
            continue
        when = date.fromisoformat(day)
        name = "Today" if when == now.date() else f"{when:%a} {when.day}"
        wet = f"{mm:.1f}" if mm >= 0.05 else "-"
        page.line(f"{name:11}{round(hi):>5}{round(lo):>5}{wet:>7}"
                  f"  {CODES.get(code, '?')}")

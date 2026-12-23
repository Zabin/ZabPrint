"""Report sections.

Each module has:
  TITLE                         heading on the paper
  fetch(cfg) -> data            network only; raises FeedError
  build(page, data, now, cfg)   layout only; no network
"""

from importlib import import_module

NAMES = (
    "weather", "weather_alerts", "air_quality", "transit", "world_news",
    "defense_news", "space_news", "hacker_news", "launches", "iss", "aurora",
    "earthquakes", "astronomy", "on_this_day", "puzzle",
)


def load(name):
    if name not in NAMES:
        raise KeyError(name)
    return import_module(f"{__name__}.{name}")

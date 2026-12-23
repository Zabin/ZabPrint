"""Three of Wikipedia's hand-picked anniversaries for today."""

import random
import re
from datetime import datetime

from .. import net
from ..page import clean, shorten

TITLE = "On this day"
URL = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/{:%m/%d}"


def fetch(cfg):
    return net.get_json(URL.format(datetime.now(cfg.tz)))["selected"]


def build(page, data, now, cfg):
    events = [e for e in data if e.get("year") is not None and e.get("text")]
    if not events:
        raise net.FeedError("no anniversaries listed")
    chosen = random.Random(now.date().toordinal()).sample(events, min(3, len(events)))
    for e in sorted(chosen, key=lambda e: e["year"]):
        text = re.sub(r" \([^()]*pictured[^()]*\)", "", clean(e["text"]))
        year = f"{e['year']}" if e["year"] > 0 else f"{-e['year']} BC"
        page.para(shorten(text, 220), first=f"{year}: ", rest="  ")

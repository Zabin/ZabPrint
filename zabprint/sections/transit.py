"""OC Transpo service notices posted or updated in the last week.

The feed keeps notices for years, so older ones are only counted."""

import calendar
import re
from datetime import datetime, timedelta, timezone

from .. import net
from ..page import shorten

TITLE = "OC Transpo"
URL = "https://www.octranspo.com/en/feeds/updates-en/"


def fetch(cfg):
    return [{"title": e.get("title", ""), "summary": e.get("summary", ""),
             "posted": calendar.timegm(e.published_parsed)
             if e.get("published_parsed") else 0}
            for e in net.get_rss(URL)]


def build(page, data, now, cfg):
    since = (now - timedelta(days=7)).timestamp()
    recent = sorted((e for e in data if e["posted"] >= since),
                    key=lambda e: -e["posted"])
    if not recent:
        page.para("No new notices this week.")
    for e in recent[:5]:
        posted = datetime.fromtimestamp(e["posted"], timezone.utc).astimezone(cfg.tz)
        page.para(e["title"], bold=True)
        # Notices open with their own date stamp, e.g. "December 21 2026 - "
        body = re.sub(r"^\s*[A-Z][a-z]+ \d{1,2},? \d{4}\s*-\s*", "", e["summary"])
        page.para(f"{posted:%a} {posted.day}: " + shorten(body, 200))
    older = len(data) - len(recent)
    if older:
        page.para(f"{older} older notices still posted.")

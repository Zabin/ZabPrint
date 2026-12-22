"""HTTP for all the feeds: one timeout policy, one retry policy."""

from __future__ import annotations

import time

import feedparser
import requests

USER_AGENT = "daily-receipt/2.0"
TIMEOUT = (10, 20)          # connect, read
ATTEMPTS = 3
MAX_WAIT = 20               # never sleep longer than this between attempts


class FeedError(Exception):
    """A feed was unreachable or returned something unusable (short message)."""


def get(url: str, params: dict | None = None) -> requests.Response:
    host = url.split("/")[2]
    problem = "no response"
    for attempt in range(ATTEMPTS):
        wait = 2 * (attempt + 1)
        try:
            r = requests.get(url, params=params, timeout=TIMEOUT,
                             headers={"User-Agent": USER_AGENT})
        except requests.exceptions.RequestException as e:
            problem = type(e).__name__
        else:
            if r.ok:
                return r
            problem = f"HTTP {r.status_code}"
            if r.status_code != 429 and r.status_code < 500:
                break       # 404 and friends won't fix themselves
            retry_after = r.headers.get("Retry-After", "")
            if retry_after.isdigit():
                wait = max(wait, int(retry_after))
        if wait > MAX_WAIT:
            break
        if attempt < ATTEMPTS - 1:
            time.sleep(wait)
    raise FeedError(f"{host}: {problem}")


def get_json(url: str, params: dict | None = None):
    r = get(url, params)
    try:
        return r.json()
    except ValueError:
        raise FeedError(f"{url.split('/')[2]}: reply was not JSON") from None


def get_rss(*urls: str) -> list:
    """Entries from the first feed that has any."""
    problems = []
    for url in urls:
        try:
            entries = feedparser.parse(get(url).content).entries
            if entries:
                return entries
            problems.append(f"{url.split('/')[2]}: no entries in feed")
        except FeedError as e:
            problems.append(str(e))
    raise FeedError("; ".join(problems))

"""Top Hacker News stories."""

from .. import net

TITLE = "Hacker News"
API = "https://hacker-news.firebaseio.com/v0"


def fetch(cfg):
    ids = net.get_json(f"{API}/topstories.json")[:5]
    return [s for s in (net.get_json(f"{API}/item/{i}.json") for i in ids) if s]


def build(page, data, now, cfg):
    for i, s in enumerate(data, 1):
        page.para(f"{s['title']} ({s.get('score', 0)} points, "
                  f"{s.get('descendants', 0)} comments)", first=f"{i}. ")

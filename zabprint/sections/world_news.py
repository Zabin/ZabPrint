"""BBC World headlines."""

from .. import net
from . import _headlines

TITLE = "World news"


def fetch(cfg):
    return _headlines.pick(net.get_rss("https://feeds.bbci.co.uk/news/world/rss.xml"))


def build(page, data, now, cfg):
    _headlines.write(page, data, summaries=True)

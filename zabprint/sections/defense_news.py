"""Defense headlines."""

from .. import net
from . import _headlines

TITLE = "Defense news"


def fetch(cfg):
    return _headlines.pick(net.get_rss(
        "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml",
        "https://breakingdefense.com/feed/"))


def build(page, data, now, cfg):
    _headlines.write(page, data)

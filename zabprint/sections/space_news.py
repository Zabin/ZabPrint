"""Space headlines."""

from .. import net
from . import _headlines

TITLE = "Space news"


def fetch(cfg):
    return _headlines.pick(net.get_rss("https://spaceflightnow.com/feed/",
                                       "https://spacenews.com/feed/"))


def build(page, data, now, cfg):
    _headlines.write(page, data)

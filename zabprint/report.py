"""Collect the sections and lay out one report.

The rule for the paper: errors go to the log, never to the printer. A section
that fails is left out and named in a single line at the bottom.
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from . import sections
from .net import FeedError
from .page import COLS, Line, Page

log = logging.getLogger("zabprint")

MAX_SECTION_MM = 200        # a runaway feed can't take more paper than this


@dataclass
class Result:
    name: str
    page: Page | None       # None if it failed
    error: str = ""
    seconds: float = 0.0


def _fetch(name, cfg):
    start = time.monotonic()
    try:
        return sections.load(name).fetch(cfg), None, time.monotonic() - start
    except Exception as e:
        return None, e, time.monotonic() - start


def _trim(page: Page, limit_mm: float) -> None:
    if page.mm > limit_mm:
        while page.items and page.mm > limit_mm - 4:
            page.items.pop()
        page.line("(cut short)")


def collect(names, now, cfg) -> list[Result]:
    """Fetch everything at once, then lay sections out one by one."""
    with ThreadPoolExecutor(max_workers=6) as pool:
        fetched = list(pool.map(lambda n: _fetch(n, cfg), names))
    results = []
    for name, (data, error, seconds) in zip(names, fetched):
        page = None
        if error is None:
            page = Page()
            try:
                sections.load(name).build(page, data, now, cfg)
                if not page.items:
                    raise FeedError("nothing to print")
                _trim(page, MAX_SECTION_MM)
            except Exception as e:
                page, error = None, e
        message = ""
        if error is not None:
            message = str(error) if isinstance(error, FeedError) else \
                f"{type(error).__name__}: {error}"
            # Expected feed trouble gets one line; a bug gets its traceback.
            log.warning("%s left out: %s", name, message,
                        exc_info=None if isinstance(error, FeedError) else error)
        results.append(Result(name, page, message, seconds))
    return results


def _heading(name) -> list:
    title = sections.load(name).TITLE.upper()
    return [Line(""), Line(f"{title} {'=' * (COLS - len(title) - 1)}", bold=True)]


def assemble(results, now, cfg) -> Page:
    page = Page()
    page.line("DAILY REPORT", bold=True, big=True, center=True)
    page.line(f"{now:%A}, {now:%B} {now.day}, {now.year}", center=True)

    footer_mm = 20
    failed, no_room = [], []
    for r in results:
        title = sections.load(r.name).TITLE
        if r.page is None:
            failed.append(title)
            continue
        block = Page()
        block.items = _heading(r.name) + r.page.items
        if page.mm + block.mm + footer_mm > cfg.max_length_mm:
            no_room.append(title)
            log.warning("%s left out: report would pass %d mm", r.name,
                        cfg.max_length_mm)
            continue
        page.items += block.items

    page.gap()
    page.line("-" * COLS)
    if failed:
        page.para("Not available today: " + ", ".join(failed) + ".")
    if no_room:
        page.para("Left out to save paper: " + ", ".join(no_room) + ".")
    page.line(f"Printed {now:%H:%M}", center=True)
    return page


def printer_test_page() -> Page:
    """About 10 cm that shows whether text, width and pictures come out."""
    from PIL import Image, ImageDraw

    from .page import WIDTH

    page = Page()
    page.line("PRINTER TEST", bold=True, big=True, center=True)
    page.line("Digits below should fill one line exactly:")
    page.line(("1234567890" * 5)[:COLS])
    page.line("This line is bold.", bold=True)
    page.line("Next: a box as wide as the paper, crossed")
    page.line("corner to corner, with no gaps or stripes.")
    img = Image.new("1", (WIDTH, 240), 1)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, WIDTH - 1, 239), outline=0, width=4)
    d.line((0, 0, WIDTH - 1, 239), fill=0, width=4)
    d.line((0, 239, WIDTH - 1, 0), fill=0, width=4)
    page.picture(img)
    page.line("The paper should cut below this line.")
    return page

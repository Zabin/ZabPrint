"""What a section draws on: a list of printed lines and pictures.

Nothing here talks to a printer. Text is reduced to plain ASCII and wrapped to
the paper width on the way in, so nothing a feed sends can upset the printer.
"""

from __future__ import annotations

import html
import re
import textwrap
import unicodedata
from dataclasses import dataclass

from PIL import Image, ImageFont

COLS = 48                   # characters per line, font A on 80 mm paper
WIDTH = 576                 # dots per line
DOTS_PER_MM = 8
LINE_DOTS = 30              # default ESC/POS line spacing

_REPLACE = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201c": '"', "\u201d": '"',
    "\u201e": '"', "\u2013": "-", "\u2014": "-", "\u2012": "-", "\u2212": "-",
    "\u2010": "-", "\u2011": "-", "\u2022": "*", "\u00b7": "*", "\u2026": "...",
    "\u00d7": "x", "\u00f8": "o", "\u00d8": "O", "\u0142": "l", "\u0141": "L",
    "\u00df": "ss", "\u00e6": "ae", "\u00c6": "AE", "\u0153": "oe",
    "\u0152": "OE", "\u0111": "d", "\u0110": "D", "\u0131": "i",
    "\u00f0": "d", "\u00fe": "th", "\u00b0": " deg", "\u20ac": "EUR ",
    "\u00a3": "GBP ", "\u00ab": '"', "\u00bb": '"',
})


def clean(text) -> str:
    """HTML or Unicode in, single-spaced printable ASCII out."""
    text = re.sub(r"<[^>]*>", " ", str(text or ""))
    text = html.unescape(text).translate(_REPLACE)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^ -~]+", " ", text)
    return re.sub(r" {2,}", " ", text).strip()


def shorten(text, limit: int) -> str:
    """Clean text cut at a sentence end if possible, else at a word."""
    text = clean(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if stop >= limit * 0.5:
        return cut[:stop + 1]
    return text[:limit - 3].rsplit(" ", 1)[0].rstrip(" .,;:-") + "..."


@dataclass
class Line:
    text: str
    bold: bool = False
    big: bool = False       # double width and height
    center: bool = False

    @property
    def dots(self) -> int:
        return 54 if self.big else LINE_DOTS


@dataclass
class Picture:
    image: Image.Image

    @property
    def dots(self) -> int:
        return self.image.height


class Page:
    def __init__(self):
        self.items: list = []

    def line(self, text="", bold=False, big=False, center=False):
        """One line, already laid out by the caller; cut if too long."""
        text = str(text).translate(_REPLACE)
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        text = re.sub(r"[^ -~]", " ", text)
        width = COLS // 2 if big else COLS
        self.items.append(Line(text[:width].rstrip(), bold, big, center))

    def para(self, text, bold=False, first="", rest=None):
        """Wrapped text. `first` and `rest` are the indents, e.g. "1. "."""
        rest = " " * len(first) if rest is None else rest
        for ln in textwrap.wrap(clean(text), COLS, initial_indent=first,
                                subsequent_indent=rest):
            self.items.append(Line(ln, bold))

    def gap(self):
        if self.items and self.items[-1] != Line(""):
            self.items.append(Line(""))

    def picture(self, image: Image.Image):
        if image.width != WIDTH:
            raise ValueError(f"picture is {image.width} dots wide, not {WIDTH}")
        self.items.append(Picture(image.convert("1", dither=Image.Dither.NONE)))

    @property
    def mm(self) -> float:
        return sum(i.dots for i in self.items) / DOTS_PER_MM


def font(size: int, bold: bool = False):
    """DejaVu Sans Mono if installed, else the scalable font inside Pillow."""
    name = "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default(size)

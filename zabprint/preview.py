"""Decode an ESC/POS job back into a picture of the paper.

This reads the exact bytes the printer would get, so the preview shows what
will print, and an unknown command is an error rather than a surprise.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from .page import COLS, LINE_DOTS, WIDTH, font

CELL_W, CELL_H = 12, 24


@dataclass
class Paper:
    lines: list = field(default_factory=list)       # text as printed
    strips: list = field(default_factory=list)      # (image, height in dots)
    cuts: int = 0

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def image(self) -> Image.Image:
        height = sum(h for _, h in self.strips)
        out = Image.new("1", (WIDTH, max(height, 1)), 1)
        y = 0
        for img, h in self.strips:
            if img:
                out.paste(img, (0, y))
            y += h
        return out


def _text_strip(text, bold, scale, align):
    img = Image.new("1", (WIDTH, CELL_H * scale), 1)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    f = font(20 * scale, bold)
    cell = CELL_W * scale
    x = (WIDTH - len(text) * cell) // 2 if align else 0
    for i, ch in enumerate(text):
        draw.text((x + i * cell, 0), ch, font=f, fill=0)
    return img


def decode(data: bytes) -> Paper:
    paper = Paper()
    bold, scale, align, spacing = False, 1, 0, LINE_DOTS
    text, picture = b"", None
    i = 0
    while i < len(data):
        b = data[i]
        two = data[i:i + 2]
        if b == 0x0A:
            if picture:
                # Column pictures are sent 24 dots at a time, line spacing off.
                paper.strips.append((picture, 24))
                picture = None
            else:
                s = text.decode("ascii")
                if len(s) * scale > COLS:
                    raise ValueError(f"line wider than the paper: {s!r}")
                paper.lines.append(s)
                strip = _text_strip(s, bold, scale, align) if s else None
                paper.strips.append((strip, max(spacing, CELL_H * scale + 6)))
                text = b""
            i += 1
        elif two == b"\x1b@":
            bold, scale, align, spacing = False, 1, 0, LINE_DOTS
            i += 2
        elif two == b"\x1b2":
            spacing = LINE_DOTS
            i += 2
        elif two == b"\x1b3":
            spacing = data[i + 2]
            i += 3
        elif two == b"\x1ba":
            align = data[i + 2]
            i += 3
        elif two == b"\x1bE":
            bold = bool(data[i + 2])
            i += 3
        elif two == b"\x1bd":
            paper.strips.append((None, data[i + 2] * LINE_DOTS))
            i += 3
        elif two == b"\x1d!":
            scale = (data[i + 2] & 7) + 1
            i += 3
        elif two == b"\x1dV":
            paper.cuts += 1
            i += 4
        elif two == b"\x1b*":
            w = data[i + 3] | data[i + 4] << 8
            if data[i + 2] != 33 or w > WIDTH:
                raise ValueError("bad column picture")
            cols = data[i + 5:i + 5 + w * 3]
            # Columns top to bottom = a 24-wide picture lying on its side.
            side = Image.frombytes("1", (24, w), bytes(c ^ 0xFF for c in cols))
            picture = side.transpose(Image.Transpose.TRANSPOSE)
            i += 5 + w * 3
        elif data[i:i + 3] == b"\x1dv0":
            wb = data[i + 4] | data[i + 5] << 8
            h = data[i + 6] | data[i + 7] << 8
            if wb * 8 > WIDTH:
                raise ValueError("bad raster picture")
            body = data[i + 8:i + 8 + wb * h]
            paper.strips.append((Image.frombytes(
                "1", (wb * 8, h), bytes(c ^ 0xFF for c in body)), h))
            i += 8 + wb * h
        elif 0x20 <= b < 0x7F:
            text += bytes([b])
            i += 1
        else:
            raise ValueError(f"unknown printer command {data[i:i + 4]!r} at {i}")
    return paper

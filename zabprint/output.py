"""Turn a Page into ESC/POS bytes, and get those bytes to the printer.

The whole job is built in memory first. The printer is only opened once the
job is complete, so a bug can never leave half a report on paper.
"""

from __future__ import annotations

import contextlib
import io

from .page import Line, Page

ESC, GS = b"\x1b", b"\x1d"
RESET = ESC + b"@"
CHUNK = 4096


class PrinterError(Exception):
    """The printer couldn't be opened or written to (short message)."""


def to_escpos(page: Page, image_mode: str = "bitImageColumn") -> bytes:
    from escpos.printer import Dummy

    p = Dummy()
    p._raw(RESET)
    style = None
    for item in page.items:
        if isinstance(item, Line):
            want = (item.bold, item.big, item.center)
            if want != style:
                p._raw(ESC + b"a" + bytes([item.center]))
                p._raw(ESC + b"E" + bytes([item.bold]))
                p._raw(GS + b"!" + (b"\x11" if item.big else b"\x00"))
                style = want
            p._raw(item.text.encode("ascii") + b"\n")
        else:
            p._raw(ESC + b"a\x00" + GS + b"!\x00")
            style = None
            # python-escpos print()s a notice about centring for every image
            with contextlib.redirect_stdout(io.StringIO()):
                p.image(item.image, impl=image_mode)
    p._raw(RESET)
    p._raw(ESC + b"d\x05" + GS + b"V\x42\x00")      # feed clear of the blade, cut
    return p.output


def _open(cfg: dict):
    from escpos import printer as ep

    kind = cfg["kind"]
    if kind == "usb":
        dev = ep.Usb(cfg["usb_vendor"], cfg["usb_product"], timeout=30000,
                     in_ep=cfg["usb_in_ep"], out_ep=cfg["usb_out_ep"])
    elif kind == "network":
        dev = ep.Network(cfg["host"], port=cfg["port"], timeout=30)
    elif kind == "serial":
        dev = ep.Serial(devfile=cfg["serial_device"], baudrate=cfg["baudrate"],
                        timeout=30)
    else:
        dev = ep.File(cfg["file_device"])
    dev.open()
    return dev


def send(data: bytes, cfg: dict) -> None:
    try:
        dev = _open(cfg)
    except Exception as e:
        where = {"usb": f"{cfg['usb_vendor']:04x}:{cfg['usb_product']:04x}",
                 "network": f"{cfg['host']}:{cfg['port']}",
                 "serial": cfg["serial_device"], "file": cfg["file_device"]}
        raise PrinterError(f"can't open {cfg['kind']} printer {where[cfg['kind']]}: "
                           f"{' '.join(str(e).split()) or type(e).__name__}") from e
    try:
        for i in range(0, len(data), CHUNK):
            dev._raw(data[i:i + CHUNK])
    except Exception as e:
        raise PrinterError(f"lost the {cfg['kind']} printer while printing: "
                           f"{' '.join(str(e).split()) or type(e).__name__}") from e
    finally:
        with contextlib.suppress(Exception):
            dev.close()

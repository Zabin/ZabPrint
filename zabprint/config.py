"""Settings: built-in defaults, overridden by an optional config.ini."""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "config.example.ini"
CONFIG = ROOT / "config.ini"

PRINTER_KINDS = ("usb", "network", "serial", "file")
IMAGE_MODES = ("bitImageColumn", "bitImageRaster", "graphics")


class ConfigError(Exception):
    """config.ini has a value we can't use. The message is for the user."""


@dataclass
class Config:
    printer: dict
    place: str
    lat: float
    lon: float
    tz: ZoneInfo
    sections: list
    max_length_mm: int


def load(path: Path = CONFIG) -> Config:
    # The example file is the single source of default values.
    ini = configparser.ConfigParser()
    ini.read(EXAMPLE, encoding="utf-8")
    try:
        ini.read(path, encoding="utf-8")
        p, loc, rep = ini["printer"], ini["location"], ini["report"]
        printer = {
            "kind": p["kind"].strip().lower(),
            "usb_vendor": int(p["usb_vendor"], 0),
            "usb_product": int(p["usb_product"], 0),
            "usb_in_ep": int(p["usb_in_ep"], 0),
            "usb_out_ep": int(p["usb_out_ep"], 0),
            "host": p["host"].strip(),
            "port": p.getint("port"),
            "serial_device": p["serial_device"].strip(),
            "baudrate": p.getint("baudrate"),
            "file_device": p["file_device"].strip(),
            "image_mode": p["image_mode"].strip(),
        }
        if printer["kind"] not in PRINTER_KINDS:
            raise ValueError(f"kind must be one of {', '.join(PRINTER_KINDS)}")
        if printer["image_mode"] not in IMAGE_MODES:
            raise ValueError(f"image_mode must be one of {', '.join(IMAGE_MODES)}")
        try:
            tz = ZoneInfo(loc["timezone"].strip())
        except Exception:
            raise ValueError(f"unknown timezone {loc['timezone']!r}") from None
        return Config(
            printer=printer,
            place=loc["name"].strip(),
            lat=loc.getfloat("latitude"),
            lon=loc.getfloat("longitude"),
            tz=tz,
            sections=[s.strip() for s in rep["sections"].replace("\n", ",").split(",")
                      if s.strip()],
            max_length_mm=rep.getint("max_length_mm"),
        )
    except (configparser.Error, ValueError) as e:
        raise ConfigError(f"{path.name}: {e}") from e

#!/usr/bin/env python3
"""Print the daily report.

  python print_daily.py                 print it
  python print_daily.py --dry-run       save a picture in out/, print nothing
  python print_daily.py --check         try every feed and list what works
  python print_daily.py --test-printer  print a 10 cm test page
  python print_daily.py --only weather,iss
"""

from __future__ import annotations

import argparse
import logging
import logging.handlers
import sys
from datetime import datetime
from pathlib import Path

from zabprint import config, output, report, sections

OUT = Path(__file__).resolve().parent / "out"


def set_up_log():
    OUT.mkdir(exist_ok=True)
    log = logging.getLogger("zabprint")
    log.setLevel(logging.INFO)
    log.propagate = False
    log.handlers.clear()
    to_file = logging.handlers.RotatingFileHandler(
        OUT / "report.log", maxBytes=200_000, backupCount=1, encoding="utf-8")
    to_file.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(to_file)
    return log


def check(results) -> int:
    for r in results:
        status = "ok  " if r.page else "FAIL"
        size = f"{r.page.mm:4.0f} mm" if r.page else "       "
        print(f"{status} {r.name:15}{r.seconds:5.1f}s {size}  {r.error}".rstrip())
    bad = sum(1 for r in results if r.page is None)
    print(f"{len(results) - bad} of {len(results)} sections work")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true",
                      help="save a picture of the report instead of printing")
    mode.add_argument("--check", action="store_true",
                      help="try every section, print nothing")
    mode.add_argument("--test-printer", action="store_true",
                      help="print a short test page")
    ap.add_argument("--only", metavar="NAMES", help="comma-separated sections")
    args = ap.parse_args(argv)

    log = set_up_log()
    try:
        cfg = config.load()
    except config.ConfigError as e:
        print(e, file=sys.stderr)
        return 2

    if args.test_printer:
        page = report.printer_test_page()
    else:
        names = ([n.strip() for n in args.only.split(",") if n.strip()]
                 if args.only else cfg.sections)
        unknown = [n for n in names if n not in sections.NAMES]
        if unknown or not names:
            print(f"Unknown section: {', '.join(unknown) or '(none given)'}\n"
                  f"Choose from: {', '.join(sections.NAMES)}", file=sys.stderr)
            return 2
        now = datetime.now(cfg.tz)
        results = report.collect(names, now, cfg)
        if args.check:
            return check(results)
        for r in results:
            if r.page is None:
                print(f"left out {r.name}: {r.error}", file=sys.stderr)
        if all(r.page is None for r in results):
            print("Every section failed, so nothing was printed.", file=sys.stderr)
            log.error("every section failed; nothing printed")
            return 1
        page = report.assemble(results, now, cfg)

    job = output.to_escpos(page, cfg.printer["image_mode"])
    if args.dry_run:
        from zabprint import preview
        path = OUT / "report.png"
        preview.decode(job).image().save(path)
        print(f"{path} ({page.mm:.0f} mm of paper)")
        return 0
    try:
        output.send(job, cfg.printer)
    except output.PrinterError as e:
        print(e, file=sys.stderr)
        log.error("%s", e)
        return 1
    log.info("printed %.0f mm", page.mm)
    return 0


if __name__ == "__main__":
    sys.exit(main())

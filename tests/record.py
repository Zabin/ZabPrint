"""Re-record tests/fixtures from the live feeds: python tests/record.py

Also update NOW in test_report.py to the time this prints."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zabprint import config, sections  # noqa: E402

OFFLINE = {"astronomy", "puzzle"}


def slim(x):
    """Keep structure, drop bulk nobody reads."""
    if isinstance(x, dict):
        return {k: slim(v) for k, v in x.items()
                if k not in ("pages", "image", "infographic", "kids", "mission",
                             "program", "rocket", "description")
                and not k.endswith("_fr")}
    if isinstance(x, list):
        return [slim(v) for v in x]
    return x[:600] if isinstance(x, str) and "\n2" not in x else x


if __name__ == "__main__":
    cfg = config.load(Path("/nonexistent"))
    names = sys.argv[1:] or [n for n in sections.NAMES if n not in OFFLINE]
    for name in names:
        data = sections.load(name).fetch(cfg)
        if name == "iss":       # a bit over a day is plenty
            lines = [ln for ln in data.splitlines() if len(ln.split()) == 7 and ln[0].isdigit()]
            first = datetime.now(timezone.utc).timestamp() - 3600
            data = "COMMENT a b c d e f\n" + "\n".join(
                ln for ln in lines if first <= datetime.fromisoformat(
                    ln[:19] + "+00:00").timestamp() <= first + 27 * 3600)
        out = Path(__file__).parent / "fixtures" / f"{name}.json"
        out.write_text(json.dumps(slim(data), indent=0, ensure_ascii=False),
                       encoding="utf-8")
        print(name, out.stat().st_size)
    print(datetime.now(cfg.tz).isoformat(timespec="minutes"))

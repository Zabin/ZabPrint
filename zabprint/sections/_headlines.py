from ..page import clean, shorten


def pick(entries, limit=5):
    return [{"title": e.get("title", ""), "summary": e.get("summary", "")}
            for e in entries if clean(e.get("title"))][:limit]


def write(page, stories, summaries=False):
    for i, s in enumerate(stories, 1):
        page.para(s["title"], bold=summaries, first=f"{i}. ")
        if summaries and clean(s["summary"]):
            page.para(shorten(s["summary"], 180), first="   ")

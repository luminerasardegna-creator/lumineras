"""Turns the anonymous page views of analytics.py into the figures of the admin page. No database here.

A visit is a series of pages opened by the same visitor with less than GAP between one and the next,
as in the common analytics tools. Visitor codes change every day, so a visit never crosses midnight.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import median
from typing import Iterable, Optional

GAP = timedelta(minutes=30)
SLOW_MS = 4000
CHANNELS = {
    "Motori di ricerca": {"Google", "Bing", "DuckDuckGo", "Yahoo", "Ecosia"},
    "Assistenti AI": {"ChatGPT", "Perplexity", "Gemini", "Copilot", "Claude"},
    "Social e messaggi": {"Instagram", "Facebook", "WhatsApp", "TikTok", "YouTube", "Telegram", "X", "LinkedIn", "Pinterest", "Threads"},
    "Tra sito e web app": {"Sito Lumi", "Web app Lumi"},
    "Link condivisi da Lumi": {"Link condiviso"},
    "Diretto": {"Diretto"},
}
_OLD_NAMES = {"luminerasardegna.it": "Sito Lumi", "lumi.luminerasardegna.it": "Web app Lumi"}   # as saved before 31/12/2026
STAYS = ((10, "Meno di 10 secondi"), (60, "Da 10 secondi a 1 minuto"), (300, "Da 1 a 5 minuti"), (None, "Più di 5 minuti"))


def on_site(d: dict) -> bool:
    return d["screen"].startswith("site-")


def in_area(docs: list, area: str) -> list:
    return docs if area == "all" else [d for d in docs if on_site(d) == (area == "site")]


def _end(d: dict) -> datetime:
    return d["at"] + timedelta(seconds=d.get("seconds") or 0)


def sessions_of(docs: list) -> list:
    """Page views -> visits, each a list of page views in order of time."""
    by_visitor = defaultdict(list)
    for d in sorted(docs, key=lambda d: d["at"]):
        by_visitor[d["visitor"]].append(d)
    out = []
    for views in by_visitor.values():
        visit = [views[0]]
        for d in views[1:]:
            if d["at"] - _end(visit[-1]) > GAP:
                out.append(visit)
                visit = []
            visit.append(d)
        out.append(visit)
    return out


def _seconds(part: list) -> Optional[float]:
    """Length of a visit. None when it is one page whose reading time never arrived."""
    if len(part) == 1 and part[0].get("seconds") is None:
        return None
    return max(0.0, (_end(part[-1]) - part[0]["at"]).total_seconds())


def _single(part: list) -> bool:
    return len(part) == 1 and not part[0].get("actions")


def _percent(n: float, total: float) -> int:
    return round(100 * n / total) if total else 0


def _mean(values: list) -> Optional[float]:
    return sum(values) / len(values) if values else None


def _passed(docs: list) -> tuple:
    """Visitors who opened the site and later, the same day, the app; and the other way round."""
    first, last = {}, {}
    for d in docs:
        k = (d["visitor"], on_site(d))
        first[k] = min(first.get(k, d["at"]), d["at"])
        last[k] = max(last.get(k, d["at"]), d["at"])
    both = [v for v, site in first if site and (v, False) in first]
    return {v for v in both if first[v, True] < last[v, False]}, {v for v in both if first[v, False] < last[v, True]}


def totals(docs: list, visits: list, area: str) -> dict:
    parts = [p for p in (in_area(v, area) for v in visits) if p]
    mine = in_area(docs, area)
    to_app, to_site = _passed(docs)
    lengths = [s for s in map(_seconds, parts) if s is not None]
    return {
        "views": len(mine),
        "visitors": len({d["visitor"] for d in mine}),   # codes change every day: 3 days count 3 times
        "site": len({d["visitor"] for d in docs if on_site(d)}),
        "app": len({d["visitor"] for d in docs if not on_site(d)}),
        "opens": sum(1 for d in docs if d.get("entry") and not on_site(d)),
        "to_app": len(to_app),
        "to_site": len(to_site),
        "visits": len(parts),
        "pages_per_visit": round(len(mine) / len(parts), 1) if parts else 0,
        "seconds": round(_mean(lengths)) if lengths else None,
        "single": _percent(sum(map(_single, parts)), len(parts)) if parts else None,
    }


def series(docs: list, field: str, keys: Iterable) -> list:
    views, people = Counter(), defaultdict(set)
    for d in docs:
        views[d[field]] += 1
        people[d[field]].add(d["visitor"])
    return [{"key": str(k), "visitors": len(people[k]), "views": views[k]} for k in keys]


def by_weekday(docs: list, start: date, end: date) -> list:
    """Average per Monday, per Tuesday... of the days really recorded. Key 0 is Monday."""
    days = Counter((start + timedelta(days=i)).weekday() for i in range((end - start).days + 1))
    views, people = Counter(), defaultdict(set)
    for d in docs:
        w = date.fromisoformat(d["day"]).weekday()
        views[w] += 1
        people[w].add(d["visitor"])
    return [{"key": str(w), "visitors": round(len(people[w]) / days[w], 1) if days[w] else 0,
             "views": round(views[w] / days[w], 1) if days[w] else 0} for w in range(7)]


def _rows(counter: Counter, limit: int) -> list:
    return [{"key": k, "count": n} for k, n in sorted(counter.items(), key=lambda x: (-x[1], str(x[0])))[:limit]]


def _channel(source: str) -> str:
    return next((c for c, names in CHANNELS.items() if source in names), "Altri siti")


def _leaving(visits: list, area: str, names: dict, now: datetime) -> list:
    """Per page: how many visits passed there and how many ended there."""
    seen, left, seconds, scroll = Counter(), Counter(), defaultdict(list), defaultdict(list)
    for v in visits:
        part = in_area(v, area)
        if not part:
            continue
        for d in part:
            if d.get("seconds") is not None:
                seconds[d["screen"]].append(d["seconds"])
            if d.get("scroll") is not None:
                scroll[d["screen"]].append(d["scroll"])
        if now - _end(v[-1]) < GAP:
            continue                     # still here
        for s in {d["screen"] for d in part}:
            seen[s] += 1
        if part[-1] is v[-1]:            # who goes from the site to the app has not left
            left[part[-1]["screen"]] += 1
    out = []
    for s in {*seen, *seconds}:
        sec, scr = _mean(seconds[s]), _mean(scroll[s])
        out.append({"key": s, "label": names.get(s, s), "visits": seen[s], "left": left[s], "percent": _percent(left[s], seen[s]),
                    "seconds": None if sec is None else round(sec), "scroll": None if scr is None else round(scr)})
    return sorted(out, key=lambda r: (-r["left"], -r["visits"], r["label"]))


def _steps(docs: list, area: str) -> list:
    """How far visitors get. Each step counts the visitors of the first one who did that too."""
    def who(test) -> set:
        return {d["visitor"] for d in docs if test(d)}
    site, app = who(on_site), who(lambda d: not on_site(d))
    if area == "site":
        steps = [("Aprono il sito", site), ("Guardano eventi o articoli", who(lambda d: d["screen"] in ("site-list", "site-event", "site-article", "site-feasts"))),
                 ("Passano alla web app", _passed(docs)[0])]
    elif area == "app":
        steps = [("Aprono la web app", app), ("Aprono la scheda di un evento o di un luogo", who(lambda d: d["screen"] in ("event", "poi"))),
                 ("Toccano un link o condividono", who(lambda d: not on_site(d) and d.get("actions"))), ("Arrivano alla pagina di accesso", who(lambda d: d["screen"] == "auth"))]
    else:
        return []
    return [{"key": label, "count": len(people & steps[0][1])} for label, people in steps]


def summary(docs: list, area: str, names: dict, now: datetime) -> dict:
    visits = sessions_of(docs)
    parts = [p for p in (in_area(v, area) for v in visits) if p]
    mine = in_area(docs, area)

    def of_visits(field: str, limit: int) -> list:
        return _rows(Counter(x for p in parts if (x := next((d[field] for d in p if d.get(field)), None))), limit)

    sources = Counter()
    for p in parts:
        if source := next((d["source"] for d in p if d.get("source")), None):
            sources[_OLD_NAMES.get(source, source)] += 1
    channels = Counter()
    for source, n in sources.items():
        channels[_channel(source)] += n

    flows = Counter((a["screen"], b["screen"]) for p in parts for a, b in zip(p, p[1:]) if a["screen"] != b["screen"])
    stays = Counter()
    for s in map(_seconds, parts):
        if s is not None:
            stays[next(label for top, label in STAYS if top is None or s < top)] += 1
    loads = [d["load_ms"] for d in mine if d.get("load_ms")]
    broken = Counter(d["screen"] for d in mine if d.get("errors"))

    def named(rows: list) -> list:
        return [{**r, "label": names.get(r["key"], r["key"])} for r in rows]

    return {
        "screens": named(_rows(Counter(d["screen"] for d in mine), 12)),
        "first_pages": named(_rows(Counter(p[0]["screen"] for p in parts), 8)),
        "leaving": _leaving(visits, area, names, now)[:12],
        "flows": [{"key": f"{a}>{b}", "label": f"{names.get(a, a)} → {names.get(b, b)}", "count": n}
                  for (a, b), n in sorted(flows.items(), key=lambda x: (-x[1], x[0]))[:10]],
        "stays": [{"key": label, "count": stays[label]} for _, label in STAYS] if stays else [],
        "steps": _steps(docs, area),
        "actions": _rows(Counter(a for d in mine for a in d.get("actions") or []), 12),
        "sources": _rows(sources, 12),
        "channels": _rows(channels, 8),
        "campaigns": of_visits("campaign", 10),
        "devices": of_visits("device", 3),
        "systems": of_visits("system", 6),
        "browsers": of_visits("browser", 8),
        "languages": of_visits("lang", 8),
        "countries": of_visits("country", 10),
        "loading": {"seconds": round(median(loads) / 1000, 1), "slow": _percent(sum(x > SLOW_MS for x in loads), len(loads)), "count": len(loads)} if loads else None,
        "problems": named(_rows(broken, 8)),
    }

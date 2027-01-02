"""The same event often reaches the web app from two sources, or twice from one: only one card is shown."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from poster_text import fold

TZ = ZoneInfo("Europe/Rome")
_STOP = {"con", "del", "della", "dei", "delle", "dell", "per", "una", "uno", "nel", "nella", "alla", "allo", "and", "the", "cinema", "teatro", "sala", "via", "piazza",
         "sardegna", "italia", "sardigna", "programmazione", "evento", "eventi", "capodanno", "concerto", "festa", "mostra"}


def _words(text) -> frozenset:
    return frozenset(w for w in re.findall(r"[a-z0-9]+", fold(str(text or ""))) if len(w) > 2 and w not in _STOP)


def _card(d: dict, now: str) -> dict:
    start = str(d.get("start_datetime") or "")
    place = _words(d.get("location_name")) | _words(re.sub(r"\d{5}", " ", str(d.get("address_complete") or "")))
    try:
        local = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(TZ)
        day, time = local.date().isoformat(), local.strftime("%H:%M")
    except ValueError:
        day, time = start[:10], ""
    return {"day": "on" if start < now else day, "time": "" if time == "00:00" else time, "venue": _words(d.get("location_name")), "place": place,
            "title": _words(d.get("title_it")), "raw": fold(str(d.get("title_it") or ""))}


def _twins(a: dict, b: dict) -> bool:
    if a["time"] and b["time"] and a["time"] != b["time"]:
        return False
    if not (a["venue"] & b["venue"]):
        return False
    x, y = a["title"] - a["place"] - b["place"], b["title"] - a["place"] - b["place"]
    if not x or not y:
        return a["raw"] == b["raw"]
    if x <= y or y <= x:
        return True
    # two headlines for one evening: same hall, same minute, at least two words of the title in common
    return bool(a["time"]) and a["time"] == b["time"] and a["day"] != "on" and len(a["venue"] & b["venue"]) >= 2 and len(x & y) >= 2


def one_card_each(docs: list, now: str) -> list:
    """The list without twins, in the same order. Of two cards the one that says more stays."""
    groups, drop = {}, set()
    for i, d in enumerate(docs):
        card = _card(d, now)
        group = groups.setdefault(card["day"], [])
        for k, (j, other) in enumerate(group):
            if _twins(card, other):
                worse = i if len(d.get("description_it") or "") <= len(docs[j].get("description_it") or "") else j
                drop.add(worse)
                if worse == j:
                    group[k] = (i, card)
                break
        else:
            group.append((i, card))
    return [d for i, d in enumerate(docs) if i not in drop]

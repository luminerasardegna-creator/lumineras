"""The itinerary without AI: used when Gemini is late or does not answer, so that whoever asks always gets a plan.
Only real events and places, chosen by interests, day and distance."""
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from core import haversine_km
from search_words import plain, word_rx, words_of

_ROME = ZoneInfo("Europe/Rome")
_SLOTS = ["Mattina", "Pomeriggio", "Aperitivo", "Sera"]
_NEAR_KM = 40
_SUMMARY = {
    "it": "Eventi e luoghi vicini tra loro, scelti in base alle date e ai tuoi gusti.",
    "en": "Events and places close to each other, chosen for your dates and tastes.",
    "de": "Events und Orte nah beieinander, passend zu deinen Daten und Vorlieben.",
    "fr": "Des événements et des lieux proches les uns des autres, selon tes dates et tes goûts.",
    "es": "Eventos y lugares cercanos entre sí, según tus fechas y tus gustos.",
}


def _when(value):
    try:
        d = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=_ROME) if d.tzinfo is None else d.astimezone(_ROME)


def _score(text: str, interests: list) -> int:
    text = plain(text)
    return sum(1 for w in interests if re.search(r"\b" + word_rx(w), text))


def _slot(start) -> str:
    if start.hour < 12:
        return "Mattina"
    return "Pomeriggio" if start.hour < 17 else "Aperitivo" if start.hour < 19 else "Sera"


def plan_without_ai(events: list, places: list, *, days: int, start: str = None, interests: str = "", moods=(), lang: str = "it") -> dict:
    wanted = words_of(interests) if interests else []
    first = _when(start).date() if _when(start) else datetime.now(_ROME).date()
    stops = []
    for e in events:
        s = _when(e.get("start_datetime"))
        if s and e.get("latitude") is not None and e.get("longitude") is not None:
            title = e.get(f"title_{lang}") or e.get("title_it") or ""
            score = _score(f'{title} {e.get("description_it") or ""}', wanted) + len(set(moods or ()) & set(e.get("mood_ids") or []))
            stops.append({"kind": "event", "it": e, "title": title, "from": s, "to": max(s, _when(e.get("end_datetime")) or s), "score": score})
    for p in places:
        score = _score(" ".join(str(p.get(k) or "") for k in ("name", "themes", "kind", "description")), wanted)
        stops.append({"kind": "place", "it": p, "title": p["name"], "score": score})

    used, steps = set(), []
    for n in range(days):
        day = first + timedelta(days=n)
        steps += _one_day(stops, used, day, n + 1)
    return {"summary": _SUMMARY.get(lang, _SUMMARY["it"]) if steps else "", "itinerary": steps}


def _one_day(stops: list, used: set, day: date, number: int) -> list:
    free = [s for s in stops if s["it"]["id"] not in used and (s["kind"] == "place" or s["from"].date() <= day <= s["to"].date())]
    if not free:
        return []
    today = lambda s: s["kind"] == "event" and s["from"].date() == day   # starts this very day: it has its own time
    # the day is built around the stop closest to the tastes, better if it happens only then
    heart = max(free, key=lambda s: (s["score"], today(s), s["kind"] == "event"))
    km = lambda s: haversine_km(heart["it"]["latitude"], heart["it"]["longitude"], s["it"]["latitude"], s["it"]["longitude"])
    near = sorted((s for s in free if km(s) <= _NEAR_KM), key=lambda s: (-s["score"], not today(s), km(s)))
    near.remove(heart)
    if heart["kind"] == "place":   # at least one event in the day, when there is one nearby
        near.sort(key=lambda s, one=next((x for x in near if x["kind"] == "event"), None): s is not one)
    taken, titles = {}, set()
    for s in [heart] + near:
        if s["title"] in titles:
            continue
        if s["kind"] == "event" and today(s) and s["from"].hour:
            slots = [_slot(s["from"])]
        else:
            slots = _SLOTS[:2]   # places, exhibitions, events without a time: during the day
        slot = next((x for x in slots if x not in taken), None)
        if slot:
            taken[slot] = s
            titles.add(s["title"])
            used.add(s["it"]["id"])
    out = []
    for slot in _SLOTS:
        s = taken.get(slot)
        if not s:
            continue
        it = s["it"]
        if s["kind"] == "event":
            text = it.get("location_name") or it.get("city") or ""
            if today(s) and s["from"].hour:
                text = " · ".join(x for x in (text, f'{s["from"]:%H:%M}') if x)
        else:
            text = (it.get("description") or it.get("city") or "")[:200]
        out.append({"day": number, "time": slot, "event_id": it["id"] if s["kind"] == "event" else None,
                    "place_id": it["id"] if s["kind"] == "place" else None, "title": s["title"], "description": text})
    return out

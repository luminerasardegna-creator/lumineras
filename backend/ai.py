"""Gemini AI utilities: one-shot ask, JSON extraction, upcoming-events context builders."""
import re
import uuid
from datetime import datetime, timedelta, timezone
from core import db, log, AI_ENABLED, haversine_km
from llm import llm_ask
from towns import TOWNS

# --------------------- AI Features (Gemini) ---------------------

_LANG_NAME = {"it": "Italian", "en": "English", "de": "German", "fr": "French", "es": "Spanish"}


async def _gemini_ask(system: str, prompt: str, session_prefix: str = "ai", seconds: tuple = None, model: str = None) -> str:
    """One-shot AI call (own Gemini key, see llm.py). Returns "" on any failure."""
    if not AI_ENABLED:
        return ""
    try:
        return await llm_ask(system, prompt, session_prefix=session_prefix, seconds=seconds, model=model)
    except Exception as e:
        log.warning(f"gemini ask ({session_prefix}): {e}")
        return ""


def _extract_json(txt: str):
    import json
    txt = re.sub(r"^```(?:json)?", "", (txt or "").strip()).strip()
    txt = re.sub(r"```$", "", txt).strip()
    m = re.search(r"[\[{][\s\S]*[\]}]", txt)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


_CITY_COORDS = {
    "cagliari": (39.2238, 9.1217), "sassari": (40.7259, 8.5557), "nuoro": (40.3209, 9.3297),
    "oristano": (39.9037, 8.5917), "olbia": (40.9234, 9.4964), "alghero": (40.5589, 8.3190),
}
for _name, _la, _lo in TOWNS:
    _CITY_COORDS.setdefault(_name.lower(), (_la, _lo))


def city_coords(city):
    return _CITY_COORDS.get((city or "").strip().lower())


async def _upcoming_events_near(lat, lon, radius_km=80, city=None, mood_id=None, limit=40, start_date=None, days=None, prefer_moods=None, center=None):
    """Events happening in a time window (default: the next 10 days).
    start_date ("YYYY-MM-DD", Rome day) + days choose the window; events already running
    (started before, still on) count too. With a city: events whose place names it, or within 25 km of it.
    prefer_moods: events of these categories come first (the others stay, so the list is never empty)."""
    from zoneinfo import ZoneInfo
    rome = ZoneInfo("Europe/Rome")
    now = datetime.now(timezone.utc)
    w_start, w_end = now, now + timedelta(days=10)
    if start_date:
        try:
            d0 = datetime.fromisoformat(start_date[:10]).replace(tzinfo=rome)
            w_start = max(now, d0)
            w_end = d0 + timedelta(days=max(1, days or 1))
        except Exception:
            pass
    q = {"status": "approved", "source_name": {"$not": {"$regex": r"^(BoxOffice|Orientare)"}},
         "start_datetime": {"$lte": w_end.isoformat()},
         "$and": [{"$or": [
             {"start_datetime": {"$gte": w_start.isoformat()}},
             {"end_datetime": {"$gte": w_start.isoformat()}},
         ]}]}
    if mood_id:
        q["mood_ids"] = mood_id
    city_c = center or city_coords(city)
    if city:
        rx = {"$regex": r"\b" + re.escape(city.strip()), "$options": "i"}
        ors = [{"location_name": rx}, {"address_complete": rx}, {"city": rx}, {"title_it": rx}]
        if city_c:
            la, lo = city_c
            ors.append({"latitude": {"$gte": la - 0.23, "$lte": la + 0.23}, "longitude": {"$gte": lo - 0.3, "$lte": lo + 0.3}})
        q["$and"].append({"$or": ors})
    docs = await db.events.find(q, {"_id": 0}).sort("start_datetime", 1).to_list(400)
    out = []
    for d in docs:
        # long events (exhibitions...) that end well after the window are fine; drop those that ended already
        if lat is not None and lon is not None and not city:
            try:
                dist = haversine_km(lat, lon, d["latitude"], d["longitude"])
            except Exception:
                continue
            if dist > radius_km:
                continue
            d["distance_km"] = round(dist, 1)
        elif city_c and d.get("latitude") is not None:
            try:
                d["distance_km"] = round(haversine_km(city_c[0], city_c[1], d["latitude"], d["longitude"]), 1)
            except Exception:
                pass
        out.append(d)
    if any(x.get("distance_km") is not None for x in out):
        out.sort(key=lambda x: x.get("distance_km") if x.get("distance_km") is not None else 999)
    if prefer_moods:
        out.sort(key=lambda x: not _is_preferred(x, prefer_moods))
    return out[:limit]


def _is_preferred(event, moods) -> bool:
    return bool(set(event.get("mood_ids") or []) & set(moods or []))


def _events_brief(events, lang="it", prefer_moods=None):
    lines = []
    for e in events:
        title = e.get(f"title_{lang}") or e.get("title_it")
        dt = (e.get("start_datetime") or "")[:16].replace("T", " ")
        if e.get("end_datetime") and (e.get("end_datetime") or "")[:10] != (e.get("start_datetime") or "")[:10]:
            dt += f' → {(e.get("end_datetime") or "")[:10]} (più giorni)'
        price = "gratis" if e.get("is_free") else (f'{e.get("price")}€' if e.get("price") else "")
        lines.append(f'- id={e["id"]} | "{title}" | {e.get("location_name","")} | {dt} | {price}' + (" | [preferito]" if _is_preferred(e, prefer_moods) else ""))
    return "\n".join(lines)


"""Gemini AI utilities: one-shot ask, JSON extraction, upcoming-events context builders."""
import re
import uuid
from datetime import datetime, timedelta, timezone
from core import db, log, AI_ENABLED, haversine_km
from llm import llm_ask

# --------------------- AI Features (Gemini) ---------------------

_LANG_NAME = {"it": "Italian", "en": "English", "de": "German", "fr": "French", "es": "Spanish"}


async def _gemini_ask(system: str, prompt: str, session_prefix: str = "ai") -> str:
    """One-shot AI call (own Gemini key, see llm.py). Returns "" on any failure."""
    if not AI_ENABLED:
        return ""
    try:
        return await llm_ask(system, prompt, session_prefix=session_prefix)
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


async def _upcoming_events_near(lat, lon, radius_km=80, city=None, mood_id=None, limit=40):
    q = {"status": "approved", "source_name": {"$not": {"$regex": r"^(BoxOffice|Orientare)"}}}
    now = datetime.now(timezone.utc)
    q["start_datetime"] = {"$gte": now.isoformat(), "$lte": (now + timedelta(days=10)).isoformat()}
    if mood_id:
        q["mood_ids"] = mood_id
    if city:
        rx = {"$regex": city, "$options": "i"}
        q["$or"] = [{"location_name": rx}, {"address_complete": rx}, {"city": rx}]
    docs = await db.events.find(q, {"_id": 0}).sort("start_datetime", 1).to_list(300)
    out = []
    for d in docs:
        if lat is not None and lon is not None and not city:
            dist = haversine_km(lat, lon, d["latitude"], d["longitude"])
            if dist > radius_km:
                continue
            d["distance_km"] = round(dist, 1)
        out.append(d)
    if lat is not None and lon is not None:
        out.sort(key=lambda x: x.get("distance_km") or 0)
    return out[:limit]


def _events_brief(events, lang="it"):
    lines = []
    for e in events:
        title = e.get(f"title_{lang}") or e.get("title_it")
        dt = (e.get("start_datetime") or "")[:16].replace("T", " ")
        price = "gratis" if e.get("is_free") else (f'{e.get("price")}€' if e.get("price") else "")
        lines.append(f'- id={e["id"]} | "{title}" | {e.get("location_name","")} | {dt} | {price}')
    return "\n".join(lines)


"""Anonymous visit counter for the admin dashboard.

Nothing is stored on the visitor's device and no IP, user id or e-mail is saved: a visitor is a hash
of IP + browser made with a random key that changes every day and is deleted afterwards, so the same
person cannot be followed from one day to the next.
"""
import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

from seo_layout import FIXED, LANGS, LIST, ONE
from core import db, get_current_user_optional, log, require_admin

router = APIRouter()
ROME = ZoneInfo("Europe/Rome")
KEEP_DAYS = 100          # raw visits are deleted by MongoDB after this many days
ACTIVE_MINUTES = 30
MAX_PER_MINUTE = 60      # per visitor: anything above is a script, not a person

# first part of the address -> name shown in the dashboard. Addresses not listed here are ignored.
SCREENS = {
    "intro": "Benvenuto", "discover": "Scopri (home)", "map": "Mappa", "mesa": "Sa Mesa",
    "percorsi": "Percorsi", "sostenibile": "Sostenibile", "profile": "Profilo", "event": "Scheda evento",
    "poi": "Scheda luogo", "itinerario": "Scheda itinerario", "oggi": "Oggi in zona", "utente": "Profilo utente", "community": "Community",
    "feste": "Feste", "itinerari": "Itinerari", "cultura": "Cultura", "museums": "Musei",
    "assistant": "Assistente", "itinerary": "Crea itinerario", "aziende": "Aziende", "classifica": "Classifica",
    "contest": "Contest", "missione": "Missione", "auth": "Accesso", "favorites": "Preferiti",
    "my-favorites": "I miei preferiti", "my-itineraries": "I miei itinerari", "my-tables": "I miei tavoli",
    "notifications": "Notifiche", "create-event": "Crea evento", "create-mesa": "Crea tavolo",
}
# pages of the public site, kept apart from the screens of the app
SITE_SCREENS = {
    "site-home": "Sito: home", "site-list": "Sito: elenchi eventi", "site-event": "Sito: scheda evento", "site-article": "Sito: articoli",
    "site-feasts": "Sito: feste dell'anno", "site-about": "Sito: chi siamo", "site-publish": "Sito: pubblica un evento", "site-privacy": "Sito: privacy",
}
_ON_SITE = {"$regex": "^site-"}
_BOT = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|headless|lighthouse|curl|python|monitor|uptime", re.I)
_ITEM = re.compile(r"^[\w.-]{1,80}$")
_SOURCES = [
    ("Instagram", re.compile(r"instagram", re.I)),
    ("Facebook", re.compile(r"facebook|\bfb\b|fbclid", re.I)),
    ("WhatsApp", re.compile(r"whatsapp|wa\.me", re.I)),
    ("Google", re.compile(r"google", re.I)),
    ("TikTok", re.compile(r"tiktok", re.I)),
    ("Bing", re.compile(r"bing\.com", re.I)),
]


class VisitIn(BaseModel):
    path: str = Field(max_length=300)
    site: bool = False                        # True from luminerasardegna.it, False from the app
    entry: bool = False                       # True for the first screen after opening the app
    referrer: str = Field("", max_length=1000)
    utm_source: str = Field("", max_length=60)


def parse_path(path: str) -> Optional[tuple]:
    """'/event/abc' -> ('event', 'abc'). None when it is not one of the public screens."""
    parts = [p for p in path.split("?")[0].split("#")[0].split("/") if p]
    if not parts or parts[0] not in SCREENS:
        return None
    item = parts[1] if len(parts) > 1 and _ITEM.match(parts[1]) else None
    return parts[0], item


def parse_site(path: str) -> Optional[tuple]:
    """'/en/event/title/abc' -> ('site-event', 'abc'). The same page in five languages counts as one."""
    parts = [p for p in path.split("?")[0].split("#")[0].split("/") if p]
    lang = parts.pop(0) if parts and parts[0] in LANGS and parts[0] != "it" else "it"
    if not parts or parts == ["index.html"]:
        return "site-home", None
    first, item = parts[0], parts[-1] if len(parts) > 1 and _ITEM.match(parts[-1]) else None
    if first == ONE[lang]:
        return ("site-event", item) if len(parts) == 3 and item else None
    if first == LIST[lang]:
        return "site-list", item
    if first == "privacy.html":
        return "site-privacy", None
    page = next((k for k, v in FIXED.items() if v[lang] == first), None)
    return ("site-article" if page == "articles" else f"site-{page}", item) if page else None


def visit_source(referrer: str, utm: str, ua: str, own_host: str = "") -> str:
    try:
        host = (urlsplit(referrer).hostname or "").lower()
    except ValueError:
        host = ""
    for text in (utm, host):
        for name, rx in _SOURCES:
            if text and rx.search(text):
                return name
    # Instagram and Facebook open links in their own browser, often without saying where from
    if "Instagram" in ua:
        return "Instagram"
    if "FBAN" in ua or "FBAV" in ua:
        return "Facebook"
    if not host:
        return "Diretto"
    if host == own_host:
        return "Link condiviso"               # our own /api/share/... pages
    return host.removeprefix("www.")[:60]


def device_of(ua: str) -> str:
    if re.search(r"ipad|tablet", ua, re.I) or ("Android" in ua and "Mobile" not in ua and "okhttp" not in ua):
        return "Tablet"
    return "Telefono" if re.search(r"mobi|iphone|android|okhttp|cfnetwork", ua, re.I) else "Computer"


_salt: tuple = ("", b"")


async def _daily_salt(day: str) -> bytes:
    """Kept in the database so that a server restart does not count everybody twice."""
    global _salt
    if _salt[0] != day:
        d = await db.visit_salts.find_one_and_update(
            {"_id": day},
            {"$setOnInsert": {"salt": secrets.token_hex(32), "expires_at": datetime.now(timezone.utc) + timedelta(days=2)}},
            upsert=True, return_document=ReturnDocument.AFTER)
        _salt = (day, d["salt"].encode())
    return _salt[1]


_minute: int = 0
_hits: dict = defaultdict(int)


def _too_many(visitor: str) -> bool:
    global _minute
    m = int(time.time() // 60)
    if m != _minute:
        _minute = m
        _hits.clear()
    _hits[visitor] += 1
    return _hits[visitor] > MAX_PER_MINUTE


@router.post("/visits", status_code=204)
async def record_visit(body: VisitIn, request: Request, user: Optional[dict] = Depends(get_current_user_optional)):
    ua = request.headers.get("user-agent", "")
    screen = parse_site(body.path) if body.site else parse_path(body.path)
    if not screen or not ua or _BOT.search(ua) or (user and user.get("role") == "admin"):
        return
    fwd = request.headers.get("x-forwarded-for", "")
    ip = fwd.split(",")[0].strip() or (request.client.host if request.client else "")
    now = datetime.now(timezone.utc)
    local = now.astimezone(ROME)
    day = local.strftime("%Y-%m-%d")
    try:
        visitor = hmac.new(await _daily_salt(day), f"{ip}|{ua}".encode(), hashlib.sha256).hexdigest()[:20]
        if _too_many(visitor):
            return
        doc = {"at": now, "day": day, "hour": local.hour, "visitor": visitor, "screen": screen[0],
               "device": device_of(ua), "entry": body.entry}
        if screen[1]:
            doc["item"] = screen[1]
        if body.entry:
            doc["source"] = visit_source(body.referrer, body.utm_source, ua, request.url.hostname or "")
        await db.visits.insert_one(doc)
    except Exception as e:
        log.warning(f"visit not recorded: {e}")   # counting must never disturb the visitor


async def _count_by(match: dict, field: str, limit: int = 10) -> list:
    rows = await db.visits.aggregate([
        {"$match": match}, {"$group": {"_id": f"${field}", "n": {"$sum": 1}}},
        {"$sort": {"n": -1, "_id": 1}}, {"$limit": limit},
    ]).to_list(limit)
    return [{"key": r["_id"], "count": r["n"]} for r in rows]


async def _totals(match: dict) -> dict:
    views = await db.visits.count_documents(match)
    opens = await db.visits.count_documents({**match, "entry": True, "screen": {"$not": _ON_SITE}})
    site = len(await db.visits.distinct("visitor", {**match, "screen": _ON_SITE}))
    # hashes change every day: someone who comes back on 3 days counts 3 times
    visitors = len(await db.visits.distinct("visitor", match))
    return {"views": views, "opens": opens, "visitors": visitors, "site": site}


async def _series(match: dict, field: str) -> dict:
    rows = await db.visits.aggregate([
        {"$match": match},
        {"$group": {"_id": {"k": f"${field}", "v": "$visitor"}, "n": {"$sum": 1}}},
        {"$group": {"_id": "$_id.k", "visitors": {"$sum": 1}, "views": {"$sum": "$n"}}},
    ]).to_list(400)
    return {r["_id"]: {"visitors": r["visitors"], "views": r["views"]} for r in rows}


async def _top_items(match: dict, screen, collection, title: str) -> list:
    rows = await _count_by({**match, "screen": screen, "item": {"$exists": True}}, "item", 30)
    docs = await collection.find({"id": {"$in": [r["key"] for r in rows]}}, {"_id": 0, "id": 1, title: 1, "city": 1, "location_name": 1}).to_list(30)
    by_id = {d["id"]: d for d in docs}
    return [{"id": r["key"], "label": by_id[r["key"]].get(title) or "", "place": by_id[r["key"]].get("city") or by_id[r["key"]].get("location_name") or "",
             "count": r["count"]} for r in rows if r["key"] in by_id][:8]


@router.get("/admin/visits")
async def visits_dashboard(days: Literal["1", "7", "30", "90"] = Query("7"), _: dict = Depends(require_admin)):
    n = int(days)
    now = datetime.now(timezone.utc)
    midnight = now.astimezone(ROME).replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(days=n - 1)
    match = {"at": {"$gte": start}}
    first = await db.visits.find_one({}, {"_id": 0, "at": 1}, sort=[("at", 1)])
    first_at = first["at"].replace(tzinfo=timezone.utc) if first else None

    # previous period up to the same time of day, only when it was fully recorded
    prev_start = start - timedelta(days=n)
    previous = None
    if first_at and first_at.astimezone(ROME).date() <= prev_start.date() and 2 * n <= KEEP_DAYS:
        previous = await _totals({"at": {"$gte": prev_start, "$lt": now - timedelta(days=n)}})

    by_hour = await _series(match, "hour")
    empty = {"visitors": 0, "views": 0}
    if n == 1:
        series = [{"key": str(h), **by_hour.get(h, empty)} for h in range(24)]
    else:
        by_day = await _series(match, "day")
        keys = [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n)]
        series = [{"key": k, **by_day.get(k, empty)} for k in keys]

    return {
        "days": n,
        "since": first_at.isoformat() if first_at else None,
        "active_minutes": ACTIVE_MINUTES,
        "active_now": len(await db.visits.distinct("visitor", {"at": {"$gte": now - timedelta(minutes=ACTIVE_MINUTES)}})),
        "totals": await _totals(match),
        "previous": previous,
        "new_users": await db.users.count_documents({"created_at": {"$gte": start.astimezone(timezone.utc).isoformat()}}),
        "series": series,
        "hours": [{"key": str(h), **by_hour.get(h, empty)} for h in range(24)],
        "screens": [{**r, "label": {**SCREENS, **SITE_SCREENS}.get(r["key"], r["key"])} for r in await _count_by(match, "screen")],
        "events": await _top_items(match, {"$in": ["event", "site-event"]}, db.events, "title_it"),
        "places": await _top_items(match, "poi", db.pois, "name"),
        "sources": await _count_by({**match, "entry": True}, "source", 8),
        "devices": await _count_by({**match, "entry": True}, "device", 3),
    }


async def init_visits():
    try:
        await db.visits.create_index("at", expireAfterSeconds=KEEP_DAYS * 86400)
        await db.visit_salts.create_index("expires_at", expireAfterSeconds=0)
    except Exception as e:
        log.warning(f"visits index: {e}")

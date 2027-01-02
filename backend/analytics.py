"""Anonymous visit counter for the admin dashboard.

Nothing is stored on the visitor's device and no IP, user id or e-mail is saved: a visitor is a hash
of IP + browser made with a random key that changes every day and is deleted afterwards, so the same
person cannot be followed from one day to the next. Of the browser only its name, system and language
are kept, of the place only the country. How visits are read for the dashboard: visit_stats.py.
"""
import asyncio
import hashlib
import hmac
import re
import secrets
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field, ValidationError
from pymongo import ReturnDocument

from seo_layout import FIXED, LANGS, LIST, ONE, FLAT
from core import db, get_current_user_optional, log, require_admin
from visit_stats import by_weekday, in_area, series, sessions_of, summary, totals

router = APIRouter()
ROME = ZoneInfo("Europe/Rome")
KEEP_DAYS = 100          # raw visits are deleted by MongoDB after this many days
ACTIVE_MINUTES = 30
MAX_PER_MINUTE = 60      # per visitor: anything above is a script, not a person

# first part of the address -> name shown in the dashboard. Addresses not listed here are ignored.
SCREENS = {
    "intro": "Benvenuto", "discover": "Scopri (home)", "map": "Mappa", "mesa": "Sa Mesa",
    "percorsi": "Percorsi", "sostenibile": "Luoghi accesi", "profile": "Profilo", "event": "Scheda evento",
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
    "site-feasts": "Sito: feste dell'anno", "site-how": "Sito: come funziona", "site-about": "Sito: chi siamo", "site-publish": "Sito: pubblica un evento", "site-privacy": "Sito: privacy", "site-link": "Sito: link per Instagram",
}
_FLAT = {v: k for k, v in FLAT.items()}
_BOT = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|headless|lighthouse|curl|python|monitor|uptime", re.I)
_ITEM = re.compile(r"^[\w.-]{1,80}$")
_SOURCES = [(name, re.compile(rx, re.I)) for name, rx in (
    ("Link condiviso", r"^link-(tavolo|evento|itinerario)$"),   # what people share: its page is on the site address
    ("Sito Lumi", r"^(www\.)?luminerasardegna\.it$"), ("Web app Lumi", r"^lumi\.luminerasardegna\.it$"),
    ("ChatGPT", r"chatgpt|openai"), ("Perplexity", r"perplexity"), ("Gemini", r"gemini\.google|^gemini$"),
    ("Copilot", r"copilot"), ("Claude", r"claude\.ai|^claude$"),
    ("Instagram", r"instagram"), ("Facebook", r"facebook|\bfb\b|fbclid"), ("WhatsApp", r"whatsapp|wa\.me"),
    ("Google", r"google"), ("TikTok", r"tiktok"), ("Bing", r"bing\.com|^bing$"), ("DuckDuckGo", r"duckduckgo"),
    ("Yahoo", r"\byahoo\b"), ("Ecosia", r"ecosia"), ("YouTube", r"youtube|youtu\.be"), ("Telegram", r"telegram|^t\.me$"),
    ("X", r"^(t\.co|x\.com|twitter|(www\.)?twitter\.com)$"), ("LinkedIn", r"linkedin|lnkd\.in"),
    ("Pinterest", r"pinterest"), ("Threads", r"threads\.(net|com)|^threads$"),
)]
SIGNAL_HOURS = 6         # a page can still send its reading time this long after it was opened
MAX_SECONDS = 3600       # a page left open on a desk is not being read for hours
MAX_ACTIONS = 30         # per page


class VisitIn(BaseModel):
    path: str = Field(max_length=300)
    site: bool = False                        # True from luminerasardegna.it, False from the app
    entry: bool = False                       # True for the first screen after opening the app
    referrer: str = Field("", max_length=1000)
    utm_source: str = Field("", max_length=60)
    utm_campaign: str = Field("", max_length=60)


class SignalIn(BaseModel):
    """What happened on a page after it was opened. Sent when the page is left or a link is touched."""
    path: str = Field(max_length=300)
    site: bool = False
    seconds: int = Field(0, ge=0)             # time the page was really on the screen
    scroll: Optional[int] = Field(None, ge=0, le=100)
    load_ms: Optional[int] = Field(None, ge=0, le=120_000)
    errors: int = Field(0, ge=0, le=1000)
    action: Optional[Literal["link", "share", "download", "phone", "mail"]] = None
    target: str = Field("", max_length=100)   # only the name of the site a link leads to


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
    if lang == "it" and len(parts) == 1 and first in _FLAT:
        return "site-list", _FLAT[first]
    if first == "link":
        return "site-link", None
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


def browser_of(ua: str) -> str:
    for name, rx in (("Instagram", "Instagram"), ("Facebook", "FBAN|FBAV"), ("TikTok", "musical_ly|TikTok|BytedanceWebview"),
                     ("Edge", "Edg"), ("Samsung Internet", "SamsungBrowser"), ("Opera", r"OPR/|OPT/"), ("Firefox", "Firefox|FxiOS"),
                     ("Chrome", "Chrome|CriOS"), ("Safari", "Safari")):
        if re.search(rx, ua):
            return name
    return "Altro"


def system_of(ua: str) -> str:
    for name, rx in (("iPhone e iPad", "iPhone|iPad|iPod"), ("Android", "Android|okhttp"), ("Windows", "Windows"),
                     ("Mac", "Macintosh"), ("Linux", "Linux|CrOS")):
        if re.search(rx, ua):
            return name
    return "Altro"


def language_of(header: str) -> str:
    m = re.match(r"\s*([a-z]{2,3})\b", header or "", re.I)
    return m.group(1).lower() if m else ""


def action_of(kind: str, target: str) -> Optional[str]:
    """('link', 'wa.me') -> 'WhatsApp'. None for links that stay on the same site."""
    if kind != "link":
        return {"share": "Condivisione", "download": "Immagine o file scaricato", "phone": "Telefono", "mail": "Email"}[kind]
    host = target.lower().removeprefix("www.")
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        return None
    if host == "lumi.luminerasardegna.it":
        return "Web app Lumi"
    if host == "luminerasardegna.it":
        return "Sito Lumi"
    if host in ("wa.me", "api.whatsapp.com"):
        return "WhatsApp"
    if host in ("openstreetmap.org", "maps.google.com", "maps.app.goo.gl", "maps.apple.com"):
        return "Mappa e indicazioni"
    return "Instagram" if host == "instagram.com" else host[:60]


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


async def _visitor(request: Request, ua: str, day: str) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    ip = fwd.split(",")[0].strip() or (request.client.host if request.client else "")
    return hmac.new(await _daily_salt(day), f"{ip}|{ua}".encode(), hashlib.sha256).hexdigest()[:20]


@router.post("/visits", status_code=204)
async def record_visit(body: VisitIn, request: Request, user: Optional[dict] = Depends(get_current_user_optional)):
    ua = request.headers.get("user-agent", "")
    screen = parse_site(body.path) if body.site else parse_path(body.path)
    if not screen or not ua or _BOT.search(ua) or (user and user.get("role") == "admin"):
        return
    now = datetime.now(timezone.utc)
    local = now.astimezone(ROME)
    day = local.strftime("%Y-%m-%d")
    try:
        visitor = await _visitor(request, ua, day)
        if _too_many(visitor):
            return
        doc = {"at": now, "day": day, "hour": local.hour, "visitor": visitor, "screen": screen[0],
               "device": device_of(ua), "browser": browser_of(ua), "system": system_of(ua), "entry": body.entry}
        if lang := language_of(request.headers.get("accept-language", "")):
            doc["lang"] = lang
        # added by the network in front of the server, when it does; XX and T1 mean unknown
        country = request.headers.get("cf-ipcountry", "").upper()
        if re.fullmatch(r"[A-Z]{2}", country) and country != "XX":
            doc["country"] = country
        if screen[1]:
            doc["item"] = screen[1]
        if body.entry:
            doc["source"] = visit_source(body.referrer, body.utm_source, ua, request.url.hostname or "")
            if body.utm_campaign:
                doc["campaign"] = body.utm_campaign
        await db.visits.insert_one(doc)
    except Exception as e:
        log.warning(f"visit not recorded: {e}")   # counting must never disturb the visitor


@router.post("/visits/signal", status_code=204)
async def record_signal(request: Request):
    """Reading time and links touched, added to the visit already counted. The body is plain text because
    browsers let a page that is closing send only that kind of request to another domain."""
    ua = request.headers.get("user-agent", "")
    raw = b""
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > 2000:
            return
    try:
        body = SignalIn.model_validate_json(raw)
    except ValidationError:
        return
    screen = parse_site(body.path) if body.site else parse_path(body.path)
    if not screen or not ua or _BOT.search(ua):
        return
    now = datetime.now(timezone.utc)
    try:
        visitor = await _visitor(request, ua, now.astimezone(ROME).strftime("%Y-%m-%d"))
        if _too_many(f"signal:{visitor}"):
            return
        # admins and unknown pages have no visit to update, so nothing is written for them
        visit = await db.visits.find_one(
            {"visitor": visitor, "screen": screen[0], "item": screen[1], "at": {"$gte": now - timedelta(hours=SIGNAL_HOURS)}},
            {"actions": 1}, sort=[("at", -1)])
        if not visit:
            return
        most = {"seconds": min(body.seconds, MAX_SECONDS), "errors": body.errors}
        if body.scroll is not None:
            most["scroll"] = body.scroll
        change: dict = {"$max": most}
        if body.load_ms:
            change["$set"] = {"load_ms": body.load_ms}
        action = action_of(body.action, body.target) if body.action else None
        if action and len(visit.get("actions") or []) < MAX_ACTIONS:
            change["$push"] = {"actions": action}
        await db.visits.update_one({"_id": visit["_id"]}, change)
    except Exception as e:
        log.warning(f"signal not recorded: {e}")


async def _top_items(docs: list, screens: tuple, collection, title: str) -> list:
    rows = Counter(d["item"] for d in docs if d.get("item") and d["screen"] in screens).most_common(30)
    found = await collection.find({"id": {"$in": [k for k, _ in rows]}}, {"_id": 0, "id": 1, title: 1, "city": 1, "location_name": 1}).to_list(30)
    by_id = {d["id"]: d for d in found}
    return [{"id": k, "label": by_id[k].get(title) or "", "place": by_id[k].get("city") or by_id[k].get("location_name") or "",
             "count": n} for k, n in rows if k in by_id][:8]


async def _done_in_app(start: datetime) -> list:
    """Things people saved in the app. Dates are stored as text in these collections."""
    since = {"created_at": {"$gte": start.astimezone(timezone.utc).isoformat()}}
    rows = []
    for label, coll in (("Nuovi iscritti", db.users), ("Preferiti salvati", db.favorites), ("Itinerari salvati", db.itineraries),
                        ("Tavolate create", db.mesa), ("Richieste di aziende", db.partner_leads)):
        rows.append({"key": label, "count": await coll.count_documents(since)})
    return rows


_FIELDS = ("at", "day", "hour", "visitor", "screen", "item", "device", "browser", "system", "lang", "country", "entry", "source",
           "campaign", "seconds", "scroll", "load_ms", "errors", "actions")


@router.get("/admin/visits")
async def visits_dashboard(days: Literal["1", "7", "30", "90"] = Query("7"), area: Literal["all", "site", "app"] = Query("all"),
                           _: dict = Depends(require_admin)):
    n = int(days)
    now = datetime.now(timezone.utc)
    midnight = now.astimezone(ROME).replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(days=n - 1)
    first = await db.visits.find_one({}, {"_id": 0, "at": 1}, sort=[("at", 1)])
    first_at = first["at"].replace(tzinfo=timezone.utc) if first else None
    detailed = await db.visits.find_one({"browser": {"$exists": True}}, {"_id": 0, "at": 1}, sort=[("at", 1)])

    # previous period up to the same time of day, only when it was fully recorded
    prev_start = start - timedelta(days=n)
    compare = bool(first_at and first_at.astimezone(ROME).date() <= prev_start.date() and 2 * n <= KEEP_DAYS)
    rows = await db.visits.find({"at": {"$gte": prev_start if compare else start}},
                                {"_id": 0, **dict.fromkeys(_FIELDS, 1)}).to_list(None)
    for d in rows:
        d["at"] = d["at"].replace(tzinfo=timezone.utc)
    current = [d for d in rows if d["at"] >= start]
    names = {**SCREENS, **SITE_SCREENS}

    def read() -> dict:      # plain counting, away from the loop that answers the other requests
        docs = in_area(current, area)
        recorded_from = max(start, first_at).astimezone(ROME).date() if first_at else start.date()
        out = {"totals": totals(current, sessions_of(current), area), "previous": None, "docs": docs,
               "active_now": len({d["visitor"] for d in docs if d["at"] >= now - timedelta(minutes=ACTIVE_MINUTES)}),
               "hours": series(docs, "hour", range(24)),
               "weekdays": by_weekday(docs, recorded_from, now.astimezone(ROME).date()),
               **summary(current, area, names, now)}
        if compare:
            before = [d for d in rows if d["at"] < now - timedelta(days=n) and d["at"] < start]
            out["previous"] = totals(before, sessions_of(before), area)
        keys = [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n)]
        out["series"] = out["hours"] if n == 1 else series(docs, "day", keys)
        return out

    out = await asyncio.to_thread(read)
    docs = out.pop("docs")
    done = await _done_in_app(start)
    return {
        "days": n,
        "area": area,
        "since": first_at.isoformat() if first_at else None,
        "detailed_since": detailed["at"].replace(tzinfo=timezone.utc).isoformat() if detailed else None,   # reading times, languages...
        "active_minutes": ACTIVE_MINUTES,
        "new_users": done[0]["count"],
        "done": done,
        "events": await _top_items(docs, ("event", "site-event"), db.events, "title_it"),
        "places": await _top_items(docs, ("poi",), db.pois, "name"),
        **out,
    }


async def init_visits():
    try:
        await db.visits.create_index("at", expireAfterSeconds=KEEP_DAYS * 86400)
        await db.visits.create_index([("visitor", 1), ("at", -1)])
        await db.visit_salts.create_index("expires_at", expireAfterSeconds=0)
    except Exception as e:
        log.warning(f"visits index: {e}")

"""Weekly recap: every event of the next seven days in a town (comune), in a province or in the whole island.

Shown in the home and in the app page /settimana/<zone>, and drawn as pictures for Instagram by recap_card.py.
Zones: "sardegna", "provincia-<key>" (see AREAS) or the name of a comune ("olbia", "quartu-sant-elena").
"""
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Response
from fastapi.concurrency import run_in_threadpool

from comuni import COMUNI_POS
from core import db, haversine_km
from poster_text import _ALSO_WORDS, _TOWN_RX, _TOWNS, fold
from scraping import is_placeholder_image

router = APIRouter()
TZ = ZoneInfo("Europe/Rome")
DAYS = 7
HOME_MIN = 5   # a town gets its own recap in the home from this many events
MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
WEEKDAYS = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]

AREAS = {
    "sassari": "Provincia di Sassari",
    "gallura": "Gallura",
    "nuoro": "Provincia di Nuoro",
    "ogliastra": "Ogliastra",
    "oristano": "Provincia di Oristano",
    "medio-campidano": "Medio Campidano",
    "sulcis": "Sulcis Iglesiente",
    "cagliari": "Provincia di Cagliari",
}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(name)).strip("-")


SLUGS = {slug(n): n for n in COMUNI_POS}

# --------------------- which comune an event belongs to ---------------------

_STREET_BEFORE = re.compile(r"(?:\b(?:via|viale|piazza|piazzale|piazzetta|p\.zza|corso|largo|vicolo|strada|rione|bosco di|monte)\s+(?:\S+\s+)?)$")


# coordinates given to imported events whose place was not found on the map (they only look like Alghero)
_UNKNOWN = (40.558, 8.318)


def _exact(text: str):
    """A piece of the address that is just the name of a town: "Via Lido 20, l'Alguer/Alghero, Tàttari/Sassari" -> Alghero."""
    for piece in re.split(r"[,()/]|\s[-–|]\s", text or ""):
        f = fold(re.sub(r"\b\d{5}\b", "", piece))
        f = re.sub(r"^comune di ", "", f).strip()
        if f in _TOWNS:
            return _TOWNS[f]
    return None


def _inside(text: str):
    """A town named inside a longer text ("Museo MAN Nuoro"), not as the name of a street ("Via Sassari")."""
    t, found = fold(text), None
    for m in _TOWN_RX.finditer(t):
        if m[1] not in _ALSO_WORDS and not _STREET_BEFORE.search(t[:m.start()]):
            found = _TOWNS[m[1]]
    return found


def _in_title(title: str):
    t, found = fold(title), None
    for m in _TOWN_RX.finditer(t):
        if m[1] not in _ALSO_WORDS and re.search(r"(?:\ba|\bad|\bdi)\s+$", t[:m.start()]):
            found = _TOWNS[m[1]]
    return found


def comune_of(ev: dict):
    """The town of an event: from its address, its place, its title, and only then from its coordinates."""
    address, place, title = ev.get("address_complete") or "", ev.get("location_name") or "", ev.get("title_it") or ""
    town = _exact(address) or _exact(place) or _inside(address) or _inside(place) or _in_title(title)
    # some sources write their own town in the address: the title and the place together win over it
    said = _in_title(title)
    if town and said and said != town and (fold(place) in _TOWNS or said == _inside(place)):
        return said
    if town:
        return town
    town = _inside(ev.get("source_name")) or _inside(title) or _in_title(ev.get("description_it"))
    if town:
        return town
    lat, lon = ev.get("latitude"), ev.get("longitude")
    if (lat, lon) == _UNKNOWN:
        return None
    if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        return None
    name, km = min(((n, haversine_km(lat, lon, p[1], p[2])) for n, p in COMUNI_POS.items()), key=lambda x: x[1])
    return name if km <= 15 else None


# --------------------- the list of the week ---------------------

_NOT_EVENTS = re.compile(r"info ?point|orari del periodo|\bproiezione\b", re.I)
_CINEMA = re.compile(r"cinema|cityplex", re.I)
_DUP_STOP = set("il lo la gli le un una e ed di a da in con su per al allo alla del dello della dei dal dalla nel nella the concerto live evento eventi "
                "natale capodanno festa tutti gran grande musica spettacolo mostra laboratorio laboratori visita visite party christmas xmas gospel".split())


def _dt(value):
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=TZ)).astimezone(TZ)


def nice_title(title: str, town: str = None) -> str:
    """Title for a list: no shouting capitals, and no "a Sassari" at the end in the recap of Sassari."""
    t = " ".join((title or "").split())
    if t.isupper() and (" " in t or len(t) > 14):
        small = {"e", "di", "a", "da", "in", "con", "su", "per", "il", "la", "del", "della", "dei", "al", "alla"}
        t = " ".join(w.lower() if i and w.lower() in small else (w if re.search(r"\d", w) else w.capitalize()) for i, w in enumerate(t.split()))
    if town:
        short = re.sub(rf"(?:\s*[,–-]\s*|\s+(?:a|ad|di)\s+){re.escape(town)}\s*$", "", t, flags=re.I).strip(" ,–-")
        if len(short) >= 6:
            t = short
    return t


_IG_RX = re.compile(r"^https?://(?:www\.|m\.)?instagram\.com/([A-Za-z0-9._]{2,30})/?(?:[?#].*)?$", re.I)
_IG_PAGES = {"explore", "reels", "stories", "accounts", "direct", "p", "tv", "reel", "luminerasardegna"}  # not profiles, or our own


def instagram_of(d: dict) -> list:
    """Instagram profiles linked by the event card: only the ones written there, never guessed from the names."""
    out = []
    for url in (d.get("ticket_link"), d.get("source_url")):
        m = _IG_RX.match(str(url or "").strip())
        handle = m[1].lower() if m else None
        if handle and handle not in _IG_PAGES and handle not in out:
            out.append(handle)
    return out


def _words(e: dict) -> frozenset:
    town = set(re.findall(r"[a-z0-9]+", fold(e["town"] or "")))
    return frozenset(w for w in re.findall(r"[a-z0-9]+", fold(e["title"])) if len(w) > 2 and w not in _DUP_STOP and w not in town)


def _same(a: dict, b: dict) -> bool:
    """The same event arrived from two sources: same town and day, compatible time, one title inside the other."""
    if a["town"] != b["town"] or a["day"] != b["day"]:
        return False
    if a["time"] and b["time"] and a["time"] != b["time"]:
        return False
    x, y = _words(a), _words(b)
    if not x or not y:
        return fold(a["title"]) == fold(b["title"])
    return x <= y or y <= x


def week_of(docs: list, now: datetime) -> list:
    """Events of the next seven days: day (ISO, None = on all week), time, title, town, place, until."""
    first, last = now.date(), now.date() + timedelta(days=DAYS - 1)
    out = []
    for d in docs:
        start, end = _dt(d.get("start_datetime")), _dt(d.get("end_datetime")) if d.get("end_datetime") else None
        title = d.get("title_it") or ""
        if not start or not title or start.date() > last:
            continue
        if _NOT_EVENTS.search(title) or _CINEMA.search(str(d.get("source_name") or "")):
            continue  # the films of the cinemas and the notices are not events of the week
        no_time = (start.hour, start.minute) == (0, 0)
        # a night out that ends at 2 is still one evening
        last_day = (end - timedelta(hours=6)).date() if end and end > start else start.date()
        long = last_day > start.date()
        if long:
            if end < now:
                continue
        elif start.date() < first or (not no_time and max(end or start, start + timedelta(hours=2)) < now):
            continue
        # imported cards that started "now" carry the minute of the import, not a real time
        fake = long and start.minute % 5 != 0
        img = d.get("image_url")
        out.append({
            "id": d.get("id"),
            "title": " ".join(title.split()),
            "town": comune_of(d),
            "place": " ".join((d.get("location_name") or "").split()),
            "day": None if start.date() < first else start.date().isoformat(),
            "time": "" if no_time or fake or start.date() < first else start.strftime("%H:%M"),
            "until": last_day.isoformat() if long else None,
            "image_url": None if is_placeholder_image(img) else img,
            "mood_ids": d.get("mood_ids") or [],
            "is_free": bool(d.get("is_free")),
            "instagram": instagram_of(d),
        })
    out.sort(key=lambda e: (e["day"] or "9999", e["until"] or "" if not e["day"] else "", e["time"] or "99:99", e["title"]))
    keep = []
    for e in out:
        twin = next((k for k in keep if _same(k, e)), None)
        if twin is None:
            keep.append(e)
            continue
        twin["instagram"] = e["instagram"] = list(dict.fromkeys(twin["instagram"] + e["instagram"]))
        if len(e["title"]) > len(twin["title"]) or (e["image_url"] and not twin["image_url"]):
            better = {**twin, **{k: v for k, v in e.items() if v}}
            keep[keep.index(twin)] = better
    return keep


_cache = {"at": 0.0, "day": None, "events": []}


async def _week() -> tuple:
    """(first day, events) of the whole island, kept for two minutes: the home asks for it at every opening."""
    now = datetime.now(TZ)
    if _cache["day"] == now.date() and time.monotonic() - _cache["at"] < 120:
        return now.date(), _cache["events"]
    # dates are stored as text with different offsets: a day of margin here, the exact check in week_of
    lo, hi = (now.date() - timedelta(days=1)).isoformat(), (now.date() + timedelta(days=DAYS + 1)).isoformat()
    docs = await db.events.find(
        {"status": "approved", "source_name": {"$not": {"$regex": r"^(BoxOffice|Orientare)"}},
         "start_datetime": {"$lt": hi}, "$or": [{"start_datetime": {"$gte": lo}}, {"end_datetime": {"$gte": lo}}]},
        {"_id": 0, "id": 1, "title_it": 1, "description_it": 1, "start_datetime": 1, "end_datetime": 1, "location_name": 1, "address_complete": 1,
         "latitude": 1, "longitude": 1, "image_url": 1, "mood_ids": 1, "is_free": 1, "source_name": 1,
         "ticket_link": 1, "source_url": 1}).to_list(5000)
    events = await run_in_threadpool(week_of, docs, now)
    _cache.update(at=time.monotonic(), day=now.date(), events=events)
    return now.date(), events


def in_zone(events: list, zone: str) -> tuple:
    """(name, events) of a zone; the name is None when the zone does not exist."""
    if zone == "sardegna":
        return "Sardegna", events
    if zone.startswith("provincia-") and zone[10:] in AREAS:
        area = zone[10:]
        return AREAS[area], [e for e in events if e["town"] and COMUNI_POS[e["town"]][0] == area]
    town = SLUGS.get(zone)
    if not town:
        return None, []
    return town, [{**e, "title": nice_title(e["title"], town)} for e in events if e["town"] == town]


def dates_label(first: date) -> str:
    last = first + timedelta(days=DAYS - 1)
    if first.month == last.month:
        return f"{first.day} – {last.day} {MONTHS[last.month - 1]}"
    return f"{first.day} {MONTHS[first.month - 1]} – {last.day} {MONTHS[last.month - 1]}"


async def _zone(zone: str) -> dict:
    first, events = await _week()
    name, mine = in_zone(events, zone)
    if not name:
        raise HTTPException(404, "Zona non trovata")
    kind = "sardegna" if zone == "sardegna" else "provincia" if zone.startswith("provincia-") else "comune"
    return {"zone": zone, "name": name, "kind": kind, "first": first, "dates": dates_label(first),
            "events": [{**e, "title": nice_title(e["title"])} for e in mine]}


@router.get("/recap")
async def recap_zones():
    """Zones with a recap this week, the fullest first: towns with at least HOME_MIN events, and the provinces."""
    first, events = await _week()
    towns, areas = {}, {}
    for e in events:
        if e["town"]:
            towns[e["town"]] = towns.get(e["town"], 0) + 1
            area = COMUNI_POS[e["town"]][0]
            areas[area] = areas.get(area, 0) + 1
    return {
        "dates": dates_label(first), "total": len(events),
        "towns": [{"zone": slug(n), "name": n, "count": c} for n, c in sorted(towns.items(), key=lambda x: (-x[1], x[0])) if c >= HOME_MIN],
        "areas": [{"zone": f"provincia-{a}", "name": AREAS[a], "count": c} for a, c in sorted(areas.items(), key=lambda x: (-x[1], x[0]))],
    }


@router.get("/recap/{zone}")
async def recap_zone(zone: str):
    """The week of a zone for the app page, with the number of pictures ready to share
    and, for each story picture, the Instagram profiles to tag (those of the events drawn on it)."""
    from recap_card import pages_of, tags_of
    data = await _zone(zone)
    n = await run_in_threadpool(lambda: len(pages_of(data, "post"))) if data["events"] else 0
    tags = await run_in_threadpool(lambda: tags_of(pages_of(data, "story")))
    return {**data, "first": data["first"].isoformat(), "pictures": n, "story_tags": tags}


@router.get("/share/recap/{zone}/{kind}-{page}.jpg")
async def recap_picture(zone: str, kind: str, page: int):
    """Picture number `page` (from 1) of the recap: "post" is 1080x1350, "story" is 1080x1920."""
    from recap_card import SIZES, pages_of, render_page
    if kind not in SIZES:
        raise HTTPException(404, "Immagine non trovata")
    data = await _zone(zone)
    pages = await run_in_threadpool(pages_of, data, kind)
    if not 1 <= page <= len(pages):
        raise HTTPException(404, "Immagine non trovata")
    jpg = await run_in_threadpool(render_page, data, pages, page - 1, kind)
    return Response(content=jpg, media_type="image/jpeg", headers={"Cache-Control": "no-cache"})

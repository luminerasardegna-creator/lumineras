"""Scraping & AI extraction helpers: geocoding, URL fetching, AI event parsing, draft building."""
import re
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Optional
from core import db, log, AI_ENABLED, haversine_km
from llm import llm_ask


def is_public_url(url: str) -> bool:
    """SSRF guard: allow only http(s) URLs whose host resolves exclusively to public IPs."""
    import ipaddress
    import socket
    from urllib.parse import urlparse
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        for info in socket.getaddrinfo(p.hostname, None):
            if not ipaddress.ip_address(info[4][0]).is_global:
                return False
        return True
    except Exception:
        return False

# --------------------- Social AI Import ---------------------

async def _geocode(query: str) -> Optional[dict]:
    """Return {lat, lon, display_name} for a place query via Nominatim, or None."""
    import httpx
    if not query:
        return None
    try:
        async with httpx.AsyncClient(timeout=8.0) as h:
            r = await h.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": query, "format": "json", "limit": 1, "countrycodes": "it"},
                headers={"User-Agent": "LUMI-App/1.0"},
            )
            if r.status_code != 200:
                return None
            data = r.json()
            if not data:
                return None
            it = data[0]
            return {"lat": float(it["lat"]), "lon": float(it["lon"]), "display_name": it.get("display_name", query)}
    except Exception:
        return None


async def _fetch_url_meta(url: str, max_chars: int = 6000, html: Optional[str] = None) -> dict:
    """Fetch a public URL (or read `html`, when the page was already downloaded) and return {text, image, images}.
    - image: og:image / twitter:image (page-level, used as fallback)
    - images: list of {url, alt} content images (absolute URLs) for per-event matching"""
    import httpx
    from urllib.parse import urljoin
    out = {"text": "", "image": None, "images": []}
    if html is None and not is_public_url(url):
        return out
    try:
        if html is None:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as h:
                r = await h.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return out
            html = r.text
        if html:
            # og:image / twitter:image
            for pat in [
                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
            ]:
                mm = re.search(pat, html, re.IGNORECASE)
                if mm:
                    out["image"] = urljoin(url, mm.group(1).strip())
                    break
            # content images with alt/title (for per-event image matching)
            imgs, seen = [], set()
            for m in re.finditer(r'<img\b[^>]*>', html, re.IGNORECASE):
                tag = m.group(0)
                srcm = re.search(r'(?:data-src|data-lazy-src|data-original|src)=["\']([^"\']+)["\']', tag, re.IGNORECASE)
                if not srcm:
                    continue
                src = srcm.group(1).strip()
                low = src.lower()
                if src.startswith("data:") or any(b in low for b in ["logo", "icon", "sprite", "placeholder", "avatar", "favicon", ".svg", "blank.gif", "spacer", "pixel"]):
                    continue
                absu = urljoin(url, src)
                if absu in seen:
                    continue
                seen.add(absu)
                altm = re.search(r'alt=["\']([^"\']*)["\']', tag, re.IGNORECASE)
                titlem = re.search(r'title=["\']([^"\']*)["\']', tag, re.IGNORECASE)
                alt = ((altm.group(1) if altm else "") or (titlem.group(1) if titlem else "")).strip()
                imgs.append({"url": absu, "alt": alt})
                if len(imgs) >= 40:
                    break
            out["images"] = imgs
            if out["image"] is None and imgs:
                out["image"] = imgs[0]["url"]
            text = re.sub(r"<script[\s\S]*?</script>", " ", html)
            text = re.sub(r"<style[\s\S]*?</style>", " ", text)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text)
            out["text"] = text[:max_chars]
            return out
    except Exception:
        return out


async def _fetch_url_text(url: str) -> str:
    meta = await _fetch_url_meta(url)
    return meta.get("text", "")


def _clean_image_url(u) -> Optional[str]:
    """Accept only real absolute http(s) image URLs."""
    if not u or not isinstance(u, str):
        return None
    u = u.strip()
    if not u.lower().startswith(("http://", "https://")):
        return None
    if u.lower().startswith("data:") or u.lower().endswith(".svg"):
        return None
    if is_placeholder_image(u):
        return None
    return u


_PLACEHOLDER_HINTS = ("loading", "spinner", "placeholder", "blank.gif", "lazy", "pixel.gif", "spacer", "transparent.gif", "ajax-loader", "foto-generica", "generica-", "-generica")


def is_placeholder_image(u) -> bool:
    """Lazy-loading sites show a 'loading' animation first: that is not the event's picture."""
    name = str(u or "").lower().split("?")[0]
    return any(h in name for h in _PLACEHOLDER_HINTS)


def _image_catalog(images: Optional[list]) -> str:
    """Build an 'IMMAGINI DISPONIBILI' block for the AI to match images to events."""
    if not images:
        return ""
    lines = []
    for i, im in enumerate(images[:40], 1):
        alt = (im.get("alt") or "").strip()[:120]
        lines.append(f'{i}. {im["url"]} — alt: "{alt}"')
    return "\n\nIMMAGINI DISPONIBILI (usa questi URL per image_url, scegli per corrispondenza con il titolo):\n" + "\n".join(lines)


async def _ai_extract_events(source_text: str, moods: list, multiple: bool) -> list:
    """Run the LLM to extract one or many events from raw social text. Returns list of parsed dicts."""
    import json
    mood_menu = ", ".join([f'{m["id"]} = {m["name_it"]}' for m in moods])
    now = datetime.now(timezone.utc)
    event_schema = (
        "{"
        '"title_it": string, '
        '"description_it": string, '
        '"start_datetime": string ISO8601 con timezone (es 2026-07-10T19:00:00+02:00) oppure null, '
        '"end_datetime": string ISO8601 con timezone se l\'evento dura piu giorni o ha un orario di fine (es. mostra "dal 7 novembre al 2 maggio" -> data di fine), altrimenti null, '
        '"location_query": string (nome luogo/indirizzo/citta da geocodificare, includi la citta se nota) oppure null, '
        '"location_name": string (nome breve del luogo) oppure null, '
        '"is_free": boolean, '
        '"price": number oppure null, '
        '"ticket_link": string oppure null, '
        '"image_url": se in fondo al testo trovi un elenco "IMMAGINI DISPONIBILI", scegli l\'URL http(s) la cui didascalia/alt corrisponde meglio al titolo o soggetto dell\'evento (es. locandina del film o foto dell\'evento); usa null se nessuna è pertinente, '
        f'"mood_ids": array di massimo 2 id scelti tra [{mood_menu}], '
        '"time_preset": uno tra ["mattina","pomeriggio","aperitivo","sera","tutto_il_giorno"] oppure null'
        "}"
    )
    if multiple:
        shape = f'un ARRAY JSON di oggetti evento. Ogni oggetto ha questo schema: {event_schema}. Se il testo contiene piu eventi distinti, crea un oggetto per ciascuno.'
    else:
        shape = f'un singolo oggetto JSON con questo schema: {event_schema}'
    system = (
        "Sei un assistente che estrae dettagli di eventi da post social (italiano) e restituisce SOLO JSON valido. "
        "Non inventare informazioni non presenti; usa null se manca un dato. "
        "Estrai SOLO eventi veri: appuntamenti con una data (concerti, spettacoli, sagre, feste, mostre, gare, mercatini...). "
        "NON sono eventi le informazioni turistiche: trasporti, bus, parcheggi, spiagge, luoghi da visitare, monumenti, "
        "ristoranti, attivita' o escursioni senza una data precisa, numeri utili, avvisi e ordinanze del Comune "
        "(chiusure, lavori, sospensioni, scadenze). Ignorali. "
        "Se nel testo non c'e' nessun evento con data, restituisci [] (oppure null se e' richiesto un singolo oggetto). "
        f"La data/ora attuale di riferimento è {now.isoformat()} (fuso UTC). Se il post indica solo un giorno/ora senza anno, assumi la prossima occorrenza futura. "
        f"Restituisci {shape} Rispondi con SOLO il JSON, senza testo aggiuntivo, senza markdown."
    )
    resp = await llm_ask(system, source_text, session_prefix="social")

    txt = (resp or "").strip()
    txt = re.sub(r"^```(?:json)?", "", txt).strip()
    txt = re.sub(r"```$", "", txt).strip()
    if multiple:
        m = re.search(r"\[[\s\S]*\]", txt)
        if not m:
            # maybe single object returned; wrap it
            mo = re.search(r"\{[\s\S]*\}", txt)
            if not mo:
                return []
            try:
                return [json.loads(mo.group(0))]
            except Exception:
                return []
        try:
            arr = json.loads(m.group(0))
            return arr if isinstance(arr, list) else []
        except Exception:
            return []
    else:
        m = re.search(r"\{[\s\S]*\}", txt)
        if not m:
            # an explicit "null"/"[]" means "no event on this page"; an empty answer means the AI failed
            return [None] if txt.lower() in ("null", "[]", "none") else []
        try:
            return [json.loads(m.group(0))]
        except Exception:
            return []


# --------------------- Events deleted by an admin ---------------------
# The full event is kept in `deleted_events`: the automatic imports and the poster seeding check it,
# otherwise a deleted event would come back at the next import or deploy.

async def remember_deleted(event: dict):
    """Call before deleting an event by hand."""
    now = datetime.now(timezone.utc).isoformat()
    await db.deleted_events.update_one({"id": event["id"]}, {"$set": {**event, "deleted_at": now}}, upsert=True)
    # poster events replaced by this one: without it the seeding would put them back
    async for d in db.manual_skipped.find({"duplicate_of": event["id"]}, {"_id": 0, "id": 1}):
        await db.deleted_events.update_one({"id": d["id"]}, {"$set": {"id": d["id"], "twin_of": event["id"], "deleted_at": now}}, upsert=True)


_TITLE_STOP = {"di", "del", "della", "dei", "delle", "il", "la", "le", "lo", "i", "gli", "e", "a", "ad", "con", "per", "in", "al", "alla", "da", "de", "the"}


def _rome_day(v):
    try:
        d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    rome = ZoneInfo("Europe/Rome")
    return (d.replace(tzinfo=rome) if d.tzinfo is None else d.astimezone(rome)).date()


async def was_deleted(title: str, start, end=None, lat: Optional[float] = None, lon: Optional[float] = None,
                      url: Optional[str] = None) -> bool:
    """True when an admin already deleted this event. Same title on other days or in another town is a different event.
    `url`: the event's own page (not a listing page), it recognises the event even if its title was edited."""
    def words(t):
        return set(re.findall(r"\w+", (t or "").lower())) - _TITLE_STOP
    mine, first = words(title), _rome_day(start)
    last = _rome_day(end) or first
    async for c in db.deleted_events.find({"title_it": {"$exists": True}}, {"_id": 0}):
        c_first = _rome_day(c.get("start_datetime"))
        c_last = _rome_day(c.get("end_datetime")) or c_first
        if url and c.get("source_url") == url and c.get("ticket_link") == url:
            # the same page months later is a new edition
            if not first or not c_last or first <= c_last + timedelta(days=60):
                return True
        if not first or not c_first or first > c_last or last < c_first:
            continue
        theirs = words(c.get("title_it"))
        sim = len(mine & theirs) / max(1, len(mine | theirs))
        km = haversine_km(lat, lon, c["latitude"], c["longitude"]) if lat is not None and c.get("latitude") is not None else 0
        if (sim >= 0.6 and km < 30) or (sim >= 0.5 and km < 2 and first == c_first):
            return True
    return False


async def _build_pending_event(parsed: dict, moods: list, admin_id: str, fallback_image: Optional[str] = None,
                               skip_deleted: bool = False, geo: Optional[dict] = None) -> Optional[dict]:
    """Turn a parsed dict into a persisted pending event doc. Geocodes location (unless `geo` is given).
    skip_deleted (automatic imports): returns None for an event an admin already deleted."""
    now = datetime.now(timezone.utc)
    lat, lon, addr = None, None, ""
    geocoded_ok = False
    loc_q = parsed.get("location_query") or parsed.get("location_name")
    if geo or loc_q:
        geo = geo or await _geocode(loc_q)
        if geo:
            lat, lon, addr = geo["lat"], geo["lon"], geo["display_name"]
            geocoded_ok = True
    if lat is None:
        lat, lon = 40.5580, 8.3180
        addr = addr or "Sardegna (da verificare)"

    start_iso = parsed.get("start_datetime")
    try:
        start_dt = datetime.fromisoformat(start_iso.replace("Z", "+00:00")) if start_iso else (now + timedelta(days=1))
    except Exception:
        start_dt = now + timedelta(days=1)
    end_dt = None
    if parsed.get("end_datetime"):
        try:
            end_dt = datetime.fromisoformat(str(parsed["end_datetime"]).replace("Z", "+00:00"))
            if end_dt.tzinfo is None:
                end_dt = end_dt.replace(tzinfo=timezone.utc)
            if end_dt <= start_dt:
                end_dt = None
        except Exception:
            end_dt = None
    if skip_deleted and await was_deleted(parsed.get("title_it") or "", start_dt, end_dt, lat, lon):
        return None

    valid_mood_ids = {m["id"] for m in moods}
    mood_ids = [x for x in (parsed.get("mood_ids") or []) if x in valid_mood_ids][:2]

    is_free = bool(parsed.get("is_free", True))
    price = parsed.get("price")
    eid = str(uuid.uuid4())
    doc = {
        "id": eid,
        "title_it": parsed.get("title_it") or "Evento importato",
        "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
        "description_it": parsed.get("description_it") or "",
        "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
        "start_datetime": start_dt.isoformat(),
        "end_datetime": end_dt.isoformat() if end_dt else None,
        "latitude": lat, "longitude": lon,
        "location_name": parsed.get("location_name") or (loc_q or "Da verificare"),
        "address_complete": addr,
        "is_free": is_free,
        "price": (float(price) if price and not is_free else None),
        "ticket_link": parsed.get("ticket_link"),
        "image_url": _clean_image_url(parsed.get("image_url")) or fallback_image,
        "mood_ids": mood_ids,
        "time_preset": parsed.get("time_preset"),
        "status": "pending",
        "source": "social_import",
        "created_by": admin_id,
        "created_at": now.isoformat(),
    }
    await db.events.insert_one(dict(doc))
    doc.pop("_id", None)
    doc["_geocoded"] = geocoded_ok
    return doc


# --------------------- Import Preview & Confirm (with duplicate detection) ---------------------

async def _find_duplicate(title: str, start_iso: Optional[str], lat: float, lon: float) -> Optional[dict]:
    import re as _re
    from datetime import datetime as _dt
    d = None
    if start_iso:
        try:
            d = _dt.fromisoformat(str(start_iso).replace("Z", "+00:00"))
        except Exception:
            d = None
    tw = set(_re.findall(r"\w+", (title or "").lower()))
    candidates = await db.events.find({"status": {"$in": ["pending", "approved"]}}, {"_id": 0}).to_list(2000)
    for c in candidates:
        cw = set(_re.findall(r"\w+", (c.get("title_it") or "").lower()))
        sim = (len(tw & cw) / max(1, len(tw | cw))) if (tw and cw) else 0
        close = far = False
        if lat and c.get("latitude"):
            km = haversine_km(lat, lon, c["latitude"], c["longitude"])
            close, far = km < 2, km > 20
        same_day = False
        if d and c.get("start_datetime"):
            try:
                cd = _dt.fromisoformat(str(c["start_datetime"]).replace("Z", "+00:00"))
                same_day = cd.date() == d.date()
            except Exception:
                pass
        # a show on tour: same title, another town and another day is another event
        if (sim >= 0.6 and not (far and d and not same_day)) or (close and same_day and sim >= 0.3):
            return {"id": c["id"], "title": c.get("title_it")}
    return None


async def _parsed_to_draft(parsed: dict, moods: list, fallback_image: Optional[str]) -> dict:
    """Build an unsaved draft dict (geocoded) + duplicate flag."""
    now = datetime.now(timezone.utc)
    lat, lon, addr = None, None, ""
    geocoded_ok = False
    loc_q = parsed.get("location_query") or parsed.get("location_name")
    if loc_q:
        geo = await _geocode(loc_q)
        if geo:
            lat, lon, addr = geo["lat"], geo["lon"], geo["display_name"]
            geocoded_ok = True
    if lat is None:
        lat, lon = 40.5580, 8.3180
        addr = addr or "Sardegna (da verificare)"

    start_iso = parsed.get("start_datetime")
    try:
        start_dt = datetime.fromisoformat(start_iso.replace("Z", "+00:00")) if start_iso else (now + timedelta(days=1))
    except Exception:
        start_dt = now + timedelta(days=1)

    valid = {m["id"] for m in moods}
    mood_ids = [x for x in (parsed.get("mood_ids") or []) if x in valid][:2]
    is_free = bool(parsed.get("is_free", True))
    price = parsed.get("price")
    dup = await _find_duplicate(parsed.get("title_it") or "", start_dt.isoformat(), lat, lon)
    return {
        "title_it": parsed.get("title_it") or "Evento importato",
        "description_it": parsed.get("description_it") or "",
        "start_datetime": start_dt.isoformat(),
        "latitude": lat, "longitude": lon,
        "location_name": parsed.get("location_name") or (loc_q or "Da verificare"),
        "address_complete": addr,
        "is_free": is_free,
        "price": (float(price) if price and not is_free else None),
        "ticket_link": parsed.get("ticket_link"),
        "image_url": _clean_image_url(parsed.get("image_url")) or fallback_image,
        "mood_ids": mood_ids,
        "time_preset": parsed.get("time_preset"),
        "geocoded": geocoded_ok,
        "duplicate_of": dup,
    }


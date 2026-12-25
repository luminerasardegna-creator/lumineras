"""Many screenshots of posters at once (admins only), without any AI service.

1. the admin's phone reads the text of each screenshot (frontend/public/ocr/worker.js);
2. POST /admin/screenshots/read turns the texts into event cards to check, joins the screenshots of the same
   event and says which ones LUMI already has. Nothing is saved;
3. POST /admin/screenshots/publish saves one checked card.
"""
import re
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from core import db, haversine_km, require_admin
from importer import _guess_moods, _titles_match
from manual_events import _GENERIC, _same_title, _words
from poster_text import fold, prepare_places, profile_link, read_poster, town_of
from programmes import covers, is_programme, runs, use_single_posters
from scraping import _geocode, was_deleted
from towns import TOWNS

router = APIRouter()
ROME = ZoneInfo("Europe/Rome")
MAX_SHOTS = 40


class Line(BaseModel):
    text: str = Field(max_length=600)
    score: float = 1
    box: List[int] = Field(min_length=4, max_length=4)


class Shot(BaseModel):
    width: int = Field(gt=0, le=20000)
    height: int = Field(gt=0, le=20000)
    lines: List[Line] = Field(default=[], max_length=400)


class ReadIn(BaseModel):
    shots: List[Shot] = Field(min_length=1, max_length=MAX_SHOTS)


class PublishIn(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9-]{8,60}$")  # chosen by the app: sending the same card twice saves it once
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    date: date
    end_date: Optional[date] = None
    time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    place: str = Field(default="", max_length=200)
    address: str = Field(default="", max_length=300)
    town: str = Field(min_length=2, max_length=60)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_free: bool = False
    price: Optional[float] = Field(default=None, ge=0, le=5000)
    image_url: Optional[str] = Field(default=None, pattern=r"^https?://", max_length=1000)
    link: str = Field(default="", max_length=500)  # shown on the event as its page
    text: str = Field(default="", max_length=5000)
    days: List[date] = Field(default=[], max_length=60)  # the days of a programme
    force: bool = False  # the admin saw "already on LUMI" and wants it anyway


def clean_link(v: str) -> Optional[str]:
    """"www.site.it" -> with https://, "@name" -> its Instagram profile. None when empty."""
    v = v.strip()
    if not v:
        return None
    if re.fullmatch(r"@[A-Za-z0-9_.]{2,30}", v):
        return profile_link(v[1:])
    if not re.match(r"https?://", v, re.I):
        v = "https://" + v
    if not re.fullmatch(r"https?://[^\s/?#@:]+\.[a-z]{2,}(:\d+)?([/?#]\S*)?", v, re.I):
        raise HTTPException(422, "Il link non è valido")
    return v


def _when(v):
    try:
        d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.replace(tzinfo=ROME) if d.tzinfo is None else d.astimezone(ROME)


# --------------------- Same event? ---------------------

def _place_key(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", fold(t))


def _same_place(a: dict, b: dict) -> bool:
    # names, not coordinates: many events without a precise address share the centre of the town
    if a.get("town") != b.get("town") or a.get("place") == a.get("town") or b.get("place") == b.get("town"):
        return False
    x, y = _place_key(a.get("place")), _place_key(b.get("place"))
    if not x or not y:
        return False
    short, words = sorted((fold(a["place"]), fold(b["place"])), key=len)
    return x == y or (min(len(x), len(y)) >= 6 and (x in y or y in x)) or (len(short) >= 4 and bool(re.search(rf"\b{re.escape(short)}\b", words)))


_SMALL = {"dell", "della", "delle", "dello", "nell", "nella", "alla", "alle", "sulla", "dalla", "ogni", "fino"}


def _minutes(t: str) -> int:
    return int(t[:2]) * 60 + int(t[3:])


def find_twin(card: dict, events: list) -> Optional[dict]:
    """The event LUMI already has, if any. Titles read from a poster are often incomplete, so the title of the
    stored event is also looked for in the whole text of the poster."""
    if not card.get("date"):
        return None
    first, last = date.fromisoformat(card["date"]), date.fromisoformat(card.get("end_date") or card["date"])
    mine = _words(card.get("title"))
    text = _words(card.get("text")) | mine
    glued = _place_key(f"{card.get('text')} {card.get('account')}")  # "ROMEUGJULIEDDA", "fabrikcagliari"
    town = card.get("town")
    by_text = by_place = None
    for e in events:
        if e["last"] < first or e["first"] > last or (town and e["town"] and town != e["town"]):
            continue
        theirs = _words(e["title"])
        if _same_title(mine, theirs) or _titles_match(card.get("title") or "", e["title"]):
            return e
        joined = _place_key(card.get("title"))  # "SULLAVIA DELLA COMETA"
        if len(joined) >= 12 and joined in _place_key(e["title"]):
            return e
        special = {w for w in theirs - _GENERIC - _words(e["town"]) - _words(e["place"]) if len(w) >= 4 and w not in _SMALL}
        found = [w for w in special if w in text or (len(w) >= 5 and _place_key(w) in glued)]
        if len(found) >= 2 and len(found) / len(special) >= 0.6:
            by_text = by_text or e
        # same place, same day, about the same time: the same evening under another title
        if not by_place and _same_place(card, e):
            t1, t2 = card.get("time"), e["time"]
            if last > first and e["last"] > e["first"]:
                same = first == e["first"] or last == e["last"]
            else:
                same = first == e["first"] and (not t1 or not t2 or abs(_minutes(t1) - _minutes(t2)) <= 90)
            by_place = e if same else None
    return by_text or by_place


async def _stored_events(first: date) -> list:
    since = (first - timedelta(days=1)).isoformat()
    docs = await db.events.find(
        {"status": {"$in": ["pending", "approved"]}, "$or": [{"start_datetime": {"$gte": since}}, {"end_datetime": {"$gte": since}}]},
        {"_id": 0, "id": 1, "title_it": 1, "start_datetime": 1, "end_datetime": 1, "location_name": 1, "address_complete": 1,
         "programme_days": 1, "programme_text": 1, "latitude": 1, "longitude": 1}).to_list(8000)
    out = []
    for d in docs:
        a, b = _when(d.get("start_datetime")), _when(d.get("end_datetime"))
        if not a:
            continue
        if b and b.hour < 6 and b.date() > a.date():
            b -= timedelta(days=1)  # ends in the night: still the evening before
        last = max(b.date() if b else a.date(), a.date())
        out.append({"id": d["id"], "title": d.get("title_it") or "", "first": a.date(), "last": last,
                    "date": a.date().isoformat(), "end_date": last.isoformat(), "days": d.get("programme_days") or [], "text": d.get("programme_text") or "",
                    "time": None if (a.hour, a.minute) == (0, 0) else a.strftime("%H:%M"), "place": d.get("location_name"),
                    "town": town_of(d.get("address_complete")) or town_of(d.get("location_name")),
                    "latitude": d.get("latitude"), "longitude": d.get("longitude")})
    return out


# --------------------- Several screenshots of one event ---------------------

def _close_days(a: dict, b: dict) -> bool:
    if not a["date"] or not b["date"]:
        return False
    return a["date"] <= (b["end_date"] or b["date"]) and b["date"] <= (a["end_date"] or a["date"])


def _one_event(a: dict, b: dict) -> bool:
    if a["town"] and b["town"] and a["town"] != b["town"]:
        return False
    if a["time"] and b["time"] and a["time"] != b["time"]:
        return False
    if is_programme(a) != is_programme(b) and a["date"] and b["date"]:
        # the programme and the poster of one of its days are two cards, unless it is the same writing photographed twice
        x, y = _words(a["text"]), _words(b["text"])
        return min(len(x), len(y)) >= 8 and len(x & y) / len(x | y) >= 0.6
    account = bool(a["account"]) and a["account"] == b["account"]
    title = _same_title(_words(a["title"]), _words(b["title"])) or _titles_match(a["title"], b["title"])
    if a["date"] and a["date"] == b["date"] and a["time"] and a["time"] == b["time"] and _same_place(a, b):
        return True
    if _close_days(a, b):
        no_place = not a["place"] or not b["place"] or a["place"] == a["town"] or b["place"] == b["town"]
        return title or (account and (no_place or _same_place(a, b)))
    if a["date"] and b["date"]:
        return False
    # one of the two has no date: only the next screenshot of the same post
    return (account and abs(a["shots"][-1] - b["shots"][0]) == 1) or (title and account)


def join_cards(cards: list) -> list:
    out = []
    for c in cards:
        twin = next((o for o in out if _one_event(o, c)), None)
        if not twin:
            out.append(c)
            continue

        def worth(x):
            return (bool(x["date"]), bool(x["town"]), x["latitude"] is not None, bool(x["time"]), x["has_poster"])
        best, other = (twin, c) if worth(twin) >= worth(c) else (c, twin)
        new = dict(best)
        if not new["date"]:
            new.update(date=other["date"], end_date=other["end_date"])
        if not new["time"]:
            new.update(time=other["time"], end_time=other["end_time"])
        if not new["place"] or (new["latitude"] is None and other["latitude"] is not None):
            new.update({k: other[k] for k in ("place", "address", "town", "latitude", "longitude")})
        if len(other["description"]) > 1.5 * len(new["description"]):
            new["description"] = other["description"]
        new["is_free"] = best["is_free"] or other["is_free"]
        new["price"] = None if new["is_free"] else best["price"] or other["price"]
        new["title_options"] = list(dict.fromkeys(best["title_options"] + [other["title"]] + other["title_options"]))[:12]
        found = [x["link"] for x in sorted((best, other), key=lambda x: not x["account"]) if x["link"]]
        new["link"] = next((u for u in found if "instagram.com/" not in u), found[0] if found else None)  # a website first
        new["links"] = list(dict.fromkeys(best["links"] + other["links"]))[:6]
        new["days"] = sorted(set(best["days"]) | set(other["days"]))
        new["text"] = (best["text"] + "\n" + other["text"])[:4800]
        new["shots"] = best["shots"] + other["shots"]
        gone = {"Manca la data": new["date"], "Manca l'orario": new["time"], "Manca il paese": new["town"], "Manca il titolo": new["title"]}
        new["warnings"] = [w for w in dict.fromkeys(best["warnings"]) if not gone.get(w)]
        out[out.index(twin)] = new
    return out


def _state(card: dict, today: date) -> str:
    if card.get("covered"):
        return "covered"
    if card["twin"]:
        return "twin"
    if card["date"] and date.fromisoformat(card["end_date"] or card["date"]) < today:
        return "past"
    many = any(w.startswith("Più date") and w.count(",") > 2 for w in card["warnings"])
    odd = any(w.startswith(("Sembra", "Controlla", "Data ricavata", "Cancellato")) for w in card["warnings"])
    return "ready" if card["date"] and card["town"] and card["title"] and not many and not odd else "check"


@router.post("/admin/screenshots/read")
async def read_screenshots(body: ReadIn, _: dict = Depends(require_admin)):
    today = datetime.now(ROME).date()
    known = await db.events.find({"location_name": {"$nin": [None, ""]}, "latitude": {"$ne": None}, "status": {"$ne": "rejected"}},
                                 {"_id": 0, "location_name": 1, "address_complete": 1, "latitude": 1, "longitude": 1, "source": 1}).to_list(12000)
    known.sort(key=lambda d: d.get("source") not in ("manual", "poster_import"))  # checked by hand: better than the sites' ones

    def work():
        places = prepare_places(known)
        cards = []
        for i, s in enumerate(body.shots):
            c = read_poster([ln.model_dump() for ln in s.lines], s.width, s.height, today, places)
            cards.append({**c, "shots": [{"n": i, "crop": c.pop("crop"), "has_poster": c["has_poster"]}]})
        for c in cards:
            c["_shots"], c["shots"] = c["shots"], [c["shots"][0]["n"]]
        info = {c["_shots"][0]["n"]: c.pop("_shots")[0] for c in cards}
        empty = [c["shots"][0] for c in cards if len(c["text"]) < 12]
        joined = join_cards([c for c in cards if len(c["text"]) >= 12])
        for c in joined:
            c["shots"] = [info[n] for n in c["shots"]]
        return joined, empty

    cards, empty = await run_in_threadpool(work)
    stored = await _stored_events(today)
    cards = await run_in_threadpool(use_single_posters, cards, stored, today)
    for c in cards:
        programme = next((e for e in stored if is_programme(e) and covers(c, e)), None)
        skip = set(c.pop("posters_online", [])) | ({programme["id"]} if programme else set())
        twin = await run_in_threadpool(find_twin, c, [e for e in stored if e["id"] not in skip])
        if programme and not twin:
            c["warnings"].append(f"Su Lumi c'è l'elenco \"{programme['title'][:60]}\": per questa giornata lo sostituisce la locandina")
        c["twin"] = {"id": twin["id"], "title": twin["title"]} if twin else None
        if not twin and c["date"] and c["title"] and await was_deleted(c["title"], f"{c['date']}T12:00:00", f"{c['end_date'] or c['date']}T12:00:00",
                                                                      c["latitude"], c["longitude"]):
            c["warnings"].append("Cancellato in passato da LUMI")
        c["state"] = _state(c, today)
        c.pop("has_poster", None)
        c.pop("covered", None)
    return {"cards": cards, "empty": empty}


# --------------------- Publish ---------------------

def _in_sardinia(lat, lon) -> bool:
    return 38.8 <= lat <= 41.35 and 8.0 <= lon <= 9.9


async def _coordinates(body: PublishIn):
    if body.latitude is not None and body.longitude is not None and _in_sardinia(body.latitude, body.longitude):
        return body.latitude, body.longitude
    town = town_of(body.town) or body.town.strip()
    centre = next(((lat, lon) for n, lat, lon in TOWNS if n == town), None)
    if not centre:
        g = await _geocode(f"{town}, Sardegna, Italia")
        centre = (g["lat"], g["lon"]) if g and _in_sardinia(g["lat"], g["lon"]) else None
    for q in dict.fromkeys(x for x in (body.address, body.place) if x and fold(x) != fold(town)):
        g = await _geocode(q if fold(town) in fold(q) else f"{q}, {town}")
        if g and _in_sardinia(g["lat"], g["lon"]) and (not centre or haversine_km(g["lat"], g["lon"], *centre) < 20):
            return g["lat"], g["lon"]
    return centre


@router.post("/admin/screenshots/publish")
async def publish_card(body: PublishIn, admin: dict = Depends(require_admin)):
    eid = f"shot-{body.id}"
    if await db.events.find_one({"id": eid}, {"_id": 0, "id": 1}):
        return {"id": eid}
    last = body.end_date if body.end_date and body.end_date > body.date else body.date
    if last < datetime.now(ROME).date():
        raise HTTPException(422, "La data è già passata")
    link = clean_link(body.link)
    days = sorted({d.isoformat() for d in body.days if body.date <= d <= last}) if last > body.date else []
    card = {**body.model_dump(), "date": body.date.isoformat(), "end_date": last.isoformat(), "days": days}
    stored = await _stored_events(body.date)
    programmes = [e for e in stored if is_programme(e) and covers(card, e)]
    if not body.force:
        twin = find_twin(card, [e for e in stored if e["id"] not in {p["id"] for p in programmes}])
        if twin:
            raise HTTPException(409, f"Già su LUMI: {twin['title']}")
    where = await _coordinates(body)
    if not where:
        raise HTTPException(422, "Paese non trovato in Sardegna")

    start = datetime.combine(body.date, datetime.strptime(body.time or "00:00", "%H:%M").time(), ROME)  # 00:00 = time not given
    end = None
    if last > body.date:
        end = datetime.combine(last, datetime.strptime(body.end_time or "23:59", "%H:%M").time(), ROME)
    elif body.time and body.end_time:
        end = datetime.combine(body.date, datetime.strptime(body.end_time, "%H:%M").time(), ROME)
        if end <= start:
            end = datetime.combine(body.date + timedelta(days=1), end.timetz())
    moods = {m["id"] for m in await db.moods.find({}, {"_id": 0, "id": 1}).to_list(50)}
    town = town_of(body.town) or body.town.strip()
    address = body.address.strip() or body.place.strip()
    if fold(town) not in fold(address):
        address = f"{address}, {town}" if address else town
    doc = {
        "id": eid, "title_it": body.title.strip(), "description_it": body.description.strip(),
        **{f"{f}_{g}": None for f in ("title", "description") for g in ("en", "de", "fr", "es")},
        "start_datetime": start.isoformat(), "end_datetime": end.isoformat() if end else None,
        "latitude": where[0], "longitude": where[1], "location_name": body.place.strip() or town, "address_complete": address,
        "is_free": body.is_free, "price": None if body.is_free else body.price, "ticket_link": link, "image_url": body.image_url,
        "mood_ids": [m for m in _guess_moods(f"{body.title} {body.description} {body.text}") if m in moods][:2], "time_preset": None,
        "status": "approved", "source": "poster_import", "source_name": "Inserito dalla redazione LUMI", "source_url": link,
        "created_by": admin["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        # a programme: the poster of one of its days, published later, takes its place for that day
        **({"programme_days": days, "programme_text": body.text} if len(days) > 1 else {}),
    }
    # upsert: two taps on "Pubblica" at the same moment still give one event
    await db.events.update_one({"id": eid}, {"$setOnInsert": doc}, upsert=True)
    for p in programmes:
        await _take_day_out(p["id"], card["date"])
    return {"id": eid}


async def _take_day_out(eid: str, day: str):
    """The poster of `day` is online: the programme stays only for its other days."""
    d = await db.events.find_one({"id": eid}, {"_id": 0})
    days = (d or {}).get("programme_days") or []
    if day not in days:
        return
    left = runs(days, [x for x in days if x != day])
    if not left:
        await db.events.update_one({"id": eid}, {"$set": {"status": "replaced", "programme_days": []}})
        return
    start, end = _when(d["start_datetime"]), _when(d.get("end_datetime"))
    for i, run in enumerate(left):
        a, b = date.fromisoformat(run[0]), date.fromisoformat(run[-1])
        # the hours of the programme are those of its first and of its last day
        first = start if a == start.date() else datetime.combine(a, datetime.min.time(), ROME)
        finish = end if end and run[-1] == days[-1] and b > a else datetime.combine(b, datetime.max.time().replace(microsecond=0), ROME) if b > a else None
        new = {"start_datetime": first.isoformat(), "end_datetime": finish.isoformat() if finish else None, "programme_days": run}
        if i == 0:
            await db.events.update_one({"id": eid}, {"$set": new})
        else:
            copy = f"{eid}-{run[0]}"
            await db.events.update_one({"id": copy}, {"$setOnInsert": {**d, **new, "id": copy}}, upsert=True)


async def show_hidden_cards() -> int:
    """Events published from screenshots before they had a link were taken off by the "no link" check: publish them again,
    except the ones that have been added again in the meantime."""
    n = 0
    today = datetime.now(ROME).date()
    async for d in db.events.find({"id": {"$regex": "^shot-"}, "status": "no_link", "link_broken": {"$ne": True}}, {"_id": 0}):
        a, b = _when(d.get("start_datetime")), _when(d.get("end_datetime"))
        if not a:
            continue
        card = {"title": d.get("title_it"), "text": d.get("description_it") or "", "account": "", "date": a.date().isoformat(),
                "end_date": max(b.date() if b else a.date(), a.date()).isoformat(), "place": d.get("location_name"),
                "time": None if (a.hour, a.minute) == (0, 0) else a.strftime("%H:%M"), "town": town_of(d.get("address_complete"))}
        if find_twin(card, await _stored_events(min(a.date(), today))):
            continue
        await db.events.update_one({"id": d["id"]}, {"$set": {"status": "approved"}})
        n += 1
    return n


async def tidy_first_uploads() -> int:
    """23/12/2026, asked by the admin: two cards that were on LUMI twice, and wrong readings. The titles are checked,
    so nothing is touched if a card was edited in the meantime."""
    n = 0
    for eid, title, twin in (("shot-mxzc3ppi-kw5wm6xz", "Margherita Riva", "shot-mxzdcfta-lqeqm2mj"),
                             ("shot-mxzdcfta-22lejq5u", "Barbqgia 26", "manual-festande-nuoro-barbagia-winter-26-2026")):
        d = await db.events.find_one({"id": eid, "title_it": title}, {"_id": 0})
        if d and await db.events.find_one({"id": twin, "status": "approved"}, {"_id": 0, "id": 1}):
            # a copy is kept, like for the events deleted in the app
            await db.deleted_events.update_one({"id": eid}, {"$set": {**d, "deleted_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
            await db.events.delete_one({"id": eid})
            n += 1
    d = await db.events.find_one({"id": "shot-mxzd7ugo-bmem0fsr", "title_it": "Abri – Careddu"}, {"_id": 0, "latitude": 1, "longitude": 1})
    if d:
        link = profile_link("santisidoroperfugas")
        new = {"title_it": "Fabrizio Careddu", "location_name": "Piazza Mannu", "address_complete": "Piazza Mannu, Perfugas", "ticket_link": link, "source_url": link}
        g = await _geocode("Piazza Mannu, Perfugas")
        if g and haversine_km(g["lat"], g["lon"], d["latitude"], d["longitude"]) < 5:
            new.update(latitude=g["lat"], longitude=g["lon"])
        for lang in ("en", "de", "fr", "es"):
            new[f"title_{lang}"] = None
        await db.events.update_one({"id": "shot-mxzd7ugo-bmem0fsr"}, {"$set": new})
        n += 1
    # link taken from the post above it
    site = "https://www.vogliotornareneglianni90.it"
    r = await db.events.update_one(
        {"id": "shot-mxzdcfta-7fsqalhv", "title_it": "Voglio Anni Lunapark"},
        {"$set": {"title_it": "Voglio tornare negli anni 90 – Luna Park The Winter Show", "location_name": "Torre Aragonese", "ticket_link": site, "source_url": site,
                  **{f"title_{lang}": None for lang in ("en", "de", "fr", "es")}}})
    n += r.modified_count
    return n

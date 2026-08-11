from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Query, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import math
import uuid
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "168"))
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

app = FastAPI(title="LUMI API")
api = APIRouter(prefix="/api")
bearer = HTTPBearer(auto_error=False)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("lumi")


# --------------------- Models ---------------------

Role = Literal["tourist", "promoter", "admin"]


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str
    role: Role
    language: str = "it"


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1)
    role: Role = "tourist"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class AuthOut(BaseModel):
    token: str
    user: UserPublic


class MoodOut(BaseModel):
    id: str
    slug: str
    name_it: str
    name_en: str
    name_de: str
    icon: str
    color: str


class EventIn(BaseModel):
    title_it: str = Field(min_length=2)
    description_it: str = ""
    start_datetime: datetime
    end_datetime: Optional[datetime] = None
    latitude: float
    longitude: float
    location_name: str
    address_complete: str = ""
    is_free: bool = True
    price: Optional[float] = None
    ticket_link: Optional[str] = None
    image_url: Optional[str] = None
    mood_ids: List[str] = []
    time_preset: Optional[str] = None  # mattina, pomeriggio, aperitivo, sera, tutto_il_giorno


class EventOut(BaseModel):
    id: str
    title_it: str
    title_en: Optional[str] = None
    title_de: Optional[str] = None
    description_it: str = ""
    description_en: Optional[str] = None
    description_de: Optional[str] = None
    start_datetime: datetime
    end_datetime: Optional[datetime] = None
    latitude: float
    longitude: float
    location_name: str
    address_complete: str = ""
    is_free: bool = True
    price: Optional[float] = None
    ticket_link: Optional[str] = None
    image_url: Optional[str] = None
    mood_ids: List[str] = []
    time_preset: Optional[str] = None
    status: Literal["pending", "approved", "rejected"] = "pending"
    distance_km: Optional[float] = None
    created_by: Optional[str] = None
    created_at: datetime
    source_name: Optional[str] = None
    source_url: Optional[str] = None


class POIOut(BaseModel):
    id: str
    name: str
    kind: str  # beach, restaurant, cove, viewpoint
    latitude: float
    longitude: float
    description: str = ""
    image_url: Optional[str] = None
    distance_km: Optional[float] = None


class ModerationDecision(BaseModel):
    action: Literal["approve", "reject"]


class SocialImportIn(BaseModel):
    content: str = Field(min_length=5, description="Raw social post caption/text or a public URL")


class EventEdit(BaseModel):
    title_it: Optional[str] = None
    description_it: Optional[str] = None
    start_datetime: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    address_complete: Optional[str] = None
    is_free: Optional[bool] = None
    price: Optional[float] = None
    ticket_link: Optional[str] = None
    image_url: Optional[str] = None
    mood_ids: Optional[List[str]] = None
    time_preset: Optional[str] = None


class DraftEvent(BaseModel):
    title_it: str = "Evento importato"
    description_it: str = ""
    start_datetime: Optional[datetime] = None
    latitude: float = 40.5580
    longitude: float = 8.3180
    location_name: str = "Da verificare"
    address_complete: str = ""
    is_free: bool = True
    price: Optional[float] = None
    ticket_link: Optional[str] = None
    image_url: Optional[str] = None
    mood_ids: List[str] = []
    time_preset: Optional[str] = None


class ConfirmDraftsIn(BaseModel):
    drafts: List[DraftEvent]


class MesaCreate(BaseModel):
    restaurant_name: str = Field(min_length=1)
    restaurant_lat: float
    restaurant_lon: float
    restaurant_address: str = ""
    datetime: datetime
    seats_total: int = Field(ge=2, le=20)
    note: str = ""


class MesaOut(BaseModel):
    id: str
    restaurant_name: str
    restaurant_lat: float
    restaurant_lon: float
    restaurant_address: str = ""
    datetime: datetime
    seats_total: int
    note: str = ""
    host_id: str
    host_name: str
    attendees: List[dict] = []
    seats_taken: int = 0
    created_at: datetime


# --------------------- Utils ---------------------

def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_token(user_id: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRES_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def get_current_user(cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    if not cred:
        raise HTTPException(status_code=401, detail="Missing token")
    try:
        payload = jwt.decode(cred.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def get_current_user_optional(cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> Optional[dict]:
    if not cred:
        return None
    try:
        return await get_current_user(cred)
    except HTTPException:
        return None


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return user


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _strip_id(doc: dict) -> dict:
    doc.pop("_id", None)
    return doc


# --------------------- Translation ---------------------

async def translate_text(text: str, target_lang: str) -> str:
    """Translate IT -> EN or DE using Emergent LLM (Gemini flash). Returns empty on failure."""
    if not text or not EMERGENT_LLM_KEY:
        return ""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        lang_name = {"en": "English", "de": "German"}.get(target_lang, target_lang)
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"trans-{uuid.uuid4()}",
            system_message=f"You are a professional translator. Translate Italian to {lang_name}. Output ONLY the translation, no explanations, no quotes.",
        ).with_model("gemini", "gemini-2.5-flash-lite")
        resp = await chat.send_message(UserMessage(text=text))
        return (resp or "").strip()
    except Exception as e:
        log.warning(f"translate failed ({target_lang}): {e}")
        return ""


async def translate_event_bg(event_id: str, title_it: str, description_it: str):
    try:
        title_en, title_de, desc_en, desc_de = await asyncio.gather(
            translate_text(title_it, "en"),
            translate_text(title_it, "de"),
            translate_text(description_it, "en") if description_it else asyncio.sleep(0, result=""),
            translate_text(description_it, "de") if description_it else asyncio.sleep(0, result=""),
        )
        await db.events.update_one(
            {"id": event_id},
            {"$set": {
                "title_en": title_en or None,
                "title_de": title_de or None,
                "description_en": desc_en or None,
                "description_de": desc_de or None,
            }},
        )
    except Exception as e:
        log.warning(f"translate_event_bg error: {e}")


# --------------------- Auth ---------------------

@api.post("/auth/register", response_model=AuthOut)
async def register(body: RegisterIn):
    existing = await db.users.find_one({"email": body.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    uid = str(uuid.uuid4())
    user_doc = {
        "id": uid,
        "email": body.email.lower(),
        "name": body.name,
        "role": body.role if body.role in ("tourist", "promoter") else "tourist",
        "password_hash": hash_password(body.password),
        "language": "it",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(user_doc)
    public = UserPublic(id=uid, email=user_doc["email"], name=user_doc["name"], role=user_doc["role"], language="it")
    return AuthOut(token=create_token(uid, user_doc["role"]), user=public)


@api.post("/auth/login", response_model=AuthOut)
async def login(body: LoginIn):
    user = await db.users.find_one({"email": body.email.lower()})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    public = UserPublic(id=user["id"], email=user["email"], name=user["name"], role=user["role"], language=user.get("language", "it"))
    return AuthOut(token=create_token(user["id"], user["role"]), user=public)


@api.get("/auth/me", response_model=UserPublic)
async def me(user: dict = Depends(get_current_user)):
    return UserPublic(id=user["id"], email=user["email"], name=user["name"], role=user["role"], language=user.get("language", "it"))


# --------------------- Moods ---------------------

@api.get("/moods", response_model=List[MoodOut])
async def list_moods():
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    return moods


# --------------------- Events ---------------------

@api.get("/events", response_model=List[EventOut])
async def list_events(
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    radius_km: float = 50,
    mood_id: Optional[str] = None,
    when: Optional[str] = Query(None, description="today, tonight, tomorrow, week, all"),
    status_filter: str = "approved",
):
    q: dict = {}
    if status_filter != "all":
        q["status"] = status_filter
    if mood_id:
        q["mood_ids"] = mood_id

    now = datetime.now(timezone.utc)
    if when == "today":
        end = (now.replace(hour=23, minute=59, second=59))
        q["start_datetime"] = {"$gte": now.isoformat(), "$lte": end.isoformat()}
    elif when == "tonight":
        start = now.replace(hour=18, minute=0, second=0)
        end = now.replace(hour=23, minute=59, second=59) + timedelta(hours=6)
        q["start_datetime"] = {"$gte": start.isoformat(), "$lte": end.isoformat()}
    elif when == "tomorrow":
        start = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0)
        end = start.replace(hour=23, minute=59, second=59)
        q["start_datetime"] = {"$gte": start.isoformat(), "$lte": end.isoformat()}
    elif when == "week":
        end = now + timedelta(days=7)
        q["start_datetime"] = {"$gte": now.isoformat(), "$lte": end.isoformat()}

    docs = await db.events.find(q, {"_id": 0}).sort("start_datetime", 1).to_list(500)

    results = []
    for d in docs:
        if lat is not None and lon is not None:
            dist = haversine_km(lat, lon, d["latitude"], d["longitude"])
            if dist > radius_km:
                continue
            d["distance_km"] = round(dist, 2)
        results.append(d)

    if lat is not None and lon is not None:
        results.sort(key=lambda x: x.get("distance_km") or 0)

    return results


@api.get("/events/{event_id}", response_model=EventOut)
async def get_event(event_id: str, lat: Optional[float] = None, lon: Optional[float] = None):
    d = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Event not found")
    if lat is not None and lon is not None:
        d["distance_km"] = round(haversine_km(lat, lon, d["latitude"], d["longitude"]), 2)
    return d


@api.post("/events", response_model=EventOut)
async def create_event(body: EventIn, background: BackgroundTasks, user: dict = Depends(get_current_user)):
    if len(body.mood_ids) > 2:
        raise HTTPException(400, "Massimo 2 mood per evento")
    eid = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    doc = {
        "id": eid,
        "title_it": body.title_it,
        "title_en": None,
        "title_de": None,
        "description_it": body.description_it,
        "description_en": None,
        "description_de": None,
        "start_datetime": body.start_datetime.isoformat(),
        "end_datetime": body.end_datetime.isoformat() if body.end_datetime else None,
        "latitude": body.latitude,
        "longitude": body.longitude,
        "location_name": body.location_name,
        "address_complete": body.address_complete,
        "is_free": body.is_free,
        "price": body.price if not body.is_free else None,
        "ticket_link": body.ticket_link,
        "image_url": body.image_url,
        "mood_ids": body.mood_ids,
        "time_preset": body.time_preset,
        "status": "approved" if user.get("role") == "admin" else "pending",
        "created_by": user["id"],
        "created_at": now.isoformat(),
    }
    await db.events.insert_one(dict(doc))
    background.add_task(translate_event_bg, eid, body.title_it, body.description_it)
    return doc


@api.get("/events/{event_id}/nearby-pois", response_model=List[POIOut])
async def nearby_pois(event_id: str, radius_km: float = 15):
    ev = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not ev:
        raise HTTPException(404, "Event not found")
    pois = await db.pois.find({}, {"_id": 0}).to_list(500)
    out = []
    for p in pois:
        d = haversine_km(ev["latitude"], ev["longitude"], p["latitude"], p["longitude"])
        if d <= radius_km:
            p["distance_km"] = round(d, 2)
            out.append(p)
    out.sort(key=lambda x: x["distance_km"])
    return out[:8]


# --------------------- Admin ---------------------

@api.get("/admin/events/pending", response_model=List[EventOut])
async def admin_pending(_: dict = Depends(require_admin)):
    docs = await db.events.find({"status": "pending"}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return docs


@api.patch("/admin/events/{event_id}", response_model=EventOut)
async def admin_edit_event(event_id: str, body: EventEdit, background: BackgroundTasks, _: dict = Depends(require_admin)):
    existing = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, "Event not found")

    updates: dict = {}
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        if k == "start_datetime" and v is not None:
            updates[k] = v.isoformat() if hasattr(v, "isoformat") else v
        elif k == "mood_ids" and v is not None:
            updates[k] = v[:2]
        else:
            updates[k] = v

    # keep price consistent with is_free
    is_free = updates.get("is_free", existing.get("is_free"))
    if is_free:
        updates["price"] = None

    title_changed = "title_it" in updates and updates["title_it"] != existing.get("title_it")
    desc_changed = "description_it" in updates and updates["description_it"] != existing.get("description_it")
    if title_changed or desc_changed:
        # reset translations, re-run in background
        updates["title_en"] = None
        updates["title_de"] = None
        updates["description_en"] = None
        updates["description_de"] = None

    if updates:
        await db.events.update_one({"id": event_id}, {"$set": updates})

    res = await db.events.find_one({"id": event_id}, {"_id": 0})
    if title_changed or desc_changed:
        background.add_task(translate_event_bg, event_id, res["title_it"], res.get("description_it", ""))
    return res


@api.post("/admin/events/{event_id}/moderate", response_model=EventOut)
async def admin_moderate(event_id: str, body: ModerationDecision, _: dict = Depends(require_admin)):
    new_status = "approved" if body.action == "approve" else "rejected"
    res = await db.events.find_one_and_update(
        {"id": event_id},
        {"$set": {"status": new_status}},
        projection={"_id": 0},
        return_document=True,
    )
    if not res:
        # motor: return_document=True may not fetch updated; do manual fetch
        res = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not res:
        raise HTTPException(404, "Event not found")
    return res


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


async def _fetch_url_meta(url: str) -> dict:
    """Fetch a public URL and return {text, image} (og:image extracted if present)."""
    import httpx, re
    out = {"text": "", "image": None}
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as h:
            r = await h.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return out
            html = r.text
            # og:image / twitter:image
            for pat in [
                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
            ]:
                mm = re.search(pat, html, re.IGNORECASE)
                if mm:
                    out["image"] = mm.group(1)
                    break
            text = re.sub(r"<script[\s\S]*?</script>", " ", html)
            text = re.sub(r"<style[\s\S]*?</style>", " ", text)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text)
            out["text"] = text[:6000]
            return out
    except Exception:
        return out


async def _fetch_url_text(url: str) -> str:
    meta = await _fetch_url_meta(url)
    return meta.get("text", "")


async def _ai_extract_events(source_text: str, moods: list, multiple: bool) -> list:
    """Run the LLM to extract one or many events from raw social text. Returns list of parsed dicts."""
    import json, re
    mood_menu = ", ".join([f'{m["id"]} = {m["name_it"]}' for m in moods])
    now = datetime.now(timezone.utc)
    event_schema = (
        "{"
        '"title_it": string, '
        '"description_it": string, '
        '"start_datetime": string ISO8601 con timezone (es 2026-07-10T19:00:00+02:00) oppure null, '
        '"location_query": string (nome luogo/indirizzo/citta da geocodificare, includi la citta se nota) oppure null, '
        '"location_name": string (nome breve del luogo) oppure null, '
        '"is_free": boolean, '
        '"price": number oppure null, '
        '"ticket_link": string oppure null, '
        '"image_url": string oppure null, '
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
        f"La data/ora attuale di riferimento è {now.isoformat()} (fuso UTC). Se il post indica solo un giorno/ora senza anno, assumi la prossima occorrenza futura. "
        f"Restituisci {shape} Rispondi con SOLO il JSON, senza testo aggiuntivo, senza markdown."
    )
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"social-{uuid.uuid4()}",
        system_message=system,
    ).with_model("gemini", "gemini-2.5-flash")
    resp = await chat.send_message(UserMessage(text=source_text))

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
            return []
        try:
            return [json.loads(m.group(0))]
        except Exception:
            return []


async def _build_pending_event(parsed: dict, moods: list, admin_id: str, fallback_image: Optional[str] = None) -> dict:
    """Turn a parsed dict into a persisted pending event doc. Geocodes location."""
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

    valid_mood_ids = {m["id"] for m in moods}
    mood_ids = [x for x in (parsed.get("mood_ids") or []) if x in valid_mood_ids][:2]

    is_free = bool(parsed.get("is_free", True))
    price = parsed.get("price")
    eid = str(uuid.uuid4())
    doc = {
        "id": eid,
        "title_it": parsed.get("title_it") or "Evento importato",
        "title_en": None, "title_de": None,
        "description_it": parsed.get("description_it") or "",
        "description_en": None, "description_de": None,
        "start_datetime": start_dt.isoformat(),
        "end_datetime": None,
        "latitude": lat, "longitude": lon,
        "location_name": parsed.get("location_name") or (loc_q or "Da verificare"),
        "address_complete": addr,
        "is_free": is_free,
        "price": (float(price) if price and not is_free else None),
        "ticket_link": parsed.get("ticket_link"),
        "image_url": parsed.get("image_url") or fallback_image,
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


@api.post("/admin/import-social")
async def import_social(body: SocialImportIn, background: BackgroundTasks, admin: dict = Depends(require_admin)):
    """Parse a single social post (text or public URL) with AI into a pending event draft."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")

    raw = body.content.strip()
    source_text, fallback_image = raw, None
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        meta = await _fetch_url_meta(raw)
        fallback_image = meta.get("image")
        source_text = (meta.get("text") + "\n\nURL: " + raw) if meta.get("text") else raw

    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    try:
        parsed_list = await _ai_extract_events(source_text, moods, multiple=False)
    except Exception as e:
        log.warning(f"import_social AI error: {e}")
        raise HTTPException(502, "Errore estrazione AI")
    if not parsed_list:
        raise HTTPException(422, "Impossibile estrarre l'evento dal testo")

    doc = await _build_pending_event(parsed_list[0], moods, admin["id"], fallback_image)
    geocoded = doc.pop("_geocoded", False)
    background.add_task(translate_event_bg, doc["id"], doc["title_it"], doc["description_it"])
    return {"event": doc, "geocoded": geocoded}


@api.post("/admin/import-social/bulk")
async def import_social_bulk(body: SocialImportIn, background: BackgroundTasks, admin: dict = Depends(require_admin)):
    """Parse MANY social posts pasted together into multiple pending event drafts."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")

    raw = body.content.strip()
    source_text, fallback_image = raw, None
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        meta = await _fetch_url_meta(raw)
        fallback_image = meta.get("image")
        source_text = (meta.get("text") + "\n\nURL: " + raw) if meta.get("text") else raw

    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    try:
        parsed_list = await _ai_extract_events(source_text, moods, multiple=True)
    except Exception as e:
        log.warning(f"import_social_bulk AI error: {e}")
        raise HTTPException(502, "Errore estrazione AI")
    if not parsed_list:
        raise HTTPException(422, "Nessun evento estratto dal testo")

    created = []
    for parsed in parsed_list[:20]:
        try:
            doc = await _build_pending_event(parsed, moods, admin["id"], fallback_image)
            doc.pop("_geocoded", False)
            background.add_task(translate_event_bg, doc["id"], doc["title_it"], doc["description_it"])
            created.append(doc)
        except Exception as e:
            log.warning(f"bulk build error: {e}")
    return {"count": len(created), "events": created}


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
        close = False
        if lat and c.get("latitude"):
            close = haversine_km(lat, lon, c["latitude"], c["longitude"]) < 2
        same_day = False
        if d and c.get("start_datetime"):
            try:
                cd = _dt.fromisoformat(str(c["start_datetime"]).replace("Z", "+00:00"))
                same_day = cd.date() == d.date()
            except Exception:
                pass
        if sim >= 0.6 or (close and same_day and sim >= 0.3):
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
        "image_url": parsed.get("image_url") or fallback_image,
        "mood_ids": mood_ids,
        "time_preset": parsed.get("time_preset"),
        "geocoded": geocoded_ok,
        "duplicate_of": dup,
    }


@api.post("/admin/import-social/preview")
async def import_social_preview(body: SocialImportIn, _: dict = Depends(require_admin)):
    """Extract one or many events WITHOUT saving; returns drafts + duplicate flags for admin review."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")
    raw = body.content.strip()
    source_text, fallback_image = raw, None
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        meta = await _fetch_url_meta(raw)
        fallback_image = meta.get("image")
        source_text = (meta.get("text") + "\n\nURL: " + raw) if meta.get("text") else raw
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    try:
        parsed_list = await _ai_extract_events(source_text, moods, multiple=True)
    except Exception as e:
        log.warning(f"preview AI error: {e}")
        raise HTTPException(502, "Errore estrazione AI")
    if not parsed_list:
        raise HTTPException(422, "Nessun evento estratto dal testo")
    drafts = []
    for parsed in parsed_list[:20]:
        try:
            drafts.append(await _parsed_to_draft(parsed, moods, fallback_image))
        except Exception as e:
            log.warning(f"draft build error: {e}")
    return {"drafts": drafts}


@api.post("/admin/import-social/confirm")
async def import_social_confirm(body: ConfirmDraftsIn, background: BackgroundTasks, admin: dict = Depends(require_admin)):
    """Persist admin-selected drafts as pending events."""
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    valid = {m["id"] for m in moods}
    created = []
    now = datetime.now(timezone.utc)
    for d in body.drafts:
        eid = str(uuid.uuid4())
        doc = {
            "id": eid,
            "title_it": d.title_it, "title_en": None, "title_de": None,
            "description_it": d.description_it, "description_en": None, "description_de": None,
            "start_datetime": d.start_datetime.isoformat() if d.start_datetime else (now + timedelta(days=1)).isoformat(),
            "end_datetime": None,
            "latitude": d.latitude, "longitude": d.longitude,
            "location_name": d.location_name, "address_complete": d.address_complete,
            "is_free": d.is_free, "price": (d.price if not d.is_free else None),
            "ticket_link": d.ticket_link, "image_url": d.image_url,
            "mood_ids": [x for x in d.mood_ids if x in valid][:2],
            "time_preset": d.time_preset,
            "status": "pending", "source": "social_import",
            "created_by": admin["id"], "created_at": now.isoformat(),
        }
        await db.events.insert_one(dict(doc))
        background.add_task(translate_event_bg, eid, doc["title_it"], doc["description_it"])
        created.append(eid)
    return {"count": len(created)}


# --------------------- Restaurants (Overpass / OSM) ---------------------

@api.get("/restaurants")
async def restaurants(lat: float, lon: float, radius_km: float = 8, limit: int = 40):
    import httpx
    q = (
        f'[out:json][timeout:15];'
        f'node["amenity"~"restaurant|cafe"]["name"](around:{int(radius_km*1000)},{lat},{lon});'
        f'out {limit};'
    )
    try:
        async with httpx.AsyncClient(timeout=20.0) as h:
            r = await h.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers={"User-Agent": "LUMI-App/1.0"})
            data = r.json()
        out = []
        for el in data.get("elements", []):
            tags = el.get("tags", {})
            name = tags.get("name")
            if not name or el.get("lat") is None:
                continue
            addr_bits = [tags.get("addr:street", ""), tags.get("addr:city", "")]
            out.append({
                "id": str(el["id"]),
                "name": name,
                "latitude": el["lat"], "longitude": el["lon"],
                "cuisine": tags.get("cuisine", ""),
                "address": ", ".join([b for b in addr_bits if b]),
                "distance_km": round(haversine_km(lat, lon, el["lat"], el["lon"]), 2),
            })
        out.sort(key=lambda x: x["distance_km"])
        if out:
            return out[:limit]
    except Exception as e:
        log.warning(f"overpass error: {e}")
    # fallback: seeded restaurant POIs
    pois = await db.pois.find({"kind": "restaurant"}, {"_id": 0}).to_list(50)
    fb = []
    for p in pois:
        fb.append({"id": p["id"], "name": p["name"], "latitude": p["latitude"], "longitude": p["longitude"], "cuisine": "", "address": p.get("description", ""), "distance_km": round(haversine_km(lat, lon, p["latitude"], p["longitude"]), 2)})
    fb.sort(key=lambda x: x["distance_km"])
    return fb


# --------------------- Sa Mesa (community lunches) ---------------------

def _mesa_out(doc: dict) -> dict:
    doc.pop("_id", None)
    doc["seats_taken"] = len(doc.get("attendees", []))
    return doc


@api.get("/mesa", response_model=List[MesaOut])
async def list_mesa(lat: Optional[float] = None, lon: Optional[float] = None, radius_km: float = 100):
    now = datetime.now(timezone.utc).isoformat()
    docs = await db.mesa.find({"datetime": {"$gte": now}}, {"_id": 0}).sort("datetime", 1).to_list(300)
    out = []
    for d in docs:
        if lat is not None and lon is not None:
            if haversine_km(lat, lon, d["restaurant_lat"], d["restaurant_lon"]) > radius_km:
                continue
        out.append(_mesa_out(d))
    return out


@api.post("/mesa", response_model=MesaOut)
async def create_mesa(body: MesaCreate, user: dict = Depends(get_current_user)):
    mid = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    doc = {
        "id": mid,
        "restaurant_name": body.restaurant_name,
        "restaurant_lat": body.restaurant_lat,
        "restaurant_lon": body.restaurant_lon,
        "restaurant_address": body.restaurant_address,
        "datetime": body.datetime.isoformat(),
        "seats_total": body.seats_total,
        "note": body.note,
        "host_id": user["id"],
        "host_name": user["name"],
        "attendees": [{"id": user["id"], "name": user["name"]}],
        "created_at": now.isoformat(),
    }
    await db.mesa.insert_one(dict(doc))
    return _mesa_out(doc)


@api.get("/mesa/{mesa_id}", response_model=MesaOut)
async def get_mesa(mesa_id: str):
    d = await db.mesa.find_one({"id": mesa_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    return _mesa_out(d)


@api.post("/mesa/{mesa_id}/join", response_model=MesaOut)
async def join_mesa(mesa_id: str, user: dict = Depends(get_current_user)):
    d = await db.mesa.find_one({"id": mesa_id})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    attendees = d.get("attendees", [])
    if any(a["id"] == user["id"] for a in attendees):
        raise HTTPException(400, "Sei gia iscritto")
    if len(attendees) >= d["seats_total"]:
        raise HTTPException(400, "Tavolo al completo")
    attendees.append({"id": user["id"], "name": user["name"]})
    await db.mesa.update_one({"id": mesa_id}, {"$set": {"attendees": attendees}})
    d["attendees"] = attendees
    return _mesa_out(d)


@api.post("/mesa/{mesa_id}/leave", response_model=MesaOut)
async def leave_mesa(mesa_id: str, user: dict = Depends(get_current_user)):
    d = await db.mesa.find_one({"id": mesa_id})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    if d["host_id"] == user["id"]:
        raise HTTPException(400, "L'host non puo lasciare il tavolo")
    attendees = [a for a in d.get("attendees", []) if a["id"] != user["id"]]
    await db.mesa.update_one({"id": mesa_id}, {"$set": {"attendees": attendees}})
    d["attendees"] = attendees
    return _mesa_out(d)


# --------------------- Sustainability content ---------------------

@api.get("/sustainability")
async def sustainability():
    tips = [
        {"icon": "water-outline", "title": "Rispetta spiagge e dune", "text": "Non raccogliere sabbia, conchiglie o ciottoli: portarli via è vietato e danneggia gli ecosistemi costieri."},
        {"icon": "trash-outline", "title": "Porta via i rifiuti", "text": "Lascia ogni luogo più pulito di come l'hai trovato. Usa borracce riutilizzabili invece della plastica monouso."},
        {"icon": "walk-outline", "title": "Segui i sentieri", "text": "Cammina sui percorsi segnati per proteggere la macchia mediterranea e la fauna locale."},
        {"icon": "restaurant-outline", "title": "Mangia locale e di stagione", "text": "Scegli ristoranti e produttori del territorio: sostieni l'economia locale e riduci l'impronta ambientale."},
        {"icon": "car-outline", "title": "Muoviti in modo sostenibile", "text": "Prediligi mezzi pubblici, bici o car sharing. Meno auto significa meno traffico nelle zone fragili."},
        {"icon": "paw-outline", "title": "Osserva senza disturbare", "text": "Mantieni la distanza dalla fauna selvatica e non dare loro cibo."},
    ]
    articles = [
        {
            "title": "Cos'è il turismo sostenibile",
            "source": "UN Tourism (UNWTO)",
            "summary": "La definizione ufficiale e i principi del turismo che rispetta ambiente, comunità ed economia locale nel lungo periodo.",
            "url": "https://www.unwto.org/sustainable-development",
            "image": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=800",
            "category": "Principi",
        },
        {
            "title": "Bandiere Blu: spiagge e approdi certificati",
            "source": "FEE Italia",
            "summary": "Il programma internazionale che premia le località costiere per qualità delle acque e gestione ambientale.",
            "url": "https://www.bandierablu.org/",
            "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
            "category": "Certificazioni",
        },
        {
            "title": "Aree protette e parchi della Sardegna",
            "source": "Sardegna Turismo",
            "summary": "Guida ai parchi nazionali e regionali dell'isola e a come visitarli riducendo l'impatto sul territorio.",
            "url": "https://www.sardegnaturismo.it/",
            "image": "https://images.unsplash.com/photo-1513305647436-fdd6ee0385d2?w=800",
            "category": "Natura",
        },
        {
            "title": "Ridurre la plastica in viaggio",
            "source": "Legambiente",
            "summary": "Consigli pratici e campagne per limitare i rifiuti plastici lungo le coste e nelle aree naturali.",
            "url": "https://www.legambiente.it/",
            "image": "https://images.unsplash.com/photo-1618477388954-7852f32655ec?w=800",
            "category": "Comportamenti",
        },
    ]
    return {"tips": tips, "articles": articles}


class MesaMessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class FavoriteIn(BaseModel):
    item_type: Literal["event", "mesa"]
    item_id: str


class PledgeIn(BaseModel):
    tip_index: int = Field(ge=0, le=50)


# --------------------- Sa Mesa chat ---------------------

async def _is_attendee(mesa: dict, user_id: str) -> bool:
    return any(a["id"] == user_id for a in mesa.get("attendees", []))


@api.get("/mesa/{mesa_id}/messages")
async def mesa_messages(mesa_id: str, user: dict = Depends(get_current_user)):
    mesa = await db.mesa.find_one({"id": mesa_id})
    if not mesa:
        raise HTTPException(404, "Tavolo non trovato")
    if not await _is_attendee(mesa, user["id"]):
        raise HTTPException(403, "Solo i partecipanti possono vedere la chat")
    msgs = await db.mesa_messages.find({"mesa_id": mesa_id}, {"_id": 0}).sort("created_at", 1).to_list(500)
    return msgs


@api.post("/mesa/{mesa_id}/messages")
async def post_mesa_message(mesa_id: str, body: MesaMessageIn, user: dict = Depends(get_current_user)):
    mesa = await db.mesa.find_one({"id": mesa_id})
    if not mesa:
        raise HTTPException(404, "Tavolo non trovato")
    if not await _is_attendee(mesa, user["id"]):
        raise HTTPException(403, "Unisciti al tavolo per scrivere")
    doc = {
        "id": str(uuid.uuid4()),
        "mesa_id": mesa_id,
        "user_id": user["id"],
        "user_name": user["name"],
        "text": body.text.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.mesa_messages.insert_one(dict(doc))
    doc.pop("_id", None)
    return doc


# --------------------- Favorites ---------------------

@api.get("/me/favorites")
async def get_favorites(user: dict = Depends(get_current_user)):
    favs = await db.favorites.find({"user_id": user["id"]}, {"_id": 0}).to_list(1000)
    event_ids = [f["item_id"] for f in favs if f["item_type"] == "event"]
    mesa_ids = [f["item_id"] for f in favs if f["item_type"] == "mesa"]
    events = await db.events.find({"id": {"$in": event_ids}}, {"_id": 0}).to_list(1000)
    mesa = await db.mesa.find({"id": {"$in": mesa_ids}}, {"_id": 0}).to_list(1000)
    for m in mesa:
        m["seats_taken"] = len(m.get("attendees", []))
    return {"event_ids": event_ids, "mesa_ids": mesa_ids, "events": events, "mesa": mesa}


@api.post("/me/favorites")
async def add_favorite(body: FavoriteIn, user: dict = Depends(get_current_user)):
    existing = await db.favorites.find_one({"user_id": user["id"], "item_type": body.item_type, "item_id": body.item_id})
    if not existing:
        await db.favorites.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "item_type": body.item_type,
            "item_id": body.item_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    return {"ok": True}


@api.delete("/me/favorites/{item_type}/{item_id}")
async def remove_favorite(item_type: str, item_id: str, user: dict = Depends(get_current_user)):
    await db.favorites.delete_one({"user_id": user["id"], "item_type": item_type, "item_id": item_id})
    return {"ok": True}


# --------------------- Sustainability badge / gamification ---------------------

GREEN_MOOD = "mood-wild"
BADGE_LEVELS = [
    {"threshold": 0, "name_it": "Esploratore", "name_en": "Explorer", "name_de": "Entdecker", "icon": "footsteps-outline"},
    {"threshold": 30, "name_it": "Viaggiatore Green", "name_en": "Green Traveller", "name_de": "Grüner Reisender", "icon": "leaf-outline"},
    {"threshold": 80, "name_it": "Custode del Territorio", "name_en": "Land Guardian", "name_de": "Hüter des Landes", "icon": "shield-checkmark-outline"},
    {"threshold": 150, "name_it": "Ambasciatore Sostenibile", "name_en": "Sustainable Ambassador", "name_de": "Nachhaltigkeits-Botschafter", "icon": "ribbon-outline"},
]


async def _compute_sustainability(user: dict) -> dict:
    uid = user["id"]
    pledges = user.get("pledges", []) or []
    pledge_pts = len(pledges) * 5

    mesa_joined = await db.mesa.count_documents({"attendees.id": uid})
    mesa_pts = mesa_joined * 10

    green_fav = 0
    favs = await db.favorites.find({"user_id": uid, "item_type": "event"}, {"_id": 0}).to_list(1000)
    if favs:
        ev_ids = [f["item_id"] for f in favs]
        green_fav = await db.events.count_documents({"id": {"$in": ev_ids}, "mood_ids": GREEN_MOOD})
    green_pts = green_fav * 10

    points = pledge_pts + mesa_pts + green_pts
    current = BADGE_LEVELS[0]
    nxt = None
    for i, lv in enumerate(BADGE_LEVELS):
        if points >= lv["threshold"]:
            current = lv
            nxt = BADGE_LEVELS[i + 1] if i + 1 < len(BADGE_LEVELS) else None
    return {
        "points": points,
        "breakdown": {"pledges": pledge_pts, "mesa": mesa_pts, "green_events": green_pts},
        "pledges": pledges,
        "level": current,
        "next_level": nxt,
        "badges": [lv for lv in BADGE_LEVELS if points >= lv["threshold"]],
    }


@api.get("/me/sustainability")
async def my_sustainability(user: dict = Depends(get_current_user)):
    fresh = await db.users.find_one({"id": user["id"]}, {"_id": 0, "password_hash": 0})
    return await _compute_sustainability(fresh or user)


@api.post("/me/sustainability/pledge")
async def toggle_pledge(body: PledgeIn, user: dict = Depends(get_current_user)):
    fresh = await db.users.find_one({"id": user["id"]})
    pledges = set(fresh.get("pledges", []) or [])
    if body.tip_index in pledges:
        pledges.discard(body.tip_index)
    else:
        pledges.add(body.tip_index)
    pledges_list = sorted(pledges)
    await db.users.update_one({"id": user["id"]}, {"$set": {"pledges": pledges_list}})
    fresh["pledges"] = pledges_list
    return await _compute_sustainability(fresh)


# --------------------- Nominatim proxy (avoid CORS) ---------------------

@api.get("/geo/search")
async def geo_search(q: str, limit: int = 6):
    import httpx
    if not q or len(q) < 2:
        return []
    async with httpx.AsyncClient(timeout=8.0) as h:
        r = await h.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": q, "format": "json", "addressdetails": 1, "limit": limit, "countrycodes": "it"},
            headers={"User-Agent": "LUMI-App/1.0"},
        )
        if r.status_code != 200:
            return []
        data = r.json()
    out = []
    for item in data:
        out.append({
            "display_name": item.get("display_name", ""),
            "lat": float(item.get("lat", 0)),
            "lon": float(item.get("lon", 0)),
            "type": item.get("type", ""),
        })
    return out


# --------------------- Health ---------------------

@api.get("/")
async def root():
    return {"app": "LUMI", "status": "ok"}


# --------------------- Seed ---------------------

async def seed_db():
    # Moods
    moods = [
        {"id": "mood-tradition", "slug": "tradition", "name_it": "Tradizione & Cultura", "name_en": "Tradition & Culture", "name_de": "Tradition & Kultur", "icon": "book-outline", "color": "#C65A41"},
        {"id": "mood-wild", "slug": "wild", "name_it": "Wild & Active", "name_en": "Wild & Active", "name_de": "Wild & Aktiv", "icon": "leaf-outline", "color": "#3A6B4E"},
        {"id": "mood-food", "slug": "food", "name_it": "Enogastronomia", "name_en": "Food & Wine", "name_de": "Essen & Wein", "icon": "wine-outline", "color": "#8A3A40"},
        {"id": "mood-nightlife", "slug": "nightlife", "name_it": "Nightlife", "name_en": "Nightlife", "name_de": "Nachtleben", "icon": "moon-outline", "color": "#DDA74F"},
    ]
    for m in moods:
        await db.moods.update_one({"id": m["id"]}, {"$set": m}, upsert=True)

    # Admin
    admin_email = "admin@lumi.app"
    if not await db.users.find_one({"email": admin_email}):
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": admin_email,
            "name": "LUMI Admin",
            "role": "admin",
            "password_hash": hash_password("admin123"),
            "language": "it",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    # Demo tourist
    if not await db.users.find_one({"email": "turista@lumi.app"}):
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": "turista@lumi.app",
            "name": "Marco Turista",
            "role": "tourist",
            "password_hash": hash_password("turista123"),
            "language": "it",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    # POIs (Sardinia)
    pois = [
        {"id": "poi-1", "name": "Spiaggia di Maria Pia", "kind": "beach", "latitude": 40.5720, "longitude": 8.3020, "description": "Ampia spiaggia di sabbia dorata circondata da pinete.", "image_url": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?w=800"},
        {"id": "poi-2", "name": "Cala Dragunara", "kind": "cove", "latitude": 40.5876, "longitude": 8.1897, "description": "Piccola caletta con acqua cristallina vicino Capo Caccia.", "image_url": "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800"},
        {"id": "poi-3", "name": "Ristorante Al Tuguri", "kind": "restaurant", "latitude": 40.5583, "longitude": 8.3170, "description": "Cucina catalano-sarda nel centro storico di Alghero.", "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800"},
        {"id": "poi-4", "name": "Grotta di Nettuno", "kind": "viewpoint", "latitude": 40.5610, "longitude": 8.1610, "description": "Spettacolare grotta marina raggiungibile via mare o scala del Cabirol.", "image_url": "https://images.unsplash.com/photo-1503756234508-e32369269deb?w=800"},
        {"id": "poi-5", "name": "Bombarde Beach", "kind": "beach", "latitude": 40.5946, "longitude": 8.1998, "description": "Spiaggia turchese vicino Alghero, ideale per snorkeling.", "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800"},
        {"id": "poi-6", "name": "Trattoria Lo Romani", "kind": "restaurant", "latitude": 40.5599, "longitude": 8.3168, "description": "Cucina tradizionale sarda con prodotti locali.", "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800"},
        {"id": "poi-7", "name": "Spiaggia della Pelosa", "kind": "beach", "latitude": 40.9670, "longitude": 8.2143, "description": "Una delle spiagge più belle del Mediterraneo, a Stintino.", "image_url": "https://images.unsplash.com/photo-1509233725247-49e657c54213?w=800"},
        {"id": "poi-8", "name": "Cala Goloritzé", "kind": "cove", "latitude": 40.1076, "longitude": 9.6801, "description": "Iconica caletta con l'arco naturale e la guglia calcarea.", "image_url": "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800"},
    ]
    for p in pois:
        await db.pois.update_one({"id": p["id"]}, {"$set": p}, upsert=True)

    # Demo events
    if await db.events.count_documents({}) == 0:
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        demos = [
            {
                "title_it": "Festa di Sant'Efisio ad Alghero",
                "description_it": "Processione tradizionale con costumi sardi lungo le vie del centro storico. Musica, canti e sapori locali.",
                "start_datetime": (now + timedelta(hours=3)).isoformat(),
                "end_datetime": (now + timedelta(hours=8)).isoformat(),
                "latitude": 40.5586, "longitude": 8.3173,
                "location_name": "Centro Storico Alghero", "address_complete": "Piazza Civica, Alghero, SS",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": "https://images.unsplash.com/photo-1714509068734-a2ece8da080e?w=1200",
                "mood_ids": ["mood-tradition"], "time_preset": "sera",
            },
            {
                "title_it": "Aperitivo al tramonto a Capo Caccia",
                "description_it": "Aperitivo con vista mozzafiato sulla scogliera. Vini sardi e taglieri di prodotti tipici.",
                "start_datetime": (now + timedelta(hours=5)).isoformat(),
                "end_datetime": (now + timedelta(hours=8)).isoformat(),
                "latitude": 40.5605, "longitude": 8.1720,
                "location_name": "Belvedere Capo Caccia", "address_complete": "Capo Caccia, Alghero",
                "is_free": False, "price": 25.0, "ticket_link": "https://example.com/aperitivo",
                "image_url": "https://images.unsplash.com/photo-1618597017017-7ce39f28eb41?w=1200",
                "mood_ids": ["mood-food"], "time_preset": "aperitivo",
            },
            {
                "title_it": "Escursione in kayak alle grotte",
                "description_it": "Pagaiata guidata attraverso calette segrete e grotte marine. Attrezzatura inclusa.",
                "start_datetime": (now + timedelta(hours=20)).isoformat(),
                "end_datetime": (now + timedelta(hours=24)).isoformat(),
                "latitude": 40.5876, "longitude": 8.1897,
                "location_name": "Cala Dragunara", "address_complete": "Cala Dragunara, Alghero",
                "is_free": False, "price": 45.0, "ticket_link": "https://example.com/kayak",
                "image_url": "https://images.unsplash.com/photo-1513305647436-fdd6ee0385d2?w=1200",
                "mood_ids": ["mood-wild"], "time_preset": "mattina",
            },
            {
                "title_it": "DJ Set sulla spiaggia - Poetto Beach Party",
                "description_it": "Serata sulla spiaggia con DJ internazionali, cocktail e falò. Dress code beach chic.",
                "start_datetime": (now + timedelta(hours=10)).isoformat(),
                "end_datetime": (now + timedelta(hours=16)).isoformat(),
                "latitude": 39.2050, "longitude": 9.1730,
                "location_name": "Poetto Beach", "address_complete": "Lungomare Poetto, Cagliari",
                "is_free": False, "price": 15.0, "ticket_link": "https://example.com/dj",
                "image_url": "https://images.unsplash.com/photo-1545128485-c400e7702796?w=1200",
                "mood_ids": ["mood-nightlife"], "time_preset": "sera",
            },
            {
                "title_it": "Sagra del Vermentino a Sassari",
                "description_it": "Degustazione dei migliori Vermentini della Sardegna con produttori locali e street food.",
                "start_datetime": (now + timedelta(hours=6)).isoformat(),
                "end_datetime": (now + timedelta(hours=12)).isoformat(),
                "latitude": 40.7259, "longitude": 8.5556,
                "location_name": "Piazza d'Italia", "address_complete": "Piazza d'Italia, Sassari",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": "https://images.unsplash.com/photo-1510812431401-41d2bd2722f3?w=1200",
                "mood_ids": ["mood-food", "mood-tradition"], "time_preset": "pomeriggio",
            },
            {
                "title_it": "Trekking al Monte Limbara al tramonto",
                "description_it": "Passeggiata guidata sul massiccio granitico con panorami sulla Gallura. Adatto a tutti.",
                "start_datetime": (now + timedelta(hours=28)).isoformat(),
                "end_datetime": (now + timedelta(hours=32)).isoformat(),
                "latitude": 40.8500, "longitude": 9.1667,
                "location_name": "Monte Limbara", "address_complete": "Tempio Pausania, SS",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=1200",
                "mood_ids": ["mood-wild"], "time_preset": "pomeriggio",
            },
            {
                "title_it": "Notte dei Falò a Olbia",
                "description_it": "Antica tradizione dei falò di San Giovanni. Musica dal vivo, danze e specialità galluresi.",
                "start_datetime": (now + timedelta(hours=12)).isoformat(),
                "end_datetime": (now + timedelta(hours=18)).isoformat(),
                "latitude": 40.9236, "longitude": 9.4989,
                "location_name": "Molo Brin", "address_complete": "Molo Brin, Olbia",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": "https://images.unsplash.com/photo-1519677100203-a0e668c92439?w=1200",
                "mood_ids": ["mood-tradition", "mood-nightlife"], "time_preset": "sera",
            },
            {
                "title_it": "Cena degustazione ai Nuraghi",
                "description_it": "Cena a base di prodotti tipici sardi vicino al sito archeologico. Menu 5 portate con abbinamento vini.",
                "start_datetime": (now + timedelta(hours=9)).isoformat(),
                "end_datetime": (now + timedelta(hours=13)).isoformat(),
                "latitude": 40.6280, "longitude": 8.6870,
                "location_name": "Nuraghe Santu Antine", "address_complete": "Torralba, SS",
                "is_free": False, "price": 55.0, "ticket_link": "https://example.com/cena",
                "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=1200",
                "mood_ids": ["mood-food", "mood-tradition"], "time_preset": "sera",
            },
        ]
        admin = await db.users.find_one({"email": admin_email})
        for e in demos:
            e["id"] = str(uuid.uuid4())
            e["status"] = "approved"
            e["created_by"] = admin["id"] if admin else None
            e["created_at"] = datetime.now(timezone.utc).isoformat()
            e["title_en"] = None
            e["title_de"] = None
            e["description_en"] = None
            e["description_de"] = None
            await db.events.insert_one(dict(e))
        log.info(f"Seeded {len(demos)} demo events")


# --------------------- App wiring ---------------------

app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def seed_referenced_events():
    """Idempotently upsert curated events referencing regional tourism sites (own short descriptions + source links)."""
    admin = await db.users.find_one({"email": "admin@lumi.app"})
    admin_id = admin["id"] if admin else None
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    refs = [
        {
            "id": "ref-alghero-1", "title_it": "Passeggiata nel centro storico di Alghero",
            "description_it": "Tour tra i bastioni catalani, le torri e i vicoli della città vecchia affacciata sul mare.",
            "lat": 40.5586, "lon": 8.3173, "location_name": "Bastioni Marco Polo, Alghero", "address": "Alghero, SS",
            "moods": ["mood-tradition"], "time_preset": "pomeriggio", "hours": 30, "free": True, "price": None,
            "image": "https://images.unsplash.com/photo-1714509068734-a2ece8da080e?w=1200",
            "source_name": "Alghero Turismo", "source_url": "https://www.algheroturismo.eu",
        },
        {
            "id": "ref-alghero-2", "title_it": "Escursione in barca a Capo Caccia",
            "description_it": "Gita via mare verso le falesie e la Grotta di Nettuno, con soste per il bagno nelle calette.",
            "lat": 40.5605, "lon": 8.1720, "location_name": "Porto di Alghero", "address": "Banchina, Alghero",
            "moods": ["mood-wild"], "time_preset": "mattina", "hours": 40, "free": False, "price": 35.0,
            "image": "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=1200",
            "source_name": "Alghero Turismo", "source_url": "https://www.algheroturismo.eu",
        },
        {
            "id": "ref-sassari-1", "title_it": "Museo Sanna e centro storico di Sassari",
            "description_it": "Visita al principale museo archeologico del nord Sardegna e passeggiata tra piazze e palazzi storici.",
            "lat": 40.7259, "lon": 8.5556, "location_name": "Piazza d'Italia, Sassari", "address": "Sassari, SS",
            "moods": ["mood-tradition"], "time_preset": "pomeriggio", "hours": 26, "free": False, "price": 5.0,
            "image": "https://images.unsplash.com/photo-1600&auto=format" if False else "https://images.unsplash.com/photo-1510812431401-41d2bd2722f3?w=1200",
            "source_name": "Turismo Sassari", "source_url": "https://www.turismosassari.it",
        },
        {
            "id": "ref-sassari-2", "title_it": "Aperitivo e cucina tipica sassarese",
            "description_it": "Serata alla scoperta dei sapori locali: fainè, cordula e i vini del territorio.",
            "lat": 40.7270, "lon": 8.5590, "location_name": "Corso Vittorio Emanuele, Sassari", "address": "Sassari, SS",
            "moods": ["mood-food"], "time_preset": "aperitivo", "hours": 8, "free": False, "price": 18.0,
            "image": "https://images.unsplash.com/photo-1618597017017-7ce39f28eb41?w=1200",
            "source_name": "Turismo Sassari", "source_url": "https://www.turismosassari.it",
        },
        {
            "id": "ref-olbia-1", "title_it": "Serata sul lungomare di Olbia",
            "description_it": "Musica dal vivo e locali affacciati sul golfo per vivere la movida gallurese.",
            "lat": 40.9236, "lon": 9.4989, "location_name": "Molo Brin, Olbia", "address": "Olbia, SS",
            "moods": ["mood-nightlife"], "time_preset": "sera", "hours": 12, "free": True, "price": None,
            "image": "https://images.unsplash.com/photo-1519677100203-a0e668c92439?w=1200",
            "source_name": "Hello Olbia", "source_url": "https://www.helloolbia.com",
        },
        {
            "id": "ref-olbia-2", "title_it": "Giornata a Cala Brandinchi",
            "description_it": "Relax nella 'piccola Tahiti' della Gallura: sabbia bianca e acqua bassa turchese.",
            "lat": 40.8060, "lon": 9.6600, "location_name": "Cala Brandinchi, San Teodoro", "address": "San Teodoro, SS",
            "moods": ["mood-wild"], "time_preset": "tutto_il_giorno", "hours": 34, "free": True, "price": None,
            "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1200",
            "source_name": "Hello Olbia", "source_url": "https://www.helloolbia.com",
        },
        {
            "id": "ref-sardegna-1", "title_it": "I Giganti di Mont'e Prama",
            "description_it": "Alla scoperta delle straordinarie sculture nuragiche, tra le più antiche del Mediterraneo.",
            "lat": 39.9640, "lon": 8.4470, "location_name": "Cabras, Oristano", "address": "Cabras, OR",
            "moods": ["mood-tradition"], "time_preset": "mattina", "hours": 50, "free": False, "price": 8.0,
            "image": "https://images.unsplash.com/photo-1526139334526-f591b7a9a0a1?w=1200",
            "source_name": "Sardegna Turismo", "source_url": "https://www.sardegnaturismo.it",
        },
        {
            "id": "ref-sardegna-2", "title_it": "Trekking nel Golfo di Orosei",
            "description_it": "Sentiero panoramico tra calette selvagge e macchia mediterranea lungo la costa orientale.",
            "lat": 40.1076, "lon": 9.6801, "location_name": "Cala Goloritzé, Baunei", "address": "Baunei, NU",
            "moods": ["mood-wild"], "time_preset": "mattina", "hours": 56, "free": False, "price": 10.0,
            "image": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=1200",
            "source_name": "Sardegna Turismo", "source_url": "https://www.sardegnaturismo.it",
        },
        {
            "id": "ref-salute-1", "title_it": "Benessere alle Terme di Sardara",
            "description_it": "Percorso termale e rituali di relax nelle acque sulfuree, per un turismo lento e rigenerante.",
            "lat": 39.6167, "lon": 8.8167, "location_name": "Terme di Sardara", "address": "Sardara, SU",
            "moods": ["mood-wild"], "time_preset": "pomeriggio", "hours": 28, "free": False, "price": 30.0,
            "image": "https://images.unsplash.com/photo-1544161515-4ab6ce6db874?w=1200",
            "source_name": "Salute Trigu", "source_url": "https://www.salutetrigu.it",
        },
        {
            "id": "ref-salute-2", "title_it": "Yoga al tramonto e cucina della salute",
            "description_it": "Sessione di yoga in riva al mare seguita da una cena leggera con prodotti locali di stagione.",
            "lat": 39.9989, "lon": 8.8072, "location_name": "Fordongianus", "address": "Fordongianus, OR",
            "moods": ["mood-wild", "mood-food"], "time_preset": "aperitivo", "hours": 22, "free": False, "price": 25.0,
            "image": "https://images.unsplash.com/photo-1506126613408-eca07ce68773?w=1200",
            "source_name": "Salute Trigu", "source_url": "https://www.salutetrigu.it",
        },
    ]

    for r in refs:
        start = now + timedelta(hours=r["hours"])
        doc = {
            "id": r["id"],
            "title_it": r["title_it"], "title_en": None, "title_de": None,
            "description_it": r["description_it"], "description_en": None, "description_de": None,
            "start_datetime": start.isoformat(),
            "end_datetime": (start + timedelta(hours=3)).isoformat(),
            "latitude": r["lat"], "longitude": r["lon"],
            "location_name": r["location_name"], "address_complete": r["address"],
            "is_free": r["free"], "price": r["price"],
            "ticket_link": None, "image_url": r["image"],
            "mood_ids": r["moods"], "time_preset": r["time_preset"],
            "status": "approved", "source": "web_import",
            "source_name": r["source_name"], "source_url": r["source_url"],
            "created_by": admin_id, "created_at": datetime.now(timezone.utc).isoformat(),
        }
        existing = await db.events.find_one({"id": r["id"]}, {"_id": 0, "title_en": 1, "title_de": 1})
        # preserve any translations already computed
        if existing:
            doc["title_en"] = existing.get("title_en")
            doc["title_de"] = existing.get("title_de")
        await db.events.update_one({"id": r["id"]}, {"$set": doc}, upsert=True)
    log.info(f"Seeded {len(refs)} referenced events")


@app.on_event("startup")
async def on_startup():
    await seed_db()
    await seed_referenced_events()
    log.info("LUMI backend ready")


@app.on_event("shutdown")
async def on_shutdown():
    client.close()

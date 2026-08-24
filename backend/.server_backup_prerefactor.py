from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Query, BackgroundTasks, UploadFile, File, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import Response, HTMLResponse
from fastapi.concurrency import run_in_threadpool
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import math
import re
import uuid
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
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
# Emails that are automatically granted admin role (e.g. on Google login)
ADMIN_EMAILS = {"infochiaramela@gmail.com", "admin@lumi.app"}
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
GOOGLE_CX = os.environ.get("GOOGLE_CX", "")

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


class SessionIn(BaseModel):
    session_id: str


class AuthOut(BaseModel):
    token: str
    user: UserPublic


class MoodOut(BaseModel):
    id: str
    slug: str
    name_it: str
    name_en: str
    name_de: str
    name_fr: str = ""
    name_es: str = ""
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
    title_fr: Optional[str] = None
    title_es: Optional[str] = None
    description_it: str = ""
    description_en: Optional[str] = None
    description_de: Optional[str] = None
    description_fr: Optional[str] = None
    description_es: Optional[str] = None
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
    kind: str  # beach, restaurant, cove, viewpoint, museum, attraction
    latitude: float
    longitude: float
    description: str = ""
    image_url: Optional[str] = None
    distance_km: Optional[float] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    city: Optional[str] = None
    recommended_for: List[str] = []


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
    restaurant_image: Optional[str] = None
    datetime: datetime
    seats_total: int = Field(ge=2, le=20)
    note: str = ""
    local_food: bool = False


class MesaOut(BaseModel):
    id: str
    restaurant_name: str
    restaurant_lat: float
    restaurant_lon: float
    restaurant_address: str = ""
    restaurant_image: Optional[str] = None
    datetime: datetime
    seats_total: int
    note: str = ""
    host_id: str
    host_name: str
    attendees: List[dict] = []
    seats_taken: int = 0
    created_at: datetime
    distance_km: Optional[float] = None
    local_food: bool = False
    sustainability_avg: float = 0
    sustainability_count: int = 0
    my_rating: Optional[int] = None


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
    """Translate IT -> EN/DE/FR/ES using Emergent LLM (Gemini flash). Returns empty on failure."""
    if not text or not EMERGENT_LLM_KEY:
        return ""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        lang_name = {"en": "English", "de": "German", "fr": "French", "es": "Spanish"}.get(target_lang, target_lang)
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"trans-{uuid.uuid4()}",
            system_message=f"You are a professional translator. Translate the Italian text to {lang_name}. Output ONLY the translated text: no preamble, no reasoning, no 'THOUGHTS', no explanations, no quotes.",
        ).with_model("gemini", "gemini-3-flash-preview")
        resp = await chat.send_message(UserMessage(text=text))
        out = (resp or "").strip()
        # defensive: some 'thinking' models may leak a reasoning block; keep only the final answer line
        markers = ("THOUGHT", "THE USER WANTS", "LET'S TRANSLATE", "LET US TRANSLATE")
        if any(mk in out.upper() for mk in markers):
            lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
            out = lines[-1] if lines else out
            if out.upper().startswith(("TRANSLATION", "FINAL")) and ":" in out:
                out = out.split(":", 1)[1].strip()
        return out.strip().strip('"').strip()
    except Exception as e:
        log.warning(f"translate failed ({target_lang}): {e}")
        return ""


async def translate_event_bg(event_id: str, title_it: str, description_it: str):
    """Fill missing localized title/description for all supported languages."""
    try:
        existing = await db.events.find_one({"id": event_id}, {"_id": 0}) or {}
        langs = ["en", "de", "fr", "es"]

        async def do(prefix: str, text: str, lg: str):
            val = await translate_text(text, lg)
            return prefix, lg, val

        tasks = []
        for lg in langs:
            if not existing.get(f"title_{lg}") and title_it:
                tasks.append(do("title", title_it, lg))
            if description_it and not existing.get(f"description_{lg}"):
                tasks.append(do("description", description_it, lg))
        if not tasks:
            return
        results = await asyncio.gather(*tasks, return_exceptions=True)
        updates: dict = {}
        for res in results:
            if isinstance(res, Exception):
                continue
            prefix, lg, val = res
            if val:
                updates[f"{prefix}_{lg}"] = val
        if updates:
            await db.events.update_one({"id": event_id}, {"$set": updates})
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


@api.post("/auth/session", response_model=AuthOut)
async def auth_session(body: SessionIn):
    """Exchange an Emergent OAuth session_id (Google login) for a LUMI JWT. Coexists with email/password."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=12.0) as h:
            r = await h.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": body.session_id},
            )
    except Exception as e:
        log.warning(f"emergent session-data error: {e}")
        raise HTTPException(502, "Servizio di autenticazione non disponibile")
    if r.status_code != 200:
        raise HTTPException(401, "Sessione non valida o scaduta")
    data = r.json()
    email = (data.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(401, "Email non fornita dal provider")
    name = data.get("name") or email.split("@")[0]
    picture = data.get("picture")

    existing = await db.users.find_one({"email": email})
    now_iso = datetime.now(timezone.utc).isoformat()
    is_admin_email = email in ADMIN_EMAILS
    if existing:
        uid = existing["id"]
        role = "admin" if is_admin_email else existing.get("role", "tourist")
        final_name = existing.get("name") or name
        language = existing.get("language", "it")
        await db.users.update_one(
            {"id": uid},
            {"$set": {"picture": picture or existing.get("picture"), "auth_provider": existing.get("auth_provider") or "google", "role": role}},
        )
    else:
        uid = str(uuid.uuid4())
        role = "admin" if is_admin_email else "tourist"
        final_name = name
        language = "it"
        await db.users.insert_one({
            "id": uid, "email": email, "name": name,
            "role": role, "password_hash": None,
            "language": "it", "picture": picture, "auth_provider": "google",
            "created_at": now_iso,
        })
    public = UserPublic(id=uid, email=email, name=final_name, role=role, language=language)
    return AuthOut(token=create_token(uid, role), user=public)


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
    category: Optional[str] = Query(None, description="'ticket' -> only ticketing events; default excludes them"),
    city: Optional[str] = Query(None, description="filter by city name (matches location/address)"),
    search_q: Optional[str] = Query(None, alias="q", description="text search in title/description/location"),
):
    q: dict = {}
    if status_filter != "all":
        q["status"] = status_filter
    if mood_id:
        ids = [m for m in mood_id.split(",") if m]
        if len(ids) == 1:
            q["mood_ids"] = ids[0]
        elif len(ids) > 1:
            q["mood_ids"] = {"$in": ids}
    if city:
        rx = {"$regex": city, "$options": "i"}
        q["$or"] = [{"location_name": rx}, {"address_complete": rx}, {"city": rx}]
    if search_q:
        srx = {"$regex": re.escape(search_q.strip()), "$options": "i"}
        text_or = [
            {"title_it": srx}, {"title_en": srx},
            {"description_it": srx}, {"description_en": srx},
            {"location_name": srx},
        ]
        if "$or" in q:
            q["$and"] = [{"$or": q.pop("$or")}, {"$or": text_or}]
        else:
            q["$or"] = text_or
    # Ticketing sources (BoxOffice / Orientare) live in their own category, hidden unless requested
    _ticket_rx = r"^(BoxOffice|Orientare)"
    if category == "ticket":
        q["source_name"] = {"$regex": _ticket_rx}
    else:
        q["source_name"] = {"$not": {"$regex": _ticket_rx}}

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
        if lat is not None and lon is not None and not city and not search_q:
            dist = haversine_km(lat, lon, d["latitude"], d["longitude"])
            if dist > radius_km:
                continue
            d["distance_km"] = round(dist, 2)
        elif lat is not None and lon is not None:
            d["distance_km"] = round(haversine_km(lat, lon, d["latitude"], d["longitude"]), 2)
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
        "title_fr": None,
        "title_es": None,
        "description_it": body.description_it,
        "description_en": None,
        "description_de": None,
        "description_fr": None,
        "description_es": None,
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


async def _overpass_pois(lat: float, lon: float, radius_km: float) -> list:
    """Fetch real nearby beaches / viewpoints / museums / historic attractions from OSM."""
    import httpx
    r_m = int(min(radius_km, 25) * 1000)
    q = (
        f'[out:json][timeout:20];('
        f'node["natural"="beach"](around:{r_m},{lat},{lon});'
        f'node["tourism"~"attraction|viewpoint|museum|artwork"]["name"](around:{r_m},{lat},{lon});'
        f'node["historic"]["name"](around:{r_m},{lat},{lon});'
        f');out 40;'
    )
    try:
        async with httpx.AsyncClient(timeout=25.0) as h:
            resp = await h.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": q},
                headers={"User-Agent": "LUMI-App/1.0 (events near POI)"},
            )
        data = resp.json()
    except Exception as e:
        log.warning(f"overpass pois: {e}")
        return []
    out = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        la, lo = el.get("lat"), el.get("lon")
        if la is None or lo is None:
            continue
        if tags.get("natural") == "beach":
            kind, nm = "beach", tags.get("name") or "Spiaggia"
        elif tags.get("tourism") == "viewpoint":
            kind, nm = "viewpoint", tags.get("name") or "Punto panoramico"
        elif tags.get("tourism") == "museum":
            kind, nm = "museum", tags.get("name")
        elif tags.get("historic"):
            kind, nm = "attraction", tags.get("name")
        else:
            kind, nm = "attraction", tags.get("name")
        if not nm:
            continue
        website = tags.get("website") or tags.get("contact:website")
        if website:
            src_name, src_url = "Sito ufficiale", website
        else:
            src_name, src_url = "OpenStreetMap", f"https://www.openstreetmap.org/node/{el.get('id')}"
        out.append({
            "id": f"osm-{el.get('id')}",
            "name": nm,
            "kind": kind,
            "latitude": la,
            "longitude": lo,
            "description": tags.get("description", "") or "",
            "image_url": None,
            "distance_km": round(haversine_km(lat, lon, la, lo), 2),
            "source_name": src_name,
            "source_url": src_url,
        })
    return out


@api.get("/events/{event_id}/nearby-pois", response_model=List[POIOut])
async def nearby_pois(event_id: str, radius_km: float = 15):
    ev = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not ev:
        raise HTTPException(404, "Event not found")
    lat, lon = ev["latitude"], ev["longitude"]
    out = []
    pois = await db.pois.find({}, {"_id": 0}).to_list(500)
    for p in pois:
        d = haversine_km(lat, lon, p["latitude"], p["longitude"])
        if d <= radius_km:
            p["distance_km"] = round(d, 2)
            out.append(p)
    # augment with real nearby beaches / attractions from OpenStreetMap
    osm = await _overpass_pois(lat, lon, radius_km)
    seen = {(p.get("name") or "").strip().lower() for p in out}
    for p in osm:
        key = (p.get("name") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(p)
    out.sort(key=lambda x: x.get("distance_km") if x.get("distance_km") is not None else 1e9)
    # only keep POIs that have a verified reference link
    out = [p for p in out if p.get("source_url")]
    out = out[:10]
    await _enrich_pois_photos(out)
    for p in out:
        p["recommended_for"] = _recommended_for(p.get("kind"))
    return out


class UISettingsIn(BaseModel):
    banner_crop: int = Field(default=7, ge=0, le=60)


@api.get("/settings/ui")
async def get_ui_settings():
    doc = await db.settings.find_one({"id": "ui"}, {"_id": 0})
    return {"banner_crop": (doc or {}).get("banner_crop", 7)}


@api.put("/admin/settings/ui")
async def update_ui_settings(body: UISettingsIn, _: dict = Depends(require_admin)):
    await db.settings.update_one({"id": "ui"}, {"$set": {"banner_crop": body.banner_crop}}, upsert=True)
    return {"banner_crop": body.banner_crop}


@api.get("/pois", response_model=List[POIOut])
async def list_pois(kind: Optional[str] = None, lat: Optional[float] = None, lon: Optional[float] = None, city: Optional[str] = None, search_q: Optional[str] = Query(None, alias="q")):
    q: dict = {}
    if kind:
        q["kind"] = kind
    if city:
        q["city"] = {"$regex": city, "$options": "i"}
    if search_q:
        srx = {"$regex": re.escape(search_q.strip()), "$options": "i"}
        q["$or"] = [{"name": srx}, {"description": srx}]
    pois = await db.pois.find(q, {"_id": 0}).to_list(500)
    out = []
    for p in pois:
        if not p.get("source_url"):
            continue
        if lat is not None and lon is not None:
            p["distance_km"] = round(haversine_km(lat, lon, p["latitude"], p["longitude"]), 2)
        out.append(p)
    if lat is not None and lon is not None:
        out.sort(key=lambda x: x.get("distance_km") if x.get("distance_km") is not None else 1e9)
    else:
        out.sort(key=lambda x: (x.get("name") or ""))
    await _enrich_pois_photos(out)
    for p in out:
        p["recommended_for"] = _recommended_for(p.get("kind"))
    return out


class PoiUpsert(BaseModel):
    name: str = Field(min_length=1)
    kind: str = "attraction"
    latitude: float
    longitude: float
    description: str = ""
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    city: Optional[str] = None
    image_url: Optional[str] = None


@api.get("/admin/pois", response_model=List[POIOut])
async def admin_list_pois(kind: Optional[str] = None, _: dict = Depends(require_admin)):
    q: dict = {}
    if kind:
        q["kind"] = kind
    pois = await db.pois.find(q, {"_id": 0}).to_list(1000)
    pois.sort(key=lambda x: (x.get("kind") or "", x.get("name") or ""))
    return pois


@api.post("/admin/pois", response_model=POIOut)
async def admin_create_poi(body: PoiUpsert, _: dict = Depends(require_admin)):
    doc = body.model_dump()
    doc["id"] = f"adm-{uuid.uuid4().hex[:10]}"
    if not doc.get("source_url"):
        doc["source_url"] = f"https://www.openstreetmap.org/?mlat={doc['latitude']}&mlon={doc['longitude']}#map=16/{doc['latitude']}/{doc['longitude']}"
        doc["source_name"] = doc.get("source_name") or "OpenStreetMap"
    await db.pois.insert_one(dict(doc))
    doc.pop("_id", None)
    return doc


@api.patch("/admin/pois/{poi_id}", response_model=POIOut)
async def admin_update_poi(poi_id: str, body: PoiUpsert, _: dict = Depends(require_admin)):
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    await db.pois.update_one({"id": poi_id}, {"$set": upd})
    r = await db.pois.find_one({"id": poi_id}, {"_id": 0})
    if not r:
        raise HTTPException(404, "POI not found")
    return r


@api.delete("/admin/pois/{poi_id}")
async def admin_delete_poi(poi_id: str, _: dict = Depends(require_admin)):
    res = await db.pois.delete_one({"id": poi_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "POI not found")
    return {"deleted": True}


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
        updates["title_fr"] = None
        updates["title_es"] = None
        updates["description_en"] = None
        updates["description_de"] = None
        updates["description_fr"] = None
        updates["description_es"] = None

    if updates:
        await db.events.update_one({"id": event_id}, {"$set": updates})

    res = await db.events.find_one({"id": event_id}, {"_id": 0})
    if title_changed or desc_changed:
        background.add_task(translate_event_bg, event_id, res["title_it"], res.get("description_it", ""))
    return res


@api.get("/admin/events/all", response_model=List[EventOut])
async def admin_all_events(q: Optional[str] = None, imported: Optional[bool] = None, _: dict = Depends(require_admin)):
    """List published (approved) events for admin management, optional text search / imported-only."""
    query: dict = {"status": "approved"}
    if imported:
        query["source"] = {"$in": ["site_import", "google_import", "social_import"]}
    if q:
        rx = {"$regex": q, "$options": "i"}
        query["$or"] = [{"title_it": rx}, {"location_name": rx}]
    docs = await db.events.find(query, {"_id": 0}).sort("start_datetime", 1).to_list(500)
    return docs


@api.delete("/admin/events/{event_id}")
async def admin_delete_event(event_id: str, _: dict = Depends(require_admin)):
    res = await db.events.delete_one({"id": event_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Event not found")
    return {"deleted": True}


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


@api.post("/admin/events/approve-all")
async def admin_approve_all(_: dict = Depends(require_admin)):
    """Approve every pending event coming from automatic/AI imports in one tap."""
    res = await db.events.update_many(
        {"status": "pending", "source": {"$in": ["site_import", "google_import", "social_import", "poster_import"]}},
        {"$set": {"status": "approved"}},
    )
    return {"approved": res.modified_count}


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
    """Fetch a public URL and return {text, image, images}.
    - image: og:image / twitter:image (page-level, used as fallback)
    - images: list of {url, alt} content images (absolute URLs) for per-event matching"""
    import httpx, re
    from urllib.parse import urljoin
    out = {"text": "", "image": None, "images": []}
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
            out["text"] = text[:6000]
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
    return u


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
        "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
        "description_it": parsed.get("description_it") or "",
        "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
        "start_datetime": start_dt.isoformat(),
        "end_datetime": None,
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
        "image_url": _clean_image_url(parsed.get("image_url")) or fallback_image,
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
        low = raw.lower()
        if "instagram.com" in low or "facebook.com" in low or "fb.watch" in low:
            raise HTTPException(
                422,
                "I link Instagram/Facebook non sono leggibili automaticamente (richiedono il login). "
                "Copia e incolla il TESTO del post qui sotto, oppure usa 'Carica locandina (AI)' con uno screenshot del post.",
            )
        meta = await _fetch_url_meta(raw)
        fallback_image = meta.get("image")
        source_text = (meta.get("text") + "\n\nURL: " + raw) if meta.get("text") else raw
        if not meta.get("text") or len(meta.get("text") or "") < 60:
            raise HTTPException(
                422,
                "Impossibile leggere il contenuto di questo link (pagina protetta o vuota). "
                "Copia e incolla il testo della pagina, oppure carica la locandina come immagine.",
            )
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
            "title_it": d.title_it, "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
            "description_it": d.description_it, "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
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


@api.post("/admin/import-poster")
async def import_poster_preview(file: UploadFile = File(...), admin: dict = Depends(require_admin)):
    """Admin uploads an event poster/flyer image; Gemini vision extracts event drafts.
    The poster is stored on Object Storage and becomes the events' photo."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "Immagine troppo grande (max 8MB)")
    ct = file.content_type or "image/jpeg"
    ext = "png" if "png" in ct else ("webp" if "webp" in ct else "jpg")
    poster_url = None
    try:
        path = f"{_APP_NAME}/uploads/{admin['id']}/{uuid.uuid4()}.{ext}"
        await run_in_threadpool(_put_object, path, data, ct)
        poster_url = f"/api/files/{path}"
    except Exception as e:
        log.warning(f"poster upload: {e}")
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    import base64
    b64 = base64.b64encode(data).decode()
    mood_list = ", ".join(f'{m["id"]} ({m["name_it"]})' for m in moods)
    today = datetime.now(timezone.utc).date().isoformat()
    system = "You read Italian event posters/flyers for Sardinia events. Output ONLY valid JSON, no markdown."
    prompt = (
        f"Leggi questa locandina ed estrai gli eventi. Oggi è {today}: se manca l'anno usa la prossima data futura.\n"
        'Restituisci un JSON array: [{"title_it": string, "description_it": string breve, '
        '"start_datetime": string ISO 8601 con orario, "location_name": string, '
        '"location_query": "luogo, città, Sardegna", "is_free": bool, "price": numero o null, '
        f'"ticket_link": null, "mood_ids": array di massimo 2 tra [{mood_list}], "time_preset": null}}]'
    )
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"poster-{uuid.uuid4()}",
            system_message=system,
        ).with_model("gemini", "gemini-3-flash-preview")
        resp = await chat.send_message(UserMessage(text=prompt, file_contents=[ImageContent(image_base64=b64)]))
    except Exception as e:
        log.warning(f"poster AI: {e}")
        raise HTTPException(502, "Errore lettura AI della locandina")
    parsed_list = _extract_json((resp or "").strip()) or []
    if isinstance(parsed_list, dict):
        parsed_list = [parsed_list]
    if not parsed_list:
        raise HTTPException(422, "Nessun evento riconosciuto nella locandina")
    drafts = []
    for parsed in parsed_list[:10]:
        try:
            parsed["image_url"] = None  # always use the uploaded poster as photo
            drafts.append(await _parsed_to_draft(parsed, moods, poster_url))
        except Exception as e:
            log.warning(f"poster draft: {e}")
    return {"drafts": drafts, "poster_url": poster_url}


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


@api.get("/restaurants/search")
async def restaurants_search(q: str, lat: Optional[float] = None, lon: Optional[float] = None, limit: int = 8):
    """Search restaurants/venues by name via Nominatim (free OSM). Returns exact place names + coords."""
    import httpx
    if not q or len(q.strip()) < 2:
        return []
    query = f"{q.strip()}, Sardegna"
    try:
        async with httpx.AsyncClient(timeout=9.0) as h:
            r = await h.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": query, "format": "json", "addressdetails": 1, "namedetails": 1, "limit": limit, "countrycodes": "it"},
                headers={"User-Agent": "LUMI-App/1.0"},
            )
            if r.status_code != 200:
                return []
            data = r.json()
    except Exception as e:
        log.warning(f"restaurant search error: {e}")
        return []
    out = []
    for it in data:
        try:
            rlat = float(it.get("lat")); rlon = float(it.get("lon"))
        except Exception:
            continue
        nd = it.get("namedetails") or {}
        addr = it.get("address") or {}
        display = it.get("display_name", "")
        name = nd.get("name") or (display.split(",")[0] if display else q)
        addr_bits = [addr.get(k) for k in ["road", "suburb", "village", "town", "city", "municipality"] if addr.get(k)]
        short_addr = ", ".join(dict.fromkeys([b for b in addr_bits if b]))
        row = {
            "id": str(it.get("osm_id") or it.get("place_id") or uuid.uuid4()),
            "name": name,
            "latitude": rlat, "longitude": rlon,
            "cuisine": "",
            "address": short_addr or display,
        }
        if lat is not None and lon is not None:
            row["distance_km"] = round(haversine_km(lat, lon, rlat, rlon), 2)
        out.append(row)
    return out[:limit]


# --------------------- Object Storage (Emergent managed) ---------------------
STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
_APP_NAME = "lumi-sardegna"
_storage_key = None


def _init_storage():
    global _storage_key
    if _storage_key:
        return _storage_key
    import requests
    resp = requests.post(f"{STORAGE_URL}/init", json={"emergent_key": EMERGENT_LLM_KEY}, timeout=30)
    resp.raise_for_status()
    _storage_key = resp.json()["storage_key"]
    return _storage_key


def _put_object(path: str, data: bytes, content_type: str) -> dict:
    import requests
    global _storage_key
    key = _init_storage()
    resp = requests.put(f"{STORAGE_URL}/objects/{path}",
                        headers={"X-Storage-Key": key, "Content-Type": content_type}, data=data, timeout=120)
    if resp.status_code == 503:
        _storage_key = None
        key = _init_storage()
        resp = requests.put(f"{STORAGE_URL}/objects/{path}",
                            headers={"X-Storage-Key": key, "Content-Type": content_type}, data=data, timeout=120)
    resp.raise_for_status()
    return resp.json()


def _get_object(path: str):
    import requests
    global _storage_key
    key = _init_storage()
    resp = requests.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": key}, timeout=60)
    if resp.status_code == 503:
        _storage_key = None
        key = _init_storage()
        resp = requests.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": key}, timeout=60)
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")


@api.post("/admin/upload-image")
async def admin_upload_image(file: UploadFile = File(...), admin: dict = Depends(require_admin)):
    """Admin uploads an image (event photo) to object storage; returns a public backend URL."""
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "Immagine troppo grande (max 8MB)")
    ext = "jpg"
    ct = file.content_type or "image/jpeg"
    if "png" in ct:
        ext = "png"
    elif "webp" in ct:
        ext = "webp"
    path = f"{_APP_NAME}/uploads/{admin['id']}/{uuid.uuid4()}.{ext}"
    try:
        await run_in_threadpool(_put_object, path, data, ct)
    except Exception as e:
        log.warning(f"upload-image error: {e}")
        raise HTTPException(502, "Upload non riuscito")
    return {"url": f"/api/files/{path}"}


@api.get("/files/{path:path}")
async def get_file(path: str):
    """Public read for stored images (event photos are public content)."""
    try:
        content, ct = await run_in_threadpool(_get_object, path)
    except Exception:
        raise HTTPException(404, "File non trovato")
    return Response(content=content, media_type=ct, headers={"Cache-Control": "public, max-age=86400"})


# --------------------- Rich share pages (WhatsApp/social link previews) ---------------------

def _share_base(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto", "https")
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    return f"{proto}://{host}"


def _share_html(title: str, desc: str, image: Optional[str], target_url: str, page_url: str) -> str:
    import html as _h
    t = _h.escape(title or "LUMI")
    d = _h.escape((desc or "")[:200])
    og_img = f'<meta property="og:image" content="{_h.escape(image)}"/>\n<meta name="twitter:image" content="{_h.escape(image)}"/>' if image else ""
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{t} · LUMI</title>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="LUMI · Sardinia"/>
<meta property="og:title" content="{t}"/>
<meta property="og:description" content="{d}"/>
{og_img}
<meta property="og:url" content="{page_url}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta http-equiv="refresh" content="0;url={target_url}"/>
</head><body style="font-family:sans-serif;background:#E4F0F6;display:flex;flex-direction:column;gap:16px;align-items:center;justify-content:center;height:100vh;margin:0">
<p style="color:#1C1C1A;font-size:16px;text-align:center;padding:0 24px">{t}</p>
<a href="{target_url}" style="background:#629983;color:#fff;padding:14px 28px;border-radius:999px;text-decoration:none;font-weight:bold">Apri in LUMI</a>
</body></html>"""


def _abs_img(base: str, img: Optional[str]) -> Optional[str]:
    if not img:
        return None
    return img if img.startswith("http") else f"{base}{img}"


@api.get("/share/event/{event_id}", response_class=HTMLResponse)
async def share_event_page(event_id: str, request: Request):
    d = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Event not found")
    base = _share_base(request)
    dt = ""
    try:
        dt = datetime.fromisoformat(d["start_datetime"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y %H:%M")
    except Exception:
        pass
    desc = f"📅 {dt} · 📍 {d.get('location_name', '')}"
    return HTMLResponse(_share_html(
        d.get("title_it") or "Evento", desc, _abs_img(base, d.get("image_url")),
        f"{base}/event/{event_id}", f"{base}/api/share/event/{event_id}",
    ))


@api.get("/share/mesa/{mesa_id}", response_class=HTMLResponse)
async def share_mesa_page(mesa_id: str, request: Request):
    d = await db.mesa.find_one({"id": mesa_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Sa Mesa not found")
    base = _share_base(request)
    dt = ""
    try:
        dt = datetime.fromisoformat(d["datetime"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y %H:%M")
    except Exception:
        pass
    desc = f"🍽️ Sa Mesa · 📅 {dt} · 📍 {d.get('restaurant_address') or d.get('restaurant_name', '')}"
    return HTMLResponse(_share_html(
        d.get("restaurant_name") or "Sa Mesa", desc, f"{base}/api/share/mesa/{mesa_id}/card.png",
        f"{base}/mesa/{mesa_id}", f"{base}/api/share/mesa/{mesa_id}",
    ))


_IT_DAYS = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
_IT_MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
_FONT_DIR = Path(__file__).parent.parent / "frontend" / "assets" / "fonts"
_LOGO_PATH = Path(__file__).parent.parent / "frontend" / "assets" / "images" / "lumi-logo-new.png"


def _render_mesa_card(d: dict, link: str) -> bytes:
    """Draw the Sa Mesa share card as a PNG (1080x1350, IG-friendly) with PIL."""
    from PIL import Image as PImage, ImageDraw, ImageFont
    import io
    W, H = 1080, 1350
    GREEN, SAGE, DARK, GRAY = "#629983", "#8EBCA4", "#1C1C1A", "#6B6B66"
    img = PImage.new("RGB", (W, H), "#FFFFFF")
    # soft sage decorative curves (echoing the round logo)
    overlay = PImage.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([W - 320, -260, W + 280, 340], fill=(142, 188, 164, 80))
    od.ellipse([-300, H - 340, 320, H + 280], fill=(142, 188, 164, 62))
    od.ellipse([-120, 470, 130, 720], outline=(142, 188, 164, 70), width=26)
    od.ellipse([W - 120, H - 480, W - 70, H - 430], fill=(98, 153, 131, 90))
    img = PImage.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    dr = ImageDraw.Draw(img)

    def _font(name: str, size: int):
        try:
            return ImageFont.truetype(str(_FONT_DIR / name), size)
        except Exception:
            return ImageFont.load_default()

    f_brand = _font("Poppins-Bold.ttf", 38)
    f_title = _font("Poppins-Bold.ttf", 78)
    f_date = _font("Poppins-Regular.ttf", 40)
    f_people = _font("Poppins-Bold.ttf", 44)
    f_link = _font("Poppins-Regular.ttf", 30)

    # logo centered top (white background made transparent)
    try:
        logo = PImage.open(_LOGO_PATH).convert("RGBA")
        logo.thumbnail((250, 250))
        logo.putdata([(r, g, b, 0) if r > 242 and g > 242 and b > 242 else (r, g, b, a) for r, g, b, a in logo.getdata()])
        img.paste(logo, ((W - logo.width) // 2, 110), logo)
        y = 110 + logo.height + 34
    except Exception:
        y = 200

    def _center(text: str, fnt, fill, yy: int, ls: int = 0) -> int:
        if ls:
            text = (" " * 1).join(text)  # light letterspacing
        bbox = dr.textbbox((0, 0), text, font=fnt)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        dr.text(((W - tw) // 2, yy), text, font=fnt, fill=fill)
        return yy + th

    y = _center("SA MESA · LUMI", f_brand, GREEN, y) + 70

    # title wrapped (max 3 lines)
    title = d.get("restaurant_name") or "Sa Mesa"
    words, lines, cur = title.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if dr.textbbox((0, 0), test, font=f_title)[2] > W - 160 and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = test
    lines.append(cur)
    for ln in lines[:3]:
        y = _center(ln, f_title, DARK, y) + 26
    y += 30

    # date in Italian
    try:
        dt = datetime.fromisoformat(str(d["datetime"]).replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Rome"))
        dtxt = f"{_IT_DAYS[dt.weekday()]} {dt.day} {_IT_MONTHS[dt.month - 1]} · ore {dt.strftime('%H:%M')}"
        y = _center(dtxt, f_date, GRAY, y) + 60
    except Exception:
        y += 20

    # participants pill
    taken = d.get("seats_taken") or len(d.get("attendees") or []) or 1
    ptxt = f"{taken}/{d.get('seats_total', '?')} partecipanti"
    bbox = dr.textbbox((0, 0), ptxt, font=f_people)
    pw = bbox[2] - bbox[0] + 130
    px, ph = (W - pw) // 2, 96
    dr.rounded_rectangle([px, y, px + pw, y + ph], radius=ph // 2, fill="#DCEAE2")
    dr.text((px + 90, y + (ph - (bbox[3] - bbox[1])) // 2 - bbox[1]), ptxt, font=f_people, fill=GREEN)
    dr.ellipse([px + 40, y + ph // 2 - 14, px + 68, y + ph // 2 + 14], fill=GREEN)  # simple people dot
    y += ph + 90

    # link pill (auto-shrink font so the full link fits)
    ltxt = link.replace("https://", "").replace("http://", "")
    lsize = 30
    while lsize > 16:
        f_link = _font("Poppins-Regular.ttf", lsize)
        bbox = dr.textbbox((0, 0), ltxt, font=f_link)
        if bbox[2] - bbox[0] <= W - 210:
            break
        lsize -= 2
    lw = min(bbox[2] - bbox[0] + 90, W - 120)
    lx, lh = (W - lw) // 2, 74
    ly = max(y, H - 170)
    dr.rounded_rectangle([lx, ly, lx + lw, ly + lh], radius=lh // 2, fill=GREEN)
    dr.text((lx + 45, ly + (lh - (bbox[3] - bbox[1])) // 2 - bbox[1]), ltxt, font=f_link, fill="#FFFFFF")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@api.get("/share/mesa/{mesa_id}/card.png")
async def share_mesa_card(mesa_id: str, request: Request):
    d = await db.mesa.find_one({"id": mesa_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Sa Mesa not found")
    base = _share_base(request)
    png = await run_in_threadpool(_render_mesa_card, d, f"{base}/api/share/mesa/{mesa_id}")
    return Response(content=png, media_type="image/png", headers={"Cache-Control": "no-cache"})



async def _place_photo(lat: Optional[float], lon: Optional[float], name: str = "") -> Optional[str]:
    """Best-effort real photo for a place from Wikimedia (free, no key).
    Strategy: Wikipedia (it) geosearch near the coords -> nearest page -> pageimages thumbnail.
    Returns an image URL or None."""
    import httpx
    if lat is None or lon is None:
        return None
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "LUMIApp/1.0 (+https://lumi.app; Sardinia tourism app)"}) as h:
            geo = await h.get(
                "https://it.wikipedia.org/w/api.php",
                params={
                    "action": "query", "format": "json", "list": "geosearch",
                    "gscoord": f"{lat}|{lon}", "gsradius": 800, "gslimit": 5,
                },
            )
            if geo.status_code != 200:
                return None
            hits = geo.json().get("query", {}).get("geosearch", [])
            if not hits:
                return None
            pageids = "|".join(str(x["pageid"]) for x in hits[:5])
            img = await h.get(
                "https://it.wikipedia.org/w/api.php",
                params={
                    "action": "query", "format": "json", "prop": "pageimages",
                    "piprop": "thumbnail", "pithumbsize": 700, "pageids": pageids,
                },
            )
            if img.status_code != 200:
                return None
            pages = img.json().get("query", {}).get("pages", {})
            # prefer the closest hit that actually has a thumbnail
            for hit in hits:
                p = pages.get(str(hit["pageid"]))
                if p and p.get("thumbnail", {}).get("source"):
                    return p["thumbnail"]["source"]
    except Exception as e:
        log.warning(f"place_photo error: {e}")
    return None


@api.get("/place/photo")
async def place_photo(lat: float, lon: float, name: str = ""):
    """Return {image: url|null} — a real nearby photo from Wikimedia when available."""
    return {"image": await _place_photo(lat, lon, name)}


def _recommended_for(kind: str) -> list:
    """Audience suggestions for a place, based on its kind."""
    k = (kind or "").lower()
    if k == "museum":
        return ["adults", "children", "schools", "teachers", "families"]
    if k in ("beach", "cove"):
        return ["adults", "children", "families"]
    if k == "viewpoint":
        return ["adults", "families"]
    if k == "restaurant":
        return ["adults", "families"]
    # attraction / historic / other
    return ["adults", "children", "schools", "teachers", "families"]


# WMO weather interpretation codes (Open-Meteo)
_WEATHER_CODES = {
    0: "clear", 1: "mainly_clear", 2: "partly_cloudy", 3: "overcast",
    45: "fog", 48: "fog", 51: "drizzle", 53: "drizzle", 55: "drizzle",
    56: "drizzle", 57: "drizzle", 61: "rain", 63: "rain", 65: "rain",
    66: "rain", 67: "rain", 71: "snow", 73: "snow", 75: "snow", 77: "snow",
    80: "showers", 81: "showers", 82: "showers", 85: "snow", 86: "snow",
    95: "thunderstorm", 96: "thunderstorm", 99: "thunderstorm",
}


@api.get("/weather")
async def weather(lat: float, lon: float):
    """Current weather for a place via Open-Meteo (free, no key)."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=8.0) as h:
            r = await h.get(
                "https://api.open-meteo.com/v1/forecast",
                params={"latitude": lat, "longitude": lon, "current": "temperature_2m,weather_code", "timezone": "auto"},
            )
            data = r.json()
        cur = data.get("current", {})
        code = cur.get("weather_code")
        return {
            "temperature": cur.get("temperature_2m"),
            "weather_code": code,
            "condition": _WEATHER_CODES.get(code, "unknown"),
        }
    except Exception as e:
        log.warning(f"weather error: {e}")
        return {"temperature": None, "weather_code": None, "condition": "unknown"}


async def _wiki_photo_by_name(name: str) -> Optional[str]:
    """Find a Wikimedia (it) thumbnail by page title search. Best-effort, no key."""
    if not name:
        return None
    import httpx
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "LUMIApp/1.0 (+https://lumi.app; Sardinia tourism app)"}) as h:
            r = await h.get(
                "https://it.wikipedia.org/w/api.php",
                params={
                    "action": "query", "format": "json", "generator": "search",
                    "gsrsearch": name, "gsrlimit": 3, "prop": "pageimages",
                    "piprop": "thumbnail", "pithumbsize": 700,
                },
            )
            if r.status_code != 200:
                return None
            pages = r.json().get("query", {}).get("pages", {})
            best = sorted(pages.values(), key=lambda p: p.get("index", 99))
            for p in best:
                thumb = p.get("thumbnail", {}).get("source")
                if thumb:
                    return thumb
    except Exception as e:
        log.warning(f"wiki photo by name '{name}': {e}")
    return None


async def _poi_photo(poi: dict) -> Optional[str]:
    """Return a real photo for a POI, using a persistent cache (place_photos)."""
    import re
    if poi.get("image_url"):
        return poi["image_url"]
    key = poi.get("id") or f"{poi.get('latitude')},{poi.get('longitude')}"
    cached = await db.place_photos.find_one({"key": key}, {"_id": 0})
    if cached is not None:
        return cached.get("image_url")
    name = poi.get("name", "")
    kind = (poi.get("kind") or "").lower()
    lat, lon = poi.get("latitude"), poi.get("longitude")
    if kind in ("museum", "attraction"):
        # museums/monuments: search by exact name first (more specific than geosearch)
        img = await _wiki_photo_by_name(name)
        if not img:
            base = re.sub(r"\s*\(.*?\)\s*", " ", name).strip()
            if base and base != name:
                img = await _wiki_photo_by_name(base)
        if not img:
            img = await _place_photo(lat, lon, name)
    else:
        img = await _place_photo(lat, lon, name)
        if not img:
            img = await _wiki_photo_by_name(name)
    await db.place_photos.update_one(
        {"key": key},
        {"$set": {"key": key, "image_url": img, "at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    return img


async def _enrich_pois_photos(items: list) -> None:
    """Fill image_url for POIs in-place, in parallel, using the photo cache."""
    missing = [p for p in items if not p.get("image_url")]
    if not missing:
        return
    try:
        imgs = await asyncio.gather(*[_poi_photo(p) for p in missing])
        for p, im in zip(missing, imgs):
            if im:
                p["image_url"] = im
    except Exception as e:
        log.warning(f"enrich pois photos: {e}")


async def _enrich_museum_photos() -> None:
    """One-off: persist Wikimedia photos on museum POIs missing an image."""
    try:
        museums = await db.pois.find(
            {"kind": "museum", "$or": [{"image_url": {"$in": [None, ""]}}, {"image_url": {"$exists": False}}]},
            {"_id": 0},
        ).to_list(200)
        for m in museums:
            img = await _poi_photo(m)
            if img:
                await db.pois.update_one({"id": m["id"]}, {"$set": {"image_url": img}})
    except Exception as e:
        log.warning(f"enrich museum photos: {e}")


# --------------------- Sa Mesa (community lunches) ---------------------

def _mesa_out(doc: dict) -> dict:
    doc.pop("_id", None)
    doc["seats_taken"] = len(doc.get("attendees", []))
    doc.setdefault("local_food", False)
    doc.setdefault("sustainability_avg", 0)
    doc.setdefault("sustainability_count", 0)
    return doc


@api.get("/mesa", response_model=List[MesaOut])
async def list_mesa(lat: Optional[float] = None, lon: Optional[float] = None, radius_km: float = 100):
    now = datetime.now(timezone.utc).isoformat()
    docs = await db.mesa.find({"datetime": {"$gte": now}}, {"_id": 0}).sort("datetime", 1).to_list(300)
    out = []
    for d in docs:
        if lat is not None and lon is not None:
            dist = haversine_km(lat, lon, d["restaurant_lat"], d["restaurant_lon"])
            if dist > radius_km:
                continue
            d["distance_km"] = round(dist, 2)
        out.append(_mesa_out(d))
    if lat is not None and lon is not None:
        out.sort(key=lambda x: x.get("distance_km") if x.get("distance_km") is not None else 1e9)
    return out


@api.get("/me/mesas")
async def my_mesas(user: dict = Depends(get_current_user)):
    """Tables the user hosts or attends, split into upcoming and past."""
    uid = user["id"]
    docs = await db.mesa.find({"attendees.id": uid}, {"_id": 0}).sort("datetime", 1).to_list(500)
    now = datetime.now(timezone.utc).isoformat()
    hosting, attending = [], []
    for d in docs:
        m = _mesa_out(d)
        m["is_past"] = (m.get("datetime") or "") < now if isinstance(m.get("datetime"), str) else False
        if d.get("host_id") == uid:
            hosting.append(m)
        else:
            attending.append(m)
    return {"hosting": hosting, "attending": attending}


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
        "restaurant_image": body.restaurant_image,
        "datetime": body.datetime.isoformat(),
        "seats_total": body.seats_total,
        "note": body.note,
        "local_food": body.local_food,
        "sustainability_avg": 0,
        "sustainability_count": 0,
        "host_id": user["id"],
        "host_name": user["name"],
        "attendees": [{"id": user["id"], "name": user["name"]}],
        "created_at": now.isoformat(),
    }
    await db.mesa.insert_one(dict(doc))
    # fetch a real venue photo in the background so mesa creation stays fast
    if not body.restaurant_image:
        asyncio.create_task(_fill_mesa_photo(mid, body.restaurant_lat, body.restaurant_lon, body.restaurant_name))
    return _mesa_out(doc)


async def _fill_mesa_photo(mesa_id: str, lat: float, lon: float, name: str):
    try:
        img = await _place_photo(lat, lon, name)
        if img:
            await db.mesa.update_one({"id": mesa_id}, {"$set": {"restaurant_image": img}})
    except Exception as e:
        log.warning(f"fill_mesa_photo error: {e}")


@api.get("/mesa/{mesa_id}", response_model=MesaOut)
async def get_mesa(mesa_id: str, user: Optional[dict] = Depends(get_current_user_optional)):
    d = await db.mesa.find_one({"id": mesa_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    out = _mesa_out(d)
    if user:
        mine = await db.mesa_ratings.find_one({"mesa_id": mesa_id, "user_id": user["id"]}, {"_id": 0})
        out["my_rating"] = mine["stars"] if mine else None
    return out


class RatingIn(BaseModel):
    stars: int = Field(ge=1, le=5)


async def _recompute_mesa_rating(mesa_id: str) -> dict:
    ratings = await db.mesa_ratings.find({"mesa_id": mesa_id}, {"_id": 0}).to_list(2000)
    count = len(ratings)
    avg = round(sum(r["stars"] for r in ratings) / count, 1) if count else 0
    await db.mesa.update_one({"id": mesa_id}, {"$set": {"sustainability_avg": avg, "sustainability_count": count}})
    return {"avg": avg, "count": count}


@api.post("/mesa/{mesa_id}/rate", response_model=MesaOut)
async def rate_mesa(mesa_id: str, body: RatingIn, user: dict = Depends(get_current_user)):
    d = await db.mesa.find_one({"id": mesa_id})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    now = datetime.now(timezone.utc).isoformat()
    await db.mesa_ratings.update_one(
        {"mesa_id": mesa_id, "user_id": user["id"]},
        {"$set": {"stars": body.stars, "updated_at": now},
         "$setOnInsert": {"id": str(uuid.uuid4()), "mesa_id": mesa_id, "user_id": user["id"], "created_at": now}},
        upsert=True,
    )
    stats = await _recompute_mesa_rating(mesa_id)
    d = await db.mesa.find_one({"id": mesa_id}, {"_id": 0})
    out = _mesa_out(d)
    out["my_rating"] = body.stars
    return out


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
    # notify existing attendees (everyone already at the table) that someone joined
    others = [a["id"] for a in attendees if a["id"] != user["id"]]
    await _notify(others, "mesa_join", "Nuovo partecipante", f'{user["name"]} si è unito a "{d.get("restaurant_name","")}"', mesa_id)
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


class MesaUpdate(BaseModel):
    restaurant_name: Optional[str] = None
    restaurant_lat: Optional[float] = None
    restaurant_lon: Optional[float] = None
    restaurant_address: Optional[str] = None
    datetime: Optional[datetime] = None
    seats_total: Optional[int] = Field(default=None, ge=2, le=20)
    note: Optional[str] = None
    local_food: Optional[bool] = None


@api.patch("/mesa/{mesa_id}", response_model=MesaOut)
async def update_mesa(mesa_id: str, body: MesaUpdate, user: dict = Depends(get_current_user)):
    d = await db.mesa.find_one({"id": mesa_id})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    if d["host_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(403, "Non autorizzato")
    upd: dict = {}
    if body.restaurant_name is not None:
        upd["restaurant_name"] = body.restaurant_name
    if body.restaurant_lat is not None:
        upd["restaurant_lat"] = body.restaurant_lat
    if body.restaurant_lon is not None:
        upd["restaurant_lon"] = body.restaurant_lon
    if body.restaurant_address is not None:
        upd["restaurant_address"] = body.restaurant_address
    if body.datetime is not None:
        upd["datetime"] = body.datetime.isoformat()
    if body.note is not None:
        upd["note"] = body.note
    if body.local_food is not None:
        upd["local_food"] = body.local_food
    if body.seats_total is not None:
        taken = len(d.get("attendees", []))
        if body.seats_total < taken:
            raise HTTPException(400, f"Ci sono già {taken} partecipanti")
        upd["seats_total"] = body.seats_total
    # if location changed, refresh photo in background
    loc_changed = ("restaurant_lat" in upd or "restaurant_lon" in upd)
    if upd:
        await db.mesa.update_one({"id": mesa_id}, {"$set": upd})
        d.update(upd)
    if loc_changed:
        upd_name = upd.get("restaurant_name", d.get("restaurant_name", ""))
        asyncio.create_task(_fill_mesa_photo(mesa_id, d["restaurant_lat"], d["restaurant_lon"], upd_name))
    return _mesa_out(d)


@api.delete("/mesa/{mesa_id}")
async def delete_mesa(mesa_id: str, user: dict = Depends(get_current_user)):
    d = await db.mesa.find_one({"id": mesa_id})
    if not d:
        raise HTTPException(404, "Tavolo non trovato")
    if d["host_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(403, "Non autorizzato")
    await db.mesa.delete_one({"id": mesa_id})
    await db.mesa_messages.delete_many({"mesa_id": mesa_id})
    # notify attendees the table was cancelled
    others = [a["id"] for a in d.get("attendees", []) if a["id"] != user["id"]]
    if others:
        await _notify(others, "mesa_cancel", "Tavolo annullato", f'Il tavolo "{d.get("restaurant_name","")}" è stato annullato', None)
    return {"deleted": True}


# --------------------- Sustainability content ---------------------

@api.get("/sustainability")
async def sustainability(lang: str = "it"):
    def L(d: dict) -> str:
        return d.get(lang) or d.get("it") or ""
    tips_src = [
        {"icon": "water-outline",
         "title": {"it": "Rispetta spiagge e dune", "en": "Respect beaches and dunes", "de": "Strände und Dünen respektieren", "fr": "Respectez les plages et les dunes", "es": "Respeta playas y dunas"},
         "text": {"it": "Non raccogliere sabbia, conchiglie o ciottoli: portarli via è vietato e danneggia gli ecosistemi costieri.", "en": "Do not collect sand, shells or pebbles: taking them away is forbidden and harms coastal ecosystems.", "de": "Sammle keinen Sand, keine Muscheln oder Kiesel: Das Mitnehmen ist verboten und schadet den Küstenökosystemen.", "fr": "Ne ramassez ni sable, ni coquillages, ni galets : les emporter est interdit et nuit aux écosystèmes côtiers.", "es": "No recojas arena, conchas ni guijarros: llevárselos está prohibido y daña los ecosistemas costeros."}},
        {"icon": "trash-outline",
         "title": {"it": "Porta via i rifiuti", "en": "Take your waste with you", "de": "Nimm deinen Müll mit", "fr": "Emportez vos déchets", "es": "Llévate tus residuos"},
         "text": {"it": "Lascia ogni luogo più pulito di come l'hai trovato. Usa borracce riutilizzabili invece della plastica monouso.", "en": "Leave every place cleaner than you found it. Use reusable bottles instead of single-use plastic.", "de": "Hinterlasse jeden Ort sauberer, als du ihn vorgefunden hast. Nutze wiederverwendbare Flaschen statt Einwegplastik.", "fr": "Laissez chaque lieu plus propre que vous ne l'avez trouvé. Utilisez des gourdes réutilisables plutôt que du plastique jetable.", "es": "Deja cada lugar más limpio de como lo encontraste. Usa botellas reutilizables en lugar de plástico de un solo uso."}},
        {"icon": "walk-outline",
         "title": {"it": "Segui i sentieri", "en": "Stay on the trails", "de": "Bleib auf den Wegen", "fr": "Suivez les sentiers", "es": "Sigue los senderos"},
         "text": {"it": "Cammina sui percorsi segnati per proteggere la macchia mediterranea e la fauna locale.", "en": "Walk on marked paths to protect the Mediterranean scrub and local wildlife.", "de": "Gehe auf markierten Wegen, um die Macchia und die einheimische Tierwelt zu schützen.", "fr": "Marchez sur les sentiers balisés pour protéger le maquis méditerranéen et la faune locale.", "es": "Camina por los senderos señalizados para proteger el monte mediterráneo y la fauna local."}},
        {"icon": "restaurant-outline",
         "title": {"it": "Mangia locale e di stagione", "en": "Eat local and seasonal", "de": "Iss lokal und saisonal", "fr": "Mangez local et de saison", "es": "Come local y de temporada"},
         "text": {"it": "Scegli ristoranti e produttori del territorio: sostieni l'economia locale e riduci l'impronta ambientale.", "en": "Choose local restaurants and producers: support the local economy and reduce your environmental footprint.", "de": "Wähle lokale Restaurants und Erzeuger: Unterstütze die lokale Wirtschaft und reduziere deinen ökologischen Fußabdruck.", "fr": "Choisissez les restaurants et producteurs locaux : soutenez l'économie locale et réduisez votre empreinte environnementale.", "es": "Elige restaurantes y productores locales: apoya la economía local y reduce tu huella ambiental."}},
        {"icon": "car-outline",
         "title": {"it": "Muoviti in modo sostenibile", "en": "Travel sustainably", "de": "Bewege dich nachhaltig", "fr": "Déplacez-vous de façon durable", "es": "Muévete de forma sostenible"},
         "text": {"it": "Prediligi mezzi pubblici, bici o car sharing. Meno auto significa meno traffico nelle zone fragili.", "en": "Prefer public transport, bikes or car sharing. Fewer cars means less traffic in fragile areas.", "de": "Bevorzuge öffentliche Verkehrsmittel, Fahrräder oder Carsharing. Weniger Autos bedeuten weniger Verkehr in sensiblen Gebieten.", "fr": "Privilégiez les transports en commun, le vélo ou le covoiturage. Moins de voitures, c'est moins de trafic dans les zones fragiles.", "es": "Prioriza el transporte público, la bici o el coche compartido. Menos coches significa menos tráfico en zonas frágiles."}},
        {"icon": "paw-outline",
         "title": {"it": "Osserva senza disturbare", "en": "Observe without disturbing", "de": "Beobachten ohne zu stören", "fr": "Observez sans déranger", "es": "Observa sin molestar"},
         "text": {"it": "Mantieni la distanza dalla fauna selvatica e non dare loro cibo.", "en": "Keep your distance from wildlife and do not feed the animals.", "de": "Halte Abstand zu Wildtieren und füttere sie nicht.", "fr": "Gardez vos distances avec la faune sauvage et ne la nourrissez pas.", "es": "Mantén la distancia con la fauna salvaje y no le des comida."}},
    ]
    articles_src = [
        {"source": "UN Tourism (UNWTO)", "url": "https://www.unwto.org/sustainable-development", "image": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=800",
         "category": {"it": "Principi", "en": "Principles", "de": "Prinzipien", "fr": "Principes", "es": "Principios"},
         "title": {"it": "Cos'è il turismo sostenibile", "en": "What sustainable tourism is", "de": "Was nachhaltiger Tourismus ist", "fr": "Qu'est-ce que le tourisme durable", "es": "Qué es el turismo sostenible"},
         "summary": {"it": "La definizione ufficiale e i principi del turismo che rispetta ambiente, comunità ed economia locale nel lungo periodo.", "en": "The official definition and principles of tourism that respects the environment, communities and the local economy over the long term.", "de": "Die offizielle Definition und die Prinzipien eines Tourismus, der Umwelt, Gemeinschaften und lokale Wirtschaft langfristig respektiert.", "fr": "La définition officielle et les principes d'un tourisme qui respecte l'environnement, les communautés et l'économie locale sur le long terme.", "es": "La definición oficial y los principios de un turismo que respeta el medio ambiente, las comunidades y la economía local a largo plazo."}},
        {"source": "FEE Italia", "url": "https://www.bandierablu.org/", "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
         "category": {"it": "Certificazioni", "en": "Certifications", "de": "Zertifizierungen", "fr": "Certifications", "es": "Certificaciones"},
         "title": {"it": "Bandiere Blu: spiagge e approdi certificati", "en": "Blue Flags: certified beaches and marinas", "de": "Blaue Flaggen: zertifizierte Strände und Häfen", "fr": "Pavillons Bleus : plages et ports certifiés", "es": "Banderas Azules: playas y puertos certificados"},
         "summary": {"it": "Il programma internazionale che premia le località costiere per qualità delle acque e gestione ambientale.", "en": "The international programme that rewards coastal spots for water quality and environmental management.", "de": "Das internationale Programm, das Küstenorte für Wasserqualität und Umweltmanagement auszeichnet.", "fr": "Le programme international qui récompense les sites côtiers pour la qualité de l'eau et la gestion environnementale.", "es": "El programa internacional que premia a las localidades costeras por la calidad del agua y la gestión ambiental."}},
        {"source": "Sardegna Turismo", "url": "https://www.sardegnaturismo.it/", "image": "https://images.unsplash.com/photo-1513305647436-fdd6ee0385d2?w=800",
         "category": {"it": "Natura", "en": "Nature", "de": "Natur", "fr": "Nature", "es": "Naturaleza"},
         "title": {"it": "Aree protette e parchi della Sardegna", "en": "Protected areas and parks of Sardinia", "de": "Schutzgebiete und Parks Sardiniens", "fr": "Aires protégées et parcs de la Sardaigne", "es": "Áreas protegidas y parques de Cerdeña"},
         "summary": {"it": "Guida ai parchi nazionali e regionali dell'isola e a come visitarli riducendo l'impatto sul territorio.", "en": "A guide to the island's national and regional parks and how to visit them while reducing your impact.", "de": "Ein Leitfaden zu den National- und Regionalparks der Insel und wie man sie besucht, ohne die Umwelt zu belasten.", "fr": "Un guide des parcs nationaux et régionaux de l'île et comment les visiter en réduisant votre impact.", "es": "Una guía de los parques nacionales y regionales de la isla y cómo visitarlos reduciendo el impacto."}},
        {"source": "Legambiente", "url": "https://www.legambiente.it/", "image": "https://images.unsplash.com/photo-1618477388954-7852f32655ec?w=800",
         "category": {"it": "Comportamenti", "en": "Behaviours", "de": "Verhalten", "fr": "Comportements", "es": "Comportamientos"},
         "title": {"it": "Ridurre la plastica in viaggio", "en": "Reducing plastic while travelling", "de": "Plastik auf Reisen reduzieren", "fr": "Réduire le plastique en voyage", "es": "Reducir el plástico al viajar"},
         "summary": {"it": "Consigli pratici e campagne per limitare i rifiuti plastici lungo le coste e nelle aree naturali.", "en": "Practical tips and campaigns to limit plastic waste along the coasts and in natural areas.", "de": "Praktische Tipps und Kampagnen zur Reduzierung von Plastikmüll an den Küsten und in Naturgebieten.", "fr": "Conseils pratiques et campagnes pour limiter les déchets plastiques le long des côtes et dans les espaces naturels.", "es": "Consejos prácticos y campañas para limitar los residuos plásticos en las costas y en las áreas naturales."}},
    ]
    tips = [{"icon": t["icon"], "title": L(t["title"]), "text": L(t["text"])} for t in tips_src]
    articles = [{"title": L(a["title"]), "source": a["source"], "summary": L(a["summary"]), "url": a["url"], "image": a["image"], "category": L(a["category"])} for a in articles_src]
    return {"tips": tips, "articles": articles}


class MesaMessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class FavoriteIn(BaseModel):
    item_type: Literal["event", "mesa"]
    item_id: str


class PledgeIn(BaseModel):
    tip_index: int = Field(ge=0, le=50)


class PartnerLeadIn(BaseModel):
    company_name: str = Field(min_length=1)
    contact_name: str = Field(min_length=1)
    email: EmailStr
    phone: str = ""
    plan: str = ""
    message: str = ""


# --------------------- Notifications helper ---------------------

async def _notify(user_ids: list, ntype: str, title: str, body: str, mesa_id: Optional[str] = None):
    if not user_ids:
        return
    now = datetime.now(timezone.utc).isoformat()
    docs = []
    for uid in set(user_ids):
        docs.append({
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "type": ntype,
            "title": title,
            "body": body,
            "mesa_id": mesa_id,
            "read": False,
            "created_at": now,
        })
    if docs:
        await db.notifications.insert_many(docs)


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
    # notify all other attendees about the new message
    others = [a["id"] for a in mesa.get("attendees", []) if a["id"] != user["id"]]
    preview = doc["text"][:60]
    await _notify(others, "mesa_chat", f'Nuovo messaggio · {mesa.get("restaurant_name","")}', f'{user["name"]}: {preview}', mesa_id)
    return doc


# --------------------- Event thread (public Q&A) ---------------------

@api.get("/events/{event_id}/messages")
async def event_messages(event_id: str):
    ev = await db.events.find_one({"id": event_id}, {"_id": 0, "id": 1})
    if not ev:
        raise HTTPException(404, "Evento non trovato")
    msgs = await db.event_messages.find({"event_id": event_id}, {"_id": 0}).sort("created_at", 1).to_list(500)
    return msgs


@api.post("/events/{event_id}/messages")
async def post_event_message(event_id: str, body: MesaMessageIn, user: dict = Depends(get_current_user)):
    ev = await db.events.find_one({"id": event_id})
    if not ev:
        raise HTTPException(404, "Evento non trovato")
    doc = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "user_id": user["id"],
        "user_name": user["name"],
        "text": body.text.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.event_messages.insert_one(dict(doc))
    doc.pop("_id", None)
    # notify other people who have posted in this thread
    prior = await db.event_messages.find({"event_id": event_id}, {"_id": 0, "user_id": 1}).to_list(500)
    others = [p["user_id"] for p in prior if p["user_id"] != user["id"]]
    title = ev.get("title_it") or ev.get("title_en") or "Evento"
    await _notify(others, "event_thread", f'Nuovo messaggio · {title}', f'{user["name"]}: {doc["text"][:60]}', None)
    return doc


# --------------------- Photo contest ---------------------

class ContestUpdate(BaseModel):
    instagram_handle: Optional[str] = None
    prize: Optional[str] = None
    active: Optional[bool] = None
    winner_name: Optional[str] = None
    winner_photo: Optional[str] = None
    winner_week: Optional[str] = None


async def _get_contest() -> dict:
    doc = await db.contest.find_one({"id": "singleton"}, {"_id": 0})
    if not doc:
        doc = {
            "id": "singleton",
            "instagram_handle": "@lumi",
            "prize": "",
            "active": True,
            "winner_name": "",
            "winner_photo": "",
            "winner_week": "",
        }
        await db.contest.insert_one(dict(doc))
    return doc


@api.get("/contest")
async def get_contest():
    return await _get_contest()


@api.put("/contest")
async def update_contest(body: ContestUpdate, admin: dict = Depends(require_admin)):
    await _get_contest()
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.contest.update_one({"id": "singleton"}, {"$set": upd})
    return await _get_contest()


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
    {"threshold": 0, "name_it": "Esploratore", "name_en": "Explorer", "name_de": "Entdecker", "name_fr": "Explorateur", "name_es": "Explorador", "icon": "footsteps-outline"},
    {"threshold": 30, "name_it": "Viaggiatore Green", "name_en": "Green Traveller", "name_de": "Grüner Reisender", "name_fr": "Voyageur Vert", "name_es": "Viajero Verde", "icon": "leaf-outline"},
    {"threshold": 80, "name_it": "Custode del Territorio", "name_en": "Land Guardian", "name_de": "Hüter des Landes", "name_fr": "Gardien du Territoire", "name_es": "Guardián del Territorio", "icon": "shield-checkmark-outline"},
    {"threshold": 150, "name_it": "Ambasciatore Sostenibile", "name_en": "Sustainable Ambassador", "name_de": "Nachhaltigkeits-Botschafter", "name_fr": "Ambassadeur Durable", "name_es": "Embajador Sostenible", "icon": "ribbon-outline"},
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

    local_food_joined = await db.mesa.count_documents({"attendees.id": uid, "local_food": True})
    local_bonus = local_food_joined * 5

    points = pledge_pts + mesa_pts + green_pts + local_bonus
    current = BADGE_LEVELS[0]
    nxt = None
    for i, lv in enumerate(BADGE_LEVELS):
        if points >= lv["threshold"]:
            current = lv
            nxt = BADGE_LEVELS[i + 1] if i + 1 < len(BADGE_LEVELS) else None
    return {
        "points": points,
        "breakdown": {"pledges": pledge_pts, "mesa": mesa_pts, "green_events": green_pts, "local_food": local_bonus},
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


# --------------------- In-app Notifications ---------------------

@api.get("/me/notifications")
async def my_notifications(user: dict = Depends(get_current_user)):
    docs = await db.notifications.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)
    unread = sum(1 for d in docs if not d.get("read"))
    return {"unread": unread, "notifications": docs}


@api.post("/me/notifications/read")
async def mark_notifications_read(user: dict = Depends(get_current_user)):
    await db.notifications.update_many({"user_id": user["id"], "read": False}, {"$set": {"read": True}})
    return {"ok": True}


# --------------------- Green leaderboard ---------------------

@api.get("/leaderboard")
async def leaderboard(lang: str = "it", user: Optional[dict] = Depends(get_current_user_optional)):
    lang_key = f"name_{lang}" if lang in ("it", "en", "de", "fr", "es") else "name_it"
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    users = await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(2000)
    rows = []
    for u in users:
        uid = u["id"]
        pledges = len(u.get("pledges", []) or []) * 5
        # green favorites created this month
        favs = await db.favorites.find({"user_id": uid, "item_type": "event", "created_at": {"$gte": month_start.isoformat()}}, {"_id": 0}).to_list(1000)
        gpts = 0
        if favs:
            ids = [f["item_id"] for f in favs]
            gpts = await db.events.count_documents({"id": {"$in": ids}, "mood_ids": GREEN_MOOD}) * 10
        # mesa this month (as attendee, table datetime within month)
        mesa_docs = await db.mesa.find({"attendees.id": uid, "datetime": {"$gte": month_start.isoformat()}}, {"_id": 0, "id": 1}).to_list(1000)
        mpts = len(mesa_docs) * 10
        lf_docs = await db.mesa.count_documents({"attendees.id": uid, "local_food": True, "datetime": {"$gte": month_start.isoformat()}})
        lf_pts = lf_docs * 5
        points = pledges + gpts + mpts + lf_pts
        if points <= 0:
            continue
        # level
        lv = BADGE_LEVELS[0]
        for l in BADGE_LEVELS:
            if points >= l["threshold"]:
                lv = l
        rows.append({"user_id": uid, "name": u.get("name", "?"), "points": points, "level": lv.get(lang_key) or lv["name_it"], "icon": lv["icon"]})
    rows.sort(key=lambda x: x["points"], reverse=True)
    top = rows[:20]
    for i, r in enumerate(top):
        r["rank"] = i + 1
        r["is_me"] = bool(user and r["user_id"] == user["id"])
    my_rank = None
    if user:
        for i, r in enumerate(rows):
            if r["user_id"] == user["id"]:
                my_rank = {"rank": i + 1, "points": r["points"]}
                break
    return {"month": month_start.strftime("%Y-%m"), "leaderboard": top, "my_rank": my_rank}


# --------------------- Business plans & partner leads ---------------------

@api.get("/plans")
async def plans():
    return [
        {
            "id": "base", "name": "Vetrina Base", "tagline": "Perfetto per iniziare",
            "price": 49, "period": "mese", "popular": False,
            "features": [
                "Profilo aziendale completo",
                "Galleria foto (max 10)",
                "Informazioni di contatto",
                "Badge sostenibilità",
                "Supporto via email",
            ],
        },
        {
            "id": "premium", "name": "Vetrina Premium", "tagline": "La scelta più popolare",
            "price": 99, "period": "mese", "popular": True,
            "features": [
                "Tutto del piano Base",
                "Galleria foto illimitata",
                "Video promozionale",
                "Eventi e promozioni",
                "Analytics dettagliati",
                "Supporto prioritario",
                "Posizionamento in evidenza",
            ],
        },
        {
            "id": "partnership", "name": "Partnership Completa", "tagline": "Massima visibilità",
            "price": 199, "period": "mese", "popular": False,
            "features": [
                "Tutto del piano Premium",
                "Storytelling personalizzato",
                "Campagne marketing dedicate",
                "Consulenza sostenibilità",
                "Formazione staff",
                "Account manager dedicato",
                "Certificazione premium",
            ],
        },
    ]


@api.post("/partner-leads")
async def create_partner_lead(body: PartnerLeadIn):
    doc = {
        "id": str(uuid.uuid4()),
        "company_name": body.company_name,
        "contact_name": body.contact_name,
        "email": str(body.email),
        "phone": body.phone,
        "plan": body.plan,
        "message": body.message,
        "status": "new",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.partner_leads.insert_one(dict(doc))
    return {"ok": True}


@api.get("/admin/partner-leads")
async def list_partner_leads(_: dict = Depends(require_admin)):
    docs = await db.partner_leads.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return docs


# --------------------- Automatic site event importer ---------------------

SALUDE_ICS_URL = "https://customer-assets-gfyr7b9c.emergentagent.net/job_mood-tourism-hub/artifacts/0233znv5_salude-trigu-56a3676597d.ics"

IMPORT_SOURCES = [
    {
        "name": "Sardegna Turismo", "mode": "links", "url": "https://www.sardegnaturismo.it/it/eventi",
        "base": "https://www.sardegnaturismo.it",
        "link_re": r'href="(/it/eventi/[a-z0-9\-]+)"', "region_hint": "Sardegna",
    },
    {
        "name": "Turismo Sassari", "mode": "links", "url": "https://www.turismosassari.it/calendario-eventi",
        "base": "https://www.turismosassari.it",
        "link_re": r'href="(/calendario-eventi/[a-z0-9\-]+/[a-z0-9\-]+)"', "region_hint": "Sassari",
    },
    {
        "name": "Spettacoli Sardegna", "mode": "links", "url": "https://www.spettacolisardegna.it/eventi/",
        "base": "https://www.spettacolisardegna.it",
        "link_re": r'href="(https?://[^"]*spettacolisardegna\.it/events/[a-z0-9\-]+)/?"', "region_hint": "Sardegna",
    },
    {
        "name": "Sagritaly Sardegna", "mode": "links", "url": "https://sagritaly.com/regioni-sagre/sardegna/",
        "base": "https://sagritaly.com",
        "link_re": r'href="(https?://[^"]*sagritaly\.com/territorio/eventi-e-sagre/[a-z0-9\-]+)/?"', "region_hint": "Sardegna",
    },
    {
        "name": "Il Tacco di Bacco (San Pantaleo)", "mode": "links", "url": "https://iltaccodibacco.it/san-pantaleo-di-olbia/",
        "base": "https://iltaccodibacco.it",
        "link_re": r'href="(https?://iltaccodibacco\.it/sardegna/eventi/(?:[0-9]{4}-[0-9]{2}-[0-9]{2}/[a-z0-9\-]+|[0-9]+\.html))/?"', "region_hint": "San Pantaleo, Olbia",
    },
    {
        "name": "Salude & Trigu", "mode": "ical", "ics_url": SALUDE_ICS_URL, "region_hint": "Sardegna",
    },
    # Listing pages parsed directly with AI (multi-event extraction, origin page saved as source)
    {"name": "Porto San Paolo Turismo", "mode": "ai_listing", "url": "https://www.portosanpaoloturismo360.it/news/", "region_hint": "Porto San Paolo, Olbia"},
    {"name": "Cagliari Turismo", "mode": "ai_listing", "url": "https://cagliariturismo.comune.cagliari.it/index.php/it/events", "region_hint": "Cagliari"},
    {"name": "Nuoro App", "mode": "ai_listing", "url": "https://web.nuoroapp.it/", "region_hint": "Nuoro"},
    {"name": "Oristano Info", "mode": "ai_listing", "url": "https://www.oristanoinfo.it/", "region_hint": "Oristano"},
    {"name": "Fondazione Pula Cultura", "mode": "ai_listing", "url": "https://www.fondazionepulacultura.it", "region_hint": "Pula, Cagliari"},
    {"name": "Ecomuseo Seulo", "mode": "ai_listing", "url": "https://www.ecomuseoseulo.it/", "region_hint": "Seulo, Nuoro"},
    {"name": "Orientare Biglietti", "mode": "ai_listing", "url": "https://ticket.orientare.it/biglietti/", "region_hint": "Sardegna"},
    {"name": "Musei Sardegna", "mode": "ai_listing", "url": "https://musei.sardegna.beniculturali.it", "region_hint": "Sardegna"},
    # ── New sources (Jun 2026) ──
    {"name": "Florinas in Giallo", "mode": "ai_listing", "url": "https://florinasingiallo.com/", "region_hint": "Florinas, Sassari"},
    {"name": "Cityplex Moderno (Cinema)", "mode": "ai_listing", "url": "https://cityplexmoderno.it/", "region_hint": "Sassari", "force_mood": "mood-cinema"},
    {"name": "Cinema Teatro Olbia", "mode": "ai_listing", "url": "https://cinemateatroolbia.18tickets.it/", "region_hint": "Olbia", "force_mood": "mood-cinema"},
    {"name": "Cinema Miramare Alghero", "mode": "ai_listing", "url": "https://cinemamiramarealghero.it/", "region_hint": "Alghero", "force_mood": "mood-cinema"},
    {"name": "NuoroApp Cinema Multiplex", "mode": "ai_listing", "url": "https://web.nuoroapp.it/eventi-nuoro-2/c/0/i/61753844/cinema-nuoro-multiplex-programmazione-settimanale-2023", "region_hint": "Nuoro", "force_mood": "mood-cinema"},
    {"name": "NuoroApp Teatro", "mode": "ai_listing", "url": "https://web.nuoroapp.it/spettacoli-teatro-nuoro/c/0", "region_hint": "Nuoro"},
    {"name": "NuoroApp Mostre", "mode": "ai_listing", "url": "https://web.nuoroapp.it/mostre-e-esposizioni-nuoro/c/0", "region_hint": "Nuoro"},
    {"name": "NuoroApp Musica", "mode": "ai_listing", "url": "https://web.nuoroapp.it/musica-concerti-nuoro/c/0", "region_hint": "Nuoro"},
    {"name": "NuoroApp Cinema", "mode": "ai_listing", "url": "https://web.nuoroapp.it/cinema-nuoro/c/0", "region_hint": "Nuoro", "force_mood": "mood-cinema"},
    {"name": "NuoroApp Convegni", "mode": "ai_listing", "url": "https://web.nuoroapp.it/convegni-incontri-nuoro/c/0", "region_hint": "Nuoro"},
    {"name": "NuoroApp Feste", "mode": "ai_listing", "url": "https://web.nuoroapp.it/feste-nuoro/c/0", "region_hint": "Nuoro"},
    {"name": "The Space Cinema Quartucciu", "mode": "ai_listing", "url": "https://www.thespacecinema.it/cinema/quartucciu/al-cinema", "region_hint": "Quartucciu, Cagliari", "force_mood": "mood-cinema"},
    {"name": "Organica Museo", "mode": "ai_listing", "url": "https://www.organicamuseo.it/", "region_hint": "Sardegna"},
    {"name": "Musica sulle Bocche", "mode": "ai_listing", "url": "https://www.musicasullebocche.it/calendario-eventi/", "region_hint": "Santa Teresa Gallura", "force_mood": "mood-tradition"},
    {"name": "Eventi Sardegna (Google Sheet)", "mode": "gsheet", "url": "https://docs.google.com/spreadsheets/d/1Q-K9WSnAqLYpbT0rZRpXAK6ppsqWnxmEaIXkSxHW-LQ/edit?gid=1320240910#gid=1320240910", "region_hint": "Sardegna"},
    {"name": "Eventi Sardegna (Drive)", "mode": "gdrive", "url": "https://drive.google.com/file/d/19EQbSENIM2k9GuaxKMMFn5sxzGd162zW/view", "region_hint": "Sardegna"},
]

# BoxOffice Sardegna (ticketing) — 4 category listing pages, shared detail-link pattern
_BOXOFFICE_LINK_RE = r'href="(/it/[a-z0-9\-]+\?occurrence=[0-9]+&(?:amp;)?event=[0-9]+)"'
for _cat in ["concerto", "teatro", "danza", "festival"]:
    IMPORT_SOURCES.append({
        "name": f"BoxOffice Sardegna ({_cat})", "mode": "links",
        "url": f"https://boxofficesardegna.it/it/{_cat}",
        "base": "https://boxofficesardegna.it",
        "link_re": _BOXOFFICE_LINK_RE, "region_hint": "Sardegna",
    })

MAX_PER_SOURCE = 12
IMPORT_INTERVAL_HOURS = 6
_import_state = {"running": False, "last_run": None, "last_result": None}

_BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
}


async def _http_get(url: str) -> str:
    import httpx
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=_BROWSER_HEADERS) as h:
            r = await h.get(url)
            if r.status_code == 200:
                body = r.text
                # reject only obvious anti-bot challenge pages (short body mentioning captcha)
                if len(body) < 2500 and "captcha" in body.lower():
                    return ""
                return body
    except Exception as e:
        log.warning(f"http_get {url}: {e}")
    return ""


def _parse_event_jsonld(html: str) -> Optional[dict]:
    import re, json
    blocks = re.findall(r'<script[^>]+application/ld\+json[^>]*>([\s\S]*?)</script>', html, re.I)
    for b in blocks:
        try:
            data = json.loads(b.strip())
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        expanded = []
        for it in items:
            expanded.append(it)
            if isinstance(it, dict) and isinstance(it.get("@graph"), list):
                expanded.extend(it["@graph"])
        for it in expanded:
            if not isinstance(it, dict):
                continue
            typ = it.get("@type")
            if typ == "Event" or (isinstance(typ, list) and "Event" in typ):
                return it
    return None


def _guess_moods(text: str) -> list:
    t = (text or "").lower()
    moods = []
    # Cinema (film screenings) — dedicated category, checked FIRST
    if any(k in t for k in ["cinema", "film", "proiezione", "pellicola", "multisala", "multiplex", "cineteatro", "rassegna cinematografica", "cortometraggio", "the space", "cityplex", "miramare"]):
        moods.append("mood-cinema")
    # Tradition & culture: concerts, theatre, dance, exhibitions, festivals
    if any(k in t for k in ["concerto", "concert", "teatro", "theatre", "theater", "danza", "dance", "balletto", "mostra", "museo", "cultura", "tradizion", "storia", "arte", "festival", "rassegna", "folklor", "processione", "sfilata", "archeolog", "libro", "poesia", "classica", "lirica", "opera", "jazz", "coro", "spettacolo", "notte bianca", "notte dei", "falò", "sagra"]):
        moods.append("mood-tradition")
    # Food & wine
    if any(k in t for k in ["sagra", "degustazion", "enogastro", "vino", "wine", "cibo", " food", "gastronom", "cucina", "cena", "pranzo", "birra", "beer", "street food", "cantina", "olio", "formaggio", "dolci", "sapori", "vernaccia"]):
        moods.append("mood-food")
    # Wild & active
    if any(k in t for k in ["trekking", "escursion", "kayak", "canoa", "naturalist", "spiaggia", "bici", "ciclo", " sport", "cammin", "passeggiat", "outdoor", " vela", "diving", "snorkel", "arrampic", "sentiero", " gita", "grotta", "immersion"]):
        moods.append("mood-wild")
    # Nightlife: only explicit party / club terms
    if any(k in t for k in ["dj set", "discoteca", "after party", "clubbing", "serata danzante", "silent disco", "aperitivo in musica", "beach party"]):
        moods.append("mood-nightlife")
    # dedupe preserving order
    seen = []
    for m in moods:
        if m not in seen:
            seen.append(m)
    return seen[:2] or ["mood-tradition"]


def _clean_html_text(s: str) -> str:
    import re, html as _h
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    s = _h.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _ld_image(ld: dict) -> Optional[str]:
    img = ld.get("image")
    if isinstance(img, list) and img:
        img = img[0]
    if isinstance(img, str):
        return img
    if isinstance(img, dict):
        return img.get("url")
    return None


def _ld_price(ld: dict):
    offers = ld.get("offers")
    if isinstance(offers, list) and offers:
        offers = offers[0]
    if isinstance(offers, dict):
        p = offers.get("price")
        try:
            pv = float(p)
            return (pv > 0, pv if pv > 0 else None)
        except Exception:
            return (True, None)
    return (True, None)


async def _import_one(url: str, src: dict, moods: list, admin_id: Optional[str]) -> Optional[str]:
    """Fetch a single event detail page, build & insert an approved event. Returns event id or None."""
    html = await _http_get(url)
    if not html:
        return None
    now = datetime.now(timezone.utc)
    ld = _parse_event_jsonld(html)

    title = desc = ""
    start_dt = None
    end_dt = None
    image = None
    lat = lon = None
    addr = ""
    loc_name = ""
    is_free = True
    price = None

    # og:image fallback
    import re as _re
    ogm = _re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html, _re.I)
    og_image = ogm.group(1) if ogm else None

    if ld:
        title = _clean_html_text(ld.get("name", ""))
        desc = _clean_html_text(ld.get("description", ""))
        image = _ld_image(ld) or og_image
        for key, target in (("startDate", "start"), ("endDate", "end")):
            v = ld.get(key)
            if v:
                try:
                    dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
                    if target == "start":
                        start_dt = dt
                    else:
                        end_dt = dt
                except Exception:
                    pass
        loc = ld.get("location")
        if isinstance(loc, list) and loc:
            loc = loc[0]
        if isinstance(loc, dict):
            loc_name = _clean_html_text(loc.get("name", ""))
            geo = loc.get("geo") or {}
            if isinstance(geo, dict):
                try:
                    lat = float(geo.get("latitude"))
                    lon = float(geo.get("longitude"))
                except Exception:
                    lat = lon = None
            a = loc.get("address")
            if isinstance(a, dict):
                addr = ", ".join([str(a.get(k)) for k in ["streetAddress", "addressLocality", "addressRegion"] if a.get(k)])
            elif isinstance(a, str):
                addr = _clean_html_text(a)
        is_free, price = _ld_price(ld)
        moods_ids = _guess_moods(f"{title} {desc}")
    else:
        # no structured data: use AI extraction on visible text + og:image
        text = _clean_html_text(_re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html))[:6000]
        if len(text) < 60:
            return None
        text = f"{text}\n\nURL: {url}"
        try:
            parsed_list = await _ai_extract_events(text, moods, multiple=False)
        except Exception:
            return None
        if not parsed_list:
            return None
        p = parsed_list[0]
        title = (p.get("title_it") or "").strip()
        desc = (p.get("description_it") or "").strip()
        image = p.get("image_url") or og_image
        loc_name = p.get("location_name") or p.get("location_query") or ""
        sd = p.get("start_datetime")
        if sd:
            try:
                start_dt = datetime.fromisoformat(str(sd).replace("Z", "+00:00"))
            except Exception:
                start_dt = None
        is_free = bool(p.get("is_free", True))
        pr = p.get("price")
        price = float(pr) if pr and not is_free else None
        valid = {m["id"] for m in moods}
        moods_ids = [x for x in (p.get("mood_ids") or []) if x in valid][:2] or _guess_moods(f"{title} {desc}")

    if not title or len(title) < 3:
        return None
    # source may force a specific category (e.g. cinema listing pages)
    if src.get("force_mood"):
        moods_ids = [src["force_mood"]]
    # normalize any timezone-naive parsed datetimes to Europe/Rome (avoids naive/aware compare errors)
    if start_dt is not None and start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=ZoneInfo("Europe/Rome"))
    if end_dt is not None and end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=ZoneInfo("Europe/Rome"))
    # skip only if we KNOW the event already ended
    if end_dt is not None and end_dt < now - timedelta(hours=6):
        return None
    # ongoing / long-running events (exhibitions, festivals) may have a past start date:
    # clamp to now so they still surface in the discovery feed
    if start_dt is None:
        start_dt = now + timedelta(days=1)
    elif start_dt < now:
        start_dt = now + timedelta(hours=1)

    # geocode if coordinates missing
    if lat is None:
        query = ", ".join([x for x in [loc_name or addr, src["region_hint"], "Sardegna"] if x])
        geo = await _geocode(query)
        await asyncio.sleep(1.0)  # respect Nominatim rate limit
        if geo:
            lat, lon = geo["lat"], geo["lon"]
            addr = addr or geo["display_name"]
        else:
            lat, lon = 40.5580, 8.3180  # Sardinia fallback

    dup = await _find_duplicate(title, start_dt.isoformat(), lat, lon)
    if dup:
        return None

    eid = str(uuid.uuid4())
    doc = {
        "id": eid,
        "title_it": title, "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
        "description_it": desc, "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
        "start_datetime": start_dt.isoformat(),
        "end_datetime": end_dt.isoformat() if end_dt else None,
        "latitude": lat, "longitude": lon,
        "location_name": loc_name or src["name"], "address_complete": addr,
        "is_free": is_free, "price": price,
        "ticket_link": url, "image_url": image,
        "mood_ids": moods_ids, "time_preset": None,
        "status": "pending", "source": "site_import",
        "source_name": src["name"], "source_url": url,
        "created_by": admin_id, "created_at": now.isoformat(),
    }
    await db.events.insert_one(dict(doc))
    asyncio.create_task(translate_event_bg(eid, title, desc))
    return eid


def _ical_unescape(s: str) -> str:
    return (s or "").replace("\\n", " ").replace("\\N", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()


async def _import_ical(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Fetch an .ics (iCal) feed by URL and import its VEVENTs as approved events."""
    txt = await _http_get(src["ics_url"])
    if not txt:
        return 0
    return await _import_ical_text(txt, src, moods, admin_id)


async def _import_ical_text(txt: str, src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Parse raw .ics (iCal) text and import VEVENTs as approved events."""
    import re as _re
    if not txt:
        return 0
    # unfold folded lines (continuation lines start with space or tab)
    txt = txt.replace("\r\n", "\n").replace("\n ", "").replace("\n\t", "")
    blocks = _re.findall(r"BEGIN:VEVENT([\s\S]*?)END:VEVENT", txt)
    now = datetime.now(timezone.utc)
    tz_rome = ZoneInfo("Europe/Rome")
    created = 0

    def field(block: str, name: str) -> str:
        m = _re.search(rf"^{name}(?:;[^:\n]*)?:(.*)$", block, _re.M)
        return m.group(1).strip() if m else ""

    def parse_dt(raw: str):
        if not raw:
            return None
        raw = raw.strip()
        try:
            if raw.endswith("Z"):
                return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if "T" in raw:
                return datetime.strptime(raw, "%Y%m%dT%H%M%S").replace(tzinfo=tz_rome)
            return datetime.strptime(raw, "%Y%m%d").replace(tzinfo=tz_rome)
        except Exception:
            return None

    for block in blocks[:60]:
        title = _ical_unescape(field(block, "SUMMARY"))
        if not title or len(title) < 3:
            continue
        desc_raw = _ical_unescape(field(block, "DESCRIPTION"))
        location = _ical_unescape(field(block, "LOCATION"))
        url = field(block, "URL")
        start_dt = parse_dt(field(block, "DTSTART"))
        end_dt = parse_dt(field(block, "DTEND"))

        # extract location from description if missing (format "📍 Place")
        if not location and desc_raw:
            m = _re.search(r"📍\s*([^\n]+)", desc_raw)
            if m:
                location = m.group(1).strip()
        # clean description of emoji lines for a nicer text
        desc = _re.sub(r"[📅📍🕒🎟️]", "", desc_raw).strip()

        if end_dt is not None and end_dt < now - timedelta(hours=6):
            continue
        if start_dt is None:
            start_dt = now + timedelta(days=1)
        elif start_dt < now:
            start_dt = now + timedelta(hours=1)

        query = ", ".join([x for x in [location, src["region_hint"], "Sardegna"] if x])
        geo = await _geocode(query)
        await asyncio.sleep(1.0)
        if geo:
            lat, lon = geo["lat"], geo["lon"]
            addr = geo["display_name"]
        else:
            lat, lon, addr = 40.5580, 8.3180, location

        dup = await _find_duplicate(title, start_dt.isoformat(), lat, lon)
        if dup:
            continue

        eid = str(uuid.uuid4())
        doc = {
            "id": eid,
            "title_it": title, "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
            "description_it": desc, "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
            "start_datetime": start_dt.isoformat(),
            "end_datetime": end_dt.isoformat() if end_dt else None,
            "latitude": lat, "longitude": lon,
            "location_name": location or src["name"], "address_complete": addr,
            "is_free": True, "price": None,
            "ticket_link": url or None, "image_url": None,
            "mood_ids": _guess_moods(f"{title} {desc}"), "time_preset": None,
            "status": "pending", "source": "site_import",
            "source_name": src["name"], "source_url": url or src.get("ics_url"),
            "created_by": admin_id, "created_at": now.isoformat(),
        }
        await db.events.insert_one(dict(doc))
        asyncio.create_task(translate_event_bg(eid, title, desc))
        created += 1
    return created


GOOGLE_QUERIES = [
    "eventi Sardegna",
    "concerti Sardegna",
    "sagre e feste Sardegna",
    "festival Sardegna",
    "eventi Cagliari",
    "eventi Sassari",
    "eventi Olbia",
    "eventi Alghero",
]
GOOGLE_MAX_PAGES_PER_QUERY = 3   # result links to open per query
GOOGLE_MAX_EVENTS_PER_PAGE = 4   # events to extract per page


async def _google_search(q: str, num: int = 5) -> list:
    """Query the Google Custom Search JSON API. Returns [{title,link,snippet}].
    No-ops (returns []) when GOOGLE_API_KEY / GOOGLE_CX are not configured."""
    if not (GOOGLE_API_KEY and GOOGLE_CX):
        return []
    import httpx
    params = {
        "q": q, "cx": GOOGLE_CX, "key": GOOGLE_API_KEY,
        "num": max(1, min(10, num)), "start": 1,
        "dateRestrict": "m3", "gl": "it", "hl": "it", "lr": "lang_it", "safe": "active",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as h:
            r = await h.get("https://www.googleapis.com/customsearch/v1", params=params)
        if r.status_code != 200:
            log.warning(f"google search {r.status_code} for '{q}'")
            return []
        body = r.json()
        if "error" in body:
            log.warning(f"google search error for '{q}'")
            return []
        return [
            {"title": it.get("title"), "link": it.get("link"), "snippet": it.get("snippet")}
            for it in body.get("items", []) if it.get("link")
        ]
    except Exception as e:
        log.warning(f"google search exception '{q}': {e}")
        return []


async def _import_google(moods: list, admin_id: Optional[str]) -> int:
    """Discover Sardinia events via Google, AI-extract them, store as PENDING
    with the origin page saved as source. Skips gracefully without API keys."""
    if not (GOOGLE_API_KEY and GOOGLE_CX and EMERGENT_LLM_KEY):
        log.info("Google import skipped: missing GOOGLE_API_KEY/GOOGLE_CX or LLM key")
        return 0
    from urllib.parse import urlparse
    created = 0
    seen_urls: set = set()
    for q in GOOGLE_QUERIES:
        results = await _google_search(q, num=5)
        for item in results[:GOOGLE_MAX_PAGES_PER_QUERY]:
            url = item.get("link")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            # skip pages we already imported before
            if await db.events.find_one({"source_url": url}, {"_id": 1}):
                continue
            meta = await _fetch_url_meta(url)
            text = meta.get("text") or item.get("snippet") or ""
            if not text or len(text) < 40:
                continue
            try:
                parsed_list = await _ai_extract_events(text + "\n\nURL: " + url, moods, multiple=True)
            except Exception as e:
                log.warning(f"google AI extract {url}: {e}")
                continue
            domain = urlparse(url).netloc.replace("www.", "")
            for parsed in parsed_list[:GOOGLE_MAX_EVENTS_PER_PAGE]:
                try:
                    if not parsed.get("title_it"):
                        continue
                    doc = await _build_pending_event(parsed, moods, admin_id, meta.get("image"))
                    await db.events.update_one(
                        {"id": doc["id"]},
                        {"$set": {"source": "google_import", "source_name": f"Google · {domain}", "source_url": url}},
                    )
                    asyncio.create_task(translate_event_bg(doc["id"], doc["title_it"], doc.get("description_it", "")))
                    created += 1
                except Exception as e:
                    log.warning(f"google build event: {e}")
    log.info(f"Google import created {created} pending events")
    return created


async def _ai_store_from_text(text: str, src: dict, moods: list, admin_id: Optional[str], fallback_image: Optional[str] = None, images: Optional[list] = None) -> int:
    """Extract multiple events from raw text with AI and store them as APPROVED.
    Origin page saved as source; honours src['force_mood'] when set.
    `images` (list of {url, alt}) lets the AI assign a per-event image from the source site."""
    if not EMERGENT_LLM_KEY:
        return 0
    text = (text or "").strip()
    if len(text) < 60:
        return 0
    url = src.get("url", "")
    src_url = src.get("source_url") or url
    catalog = _image_catalog(images)
    valid_imgs = {i["url"] for i in (images or [])}
    try:
        parsed_list = await _ai_extract_events(
            text[:8000] + f"\n\nRegione: {src.get('region_hint', 'Sardegna')}\nURL: {url}" + catalog,
            moods, multiple=True,
        )
    except Exception as e:
        log.warning(f"ai store extract {url}: {e}")
        return 0
    created = 0
    for parsed in (parsed_list or [])[:MAX_PER_SOURCE]:
        try:
            title = (parsed.get("title_it") or "").strip()
            if not title:
                continue
            if await db.events.find_one({"source_url": src_url, "title_it": title}, {"_id": 1}):
                continue
            # keep AI-chosen image only if it is a real image URL from this page
            img = _clean_image_url(parsed.get("image_url"))
            if img and valid_imgs and img not in valid_imgs:
                img = None
            parsed["image_url"] = img
            doc = await _build_pending_event(parsed, moods, admin_id, fallback_image)
            upd = {"status": "pending", "source": "site_import",
                   "source_name": src["name"], "source_url": src_url}
            if src.get("force_mood"):
                upd["mood_ids"] = [src["force_mood"]]
            await db.events.update_one({"id": doc["id"]}, {"$set": upd})
            asyncio.create_task(translate_event_bg(doc["id"], doc["title_it"], doc.get("description_it", "")))
            created += 1
        except Exception as e:
            log.warning(f"ai store build {url}: {e}")
    return created


async def _import_listing_ai(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Fetch a listing/news page and AI-extract multiple events directly from it."""
    if not EMERGENT_LLM_KEY:
        return 0
    meta = await _fetch_url_meta(src["url"])
    return await _ai_store_from_text(meta.get("text") or "", src, moods, admin_id, meta.get("image"), meta.get("images"))


async def _import_gsheet(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Read a public Google Sheet as CSV and AI-extract events from its rows."""
    import re, httpx
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", src["url"])
    if not m:
        return 0
    sid = m.group(1)
    gid_m = re.search(r"[#&?]gid=(\d+)", src["url"])
    gid = gid_m.group(1) if gid_m else "0"
    csv_url = f"https://docs.google.com/spreadsheets/d/{sid}/export?format=csv&gid={gid}"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as h:
            r = await h.get(csv_url, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return 0
            text = r.text
    except Exception as e:
        log.warning(f"gsheet {src['url']}: {e}")
        return 0
    return await _ai_store_from_text(text, {**src, "source_url": src["url"]}, moods, admin_id)


async def _import_gdrive(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Download a public Google Drive file; AI-extract if it is text/CSV."""
    import re, httpx
    m = re.search(r"/file/d/([a-zA-Z0-9-_]+)", src["url"]) or re.search(r"[?&]id=([a-zA-Z0-9-_]+)", src["url"])
    if not m:
        return 0
    fid = m.group(1)
    dl = f"https://drive.google.com/uc?export=download&id={fid}"
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as h:
            r = await h.get(dl, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return 0
            ct = (r.headers.get("content-type") or "").lower()
            if not any(x in ct for x in ["text", "csv", "json", "html"]):
                return 0  # binary (pdf/xlsx) not reliably parseable as text
            text = r.text
    except Exception as e:
        log.warning(f"gdrive {src['url']}: {e}")
        return 0
    return await _ai_store_from_text(text, {**src, "source_url": src["url"]}, moods, admin_id)


async def run_site_import() -> dict:
    if _import_state["running"]:
        return {"skipped": "already running"}
    _import_state["running"] = True
    import re as _re
    now = datetime.now(timezone.utc)
    admin = await db.users.find_one({"email": "admin@lumi.app"})
    admin_id = admin["id"] if admin else None
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    custom_sources = await db.import_sources.find({}, {"_id": 0}).to_list(200)
    all_sources = IMPORT_SOURCES + [
        {"name": c["name"], "mode": "ai_listing", "url": c["url"], "region_hint": c.get("region_hint", "Sardegna")}
        for c in custom_sources
    ]
    per_source = {}
    total = 0
    try:
        for src in all_sources:
            created = 0
            if src.get("mode") == "ical":
                try:
                    created = await _import_ical(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": "ical"}
                except Exception as e:
                    log.warning(f"ical import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": "ical error"}
                total += created
                continue
            if src.get("mode") == "ai_listing":
                try:
                    created = await _import_listing_ai(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": "ai_listing"}
                except Exception as e:
                    log.warning(f"ai_listing import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": "ai error"}
                total += created
                continue
            if src.get("mode") in ("gsheet", "gdrive"):
                try:
                    if src["mode"] == "gsheet":
                        created = await _import_gsheet(src, moods, admin_id)
                    else:
                        created = await _import_gdrive(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": src["mode"]}
                except Exception as e:
                    log.warning(f"{src['mode']} import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": f"{src['mode']} error"}
                total += created
                continue
            listing = await _http_get(src["url"])
            if not listing:
                per_source[src["name"]] = {"created": 0, "note": "unreachable"}
                continue
            raw_links = _re.findall(src["link_re"], listing, _re.I)
            urls = []
            seen = set()
            for l in raw_links:
                full = l if l.startswith("http") else (src["base"] + l)
                full = full.replace("&amp;", "&").split("#")[0].rstrip("/")
                # skip the listing/base itself
                if full.rstrip("/") == src["url"].rstrip("/") or full.rstrip("/") == src["base"].rstrip("/"):
                    continue
                if full not in seen:
                    seen.add(full)
                    urls.append(full)
            urls = urls[:MAX_PER_SOURCE]
            for u in urls:
                try:
                    eid = await _import_one(u, src, moods, admin_id)
                    if eid:
                        created += 1
                except Exception as e:
                    log.warning(f"import_one {u}: {e}")
            per_source[src["name"]] = {"created": created, "found": len(urls)}
            total += created
        # Google Custom Search discovery (imported as PENDING; gated on API keys)
        try:
            g_created = await _import_google(moods, admin_id)
            if GOOGLE_API_KEY and GOOGLE_CX:
                per_source["Google"] = {"created": g_created, "mode": "google"}
            total += g_created
        except Exception as e:
            log.warning(f"google import: {e}")
        result = {"total": total, "per_source": per_source, "at": now.isoformat()}
        await db.import_runs.insert_one({"id": str(uuid.uuid4()), **result})
        _import_state["last_run"] = now.isoformat()
        _import_state["last_result"] = result
        log.info(f"Site import done: {result}")
        return result
    finally:
        _import_state["running"] = False


async def _import_scheduler():
    await asyncio.sleep(25)  # let startup + seeding settle
    while True:
        try:
            await run_site_import()
        except Exception as e:
            log.warning(f"import scheduler error: {e}")
        await asyncio.sleep(IMPORT_INTERVAL_HOURS * 3600)


@api.post("/admin/import-sites/run")
async def admin_run_site_import(background: BackgroundTasks, _: dict = Depends(require_admin)):
    """Manually trigger a site import run (runs in background)."""
    if _import_state["running"]:
        return {"status": "already_running"}
    background.add_task(run_site_import)
    return {"status": "started"}


@api.get("/admin/import-sites/status")
async def admin_import_status(_: dict = Depends(require_admin)):
    custom = await db.import_sources.find({}, {"_id": 0}).to_list(200)
    return {
        "running": _import_state["running"],
        "last_run": _import_state["last_run"],
        "last_result": _import_state["last_result"],
        "sources": [s["name"] for s in IMPORT_SOURCES] + [c["name"] for c in custom],
        "interval_hours": IMPORT_INTERVAL_HOURS,
        "google_enabled": bool(GOOGLE_API_KEY and GOOGLE_CX),
    }


class ImportSourceIn(BaseModel):
    name: str = Field(min_length=2)
    url: str = Field(min_length=8)
    region_hint: str = "Sardegna"


@api.get("/admin/import-sources")
async def admin_list_import_sources(_: dict = Depends(require_admin)):
    custom = await db.import_sources.find({}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return {
        "builtin": [{"name": s["name"], "url": s.get("url") or s.get("ics_url", ""), "mode": s.get("mode")} for s in IMPORT_SOURCES],
        "custom": custom,
    }


@api.post("/admin/import-sources")
async def admin_add_import_source(body: ImportSourceIn, _: dict = Depends(require_admin)):
    url = body.url.strip()
    if not url.lower().startswith("http"):
        raise HTTPException(400, "URL non valido (deve iniziare con http)")
    norm = url.rstrip("/")
    if await db.import_sources.find_one({"url": {"$in": [url, norm, norm + "/"]}}):
        raise HTTPException(409, "Sito già presente nella lista")
    if any((s.get("url") or "").rstrip("/") == norm for s in IMPORT_SOURCES):
        raise HTTPException(409, "Sito già incluso tra le sorgenti predefinite")
    doc = {
        "id": str(uuid.uuid4()), "name": body.name.strip(), "url": url,
        "region_hint": (body.region_hint or "Sardegna").strip() or "Sardegna",
        "mode": "ai_listing", "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.import_sources.insert_one(dict(doc))
    return {k: v for k, v in doc.items()}


@api.delete("/admin/import-sources/{source_id}")
async def admin_delete_import_source(source_id: str, _: dict = Depends(require_admin)):
    res = await db.import_sources.delete_one({"id": source_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Sorgente non trovata")
    return {"ok": True}


@api.post("/admin/import-google/run")
async def admin_run_google_import(background: BackgroundTasks, _: dict = Depends(require_admin)):
    """Manually trigger a Google Custom Search discovery run (pending events)."""
    if not (GOOGLE_API_KEY and GOOGLE_CX):
        raise HTTPException(400, "Google non configurato: mancano GOOGLE_API_KEY / GOOGLE_CX")

    async def _job():
        moods = await db.moods.find({}, {"_id": 0}).to_list(50)
        admin = await db.users.find_one({"email": "admin@lumi.app"})
        await _import_google(moods, admin["id"] if admin else None)

    background.add_task(_job)
    return {"status": "started"}


class ICalImportIn(BaseModel):
    content: str = Field(min_length=20, description="Raw .ics (iCal) file text")
    source_name: str = "Salude & Trigu"
    region_hint: str = "Sardegna"


@api.post("/admin/import-ical")
async def admin_import_ical(body: ICalImportIn, admin: dict = Depends(require_admin)):
    """Import events from a pasted/uploaded .ics file (used for sites blocked by CAPTCHA, e.g. Salude & Trigu)."""
    if "BEGIN:VEVENT" not in body.content:
        raise HTTPException(422, "Il testo non sembra un file .ics valido (manca BEGIN:VEVENT)")
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    src = {"name": body.source_name or "Calendario .ics", "region_hint": body.region_hint or "Sardegna"}
    try:
        created = await _import_ical_text(body.content, src, moods, admin["id"])
    except Exception as e:
        log.warning(f"admin_import_ical error: {e}")
        raise HTTPException(502, "Errore durante l'import del calendario")
    return {"created": created, "source": src["name"]}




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
        {"id": "mood-tradition", "slug": "tradition", "name_it": "Tradizione & Cultura", "name_en": "Tradition & Culture", "name_de": "Tradition & Kultur", "name_fr": "Tradition & Culture", "name_es": "Tradición y Cultura", "icon": "book-outline", "color": "#C65A41"},
        {"id": "mood-wild", "slug": "wild", "name_it": "Wild & Active", "name_en": "Wild & Active", "name_de": "Wild & Aktiv", "name_fr": "Wild & Active", "name_es": "Wild & Active", "icon": "leaf-outline", "color": "#3A6B4E"},
        {"id": "mood-food", "slug": "food", "name_it": "Enogastronomia", "name_en": "Food & Wine", "name_de": "Essen & Wein", "name_fr": "Gastronomie & Vin", "name_es": "Gastronomía y Vino", "icon": "wine-outline", "color": "#8A3A40"},
        {"id": "mood-nightlife", "slug": "nightlife", "name_it": "Nightlife", "name_en": "Nightlife", "name_de": "Nachtleben", "name_fr": "Vie Nocturne", "name_es": "Vida Nocturna", "icon": "moon-outline", "color": "#DDA74F"},
        {"id": "mood-cinema", "slug": "cinema", "name_it": "Cinema", "name_en": "Cinema", "name_de": "Kino", "name_fr": "Cinéma", "name_es": "Cine", "icon": "film-outline", "color": "#5B4B8A"},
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

    # Demo POIs removed — nearby places now come from real OSM data with exact source pages.
    await db.pois.delete_many({"id": {"$regex": "^poi-"}})

    # Musei di riferimento in Sardegna (schede con sito ufficiale) — categoria "museum"
    museums = [
        {"id": "museum-ca-arch", "name": "Museo Archeologico Nazionale di Cagliari", "latitude": 39.2159, "longitude": 9.1247, "description": "Cagliari · Il più importante museo archeologico della Sardegna, con reperti nuragici, fenici e romani.", "source_name": "beniculturali.it", "source_url": "https://museoarcheologicocagliari.beniculturali.it"},
        {"id": "museum-ca-civici", "name": "Musei Civici di Cagliari", "latitude": 39.2149, "longitude": 9.1140, "description": "Cagliari · Galleria Comunale d'Arte e Palazzo di Città, arte moderna e collezioni civiche.", "source_name": "comune.cagliari.it", "source_url": "https://sistemamuseali.comune.cagliari.it"},
        {"id": "museum-barumini", "name": "Su Nuraxi di Barumini", "latitude": 39.7057, "longitude": 9.0967, "description": "Barumini · Villaggio nuragico patrimonio UNESCO, con Casa Zapata. Fondazione Barumini.", "source_name": "fondazionebarumini.it", "source_url": "https://www.fondazionebarumini.it/"},
        {"id": "museum-santantioco", "name": "Museo Archeologico di Sant'Antioco (MUMA)", "latitude": 39.0709, "longitude": 8.4573, "description": "Sant'Antioco · Reperti fenicio-punici e il tophet dell'antica Sulky.", "source_name": "archeotour.it", "source_url": "https://www.archeotour.it"},
        {"id": "museum-nora", "name": "Parco Archeologico di Nora", "latitude": 38.9860, "longitude": 9.0160, "description": "Pula · Antica città fenicio-romana affacciata sul mare, teatro e terme.", "source_name": "norastatodellarte.it", "source_url": "https://www.norastatodellarte.it"},
        {"id": "museum-ss-sanna", "name": "Museo Sanna e Pinacoteca (Sassari)", "latitude": 40.7233, "longitude": 8.5546, "description": "Sassari · Museo archeologico ed etnografico G.A. Sanna e Pinacoteca Nazionale.", "source_name": "beniculturali.it", "source_url": "https://musei.sardegna.beniculturali.it"},
        {"id": "museum-portotorres", "name": "Antiquarium Turritano (Porto Torres)", "latitude": 40.8386, "longitude": 8.4016, "description": "Porto Torres · Area archeologica romana di Turris Libisonis.", "source_name": "beniculturali.it", "source_url": "https://musei.sardegna.beniculturali.it"},
        {"id": "museum-olbia", "name": "Museo Archeologico di Olbia", "latitude": 40.9236, "longitude": 9.4989, "description": "Olbia · Storia e reperti del golfo, dai fenici ai romani.", "source_name": "olbiagiovani.it", "source_url": "https://www.olbiagiovani.it/museo"},
        {"id": "museum-caprera", "name": "Compendio Garibaldino di Caprera", "latitude": 41.2072, "longitude": 9.4640, "description": "La Maddalena · Casa-museo di Giuseppe Garibaldi sull'isola di Caprera.", "source_name": "beniculturali.it", "source_url": "https://garibaldicaprera.beniculturali.it"},
        {"id": "museum-nuoro-man", "name": "MAN - Museo d'Arte di Nuoro", "latitude": 40.3216, "longitude": 9.3290, "description": "Nuoro · Principale museo d'arte moderna e contemporanea della Sardegna.", "source_name": "museoman.it", "source_url": "https://www.museoman.it"},
        {"id": "museum-nuoro-isre", "name": "ISRE - Museo del Costume (Nuoro)", "latitude": 40.3167, "longitude": 9.3300, "description": "Nuoro · Costumi, maschere e tradizioni sarde; Casa Deledda.", "source_name": "isresardegna.it", "source_url": "https://www.isresardegna.it"},
        {"id": "museum-mamoiada", "name": "Museo delle Maschere Mediterranee", "latitude": 40.2000, "longitude": 9.2670, "description": "Mamoiada · Mamuthones, Issohadores e le maschere del Mediterraneo.", "source_name": "museodellemaschere.it", "source_url": "https://www.museodellemaschere.it"},
        {"id": "museum-ulassai", "name": "Stazione dell'Arte - Museo Maria Lai", "latitude": 39.7960, "longitude": 9.4870, "description": "Ulassai · Opere di Maria Lai nel cuore dell'Ogliastra.", "source_name": "stazionedellarte.com", "source_url": "https://www.stazionedellarte.com"},
        {"id": "museum-cabras", "name": "Museo di Cabras e Giganti di Mont'e Prama", "latitude": 39.9260, "longitude": 8.5330, "description": "Cabras · Le straordinarie statue nuragiche dei Giganti di Mont'e Prama.", "source_name": "museocabras.it", "source_url": "https://www.museocabras.it"},
        {"id": "museum-oristano", "name": "Antiquarium Arborense (Oristano)", "latitude": 39.9036, "longitude": 8.5917, "description": "Oristano · Reperti dell'antica Tharros e del Sinis.", "source_name": "museoantiquariumarborense.it", "source_url": "https://www.museoantiquariumarborense.it"},
        {"id": "museum-losa", "name": "Nuraghe Losa (Abbasanta)", "latitude": 40.1230, "longitude": 8.8100, "description": "Abbasanta · Uno dei nuraghi meglio conservati dell'isola.", "source_name": "nuraghelosa.net", "source_url": "https://www.nuraghelosa.net"},
    ]
    for m in museums:
        m["kind"] = "museum"
        m["city"] = (m.get("description") or "").split(" · ")[0]
        m.pop("image_url", None)  # never reset an already-enriched photo
        await db.pois.update_one({"id": m["id"]}, {"$set": m}, upsert=True)
    # Refresh museum photos using the improved name-based Wikimedia search (more specific)
    await db.pois.update_many({"kind": "museum"}, {"$unset": {"image_url": ""}})
    await db.place_photos.delete_many({"key": {"$regex": "^museum-"}})
    asyncio.create_task(_enrich_museum_photos())

    # Demo events (disabled: superseded by real imported + curated referenced events)
    # Also purge legacy demo/linkless events — only entries with a verified source link are kept.
    await db.events.delete_many({
        "status": "approved",
        "$or": [{"source_url": {"$in": [None, ""]}}, {"source_url": {"$exists": False}}],
    })
    if False:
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


# --------------------- AI Features (Gemini 3 Flash) ---------------------

_LANG_NAME = {"it": "Italian", "en": "English", "de": "German", "fr": "French", "es": "Spanish"}


async def _gemini_ask(system: str, prompt: str, session_prefix: str = "ai") -> str:
    """One-shot Gemini 3 Flash call via the Emergent Universal key."""
    if not EMERGENT_LLM_KEY:
        return ""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"{session_prefix}-{uuid.uuid4()}",
            system_message=system,
        ).with_model("gemini", "gemini-3-flash-preview")
        resp = await chat.send_message(UserMessage(text=prompt))
        return (resp or "").strip()
    except Exception as e:
        log.warning(f"gemini ask ({session_prefix}): {e}")
        return ""


def _extract_json(txt: str):
    import json, re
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


class ItineraryIn(BaseModel):
    lang: str = "it"
    city: Optional[str] = None
    mood_id: Optional[str] = None
    date: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    days: int = Field(default=1, ge=1, le=3)


@api.post("/ai/itinerary")
async def ai_itinerary(body: ItineraryIn):
    """Generate a 1-3 day Sardinia itinerary from real upcoming events."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")
    days = max(1, min(3, body.days))
    events = await _upcoming_events_near(body.lat, body.lon, city=body.city, mood_id=body.mood_id, limit=40 if days == 1 else 60)
    if not events:
        return {"summary": "", "itinerary": [], "days": days}
    lang_name = _LANG_NAME.get(body.lang, "Italian")
    system = (
        f"You are LUMI, a Sardinia travel planner. Build a realistic {days}-day itinerary using ONLY the events provided. "
        f"Reply in {lang_name}. Output ONLY valid JSON, no markdown."
    )
    day_hint = (
        "Organizza le tappe su un solo giorno." if days == 1
        else f"Organizza le tappe su {days} giorni consecutivi partendo da oggi/domani: eventi in giorni diversi vanno in giornate diverse; raggruppa per vicinanza geografica."
    )
    prompt = (
        f"Città: {body.city or 'qualsiasi'}. Giorno di partenza: {body.date or 'oggi'}. Durata: {days} giorni.\n"
        f"Eventi disponibili:\n{_events_brief(events, body.lang)}\n\n"
        'Restituisci JSON: {"summary": stringa breve, "itinerary": '
        '[{"day": numero da 1 a ' + str(days) + ',"time":"Mattina|Pomeriggio|Aperitivo|Sera","event_id":stringa o null,"title":stringa,"description":stringa breve}]}. '
        f"{day_hint} Scegli 3-5 tappe per giorno, coerenti per orario e vicinanza. Usa event_id reali dalla lista quando corrispondono."
    )
    raw = await _gemini_ask(system, prompt, "itinerary")
    data = _extract_json(raw) or {}
    by_id = {e["id"]: e for e in events}
    for step in (data.get("itinerary") or []):
        try:
            step["day"] = max(1, min(days, int(step.get("day") or 1)))
        except Exception:
            step["day"] = 1
        ev = by_id.get(step.get("event_id"))
        if ev:
            step["event"] = {"id": ev["id"], "image_url": ev.get("image_url"), "location_name": ev.get("location_name"), "start_datetime": ev.get("start_datetime")}
    steps = sorted(data.get("itinerary") or [], key=lambda s: s.get("day", 1))
    return {"summary": data.get("summary", ""), "itinerary": steps, "days": days}


# --------------------- Saved itineraries ---------------------

class ItinerarySaveIn(BaseModel):
    summary: str = ""
    days: int = Field(default=1, ge=1, le=3)
    city: Optional[str] = None
    steps: List[dict] = Field(default_factory=list)


@api.post("/itineraries")
async def save_itinerary(body: ItinerarySaveIn, user: dict = Depends(get_current_user)):
    if not body.steps:
        raise HTTPException(400, "Itinerario vuoto")
    doc = {
        "id": str(uuid.uuid4()), "user_id": user["id"],
        "summary": body.summary, "days": body.days, "city": body.city,
        "steps": body.steps[:30],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.itineraries.insert_one(dict(doc))
    return {k: v for k, v in doc.items()}


@api.get("/itineraries/my")
async def my_itineraries(user: dict = Depends(get_current_user)):
    return await db.itineraries.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)


@api.delete("/itineraries/{itinerary_id}")
async def delete_itinerary(itinerary_id: str, user: dict = Depends(get_current_user)):
    res = await db.itineraries.delete_one({"id": itinerary_id, "user_id": user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(404, "Itinerario non trovato")
    return {"ok": True}


@api.get("/ai/recommendations")
async def ai_recommendations(lat: Optional[float] = None, lon: Optional[float] = None, lang: str = "it", city: Optional[str] = None):
    """AI-picked 'recommended for you' events near the user."""
    if not EMERGENT_LLM_KEY:
        return {"items": []}
    events = await _upcoming_events_near(lat, lon, city=city, limit=30)
    if len(events) < 3:
        return {"items": []}
    lang_name = _LANG_NAME.get(lang, "Italian")
    system = f"You are LUMI recommending Sardinia events. Reply in {lang_name}. Output ONLY valid JSON, no markdown."
    prompt = (
        f"Eventi disponibili vicino all'utente:\n{_events_brief(events, lang)}\n\n"
        'Scegli i 5 migliori e più vari. Restituisci JSON array: [{"event_id":stringa,"reason":stringa molto breve max 8 parole}].'
    )
    raw = await _gemini_ask(system, prompt, "recs")
    arr = _extract_json(raw) or []
    by_id = {e["id"]: e for e in events}
    items = []
    for r in (arr if isinstance(arr, list) else [])[:5]:
        ev = by_id.get(r.get("event_id"))
        if not ev:
            continue
        items.append({
            "event_id": ev["id"],
            "reason": r.get("reason", ""),
            "title": ev.get(f"title_{lang}") or ev.get("title_it"),
            "image_url": ev.get("image_url"),
            "location_name": ev.get("location_name"),
            "start_datetime": ev.get("start_datetime"),
        })
    return {"items": items}


class DescribeIn(BaseModel):
    lang: str = "it"
    event_id: Optional[str] = None
    name: Optional[str] = None
    kind: Optional[str] = None
    location_name: Optional[str] = None


@api.post("/ai/describe")
async def ai_describe(body: DescribeIn):
    """Generate a short tourism description for an event or place."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")
    name = body.name
    loc = body.location_name or ""
    if body.event_id:
        ev = await db.events.find_one({"id": body.event_id}, {"_id": 0})
        if ev:
            name = name or ev.get("title_it")
            loc = loc or ev.get("location_name", "")
    if not name:
        raise HTTPException(400, "name o event_id richiesto")
    lang_name = _LANG_NAME.get(body.lang, "Italian")
    system = (
        f"You write short, engaging tourism descriptions for Sardinia. Reply in {lang_name}. "
        "Output ONLY the description text (2-3 sentences), no preamble, no quotes."
    )
    prompt = (
        f'Descrivi in modo invitante: "{name}"'
        + (f" a {loc}" if loc else "")
        + (f" (tipo: {body.kind})" if body.kind else "")
        + ". Massimo 45 parole."
    )
    text = (await _gemini_ask(system, prompt, "describe")).strip().strip('"')
    return {"description": text}


class ChatIn(BaseModel):
    message: str = Field(min_length=1)
    session_id: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    lang: str = "it"


@api.post("/ai/chat")
async def ai_chat(body: ChatIn, user: Optional[dict] = Depends(get_current_user_optional)):
    """Travel-assistant chatbot that recommends events/places from the app."""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(503, "AI non configurata")
    sid = body.session_id or str(uuid.uuid4())
    history = await db.ai_chats.find({"session_id": sid}, {"_id": 0}).sort("at", 1).to_list(20)
    events = await _upcoming_events_near(body.lat, body.lon, limit=25)
    lang_name = _LANG_NAME.get(body.lang, "Italian")
    system = (
        f"You are LUMI, a friendly Sardinia travel assistant. Reply in {lang_name}, concise and warm. "
        "Recommend events/places from the provided list when relevant (mention names, place and time); "
        "if nothing fits, give useful general Sardinia advice. Never invent events."
    )
    convo = ""
    for h in history[-8:]:
        convo += f'{h["role"].upper()}: {h["content"]}\n'
    prompt = (
        f"Eventi vicini disponibili:\n{_events_brief(events, body.lang)}\n\n"
        + (f"Conversazione precedente:\n{convo}\n" if convo else "")
        + f"UTENTE: {body.message}\nASSISTENTE:"
    )
    reply = await _gemini_ask(system, prompt, "chat")
    now = datetime.now(timezone.utc).isoformat()
    uid = (user or {}).get("id")
    await db.ai_chats.insert_many([
        {"id": str(uuid.uuid4()), "session_id": sid, "role": "user", "content": body.message, "at": now, "user_id": uid},
        {"id": str(uuid.uuid4()), "session_id": sid, "role": "assistant", "content": reply, "at": now, "user_id": uid},
    ])
    return {"session_id": sid, "reply": reply}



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


async def backfill_translations():
    """Schedule background translation for events missing FR (or other) localized fields."""
    try:
        docs = await db.events.find(
            {"$or": [
                {"title_fr": {"$exists": False}}, {"title_fr": None},
                {"title_es": {"$exists": False}}, {"title_es": None},
            ]},
            {"_id": 0, "id": 1, "title_it": 1, "description_it": 1},
        ).to_list(2000)
        for d in docs:
            asyncio.create_task(translate_event_bg(d["id"], d.get("title_it", ""), d.get("description_it", "")))
        if docs:
            log.info(f"Backfill: scheduled translation for {len(docs)} events")
    except Exception as e:
        log.warning(f"backfill_translations error: {e}")


async def backfill_event_images():
    """One-off: give events missing an image the og:image of their source page."""
    try:
        docs = await db.events.find(
            {"status": "approved", "source_url": {"$nin": [None, ""]},
             "$or": [{"image_url": {"$in": [None, ""]}}, {"image_url": {"$exists": False}}]},
            {"_id": 0, "id": 1, "source_url": 1},
        ).to_list(150)
        cache, n = {}, 0
        for e in docs:
            su = e["source_url"]
            if su not in cache:
                meta = await _fetch_url_meta(su)
                cache[su] = meta.get("image")
            img = cache.get(su)
            if img:
                await db.events.update_one({"id": e["id"]}, {"$set": {"image_url": img}})
                n += 1
        if n:
            log.info(f"Backfilled images for {n} events")
    except Exception as ex:
        log.warning(f"backfill_event_images: {ex}")


async def retag_cinema_events():
    """One-off: move existing cinema/film events into the dedicated Cinema category."""
    try:
        rx = {"$regex": r"cinema|film|proiezione|multiplex|multisala|the space|cityplex|miramare", "$options": "i"}
        docs = await db.events.find(
            {"mood_ids": {"$ne": "mood-cinema"}, "$or": [{"title_it": rx}, {"description_it": rx}, {"source_name": rx}]},
            {"_id": 0, "id": 1},
        ).to_list(2000)
        for d in docs:
            await db.events.update_one({"id": d["id"]}, {"$set": {"mood_ids": ["mood-cinema"]}})
        if docs:
            log.info(f"Re-tagged {len(docs)} events as Cinema")
    except Exception as e:
        log.warning(f"retag_cinema_events error: {e}")


@app.on_event("startup")
async def on_startup():
    await seed_db()
    await seed_referenced_events()
    await retag_cinema_events()
    await backfill_translations()
    try:
        await run_in_threadpool(_init_storage)
    except Exception as e:
        log.warning(f"storage init failed (uploads disabled): {e}")
    asyncio.create_task(backfill_event_images())
    asyncio.create_task(_import_scheduler())
    log.info("LUMI backend ready")


@app.on_event("shutdown")
async def on_shutdown():
    client.close()

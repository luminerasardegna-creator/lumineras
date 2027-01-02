"""Phone notifications (Web Push): they arrive, with the phone's own sound, also when LUMI is closed.

The keys that sign the messages are made once and kept in the database: nothing to configure on Render.
"""
import asyncio
import base64
import json
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlsplit

from fastapi.concurrency import run_in_threadpool

from core import db, log

CONTACT = "https://lumi.luminerasardegna.it"   # who sends, required by the push services
MAX_PHONES = 10                                 # per person
# only the push services of the browsers: the server never calls an address chosen by a visitor
_SERVICES = ("fcm.googleapis.com", ".push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")
_keys: dict = {}
_running: set = set()


def allowed_endpoint(url: str) -> bool:
    try:
        u = urlsplit(url)
        host, port = (u.hostname or "").lower(), u.port
    except ValueError:
        return False
    return u.scheme == "https" and port in (None, 443) and not u.username and any(
        host.endswith(s) if s.startswith(".") else host == s for s in _SERVICES)


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _new_keys() -> dict:
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    k = ec.generate_private_key(ec.SECP256R1())
    return {"private": _b64(k.private_numbers().private_value.to_bytes(32, "big")),
            "public": _b64(k.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))}


async def push_keys() -> dict:
    if not _keys:
        await db.push_keys.update_one({"_id": "vapid"}, {"$setOnInsert": _new_keys()}, upsert=True)
        d = await db.push_keys.find_one({"_id": "vapid"})
        _keys.update(private=d["private"], public=d["public"])
    return _keys


async def save_phone(user_id: str, endpoint: str, p256dh: str, auth: str):
    """One line per phone: whoever is signed in there now receives the notifications."""
    await db.push_phones.update_one({"_id": endpoint}, {"$set": {
        "user_id": user_id, "p256dh": p256dh, "auth": auth, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    old = await db.push_phones.find({"user_id": user_id}).sort("at", -1).to_list(100)
    if len(old) > MAX_PHONES:
        await db.push_phones.delete_many({"_id": {"$in": [d["_id"] for d in old[MAX_PHONES:]]}})


def page_of(n: dict) -> str:
    """The screen a notification opens, from the phone and from the list in the app."""
    kind, target = n.get("type"), n.get("target_id")
    if kind == "event_pending":
        return "/admin"
    if kind == "partner_lead":
        return "/admin-leads"
    if kind == "content_report":
        return "/admin-reports"
    if kind == "photo_report" and target:
        return f"/utente/{target}"
    if kind == "photo_removed":
        return "/profilo-modifica"
    if kind in ("event_thread", "event_approved") and target:
        return f"/event/{target}"
    if n.get("mesa_id"):
        return f"/mesa/{n['mesa_id']}"
    return "/notifications"


def _send(phone: dict, data: str, private: str) -> Optional[int]:
    from pywebpush import WebPushException, webpush
    try:
        return webpush({"endpoint": phone["_id"], "keys": {"p256dh": phone["p256dh"], "auth": phone["auth"]}}, data,
                       vapid_private_key=private, vapid_claims={"sub": CONTACT}, ttl=3 * 86400,
                       headers={"Urgency": "high"}, timeout=10).status_code
    except WebPushException as e:
        code = e.response.status_code if e.response is not None else None
        if code not in (404, 410):
            log.warning(f"push refused: {code}")
        return code


async def push_now(notices: list) -> int:
    """Send each notification to the phones of its owner. Returns how many were accepted."""
    sent = 0
    try:
        phones: dict = {}
        async for p in db.push_phones.find({"user_id": {"$in": [n["user_id"] for n in notices]}}):
            phones.setdefault(p["user_id"], []).append(p)
        if not phones:
            return 0
        private = (await push_keys())["private"]
        for n in notices:
            data = json.dumps({"id": n["id"], "title": n["title"][:120], "body": n["body"][:300], "url": page_of(n)}, ensure_ascii=False)
            for p in phones.get(n["user_id"], []):
                try:
                    code = await run_in_threadpool(_send, p, data, private)
                except Exception as e:       # one phone that fails never stops the others
                    log.warning(f"push error: {type(e).__name__}")
                    continue
                if code in (404, 410):       # notifications turned off, or browser removed
                    await db.push_phones.delete_one({"_id": p["_id"]})
                elif code and code < 300:
                    sent += 1
    except Exception as e:
        log.warning(f"push error: {type(e).__name__}: {e}")
    return sent


def push_later(notices: list):
    """Without making the person who caused the notification wait."""
    task = asyncio.create_task(push_now(notices))
    _running.add(task)
    task.add_done_callback(_running.discard)

"""AI translations (IT -> EN/DE/FR/ES) via Gemini (see llm.py)."""
import asyncio
import json
import os
from core import db, log, AI_ENABLED
from llm import llm_ask

# --------------------- Translation ---------------------

async def translate_text(text: str, target_lang: str) -> str:
    """Translate IT -> EN/DE/FR/ES using Gemini. Returns empty on failure."""
    if not text or not AI_ENABLED:
        return ""
    try:
        lang_name = {"en": "English", "de": "German", "fr": "French", "es": "Spanish"}.get(target_lang, target_lang)
        resp = await llm_ask(
            f"You are a professional translator. Translate the Italian text to {lang_name}. Output ONLY the translated text: no preamble, no reasoning, no 'THOUGHTS', no explanations, no quotes.",
            text, session_prefix="trans")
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


LANGS = ["en", "de", "fr", "es"]
_TRANSLATE_ALL_SYSTEM = (
    "You are a professional translator for a Sardinia tourism app. Translate the Italian event title "
    "and description into English (en), German (de), French (fr) and Spanish (es). Keep place names "
    "unchanged. Reply with ONLY a JSON object, no markdown, exactly in this shape: "
    '{"en":{"title":"...","description":"..."},"de":{...},"fr":{...},"es":{...}}'
)


def _parse_json_obj(raw: str) -> dict:
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[raw.find("{"):]
    a, b = raw.find("{"), raw.rfind("}")
    if a < 0 or b <= a:
        return {}
    try:
        return json.loads(raw[a:b + 1])
    except Exception:
        return {}


async def translate_event_all(event_id: str, interactive: bool = False) -> dict:
    """Translate title+description into all 4 languages with a SINGLE AI call
    (was 8 separate calls). Only missing fields are written. Returns the updates."""
    if not AI_ENABLED:
        return {}
    ev = await db.events.find_one({"id": event_id}, {"_id": 0}) or {}
    title_it = ev.get("title_it") or ""
    desc_it = (ev.get("description_it") or "")[:3000]
    if not title_it:
        return {}
    if all(ev.get(f"title_{lg}") for lg in LANGS) and (not desc_it or all(ev.get(f"description_{lg}") for lg in LANGS)):
        return {}
    payload = json.dumps({"title": title_it, "description": desc_it}, ensure_ascii=False)
    try:
        raw = await llm_ask(_TRANSLATE_ALL_SYSTEM, payload,
                            session_prefix="trans_user" if interactive else "trans")
    except Exception as e:
        log.warning(f"translate_event_all {event_id}: {e}")
        return {}
    data = _parse_json_obj(raw)
    updates = {}
    for lg in LANGS:
        part = data.get(lg) or {}
        if isinstance(part, dict):
            if part.get("title") and not ev.get(f"title_{lg}"):
                updates[f"title_{lg}"] = str(part["title"]).strip()
            if desc_it and part.get("description") and not ev.get(f"description_{lg}"):
                updates[f"description_{lg}"] = str(part["description"]).strip()
    if updates:
        await db.events.update_one({"id": event_id}, {"$set": updates})
    return updates


async def translate_event_bg(event_id: str, title_it: str = "", description_it: str = ""):
    """Kept for compatibility with existing callers.
    Translations are now done ON DEMAND (when someone opens the event in another
    language, see POST /api/events/{id}/translate), so nothing is spent on events
    nobody reads. Set TRANSLATE_ON_IMPORT=1 to translate right away instead."""
    if os.environ.get("TRANSLATE_ON_IMPORT", "0") == "1":
        await translate_event_all(event_id)

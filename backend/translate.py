"""AI translations (IT -> EN/DE/FR/ES) via the Emergent LLM key."""
import asyncio
import uuid
from core import db, log, EMERGENT_LLM_KEY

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


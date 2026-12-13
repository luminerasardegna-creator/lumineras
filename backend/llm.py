"""Single entry point for every AI call in LUMI.

Uses Google Gemini directly with the owner's own key (GEMINI_API_KEY).
If only the old EMERGENT_LLM_KEY is set (app still hosted on Emergent),
it falls back to the Emergent library so nothing breaks during the move.
"""
import uuid
from typing import Optional

import httpx

from core import log, GEMINI_API_KEY, GEMINI_MODEL, EMERGENT_LLM_KEY

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Google keeps this alias pointed at its newest Flash model: used if the configured model fails.
FALLBACK_MODEL = "gemini-flash-latest"


async def llm_ask(system: str, prompt: str, *, image_b64: Optional[str] = None,
                  image_mime: str = "image/jpeg", session_prefix: str = "ai",
                  model: Optional[str] = None) -> str:
    """Send one prompt (optionally with one image) and return the text answer.

    Returns "" when AI is not configured. Raises on network/API errors so callers
    can decide how to handle them (most wrap this in try/except).
    """
    if GEMINI_API_KEY:
        first = model or GEMINI_MODEL
        try:
            return await _gemini_direct(system, prompt, image_b64, image_mime, first)
        except Exception as e:
            if first == FALLBACK_MODEL:
                raise
            log.warning(f"gemini model {first} failed ({e}); retrying with {FALLBACK_MODEL}")
            return await _gemini_direct(system, prompt, image_b64, image_mime, FALLBACK_MODEL)
    if EMERGENT_LLM_KEY:
        return await _emergent_fallback(system, prompt, image_b64, session_prefix)
    return ""


async def _gemini_direct(system, prompt, image_b64, image_mime, model) -> str:
    parts = [{"text": prompt}]
    if image_b64:
        parts.append({"inline_data": {"mime_type": image_mime, "data": image_b64}})
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
    }
    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(
            GEMINI_URL.format(model=model),
            headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
            json=body,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        log.warning(f"gemini: no candidates ({str(data.get('promptFeedback'))[:200]})")
        return ""
    out = []
    for part in (candidates[0].get("content") or {}).get("parts") or []:
        if part.get("thought"):
            continue  # skip internal reasoning, keep only the answer
        if part.get("text"):
            out.append(part["text"])
    return "".join(out).strip()


async def _emergent_fallback(system, prompt, image_b64, session_prefix) -> str:
    # Only works while the app still runs on Emergent (library not on public PyPI).
    from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"{session_prefix}-{uuid.uuid4()}",
        system_message=system,
    ).with_model("gemini", "gemini-3-flash-preview")
    files = [ImageContent(image_base64=image_b64)] if image_b64 else None
    msg = UserMessage(text=prompt, file_contents=files) if files else UserMessage(text=prompt)
    resp = await chat.send_message(msg)
    return (resp or "").strip()

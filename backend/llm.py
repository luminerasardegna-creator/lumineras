"""Single entry point for every AI call in LUMI.

Uses Google Gemini directly with the owner's own key (GEMINI_API_KEY).
If only the old EMERGENT_LLM_KEY is set (app still hosted on Emergent),
it falls back to the Emergent library so nothing breaks during the move.
"""
import asyncio
import contextvars
import re
import uuid
from typing import Optional

import httpx

from core import log, GEMINI_API_KEY, GEMINI_MODEL, GEMINI_BG_MODEL, EMERGENT_LLM_KEY

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Google keeps this alias pointed at its newest Flash model: used if the configured model fails.
FALLBACK_MODEL = "gemini-flash-latest"
# At most 2 AI calls at the same time: avoids "429 too many requests" bursts
# (e.g. the importer translating dozens of events into 4 languages at once).
_SEM = asyncio.Semaphore(2)          # background work: importer, translations
_SEM_USER = asyncio.Semaphore(4)     # a person is waiting: chat, itinerary, poster...
_INTERACTIVE = {"chat", "itinerary", "recs", "describe", "poster", "social", "health", "trans_user"}
# Set to True while the automatic importer / startup jobs run: their calls use the
# background lane and the cheaper "lite" model even when they go through shared helpers.
BACKGROUND = contextvars.ContextVar("lumi_ai_background", default=False)


def is_interactive(session_prefix: str) -> bool:
    return session_prefix in _INTERACTIVE and not BACKGROUND.get()
_MAX_429_RETRIES = 3


async def llm_ask(system: str, prompt: str, *, image_b64: Optional[str] = None,
                  image_mime: str = "image/jpeg", session_prefix: str = "ai",
                  model: Optional[str] = None, seconds: Optional[tuple] = None) -> str:
    """Send one prompt (optionally with one image) and return the text answer.

    Returns "" when AI is not configured. Raises on network/API errors so callers
    can decide how to handle them (most wrap this in try/except).
    seconds: how long to wait for the first model and then for the other one. Somebody is watching the screen:
    no second try on the same model, and little thinking.
    """
    if GEMINI_API_KEY:
        interactive = is_interactive(session_prefix)
        # background work (import, translations) uses the cheaper lite model
        first = model or (GEMINI_MODEL if interactive else GEMINI_BG_MODEL)
        try:
            return await asyncio.wait_for(_gemini_direct(system, prompt, image_b64, image_mime, first, interactive=interactive, fast=bool(seconds)), seconds and seconds[0])
        except Exception as e:
            # quota finished on the main model -> use the cheaper model (separate quota);
            # model missing/retired -> use Google's always-current alias
            # quota finished or Google overloaded on one model -> try the other one
            # (flash <-> flash-lite: separate quotas and capacity)
            # too slow counts as overloaded: before, a main model that hung was never replaced
            busy = isinstance(e, (asyncio.TimeoutError, httpx.TimeoutException)) or any(f"HTTP {c}" in str(e) for c in (429, 500, 503))
            if busy:
                alt = GEMINI_MODEL if first == GEMINI_BG_MODEL else GEMINI_BG_MODEL
            else:
                alt = FALLBACK_MODEL
            if alt == first:
                raise
            log.warning(f"gemini model {first} failed ({str(e)[:120] or type(e).__name__}); retrying with {alt}")
            return await asyncio.wait_for(_gemini_direct(system, prompt, image_b64, image_mime, alt, interactive=interactive, fast=bool(seconds)), seconds and seconds[1])
    if EMERGENT_LLM_KEY:
        return await _emergent_fallback(system, prompt, image_b64, session_prefix)
    return ""


async def _gemini_direct(system, prompt, image_b64, image_mime, model, interactive=False, fast=False) -> str:
    parts = [{"text": prompt}]
    if image_b64:
        parts.append({"inline_data": {"mime_type": image_mime, "data": image_b64}})
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
    }
    if fast and "lite" not in model:   # the lite models already think as little as possible
        body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": "low"}}
    # People waiting get a separate, larger lane and only one quick retry.
    retries = 0 if fast else 1 if interactive else _MAX_429_RETRIES
    async with (_SEM_USER if interactive else _SEM):
        for attempt in range(retries + 1):
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    GEMINI_URL.format(model=model),
                    headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                    json=body,
                )
            if resp.status_code in (429, 500, 503) and attempt < retries:
                # 429 = quota, 503/500 = Google overloaded ("high demand"): wait and retry.
                # Google says how long to wait ("retryDelay": "17s"); default grows 10s, 20s, 40s
                m = re.search(r'"retryDelay":\s*"(\d+)', resp.text)
                wait = min(int(m.group(1)) + 1 if m else 10 * (2 ** attempt), 8 if interactive else 60)
                log.info(f"gemini {resp.status_code} on {model}, retry in {wait}s")
                await asyncio.sleep(wait)
                continue
            break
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

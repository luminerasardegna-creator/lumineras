"""Direct "Sign in with Google": checks the ID token that Google hands to the web app.

Needs only GOOGLE_CLIENT_ID (public, no secret): the token is signed by Google and issued for our client.
"""
import hmac
import os

import jwt
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool

from core import log

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
_keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", cache_keys=True, timeout=10)


def _verify(token: str, nonce: str) -> dict:
    key = _keys.get_signing_key_from_jwt(token).key
    data = jwt.decode(
        token, key, algorithms=["RS256"], audience=GOOGLE_CLIENT_ID, leeway=30,
        options={"require": ["exp", "iat", "aud", "iss", "sub"]},
    )
    if data["iss"] not in _ISSUERS:
        raise jwt.InvalidIssuerError("wrong issuer")
    # the nonce ties the token to the browser that started this login
    if not hmac.compare_digest(str(data.get("nonce") or "").encode(), nonce.encode()):
        raise jwt.InvalidTokenError("wrong nonce")
    return data


async def google_profile(token: str, nonce: str) -> dict:
    """The verified Google profile (email, name, picture), or an HTTP error."""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(503, "Accesso con Google non ancora attivo")
    try:
        data = await run_in_threadpool(_verify, token, nonce)
    except jwt.PyJWKClientConnectionError as e:
        log.warning(f"google keys error: {e}")
        raise HTTPException(502, "Servizio di autenticazione non disponibile")
    except jwt.PyJWTError as e:
        log.warning(f"google token refused: {e}")
        raise HTTPException(401, "Accesso con Google non riuscito, riprova")
    if data.get("email_verified") is not True or not data.get("email"):
        raise HTTPException(401, "Email Google non verificata")
    return data

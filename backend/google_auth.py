"""Google sign-in: checks the ID token that Google gives directly to the LUMI app.

Needs GOOGLE_CLIENT_ID (OAuth client created by the owner on Google Cloud).
"""
import jwt
from jwt import PyJWKClient

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
_jwks = PyJWKClient(GOOGLE_CERTS_URL, cache_keys=True, timeout=10)


def verify_google_id_token(token: str, client_id: str, nonce: str) -> dict:
    """Return the token claims, or raise jwt.PyJWTError if anything does not match.

    Blocking (may download Google's public keys): call it in a threadpool.
    """
    if not client_id:
        raise jwt.InvalidTokenError("GOOGLE_CLIENT_ID not configured")
    key = _jwks.get_signing_key_from_jwt(token).key
    claims = jwt.decode(
        token, key, algorithms=["RS256"], audience=client_id, leeway=30,
        options={"require": ["exp", "iat", "aud", "iss", "sub"]},
    )
    if claims["iss"] not in GOOGLE_ISSUERS:
        raise jwt.InvalidIssuerError("Invalid issuer")
    if not nonce or claims.get("nonce") != nonce:
        raise jwt.InvalidTokenError("Invalid nonce")
    if claims.get("email_verified") is not True or not claims.get("email"):
        raise jwt.InvalidTokenError("Email not verified")
    return claims

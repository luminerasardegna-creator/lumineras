"""Unit tests for Google sign-in (no server, database or network needed)."""
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import google_auth  # noqa: E402

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def fake_google_keys(monkeypatch):
    monkeypatch.setattr(google_auth, "_jwks", SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=KEY.public_key())))


def make(key=KEY, **changes):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": "lumi-client", "sub": "1", "iat": now,
              "exp": now + 600, "nonce": "n1", "email": "a@example.com", "email_verified": True}
    claims.update(changes)
    return jwt.encode(claims, key, algorithm="RS256")


def test_valid_token():
    assert google_auth.verify_google_id_token(make(), "lumi-client", "n1")["email"] == "a@example.com"


@pytest.mark.parametrize("token", [
    make(key=OTHER_KEY),
    make(aud="another-app"),
    make(iss="https://evil.example"),
    make(nonce="other"),
    make(email_verified=False),
    make(exp=int(time.time()) - 3600),
    "not-a-token",
])
def test_rejected_tokens(token):
    with pytest.raises(jwt.PyJWTError):
        google_auth.verify_google_id_token(token, "lumi-client", "n1")


def test_rejected_without_client_id():
    with pytest.raises(jwt.PyJWTError):
        google_auth.verify_google_id_token(make(), "", "n1")

"""Direct Google login: only tokens signed by Google, for our client and this browser, are accepted."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

google_login = pytest.importorskip("google_login")

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
NONCE = "n" * 32


@pytest.fixture(autouse=True)
def fake_google(monkeypatch):
    signing = type("K", (), {"key": KEY.public_key()})
    monkeypatch.setattr(google_login, "GOOGLE_CLIENT_ID", "lumi-client")
    monkeypatch.setattr(google_login._keys, "get_signing_key_from_jwt", lambda _t: signing)


def _token(key=KEY, **changes):
    now = int(time.time())
    data = {"iss": "https://accounts.google.com", "aud": "lumi-client", "sub": "1", "iat": now, "exp": now + 3600,
            "nonce": NONCE, "email": "Anna@Example.com", "email_verified": True, **changes}
    return jwt.encode(data, key, algorithm="RS256")


def test_good_token():
    assert google_login._verify(_token(), NONCE)["email"] == "Anna@Example.com"


@pytest.mark.parametrize("token", [
    lambda: _token(key=OTHER_KEY),
    lambda: _token(aud="another-app"),
    lambda: _token(iss="https://evil.example"),
    lambda: _token(exp=int(time.time()) - 600),
    lambda: _token(nonce="x" * 32),
    lambda: _token(nonce=None),
    lambda: jwt.encode({"aud": "lumi-client"}, "s" * 32, algorithm="HS256"),
])
def test_bad_tokens(token):
    with pytest.raises(jwt.PyJWTError):
        google_login._verify(token(), NONCE)

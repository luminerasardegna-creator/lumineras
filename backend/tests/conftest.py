import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "https://mood-tourism-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="session")
def api():
    return API


@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def admin_token(client):
    r = client.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": "admin123"})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="session")
def tourist_token(client):
    # try login first, register if missing
    r = client.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": "turista123"})
    if r.status_code != 200:
        r = client.post(f"{API}/auth/register", json={"email": "turista@lumi.app", "password": "turista123", "name": "Turista", "role": "tourist"})
        assert r.status_code in (200, 201), f"Tourist register failed: {r.status_code} {r.text}"
    return r.json()["token"]

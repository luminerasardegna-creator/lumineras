"""
Iteration 13 (fork 2e) — Backend tests for PATCH /api/mesa/{id} and DELETE /api/mesa/{id}.

Coverage:
- host can PATCH own table (seats_total, note) -> 200 with values reflected
- admin can PATCH another user's table -> 200
- non-owner tourist PATCH -> 403
- PATCH seats_total below current attendee count -> 400
- non-owner tourist DELETE -> 403
- host DELETE own -> 200 {deleted:true} and GET afterwards -> 404
- admin DELETE any table -> 200

All test tables created here are prefixed with "ZZZ Test" and cleaned up.
"""
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"

TEST_PREFIX = "ZZZ Test"

# Alghero-ish coords (matches existing seeded location)
LAT = 40.5586
LON = 8.3160


# ---------------------------- helpers ----------------------------

def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _login(client, email, password):
    r = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login {email} failed: {r.status_code} {r.text}"
    return r.json()["token"]


def _future_dt(hours=48):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def _create_table(client, token, name_suffix="", seats=4):
    body = {
        "restaurant_name": f"{TEST_PREFIX} {name_suffix} {uuid.uuid4().hex[:6]}",
        "restaurant_lat": LAT,
        "restaurant_lon": LON,
        "restaurant_address": "Via Test 1, Alghero",
        "datetime": _future_dt(),
        "seats_total": seats,
        "note": "seed note",
    }
    r = client.post(f"{API}/mesa", json=body, headers=auth_headers(token))
    assert r.status_code == 200, f"create mesa failed: {r.status_code} {r.text}"
    return r.json()


def _delete_table(client, token, mesa_id):
    """Best-effort cleanup (ignore status)."""
    try:
        client.delete(f"{API}/mesa/{mesa_id}", headers=auth_headers(token))
    except Exception:
        pass


# ---------------------------- fixtures ----------------------------

@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_token(client):
    return _login(client, "admin@lumi.app", os.environ.get("TEST_ADMIN_PASSWORD", ""))


@pytest.fixture(scope="module")
def tourist_token(client):
    # register-fallback (matches project conftest pattern)
    r = client.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
    if r.status_code != 200:
        r = client.post(f"{API}/auth/register", json={
            "email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"
        })
        assert r.status_code in (200, 201)
    return r.json()["token"]


@pytest.fixture(scope="module")
def other_tourist_token(client):
    """Second tourist for non-owner 403 checks."""
    email = f"zzz_nonowner_{uuid.uuid4().hex[:8]}@lumi.app"
    password = "pw12345678"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": password, "name": "NonOwner", "role": "tourist"
    })
    assert r.status_code in (200, 201), f"register other tourist failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def third_tourist_token(client):
    """Third tourist so we can build attendee count = 3 for the seats_below test."""
    email = f"zzz_third_{uuid.uuid4().hex[:8]}@lumi.app"
    password = "pw12345678"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": password, "name": "ThirdT", "role": "tourist"
    })
    assert r.status_code in (200, 201)
    return r.json()["token"]


@pytest.fixture(scope="module", autouse=True)
def _cleanup_after(client, admin_token):
    """After all tests: bulk delete any leftover ZZZ Test tables (admin can delete any)."""
    yield
    # list all mesa via wide radius
    try:
        r = client.get(f"{API}/mesa", params={"lat": LAT, "lon": LON, "radius_km": 500})
        if r.status_code == 200:
            for m in r.json():
                if str(m.get("restaurant_name", "")).startswith(TEST_PREFIX):
                    client.delete(f"{API}/mesa/{m['id']}", headers=auth_headers(admin_token))
    except Exception:
        pass


# ---------------------------- PATCH tests ----------------------------

class TestMesaPatch:
    def test_host_can_patch_own_table(self, client, tourist_token):
        created = _create_table(client, tourist_token, "host-patch")
        mid = created["id"]
        try:
            body = {"seats_total": 8, "note": "updated by host"}
            r = client.patch(f"{API}/mesa/{mid}", json=body, headers=auth_headers(tourist_token))
            assert r.status_code == 200, r.text
            data = r.json()
            assert data["seats_total"] == 8
            assert data["note"] == "updated by host"

            # GET verifies persistence
            g = client.get(f"{API}/mesa/{mid}")
            assert g.status_code == 200
            gd = g.json()
            assert gd["seats_total"] == 8
            assert gd["note"] == "updated by host"
        finally:
            _delete_table(client, tourist_token, mid)

    def test_admin_can_patch_other_users_table(self, client, tourist_token, admin_token):
        created = _create_table(client, tourist_token, "admin-patch")
        mid = created["id"]
        try:
            body = {"note": "admin edited this"}
            r = client.patch(f"{API}/mesa/{mid}", json=body, headers=auth_headers(admin_token))
            assert r.status_code == 200, r.text
            assert r.json()["note"] == "admin edited this"
        finally:
            _delete_table(client, tourist_token, mid)

    def test_non_owner_tourist_patch_forbidden(self, client, tourist_token, other_tourist_token):
        created = _create_table(client, tourist_token, "nonowner-patch")
        mid = created["id"]
        try:
            r = client.patch(f"{API}/mesa/{mid}", json={"note": "hax"}, headers=auth_headers(other_tourist_token))
            assert r.status_code == 403, f"expected 403, got {r.status_code} {r.text}"
        finally:
            _delete_table(client, tourist_token, mid)

    def test_patch_seats_below_attendee_count_400(self, client, tourist_token, other_tourist_token, third_tourist_token):
        # host creates with 4 seats; 2 more tourists join -> attendees = [host, other, third] = 3
        created = _create_table(client, tourist_token, "seats-low", seats=4)
        mid = created["id"]
        try:
            j1 = client.post(f"{API}/mesa/{mid}/join", headers=auth_headers(other_tourist_token))
            assert j1.status_code == 200, j1.text
            j2 = client.post(f"{API}/mesa/{mid}/join", headers=auth_headers(third_tourist_token))
            assert j2.status_code == 200, j2.text
            attendees = j2.json()["attendees"]
            assert len(attendees) == 3

            # Reduce seats_total to 2 (valid pydantic value, but < 3 attendees) -> business 400
            r = client.patch(f"{API}/mesa/{mid}", json={"seats_total": 2}, headers=auth_headers(tourist_token))
            assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"
            assert "3" in r.json().get("detail", "") or "partecipanti" in r.json().get("detail", "").lower()
        finally:
            _delete_table(client, tourist_token, mid)


# ---------------------------- DELETE tests ----------------------------

class TestMesaDelete:
    def test_non_owner_tourist_delete_forbidden(self, client, tourist_token, other_tourist_token):
        created = _create_table(client, tourist_token, "nonowner-del")
        mid = created["id"]
        try:
            r = client.delete(f"{API}/mesa/{mid}", headers=auth_headers(other_tourist_token))
            assert r.status_code == 403, f"expected 403, got {r.status_code} {r.text}"
            # confirm still exists
            g = client.get(f"{API}/mesa/{mid}")
            assert g.status_code == 200
        finally:
            _delete_table(client, tourist_token, mid)

    def test_host_can_delete_own(self, client, tourist_token):
        created = _create_table(client, tourist_token, "host-del")
        mid = created["id"]
        r = client.delete(f"{API}/mesa/{mid}", headers=auth_headers(tourist_token))
        assert r.status_code == 200, r.text
        assert r.json() == {"deleted": True}
        # GET should be 404 now
        g = client.get(f"{API}/mesa/{mid}")
        assert g.status_code == 404, f"expected 404 post-delete, got {g.status_code}"

    def test_admin_can_delete_any(self, client, tourist_token, admin_token):
        created = _create_table(client, tourist_token, "admin-del")
        mid = created["id"]
        r = client.delete(f"{API}/mesa/{mid}", headers=auth_headers(admin_token))
        assert r.status_code == 200, r.text
        assert r.json() == {"deleted": True}
        g = client.get(f"{API}/mesa/{mid}")
        assert g.status_code == 404

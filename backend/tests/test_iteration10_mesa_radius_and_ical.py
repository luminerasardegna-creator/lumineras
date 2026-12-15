"""
Iteration 10 (fork 2b) backend tests:
- GET /api/mesa now supports lat/lon/radius_km with distance_km + nearest-first sort
- POST /api/admin/import-ical regression (admin only, valid future ics)
- GET /api/restaurants/search regression
"""
import os
import pytest
import requests
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL") or os.environ.get("EXPO_BACKEND_URL")
BASE_URL = BASE_URL.rstrip("/")

ADMIN_EMAIL = "admin@lumi.app"
ADMIN_PASS = os.environ.get("TEST_ADMIN_PASSWORD", "")
TOURIST_EMAIL = "turista@lumi.app"
TOURIST_PASS = os.environ.get("TEST_TOURIST_PASSWORD", "")


@pytest.fixture(scope="module")
def api():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_token(api):
    r = api.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def tourist_token(api):
    r = api.post(f"{BASE_URL}/api/auth/login", json={"email": TOURIST_EMAIL, "password": TOURIST_PASS})
    assert r.status_code == 200, r.text
    return r.json()["token"]


# --- MESA: distance filter ---

class TestMesaRadius:
    def test_mesa_with_coords_returns_distance_and_sorted(self, api):
        r = api.get(f"{BASE_URL}/api/mesa", params={"lat": 40.55, "lon": 8.31, "radius_km": 200})
        assert r.status_code == 200, r.text
        items = r.json()
        assert isinstance(items, list)
        # Each item has numeric distance_km
        for it in items:
            assert "distance_km" in it, f"missing distance_km in {it}"
            assert isinstance(it["distance_km"], (int, float)), f"distance_km must be numeric: {it['distance_km']}"
            assert it["distance_km"] <= 200 + 0.01
        # Sorted nearest first
        dists = [it["distance_km"] for it in items]
        assert dists == sorted(dists), f"not sorted ascending: {dists}"

    def test_mesa_radius_scaling(self, api):
        r30 = api.get(f"{BASE_URL}/api/mesa", params={"lat": 40.55, "lon": 8.31, "radius_km": 30})
        r500 = api.get(f"{BASE_URL}/api/mesa", params={"lat": 40.55, "lon": 8.31, "radius_km": 500})
        assert r30.status_code == 200
        assert r500.status_code == 200
        c30, c500 = len(r30.json()), len(r500.json())
        assert c500 >= c30, f"expected 500km ({c500}) >= 30km ({c30})"

    def test_mesa_without_coords_no_distance(self, api):
        r = api.get(f"{BASE_URL}/api/mesa")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        # No distance_km when lat/lon absent
        for it in items:
            assert it.get("distance_km") is None, f"distance should be None: {it.get('distance_km')}"


# --- Admin ical import regression ---

def _future_ics(summary_prefix: str = "ZZZ Test") -> str:
    start = datetime.now(timezone.utc) + timedelta(days=45)
    end = start + timedelta(hours=2)
    fmt = "%Y%m%dT%H%M%SZ"
    return (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//LumiTest//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:zzz-test-{int(start.timestamp())}@lumi.test\r\n"
        f"DTSTAMP:{datetime.now(timezone.utc).strftime(fmt)}\r\n"
        f"DTSTART:{start.strftime(fmt)}\r\n"
        f"DTEND:{end.strftime(fmt)}\r\n"
        f"SUMMARY:{summary_prefix} Mesa Radius Iter10\r\n"
        "DESCRIPTION:Test event for iteration 10\r\n"
        "LOCATION:Sassari, Sardegna\r\n"
        "GEO:40.7259;8.5556\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )


class TestAdminIcal:
    def test_import_ical_admin_valid(self, api, admin_token):
        payload = {"content": _future_ics(), "source_name": "Salude & Trigu"}
        r = api.post(
            f"{BASE_URL}/api/admin/import-ical",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "created" in data and isinstance(data["created"], int)
        assert "source" in data and data["source"] == "Salude & Trigu"

    def test_import_ical_invalid_body(self, api, admin_token):
        r = api.post(
            f"{BASE_URL}/api/admin/import-ical",
            json={"content": "not an ics file at all", "source_name": "X"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r.status_code == 422, r.text

    def test_import_ical_tourist_forbidden(self, api, tourist_token):
        r = api.post(
            f"{BASE_URL}/api/admin/import-ical",
            json={"content": _future_ics(), "source_name": "X"},
            headers={"Authorization": f"Bearer {tourist_token}"},
        )
        assert r.status_code == 403, r.text


class TestRestaurantSearch:
    def test_restaurants_search(self, api):
        r = api.get(
            f"{BASE_URL}/api/restaurants/search",
            params={"q": "Da Pietro Alghero", "lat": 40.55, "lon": 8.31},
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)

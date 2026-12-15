"""
Iteration 9 tests — Restaurant Nominatim NAME search + Admin .ics import.

Endpoints under test:
- GET /api/restaurants/search?q=<name>[&lat=&lon=]
- POST /api/admin/import-ical  (admin auth; body: {content:<.ics>, source_name})
- GET /api/events  (verify created events appear as approved)
"""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"

TEST_SUMMARY_PREFIX = "ZZZ Test Ical Event"


# --------------------- Restaurants NAME search (Nominatim proxy) ---------------------
class TestRestaurantsSearch:
    def test_search_by_name_returns_list(self):
        r = requests.get(f"{API}/restaurants/search", params={"q": "Da Pietro Alghero", "lat": 40.55, "lon": 8.31}, timeout=20)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        data = r.json()
        assert isinstance(data, list)
        # Nominatim usually returns something for a well-known restaurant/street; allow empty but common shape:
        if data:
            row = data[0]
            for k in ("id", "name", "latitude", "longitude", "address"):
                assert k in row, f"missing field {k} in {row}"
            # distance_km should be present when lat/lon provided
            assert "distance_km" in row
            assert isinstance(row["latitude"], (int, float))
            assert isinstance(row["longitude"], (int, float))

    def test_search_too_short_returns_empty(self):
        r = requests.get(f"{API}/restaurants/search", params={"q": "a"}, timeout=10)
        assert r.status_code == 200
        assert r.json() == []

    def test_search_generic_ristorante_alghero(self):
        # Fallback query far more likely to hit Nominatim
        r = requests.get(f"{API}/restaurants/search", params={"q": "Ristorante Alghero", "lat": 40.55, "lon": 8.31}, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)


# --------------------- Admin iCal import ---------------------
from datetime import datetime, timedelta, timezone

def _future_dt(days_ahead: int) -> tuple[str, str]:
    start = datetime.now(timezone.utc) + timedelta(days=days_ahead)
    end = start + timedelta(hours=2)
    fmt = "%Y%m%dT%H%M%SZ"
    return start.strftime(fmt), end.strftime(fmt)

_ds1, _de1 = _future_dt(45)
_ds2, _de2 = _future_dt(90)

SAMPLE_ICS = (
    "BEGIN:VCALENDAR\r\n"
    "VERSION:2.0\r\n"
    "PRODID:-//LUMI//TEST//IT\r\n"
    "BEGIN:VEVENT\r\n"
    "UID:zzz-test-ical-1@lumi\r\n"
    "SUMMARY:ZZZ Test Ical Event 1\r\n"
    "DESCRIPTION:Test event 1 for iteration 9\\n📍 Alghero\r\n"
    "LOCATION:Alghero\r\n"
    f"DTSTART:{_ds1}\r\n"
    f"DTEND:{_de1}\r\n"
    "URL:https://example.org/z1\r\n"
    "END:VEVENT\r\n"
    "BEGIN:VEVENT\r\n"
    "UID:zzz-test-ical-2@lumi\r\n"
    "SUMMARY:ZZZ Test Ical Event 2\r\n"
    "DESCRIPTION:Test event 2 for iteration 9\r\n"
    "LOCATION:Sassari\r\n"
    f"DTSTART:{_ds2}\r\n"
    f"DTEND:{_de2}\r\n"
    "END:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)


@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def tourist_token():
    r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"tourist login failed: {r.status_code} {r.text}"
    return r.json()["token"]


class TestAdminImportIcal:
    def test_no_auth_forbidden(self):
        r = requests.post(f"{API}/admin/import-ical", json={"content": SAMPLE_ICS, "source_name": "Salude & Trigu"}, timeout=15)
        # 401 (missing auth) or 403 acceptable
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_tourist_forbidden(self, tourist_token):
        r = requests.post(
            f"{API}/admin/import-ical",
            json={"content": SAMPLE_ICS, "source_name": "Salude & Trigu"},
            headers={"Authorization": f"Bearer {tourist_token}"},
            timeout=15,
        )
        assert r.status_code == 403, f"expected 403 for tourist, got {r.status_code} {r.text}"

    def test_invalid_content_422(self, admin_token):
        r = requests.post(
            f"{API}/admin/import-ical",
            json={"content": "this is not an ical file at all, no vevent here", "source_name": "Salude & Trigu"},
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=15,
        )
        assert r.status_code == 422, f"expected 422 for bad content, got {r.status_code} {r.text}"

    def test_import_valid_ical_and_verify_events(self, admin_token):
        r = requests.post(
            f"{API}/admin/import-ical",
            json={"content": SAMPLE_ICS, "source_name": "Salude & Trigu"},
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=60,  # geocoding + optional translation is slow
        )
        assert r.status_code == 200, f"import failed: {r.status_code} {r.text}"
        body = r.json()
        assert "created" in body and "source" in body
        assert body["source"] == "Salude & Trigu"
        # Either freshly created or already there (dup). If dup, created may be 0 on re-run.
        created_count = body["created"]
        assert isinstance(created_count, int)
        assert created_count >= 0

        # Give backend a moment
        time.sleep(1.5)

        # Verify by listing events and searching for our unique summary prefix
        r2 = requests.get(f"{API}/events", params={"lat": 40.55, "lon": 8.31, "radius_km": 500}, timeout=20)
        assert r2.status_code == 200
        events = r2.json()
        assert isinstance(events, list) and len(events) > 0
        titles = [e.get("title_it", "") for e in events]
        matching = [t for t in titles if t and TEST_SUMMARY_PREFIX in t]
        assert len(matching) >= 1, f"expected at least one event with prefix '{TEST_SUMMARY_PREFIX}', got titles sample: {titles[:20]}"

"""Iteration 22 tests: text search on events/pois and admin banner_crop UI setting.

Covers:
- GET /api/settings/ui (public, default 7)
- PUT /api/admin/settings/ui (admin-only, validation 0..60, persistence)
- GET /api/events?q=... (case-insensitive text search across title/description/location)
- GET /api/pois?q=... (name/description search, distance_km when lat/lon)
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", os.environ.get("EXPO_BACKEND_URL", "")).rstrip("/")
assert BASE_URL, "EXPO_PUBLIC_BACKEND_URL not set"

ADMIN_EMAIL = "admin@lumi.app"
ADMIN_PW = os.environ.get("TEST_ADMIN_PASSWORD", "")
TOURIST_EMAIL = "turista@lumi.app"
TOURIST_PW = os.environ.get("TEST_TOURIST_PASSWORD", "")


# ------------------------- fixtures -------------------------

@pytest.fixture(scope="module")
def api():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(api, email, pw):
    r = api.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def admin_token(api):
    return _login(api, ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture(scope="module")
def tourist_token(api):
    return _login(api, TOURIST_EMAIL, TOURIST_PW)


@pytest.fixture(scope="module", autouse=True)
def restore_banner_crop(api, admin_token):
    """Ensure banner_crop is restored to 7 at end of the module."""
    yield
    api.put(
        f"{BASE_URL}/api/admin/settings/ui",
        json={"banner_crop": 7},
        headers={"Authorization": f"Bearer {admin_token}"},
        timeout=15,
    )


# --------------------- UI settings ---------------------

class TestUISettings:
    def test_get_settings_ui_public_no_auth(self, api):
        r = api.get(f"{BASE_URL}/api/settings/ui", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "banner_crop" in data
        assert isinstance(data["banner_crop"], int)

    def test_put_settings_ui_requires_auth(self, api):
        r = api.put(f"{BASE_URL}/api/admin/settings/ui", json={"banner_crop": 10}, timeout=15)
        assert r.status_code in (401, 403), f"expected 401/403 without token, got {r.status_code}"

    def test_put_settings_ui_forbidden_for_tourist(self, api, tourist_token):
        r = api.put(
            f"{BASE_URL}/api/admin/settings/ui",
            json={"banner_crop": 10},
            headers={"Authorization": f"Bearer {tourist_token}"},
            timeout=15,
        )
        assert r.status_code == 403, f"expected 403 for tourist, got {r.status_code} {r.text}"

    def test_put_settings_ui_admin_persists(self, api, admin_token):
        h = {"Authorization": f"Bearer {admin_token}"}
        r = api.put(f"{BASE_URL}/api/admin/settings/ui", json={"banner_crop": 12}, headers=h, timeout=15)
        assert r.status_code == 200, r.text
        assert r.json()["banner_crop"] == 12
        # Verify GET
        g = api.get(f"{BASE_URL}/api/settings/ui", timeout=15)
        assert g.status_code == 200
        assert g.json()["banner_crop"] == 12

    def test_put_settings_ui_validation_negative(self, api, admin_token):
        h = {"Authorization": f"Bearer {admin_token}"}
        r = api.put(f"{BASE_URL}/api/admin/settings/ui", json={"banner_crop": -1}, headers=h, timeout=15)
        assert r.status_code == 422, f"expected 422 for -1, got {r.status_code} {r.text}"

    def test_put_settings_ui_validation_too_large(self, api, admin_token):
        h = {"Authorization": f"Bearer {admin_token}"}
        r = api.put(f"{BASE_URL}/api/admin/settings/ui", json={"banner_crop": 100}, headers=h, timeout=15)
        assert r.status_code == 422, f"expected 422 for 100, got {r.status_code} {r.text}"

    def test_put_settings_ui_boundary_zero_and_sixty(self, api, admin_token):
        h = {"Authorization": f"Bearer {admin_token}"}
        for v in (0, 60):
            r = api.put(f"{BASE_URL}/api/admin/settings/ui", json={"banner_crop": v}, headers=h, timeout=15)
            assert r.status_code == 200, f"boundary {v} should be accepted; got {r.status_code}"
            assert r.json()["banner_crop"] == v


# --------------------- Events text search ---------------------

class TestEventsSearch:
    def test_events_search_case_insensitive(self, api):
        r = api.get(f"{BASE_URL}/api/events", params={"q": "jazz"}, timeout=20)
        assert r.status_code == 200, r.text
        results = r.json()
        assert isinstance(results, list)
        # All results must match 'jazz' (case-insensitive) in at least one text field
        for e in results:
            hay = " ".join(str(e.get(k, "")) for k in ("title_it", "title_en", "description_it", "description_en", "location_name")).lower()
            assert "jazz" in hay, f"event {e.get('id')} does not contain 'jazz': {hay[:200]}"

    def test_events_search_nonsense_returns_empty(self, api):
        r = api.get(f"{BASE_URL}/api/events", params={"q": "zzzzqqqxyzunlikely9999"}, timeout=20)
        assert r.status_code == 200
        assert r.json() == []

    def test_events_search_combined_with_city(self, api):
        r = api.get(f"{BASE_URL}/api/events", params={"q": "jazz", "city": "Alghero"}, timeout=20)
        assert r.status_code == 200
        results = r.json()
        assert isinstance(results, list)
        # Every result must satisfy BOTH text and city filter (case-insensitive)
        for e in results:
            hay = " ".join(str(e.get(k, "")) for k in ("title_it", "title_en", "description_it", "description_en", "location_name")).lower()
            assert "jazz" in hay
            city_hay = " ".join(str(e.get(k, "")) for k in ("location_name", "address_complete", "city")).lower()
            assert "alghero" in city_hay, f"event {e.get('id')} not in Alghero: {city_hay[:200]}"

    def test_events_search_skips_radius(self, api):
        """When q is present, radius filtering must be skipped so results outside radius still appear."""
        # Radius=1km from (0,0) would return nothing normally; with q we expect results.
        r_no_q = api.get(
            f"{BASE_URL}/api/events",
            params={"lat": 0.0, "lon": 0.0, "radius_km": 1},
            timeout=20,
        )
        assert r_no_q.status_code == 200
        assert r_no_q.json() == [], "no q + tiny radius from (0,0) should be empty"

        r_q = api.get(
            f"{BASE_URL}/api/events",
            params={"lat": 0.0, "lon": 0.0, "radius_km": 1, "q": "jazz"},
            timeout=20,
        )
        assert r_q.status_code == 200
        results = r_q.json()
        # There is jazz content on the platform, so len > 0 proves radius was skipped.
        assert len(results) > 0, "with q=jazz, radius should be skipped and jazz events should appear"


# --------------------- POIs text search ---------------------

class TestPoisSearch:
    def test_pois_search_by_name(self, api):
        r = api.get(f"{BASE_URL}/api/pois", params={"q": "museo"}, timeout=20)
        assert r.status_code == 200, r.text
        results = r.json()
        assert isinstance(results, list)
        for p in results:
            hay = (str(p.get("name", "")) + " " + str(p.get("description", ""))).lower()
            assert "museo" in hay, f"poi {p.get('id')} does not contain 'museo': {hay[:200]}"

    def test_pois_search_nonsense_returns_empty(self, api):
        r = api.get(f"{BASE_URL}/api/pois", params={"q": "zzzzqqqxyzunlikely9999"}, timeout=20)
        assert r.status_code == 200
        assert r.json() == []

    def test_pois_search_with_lat_lon_returns_distance(self, api):
        # Cagliari-ish center
        r = api.get(
            f"{BASE_URL}/api/pois",
            params={"q": "museo", "lat": 39.2238, "lon": 9.1217},
            timeout=20,
        )
        assert r.status_code == 200
        results = r.json()
        if results:
            for p in results[:5]:
                assert "distance_km" in p, f"missing distance_km for poi {p.get('id')}"
                assert isinstance(p["distance_km"], (int, float))

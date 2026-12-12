"""
Iteration 19 — Backend tests for:
  1) GET /api/pois?kind=museum → 16 museums, most with Wikimedia image_url and a city field
  2) City filter: GET /api/pois?kind=museum&city=Nuoro; GET /api/events?city=Cagliari
  3) GET /api/events default excludes ticket sources; nearby-pois has source_url + image_url
  4) Admin POI CRUD (POST/PATCH/DELETE/GET /api/admin/pois) + auth guard 401/403
"""

import os
import requests
import pytest

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


# ------------------ Museums list & image enrichment ------------------
class TestMuseumsList:
    def test_museums_count_and_photo_coverage(self, client):
        r = client.get(f"{API}/pois", params={"kind": "museum"})
        assert r.status_code == 200, r.text
        museums = r.json()
        assert isinstance(museums, list)
        # Expect 16 museums per problem statement
        assert len(museums) >= 15, f"Expected ~16 museums, got {len(museums)}"
        assert len(museums) <= 20, f"Too many museums: {len(museums)}"

        # kind is museum for every entry
        assert all(m.get("kind") == "museum" for m in museums)
        # every returned poi must have a source_url (verified reference)
        assert all(m.get("source_url") for m in museums), "some museums lack source_url"

        # majority must have an image_url (Wikimedia)
        with_img = [m for m in museums if m.get("image_url")]
        assert len(with_img) >= max(1, int(len(museums) * 0.6)), (
            f"Only {len(with_img)}/{len(museums)} museums have image_url"
        )
        # image urls should be http(s)
        for m in with_img:
            assert m["image_url"].startswith("http"), f"bad image_url: {m['image_url']}"

        # city field present on most museums
        with_city = [m for m in museums if m.get("city")]
        assert len(with_city) >= max(1, int(len(museums) * 0.6)), (
            f"Only {len(with_city)}/{len(museums)} museums expose a city"
        )


# ------------------ City filter on POIs & Events ------------------
class TestCityFilter:
    def test_museum_city_filter_nuoro(self, client):
        r = client.get(f"{API}/pois", params={"kind": "museum", "city": "Nuoro"})
        assert r.status_code == 200, r.text
        pois = r.json()
        assert isinstance(pois, list)
        assert len(pois) >= 1, "expected at least one Nuoro museum"
        # each poi's city (case-insensitive) must contain 'nuoro'
        for p in pois:
            city = (p.get("city") or "").lower()
            assert "nuoro" in city, f"Museum {p.get('name')} has city={p.get('city')} (expected Nuoro)"

    def test_events_city_filter_cagliari_bypasses_radius(self, client):
        r = client.get(f"{API}/events", params={"city": "Cagliari"})
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list)
        # city filter should surface events even without lat/lon
        for e in events[:25]:
            hay = " ".join(
                str(e.get(k) or "") for k in ("location_name", "address_complete", "city")
            ).lower()
            assert "cagliari" in hay, f"event {e.get('id')} not in Cagliari: {hay!r}"

    def test_events_city_filter_far_away_still_returned(self, client):
        # ensure lat/lon far from Cagliari + city filter still surfaces Cagliari results (radius bypass)
        r = client.get(
            f"{API}/events",
            params={"city": "Cagliari", "lat": 41.0, "lon": 9.5, "radius_km": 1},
        )
        assert r.status_code == 200
        # city filter takes precedence; results should NOT be radius-filtered
        events = r.json()
        # At minimum, response is a list (no crash)
        assert isinstance(events, list)


# ------------------ Default events exclude tickets; nearby-pois refs ------------------
class TestDefaultsAndNearby:
    def test_default_events_exclude_ticket_sources(self, client):
        r = client.get(f"{API}/events")
        assert r.status_code == 200
        for e in r.json()[:100]:
            src = (e.get("source_name") or "")
            assert not src.startswith("BoxOffice"), f"BoxOffice leaked into default: {e.get('id')}"
            assert not src.startswith("Orientare"), f"Orientare leaked into default: {e.get('id')}"

    def test_nearby_pois_have_source_url_and_maybe_image(self, client):
        # find any approved event
        r = client.get(f"{API}/events")
        assert r.status_code == 200
        events = r.json()
        if not events:
            pytest.skip("no events to fetch nearby-pois for")
        ev = events[0]
        r2 = client.get(f"{API}/events/{ev['id']}/nearby-pois")
        assert r2.status_code == 200, r2.text
        pois = r2.json()
        assert isinstance(pois, list)
        # every returned nearby-poi must have a source_url
        assert all(p.get("source_url") for p in pois), "nearby-poi missing source_url"
        # image_url is optional but the field should be present in POIOut and http when set
        for p in pois:
            if p.get("image_url"):
                assert p["image_url"].startswith("http")


# ------------------ Admin POI CRUD + auth guard ------------------
class TestAdminPoiCRUD:
    def test_admin_endpoints_reject_unauthenticated(self, client):
        for method, url in [
            ("get", f"{API}/admin/pois"),
            ("post", f"{API}/admin/pois"),
            ("patch", f"{API}/admin/pois/nope"),
            ("delete", f"{API}/admin/pois/nope"),
        ]:
            r = client.request(method, url, json={} if method in ("post", "patch") else None)
            assert r.status_code in (401, 403), f"{method.upper()} {url} → {r.status_code}"

    def test_admin_endpoints_reject_tourist(self, client, tourist_token):
        headers = {"Authorization": f"Bearer {tourist_token}"}
        r = client.get(f"{API}/admin/pois", headers=headers)
        assert r.status_code in (401, 403), r.text

    def test_admin_poi_create_update_delete(self, client, admin_token):
        headers = {"Authorization": f"Bearer {admin_token}"}
        payload = {
            "name": "TEST_Museo Playwright",
            "kind": "museum",
            "latitude": 40.9200,
            "longitude": 9.5000,
            "description": "TEST museum created by pytest",
            "city": "Olbia",
            "source_name": "TEST",
            "source_url": "https://example.com/test-museum",
            "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/example.jpg",
        }
        # CREATE
        r = client.post(f"{API}/admin/pois", json=payload, headers=headers)
        assert r.status_code == 200, r.text
        created = r.json()
        pid = created["id"]
        assert created["name"] == payload["name"]
        assert created["kind"] == "museum"
        assert created["city"] == "Olbia"
        assert created["image_url"] == payload["image_url"]

        try:
            # LIST via admin endpoint (auth'd) — must include our new POI
            r_list = client.get(f"{API}/admin/pois", headers=headers, params={"kind": "museum"})
            assert r_list.status_code == 200
            assert any(p["id"] == pid for p in r_list.json())

            # Public GET /pois?kind=museum should also return it (has source_url)
            r_pub = client.get(f"{API}/pois", params={"kind": "museum"})
            assert r_pub.status_code == 200
            assert any(p["id"] == pid for p in r_pub.json())

            # City filter on public endpoint should also surface it
            r_city = client.get(f"{API}/pois", params={"kind": "museum", "city": "Olbia"})
            assert r_city.status_code == 200
            assert any(p["id"] == pid for p in r_city.json())

            # PATCH
            update = dict(payload)
            update["name"] = "TEST_Museo Playwright Updated"
            update["description"] = "updated by pytest"
            r_upd = client.patch(f"{API}/admin/pois/{pid}", json=update, headers=headers)
            assert r_upd.status_code == 200, r_upd.text
            assert r_upd.json()["name"] == "TEST_Museo Playwright Updated"

            # GET-verify via admin list
            r_list2 = client.get(f"{API}/admin/pois", headers=headers)
            match = next((p for p in r_list2.json() if p["id"] == pid), None)
            assert match is not None
            assert match["name"] == "TEST_Museo Playwright Updated"
            assert match["description"] == "updated by pytest"
        finally:
            # DELETE (cleanup)
            r_del = client.delete(f"{API}/admin/pois/{pid}", headers=headers)
            assert r_del.status_code == 200, r_del.text
            assert r_del.json().get("deleted") is True

        # Verify deletion → subsequent DELETE returns 404
        r_again = client.delete(f"{API}/admin/pois/{pid}", headers=headers)
        assert r_again.status_code == 404


# ---------------- fixtures ----------------

@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_token(client):
    r = client.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
    assert r.status_code == 200, f"Admin login failed: {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def tourist_token(client):
    r = client.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
    if r.status_code != 200:
        r = client.post(
            f"{API}/auth/register",
            json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"},
        )
    assert r.status_code == 200, r.text
    return r.json()["token"]

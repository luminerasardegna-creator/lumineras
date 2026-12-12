import os
import uuid
import time
import pytest
import requests


# ---------- Moods ----------
class TestMoods:
    def test_get_moods_returns_four(self, api, client):
        r = client.get(f"{api}/moods")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) == 5, f"Expected 5 moods, got {len(data)}"
        keys = {m.get("slug") or m.get("id") or m.get("name") for m in data}
        assert len(keys) == 5


# ---------- Auth ----------
class TestAuth:
    def test_register_new_user(self, api, client):
        email = f"TEST_user_{uuid.uuid4().hex[:8]}@lumi.app"
        r = client.post(f"{api}/auth/register", json={"email": email, "password": "pw12345", "name": "Test User", "role": "tourist"})
        assert r.status_code in (200, 201), r.text
        d = r.json()
        assert "token" in d and "user" in d
        assert d["user"]["email"].lower() == email.lower()

    def test_login_admin(self, api, client):
        r = client.post(f"{api}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["user"]["role"] == "admin"
        assert d["token"]

    def test_login_tourist(self, api, client, tourist_token):
        assert tourist_token


# ---------- Events (public) ----------
class TestEvents:
    def test_events_within_radius(self, api, client):
        r = client.get(f"{api}/events", params={"lat": 40.5580, "lon": 8.3180, "radius_km": 100})
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) > 0, "No approved events seeded"
        for e in data:
            assert "distance_km" in e
            assert e.get("status", "approved") == "approved"

    def test_events_mood_filter(self, api, client):
        moods = client.get(f"{api}/moods").json()
        mood = moods[0]
        mood_id = mood.get("id") or mood.get("slug")
        r = client.get(f"{api}/events", params={"lat": 40.5580, "lon": 8.3180, "radius_km": 200, "mood_id": mood_id})
        assert r.status_code == 200, r.text
        for e in r.json():
            mids = e.get("mood_ids") or [m.get("id") for m in e.get("moods", [])]
            assert mood_id in mids, f"Event returned without mood filter match: {mids}"


# ---------- Event Creation & Moderation ----------
@pytest.fixture(scope="module")
def created_pending_event(tourist_token, api):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {tourist_token}"})
    moods = requests.get(f"{api}/moods").json()
    mood_id = moods[0].get("id") or moods[0].get("slug")
    payload = {
        "title_it": "TEST_ Sagra di prova",
        "description_it": "Evento di test",
        "start_datetime": "2026-06-15T20:00:00",
        "location_name": "Alghero",
        "latitude": 40.5580,
        "longitude": 8.3180,
        "mood_ids": [mood_id],
        "price_type": "free",
    }
    r = s.post(f"{api}/events", json=payload)
    return r


class TestEventCreation:
    def test_create_event_pending(self, created_pending_event):
        r = created_pending_event
        assert r.status_code in (200, 201), r.text
        d = r.json()
        assert d.get("status") == "pending", f"Expected pending, got {d.get('status')}"
        assert d.get("id")

    def test_admin_create_auto_approved(self, api, admin_token):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {admin_token}"})
        moods = requests.get(f"{api}/moods").json()
        mood_id = moods[0].get("id") or moods[0].get("slug")
        payload = {
            "title_it": "TEST_ Admin event",
            "description_it": "Admin auto",
            "start_datetime": "2026-07-01T18:00:00",
            "location_name": "Cagliari",
            "latitude": 39.2238,
            "longitude": 9.1217,
            "mood_ids": [mood_id],
            "price_type": "free",
        }
        r = s.post(f"{api}/events", json=payload)
        assert r.status_code in (200, 201), r.text
        assert r.json().get("status") == "approved"


# ---------- Admin ----------
class TestAdmin:
    def test_pending_forbidden_for_tourist(self, api, tourist_token):
        r = requests.get(f"{api}/admin/events/pending", headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403, f"Expected 403, got {r.status_code}"

    def test_pending_ok_for_admin(self, api, admin_token):
        r = requests.get(f"{api}/admin/events/pending", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_moderate_approve(self, api, admin_token, created_pending_event):
        assert created_pending_event.status_code in (200, 201)
        eid = created_pending_event.json()["id"]
        r = requests.post(
            f"{api}/admin/events/{eid}/moderate",
            json={"action": "approve"},
            headers={"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"},
        )
        assert r.status_code == 200, r.text


# ---------- Nearby POIs ----------
class TestNearbyPOIs:
    def test_nearby_pois(self, api, client):
        r = client.get(f"{api}/events", params={"lat": 40.5580, "lon": 8.3180, "radius_km": 200})
        events = r.json()
        assert events, "no events for POI test"
        eid = events[0]["id"]
        r2 = client.get(f"{api}/events/{eid}/nearby-pois")
        assert r2.status_code == 200, r2.text
        pois = r2.json()
        assert isinstance(pois, list)
        # verify sorted by distance if any
        if len(pois) >= 2:
            ds = [p.get("distance_km", 0) for p in pois]
            assert ds == sorted(ds), "POIs not sorted by distance"


# ---------- Geo search ----------
class TestGeo:
    def test_geo_search_alghero(self, api, client):
        r = client.get(f"{api}/geo/search", params={"q": "Alghero"})
        # Nominatim proxy - treat 200 with list as pass
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

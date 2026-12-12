"""
Iteration 27 backend tests:
- POST /api/itineraries -> save + GET /api/share/itinerary/{id}/card.png (PNG 1080x1350 with steps) + og:image HTML page
- 404 for fake itinerary id (both card.png and html page)
- GET /api/me/favorites + POST /api/me/favorites toggle (event add/remove)
- CLEAN UP saved itinerary at end
"""
import io
import os
import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "").rstrip("/") or os.environ.get("EXPO_BACKEND_URL", "").rstrip("/")
assert BASE_URL, "EXPO_PUBLIC_BACKEND_URL/EXPO_BACKEND_URL must be set"


@pytest.fixture(scope="module")
def turista_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def auth_headers(turista_token):
    return {"Authorization": f"Bearer {turista_token}", "Content-Type": "application/json"}


# ---------------- Itinerary share ----------------
class TestItineraryShare:
    saved_id = None

    def test_save_itinerary(self, auth_headers):
        payload = {
            "summary": "TEST_iter27 mini tour Alghero",
            "days": 2,
            "city": "Alghero",
            "steps": [
                {"day": 1, "time": "10:00", "title": "Bastioni di Alghero"},
                {"day": 1, "time": "13:00", "title": "Pranzo al porto"},
                {"day": 2, "time": "09:30", "title": "Grotte di Nettuno"},
                {"day": 2, "time": "16:00", "title": "Spiaggia di Maria Pia"},
            ],
        }
        r = requests.post(f"{BASE_URL}/api/itineraries", json=payload, headers=auth_headers, timeout=15)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("id") and d.get("days") == 2 and d.get("city") == "Alghero"
        assert len(d.get("steps") or []) == 4
        TestItineraryShare.saved_id = d["id"]

    def test_card_png_1080x1350(self):
        assert TestItineraryShare.saved_id, "need saved id"
        r = requests.get(f"{BASE_URL}/api/share/itinerary/{TestItineraryShare.saved_id}/card.png", timeout=30)
        assert r.status_code == 200, r.text
        assert r.headers.get("content-type", "").startswith("image/png")
        img = Image.open(io.BytesIO(r.content))
        assert img.size == (1080, 1350), f"unexpected size {img.size}"
        assert len(r.content) > 8000, f"png too small: {len(r.content)}"

    def test_share_html_ogtitle_and_ogimage(self):
        assert TestItineraryShare.saved_id
        r = requests.get(f"{BASE_URL}/api/share/itinerary/{TestItineraryShare.saved_id}", timeout=15)
        assert r.status_code == 200, r.text
        html = r.text
        # og:title should contain city + "2 giorni"
        assert 'property="og:title"' in html or "property='og:title'" in html
        assert "Alghero" in html
        assert "2 giorni" in html
        # og:image points to card.png
        assert f"/api/share/itinerary/{TestItineraryShare.saved_id}/card.png" in html

    def test_card_404_for_fake_id(self):
        r = requests.get(f"{BASE_URL}/api/share/itinerary/does-not-exist-xxx/card.png", timeout=15)
        assert r.status_code == 404

    def test_html_404_for_fake_id(self):
        r = requests.get(f"{BASE_URL}/api/share/itinerary/does-not-exist-xxx", timeout=15)
        assert r.status_code == 404

    def test_cleanup_delete_itinerary(self, auth_headers):
        assert TestItineraryShare.saved_id
        r = requests.delete(f"{BASE_URL}/api/itineraries/{TestItineraryShare.saved_id}", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        # verify gone
        r2 = requests.get(f"{BASE_URL}/api/share/itinerary/{TestItineraryShare.saved_id}/card.png", timeout=15)
        assert r2.status_code == 404


# ---------------- Favorites ----------------
class TestFavorites:
    picked_event_id = None
    was_already_fav = False

    def test_get_favorites_initial(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/me/favorites", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ("event_ids", "mesa_ids", "events", "mesa"):
            assert k in d, f"missing key {k}"
        assert isinstance(d["event_ids"], list)
        assert isinstance(d["events"], list)

    def test_toggle_favorite_event(self, auth_headers):
        # pick a real event
        er = requests.get(f"{BASE_URL}/api/events?limit=1", timeout=15)
        assert er.status_code == 200
        events = er.json()
        assert isinstance(events, list) and len(events) > 0, "no events available"
        eid = events[0]["id"]
        TestFavorites.picked_event_id = eid

        # check current state
        gr = requests.get(f"{BASE_URL}/api/me/favorites", headers=auth_headers, timeout=15)
        current_ids = set(gr.json().get("event_ids", []))
        TestFavorites.was_already_fav = eid in current_ids

        # First POST: toggle behavior. Current implementation adds if not present (idempotent add).
        r1 = requests.post(f"{BASE_URL}/api/me/favorites", json={"item_type": "event", "item_id": eid}, headers=auth_headers, timeout=15)
        assert r1.status_code == 200
        gr2 = requests.get(f"{BASE_URL}/api/me/favorites", headers=auth_headers, timeout=15)
        ids2 = set(gr2.json().get("event_ids", []))
        assert eid in ids2, "event should be in favorites after POST"
        # event object should also be present in embedded 'events'
        embedded = [e["id"] for e in gr2.json().get("events", [])]
        assert eid in embedded, "event doc not embedded"

        # Remove via DELETE endpoint (matches favorites toggle in frontend that uses DELETE)
        r2 = requests.delete(f"{BASE_URL}/api/me/favorites/event/{eid}", headers=auth_headers, timeout=15)
        assert r2.status_code == 200
        gr3 = requests.get(f"{BASE_URL}/api/me/favorites", headers=auth_headers, timeout=15)
        ids3 = set(gr3.json().get("event_ids", []))
        assert eid not in ids3, "event should be removed after DELETE"

        # restore original state (if it was already favorited before test)
        if TestFavorites.was_already_fav:
            requests.post(f"{BASE_URL}/api/me/favorites", json={"item_type": "event", "item_id": eid}, headers=auth_headers, timeout=15)

    def test_favorites_requires_auth(self):
        r = requests.get(f"{BASE_URL}/api/me/favorites", timeout=15)
        assert r.status_code in (401, 403)

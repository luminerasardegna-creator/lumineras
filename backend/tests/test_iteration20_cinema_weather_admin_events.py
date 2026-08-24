"""
Iteration 20 backend tests:
- PHASE 2: mood-cinema added to /api/moods
- PHASE 4: /api/weather endpoint
- PHASE 4: POIOut.recommended_for populated on /api/pois and /api/events/{id}/nearby-pois
- PHASE 5: Museum photos populated (Wikimedia name-based lookup)
- PHASE 1: /api/admin/events/all (list + q search) and DELETE /api/admin/events/{id}
- PHASE 6: new import sources registered in /api/admin/import-sites/status
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "https://mood-tourism-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


# ---------- PHASE 2: Cinema mood ----------
class TestCinemaMood:
    def test_moods_contains_cinema(self, client):
        r = client.get(f"{API}/moods")
        assert r.status_code == 200
        moods = r.json()
        ids = [m.get("id") for m in moods]
        assert "mood-cinema" in ids, f"mood-cinema missing; got {ids}"
        cinema = next(m for m in moods if m["id"] == "mood-cinema")
        assert cinema["name_it"] == "Cinema"
        # There must be 5 moods now (was 4)
        assert len(moods) >= 5, f"Expected >= 5 moods, got {len(moods)}"

    def test_events_filter_by_mood_cinema(self, client):
        r = client.get(f"{API}/events", params={"mood_id": "mood-cinema"})
        assert r.status_code == 200
        events = r.json()
        # not strictly required to have >0 (depends on tagging), but the endpoint must accept the filter
        # if any events are tagged, they should have mood-cinema in mood_ids
        for e in events[:20]:
            assert "mood-cinema" in (e.get("mood_ids") or []), \
                f"event {e.get('id')} filtered by mood-cinema but doesn't include it"


# ---------- PHASE 4: Weather ----------
class TestWeather:
    def test_weather_shape(self, client):
        r = client.get(f"{API}/weather", params={"lat": 40.55, "lon": 8.31})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "temperature" in data
        assert "weather_code" in data
        assert "condition" in data
        assert isinstance(data["condition"], str), f"condition not string: {data['condition']!r}"
        # Should not be 'unknown' for a well-known lat/lon; but Open-Meteo could be down. We just assert it's a non-empty string
        assert data["condition"], "condition is empty"


# ---------- PHASE 4: recommended_for on POIs ----------
class TestRecommendedFor:
    def test_pois_museum_recommended_for(self, client):
        r = client.get(f"{API}/pois", params={"kind": "museum"})
        assert r.status_code == 200
        pois = r.json()
        assert pois, "no museums returned"
        empty = [p["id"] for p in pois if not p.get("recommended_for")]
        assert not empty, f"museums with empty recommended_for: {empty[:5]}"
        expected_audiences = {"adults", "children", "schools", "teachers", "families"}
        first = pois[0]
        assert set(first["recommended_for"]) & expected_audiences, \
            f"unexpected recommended_for: {first['recommended_for']}"

    def test_nearby_pois_recommended_for(self, client):
        # find an event
        r = client.get(f"{API}/events")
        assert r.status_code == 200
        events = r.json()
        if not events:
            pytest.skip("no events available")
        ev = events[0]
        r = client.get(f"{API}/events/{ev['id']}/nearby-pois")
        assert r.status_code == 200
        pois = r.json()
        if not pois:
            pytest.skip("no nearby pois")
        empty = [p["id"] for p in pois if not p.get("recommended_for")]
        assert not empty, f"nearby pois with empty recommended_for: {empty[:5]}"


# ---------- PHASE 5: Museum photos ----------
class TestMuseumPhotos:
    def test_museums_have_image(self, client):
        r = client.get(f"{API}/pois", params={"kind": "museum"})
        assert r.status_code == 200
        museums = r.json()
        assert museums, "no museums returned"
        with_img = [m for m in museums if m.get("image_url")]
        ratio = len(with_img) / len(museums)
        assert ratio >= 0.8, f"only {len(with_img)}/{len(museums)} museums have image_url ({ratio:.0%})"


# ---------- PHASE 1: Admin published events ----------
class TestAdminEventsCRUD:
    def test_admin_all_events_requires_admin(self, client):
        r = client.get(f"{API}/admin/events/all")
        assert r.status_code in (401, 403)

    def test_admin_all_events_forbidden_tourist(self, client, tourist_token):
        r = client.get(f"{API}/admin/events/all",
                       headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403

    def test_admin_all_events_ok(self, client, admin_token):
        r = client.get(f"{API}/admin/events/all",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list)
        # all must be approved
        for e in events[:50]:
            assert e.get("status") == "approved", f"non-approved event in admin/events/all: {e.get('id')} status={e.get('status')}"

    def test_admin_all_events_search(self, client, admin_token):
        r = client.get(f"{API}/admin/events/all", params={"q": "cinema"},
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        events = r.json()
        # search should still return only approved
        for e in events[:20]:
            assert e.get("status") == "approved"

    def test_admin_delete_event_forbidden_tourist(self, client, tourist_token):
        # random id
        r = client.delete(f"{API}/admin/events/nonexistent-xyz",
                          headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403

    def test_admin_delete_event_flow(self, client, admin_token):
        # Create a test event as admin (auto-approved)
        payload = {
            "title_it": "TEST_iter20_delete_me",
            "description_it": "test event to be deleted",
            "start_datetime": "2099-01-01T20:00:00",
            "end_datetime": "2099-01-01T22:00:00",
            "location_name": "TEST place",
            "latitude": 40.55, "longitude": 8.31,
            "mood_ids": ["mood-cinema"],
            "source_url": "https://example.com/test",
        }
        r = client.post(f"{API}/events", json=payload,
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code in (200, 201), r.text
        ev = r.json()
        ev_id = ev["id"]

        # Confirm it appears in admin/events/all
        r = client.get(f"{API}/admin/events/all", params={"q": "TEST_iter20_delete_me"},
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        ids = [e["id"] for e in r.json()]
        assert ev_id in ids, "created event not visible via admin/events/all"

        # PATCH still works
        r = client.patch(f"{API}/admin/events/{ev_id}",
                        json={"title_it": "TEST_iter20_patched"},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        assert r.json().get("title_it") == "TEST_iter20_patched"

        # DELETE
        r = client.delete(f"{API}/admin/events/{ev_id}",
                          headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        assert r.json().get("deleted") is True

        # verify gone
        r = client.delete(f"{API}/admin/events/{ev_id}",
                          headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 404


# ---------- PHASE 6: New import sources ----------
class TestImportSitesStatus:
    def test_import_sites_status_new_sources(self, client, admin_token):
        r = client.get(f"{API}/admin/import-sites/status",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        data = r.json()
        # Response may be dict with "sources" or a list. Handle both.
        if isinstance(data, dict) and "sources" in data:
            sources = data["sources"]
        else:
            sources = data
        names = []
        for s in sources:
            if isinstance(s, dict):
                n = s.get("name")
            else:
                n = s  # plain string
            if n:
                names.append(n)
        expected = [
            "Cityplex Moderno (Cinema)",
            "The Space Cinema Quartucciu",
            "NuoroApp Cinema",
            "Musica sulle Bocche",
            "Eventi Sardegna (Google Sheet)",
            "Eventi Sardegna (Drive)",
        ]
        missing = [e for e in expected if e not in names]
        assert not missing, f"missing new import sources: {missing}; got names: {names}"

    def test_import_sites_status_forbidden_tourist(self, client, tourist_token):
        r = client.get(f"{API}/admin/import-sites/status",
                       headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403

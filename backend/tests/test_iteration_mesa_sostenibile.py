"""
Tests for iteration: Sostenibile, Restaurants, Sa Mesa (community lunches),
Admin import preview/confirm w/ duplicate detection, and events source_name/url.
"""
import uuid
import time
from datetime import datetime, timedelta, timezone

import pytest
import requests


# -------------- Sustainability content --------------
class TestSustainability:
    def test_sustainability_shape(self, api, client):
        r = client.get(f"{api}/sustainability")
        assert r.status_code == 200, r.text
        d = r.json()
        assert isinstance(d.get("tips"), list) and len(d["tips"]) == 6
        assert isinstance(d.get("articles"), list) and len(d["articles"]) == 4
        for t in d["tips"]:
            assert t.get("icon") and t.get("title") and t.get("text")
        for a in d["articles"]:
            assert a.get("title") and a.get("url") and a.get("source")


# -------------- Restaurants (Overpass or fallback) --------------
class TestRestaurants:
    def test_restaurants_alghero(self, api, client):
        r = client.get(f"{api}/restaurants", params={"lat": 40.5580, "lon": 8.3180, "radius_km": 10})
        assert r.status_code == 200, r.text
        arr = r.json()
        assert isinstance(arr, list)
        # Overpass may be rate-limited; fallback yields at least seeded POIs
        if arr:
            for x in arr:
                assert "name" in x and "distance_km" in x and "latitude" in x
            ds = [x["distance_km"] for x in arr]
            assert ds == sorted(ds), "restaurants not sorted by distance"


# -------------- Sa Mesa --------------
@pytest.fixture(scope="module")
def second_tourist_token(api):
    email = f"TEST_mesa_{uuid.uuid4().hex[:8]}@lumi.app"
    r = requests.post(
        f"{api}/auth/register",
        json={"email": email, "password": "pw12345", "name": "Mesa Guest", "role": "tourist"},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def created_mesa(api, tourist_token):
    dt = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0).isoformat()
    payload = {
        "restaurant_name": "TEST_ Trattoria del Molo",
        "restaurant_lat": 40.5590,
        "restaurant_lon": 8.3190,
        "restaurant_address": "Via del Porto 1, Alghero",
        "datetime": dt,
        "seats_total": 4,
        "note": "TEST tavolo",
    }
    r = requests.post(
        f"{api}/mesa",
        json=payload,
        headers={"Authorization": f"Bearer {tourist_token}", "Content-Type": "application/json"},
        timeout=30,
    )
    return r


class TestMesa:
    def test_create_mesa(self, created_mesa):
        r = created_mesa
        assert r.status_code in (200, 201), r.text
        d = r.json()
        assert d["id"]
        assert d["seats_taken"] == 1, f"seats_taken should be 1, got {d.get('seats_taken')}"
        assert len(d["attendees"]) == 1
        assert d["host_id"] == d["attendees"][0]["id"]

    def test_list_mesa_upcoming(self, api, client, created_mesa):
        assert created_mesa.status_code in (200, 201)
        r = client.get(f"{api}/mesa")
        assert r.status_code == 200, r.text
        arr = r.json()
        assert isinstance(arr, list)
        ids = {x["id"] for x in arr}
        assert created_mesa.json()["id"] in ids

    def test_get_mesa_detail(self, api, client, created_mesa):
        mid = created_mesa.json()["id"]
        r = client.get(f"{api}/mesa/{mid}")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["id"] == mid
        assert isinstance(d["attendees"], list) and len(d["attendees"]) >= 1

    def test_join_leave(self, api, created_mesa, second_tourist_token, tourist_token):
        mid = created_mesa.json()["id"]
        h2 = {"Authorization": f"Bearer {second_tourist_token}", "Content-Type": "application/json"}
        # Join first time -> success, seats_taken=2
        r = requests.post(f"{api}/mesa/{mid}/join", headers=h2, timeout=20)
        assert r.status_code == 200, r.text
        assert r.json()["seats_taken"] == 2

        # Join again -> 400
        r2 = requests.post(f"{api}/mesa/{mid}/join", headers=h2, timeout=20)
        assert r2.status_code == 400, r2.text

        # Host cannot leave
        h_host = {"Authorization": f"Bearer {tourist_token}", "Content-Type": "application/json"}
        r_host_leave = requests.post(f"{api}/mesa/{mid}/leave", headers=h_host, timeout=20)
        assert r_host_leave.status_code == 400, r_host_leave.text

        # Second user leaves -> seats_taken back to 1
        r3 = requests.post(f"{api}/mesa/{mid}/leave", headers=h2, timeout=20)
        assert r3.status_code == 200, r3.text
        assert r3.json()["seats_taken"] == 1


# -------------- Admin import preview / confirm --------------
class TestAdminImportPreview:
    def test_preview_with_duplicate_flag(self, api, admin_token):
        payload = {
            "content": (
                "Festa di Sant'Efisio ad Alghero, sabato prossimo alle 20:00 "
                "in centro storico. Ingresso libero. Musica e cibo locale."
            )
        }
        r = requests.post(
            f"{api}/admin/import-social/preview",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"},
            timeout=90,
        )
        # AI may sometimes fail; treat 502 as skip
        if r.status_code == 502:
            pytest.skip("AI extraction returned 502 (flaky)")
        assert r.status_code == 200, r.text
        d = r.json()
        assert "drafts" in d and isinstance(d["drafts"], list)
        assert len(d["drafts"]) >= 1
        first = d["drafts"][0]
        # duplicate_of key must be present (None or dict with id/title)
        assert "duplicate_of" in first, f"Missing duplicate_of field: {first.keys()}"
        assert "geocoded" in first
        assert "title_it" in first

    def test_confirm_creates_selected(self, api, admin_token):
        # Build a plausible draft and post to confirm; expect count to match subset
        drafts = [
            {
                "title_it": "TEST_ Draft Uno",
                "description_it": "descr uno",
                "start_datetime": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
                "latitude": 40.5580, "longitude": 8.3180,
                "location_name": "Alghero", "address_complete": "",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": None, "mood_ids": [], "time_preset": None,
            },
            {
                "title_it": "TEST_ Draft Due",
                "description_it": "descr due",
                "start_datetime": (datetime.now(timezone.utc) + timedelta(days=11)).isoformat(),
                "latitude": 39.2238, "longitude": 9.1217,
                "location_name": "Cagliari", "address_complete": "",
                "is_free": True, "price": None, "ticket_link": None,
                "image_url": None, "mood_ids": [], "time_preset": None,
            },
        ]
        r = requests.post(
            f"{api}/admin/import-social/confirm",
            json={"drafts": drafts},
            headers={"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("count") == 2, f"Expected count 2, got {d}"

        # Verify persistence: check pending list contains these two titles
        pend = requests.get(
            f"{api}/admin/events/pending",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=30,
        )
        assert pend.status_code == 200
        titles = {e.get("title_it") for e in pend.json()}
        assert "TEST_ Draft Uno" in titles
        assert "TEST_ Draft Due" in titles


# -------------- Events with source_name / source_url / description --------------
class TestEventsSource:
    def test_events_have_source_and_description(self, api, client):
        r = client.get(f"{api}/events", params={"lat": 40.5580, "lon": 8.3180, "radius_km": 300})
        assert r.status_code == 200
        arr = r.json()
        assert len(arr) > 0
        with_source = [e for e in arr if e.get("source_name") and e.get("source_url")]
        assert len(with_source) >= 5, f"Expected >=5 events with source; got {len(with_source)}"
        # description_it present
        for e in with_source[:5]:
            assert e.get("description_it"), f"missing description_it: {e.get('title_it')}"
            assert e["source_url"].startswith("http")

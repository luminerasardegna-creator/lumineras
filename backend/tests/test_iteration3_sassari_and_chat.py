"""
Iteration 3 tests:
(A) Sassari events use source_name 'Turismo Sassari' + source_url 'https://www.turismosassari.it';
    NO event has source_url containing 'sassariturismo.it' (the wrong URL).
(B) Chat still enforces attendee-only: POST /api/mesa/{id}/messages returns 403 for non-attendee,
    200 for attendee (regression check).
"""
import time
import uuid
import pytest
import requests
from conftest import API


# --- (A) Sassari events data correction ---
class TestSassariSource:
    def test_two_sassari_events_present_with_correct_source(self, client):
        r = client.get(f"{API}/events")
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list)

        museo = [e for e in events if "Museo Sanna" in (e.get("title_it") or e.get("title") or "")]
        aperitivo = [e for e in events if "Aperitivo e cucina tipica sassarese" in (e.get("title_it") or e.get("title") or "")]

        assert museo, "Missing 'Museo Sanna...' Sassari event"
        assert aperitivo, "Missing 'Aperitivo e cucina tipica sassarese' Sassari event"

        for e in museo + aperitivo:
            assert e.get("source_name") == "Turismo Sassari", f"Bad source_name: {e.get('source_name')}"
            assert e.get("source_url") == "https://www.turismosassari.it", f"Bad source_url: {e.get('source_url')}"

    def test_no_event_references_wrong_sassariturismo_domain(self, client):
        r = client.get(f"{API}/events")
        assert r.status_code == 200
        events = r.json()
        offenders = [e for e in events if "sassariturismo.it" in (e.get("source_url") or "")]
        assert offenders == [], f"Events still using wrong domain: {[e.get('id') for e in offenders]}"


# --- (B) Chat attendee-only regression ---
class TestMesaChatAuthRegression:
    @pytest.fixture(scope="class")
    def host_token_and_mesa(self, client):
        # register a fresh host user
        email = f"TEST_it3_host_{uuid.uuid4().hex[:8]}@lumi.app"
        r = client.post(f"{API}/auth/register", json={"email": email, "password": "pass1234", "name": "IT3 Host", "role": "tourist"})
        assert r.status_code in (200, 201), r.text
        host_token = r.json()["token"]

        # create a mesa (host auto-joins)
        payload = {
            "restaurant_name": "TEST IT3 Trattoria",
            "restaurant_address": "Via Test 1, Cagliari",
            "restaurant_lat": 39.2238,
            "restaurant_lon": 9.1217,
            "datetime": "2030-01-01T20:00:00",
            "seats_total": 4,
            "note": "test",
        }
        r = client.post(f"{API}/mesa", json=payload, headers={"Authorization": f"Bearer {host_token}"})
        assert r.status_code in (200, 201), r.text
        mesa = r.json()
        return host_token, mesa["id"]

    @pytest.fixture(scope="class")
    def other_token(self, client):
        email = f"TEST_it3_other_{uuid.uuid4().hex[:8]}@lumi.app"
        r = client.post(f"{API}/auth/register", json={"email": email, "password": "pass1234", "name": "IT3 Other", "role": "tourist"})
        assert r.status_code in (200, 201), r.text
        return r.json()["token"]

    def test_non_attendee_gets_403(self, client, host_token_and_mesa, other_token):
        _, mesa_id = host_token_and_mesa
        r = client.post(
            f"{API}/mesa/{mesa_id}/messages",
            json={"text": "should be blocked"},
            headers={"Authorization": f"Bearer {other_token}"},
        )
        assert r.status_code == 403, f"Expected 403 for non-attendee, got {r.status_code} {r.text}"

    def test_attendee_can_post_and_read(self, client, host_token_and_mesa):
        host_token, mesa_id = host_token_and_mesa
        text = f"hello it3 {int(time.time())}"
        r = client.post(
            f"{API}/mesa/{mesa_id}/messages",
            json={"text": text},
            headers={"Authorization": f"Bearer {host_token}"},
        )
        assert r.status_code == 200, r.text
        msg = r.json()
        assert msg["text"] == text
        assert msg.get("id")

        # GET returns the posted message
        r = client.get(f"{API}/mesa/{mesa_id}/messages", headers={"Authorization": f"Bearer {host_token}"})
        assert r.status_code == 200
        msgs = r.json()
        assert any(m.get("text") == text for m in msgs)

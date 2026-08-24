"""
Iteration 24 tests: Saved itineraries (POST/GET/DELETE /api/itineraries)
- Auth required (401 without token)
- Validation (empty steps -> 400, days out of [1..3] -> 422)
- User isolation (turista's itinerary must not appear in admin's list)
- Ownership on DELETE (owner 200; non-owner / fake id -> 404)
- Cleanup of TEST_ itineraries at the end
"""
import os
import uuid
import time
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "https://mood-tourism-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


def _hdr(tok):
    return {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}


def _sample_payload(days=2, tag="TEST_iter24"):
    return {
        "summary": f"{tag} summary {uuid.uuid4().hex[:6]}",
        "days": days,
        "city": "Cagliari",
        "steps": [
            {"day": 1, "time": "Mattina", "title": f"{tag} colazione", "description": "caffè al porto", "event": None},
            {"day": 1, "time": "Sera", "title": f"{tag} cena", "description": "pesce", "event": None},
            {"day": 2, "time": "Mattina", "title": f"{tag} spiaggia", "description": "Poetto", "event": None},
        ],
    }


class TestItinerariesAuth:
    """POST/GET/DELETE require JWT"""

    def test_post_without_token_401(self):
        r = requests.post(f"{API}/itineraries", json=_sample_payload())
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_get_my_without_token_401(self):
        r = requests.get(f"{API}/itineraries/my")
        assert r.status_code in (401, 403)

    def test_delete_without_token_401(self):
        r = requests.delete(f"{API}/itineraries/{uuid.uuid4()}")
        assert r.status_code in (401, 403)


class TestItinerariesValidation:
    """Body validation: empty steps -> 400; days out of range -> 422"""

    def test_empty_steps_400(self, tourist_token):
        payload = _sample_payload()
        payload["steps"] = []
        r = requests.post(f"{API}/itineraries", json=payload, headers=_hdr(tourist_token))
        assert r.status_code == 400, f"got {r.status_code} {r.text}"

    def test_days_zero_422(self, tourist_token):
        payload = _sample_payload(days=0)
        r = requests.post(f"{API}/itineraries", json=payload, headers=_hdr(tourist_token))
        assert r.status_code == 422

    def test_days_five_422(self, tourist_token):
        payload = _sample_payload(days=5)
        r = requests.post(f"{API}/itineraries", json=payload, headers=_hdr(tourist_token))
        assert r.status_code == 422


class TestItinerariesCRUD:
    """Create -> GET my (list) -> DELETE -> GET (gone). Verify persistence and ordering."""

    created_ids = []  # class-level for cleanup

    def test_create_and_persist(self, tourist_token):
        payload = _sample_payload(days=2)
        r = requests.post(f"{API}/itineraries", json=payload, headers=_hdr(tourist_token))
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        doc = r.json()
        assert "id" in doc and isinstance(doc["id"], str)
        assert "user_id" in doc and isinstance(doc["user_id"], str)
        assert "created_at" in doc
        assert doc["days"] == 2
        assert doc["city"] == "Cagliari"
        assert doc["summary"].startswith("TEST_iter24")
        assert len(doc["steps"]) == 3
        assert "_id" not in doc, "MongoDB _id must not leak"
        TestItinerariesCRUD.created_ids.append(doc["id"])

        # GET my must contain the just-created itinerary
        g = requests.get(f"{API}/itineraries/my", headers=_hdr(tourist_token))
        assert g.status_code == 200
        my = g.json()
        assert isinstance(my, list)
        assert any(x["id"] == doc["id"] for x in my), "created itinerary not returned by /my"

    def test_ordering_newest_first(self, tourist_token):
        # create two more to check ordering
        ids = []
        for _ in range(2):
            time.sleep(0.05)
            r = requests.post(f"{API}/itineraries", json=_sample_payload(days=1), headers=_hdr(tourist_token))
            assert r.status_code == 200
            ids.append(r.json()["id"])
            TestItinerariesCRUD.created_ids.append(r.json()["id"])

        g = requests.get(f"{API}/itineraries/my", headers=_hdr(tourist_token))
        assert g.status_code == 200
        my = g.json()
        # Find positions of our two ids - the newer one (ids[1]) must appear before ids[0]
        pos = {x["id"]: i for i, x in enumerate(my)}
        assert pos.get(ids[1], 99) < pos.get(ids[0], 100), f"expected newest first, got positions {pos.get(ids[1])} < {pos.get(ids[0])}"

    def test_user_isolation(self, tourist_token, admin_token):
        # admin's list must NOT contain turista's TEST_ itineraries
        g = requests.get(f"{API}/itineraries/my", headers=_hdr(admin_token))
        assert g.status_code == 200
        admin_list = g.json()
        for x in admin_list:
            assert x["id"] not in TestItinerariesCRUD.created_ids, "turista's itinerary leaked to admin's list"

    def test_delete_non_owner_404(self, tourist_token, admin_token):
        # create as turista, try to delete as admin
        r = requests.post(f"{API}/itineraries", json=_sample_payload(days=1), headers=_hdr(tourist_token))
        assert r.status_code == 200
        iid = r.json()["id"]
        TestItinerariesCRUD.created_ids.append(iid)

        d = requests.delete(f"{API}/itineraries/{iid}", headers=_hdr(admin_token))
        assert d.status_code == 404, f"non-owner delete should 404, got {d.status_code}"

        # confirm still present for owner
        g = requests.get(f"{API}/itineraries/my", headers=_hdr(tourist_token))
        assert any(x["id"] == iid for x in g.json())

    def test_delete_fake_id_404(self, tourist_token):
        d = requests.delete(f"{API}/itineraries/{uuid.uuid4()}", headers=_hdr(tourist_token))
        assert d.status_code == 404

    def test_delete_owner_success(self, tourist_token):
        # create + delete + verify gone
        r = requests.post(f"{API}/itineraries", json=_sample_payload(days=3), headers=_hdr(tourist_token))
        assert r.status_code == 200
        iid = r.json()["id"]
        d = requests.delete(f"{API}/itineraries/{iid}", headers=_hdr(tourist_token))
        assert d.status_code == 200
        assert d.json().get("ok") is True

        g = requests.get(f"{API}/itineraries/my", headers=_hdr(tourist_token))
        assert not any(x["id"] == iid for x in g.json()), "deleted itinerary still in /my"


@pytest.fixture(scope="module", autouse=True)
def _cleanup_after_module(tourist_token):
    yield
    # Delete all TEST_ itineraries at the end
    try:
        r = requests.get(f"{API}/itineraries/my", headers=_hdr(tourist_token))
        if r.status_code == 200:
            for x in r.json():
                if isinstance(x.get("summary"), str) and x["summary"].startswith("TEST_iter24"):
                    requests.delete(f"{API}/itineraries/{x['id']}", headers=_hdr(tourist_token))
    except Exception as e:
        print(f"cleanup error: {e}")

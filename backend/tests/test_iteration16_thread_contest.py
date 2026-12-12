"""Iteration 16: Event discussion thread + Photo contest.
Tests:
  - GET/POST /api/events/{event_id}/messages (public GET, auth POST, 404 non-existent)
  - GET /api/contest (public), PUT /api/contest (admin-only)
  - Cleanup: reset contest to default, delete test thread messages
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"
TEST_TEXT = "A che ora inizia?"


# ---------- Fixtures ----------
@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def tourist_token(s):
    r = s.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"tourist login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def admin_token(s):
    r = s.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def event_id(s):
    r = s.get(f"{API}/events", params={"limit": 1}, timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) > 0, "no events available"
    return data[0]["id"]


# ---------- Event thread ----------
class TestEventThread:
    def test_get_messages_public_200(self, s, event_id):
        r = s.get(f"{API}/events/{event_id}/messages", timeout=15)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_post_message_without_auth_401(self, s, event_id):
        r = s.post(f"{API}/events/{event_id}/messages", json={"text": TEST_TEXT}, timeout=15)
        assert r.status_code in (401, 403), f"expected 401/403 got {r.status_code}"

    def test_post_message_with_auth(self, s, event_id, tourist_token):
        r = s.post(
            f"{API}/events/{event_id}/messages",
            headers={"Authorization": f"Bearer {tourist_token}"},
            json={"text": TEST_TEXT},
            timeout=15,
        )
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        data = r.json()
        assert data.get("text") == TEST_TEXT
        assert data.get("user_name")
        assert data.get("id")
        # verify GET returns it
        r2 = s.get(f"{API}/events/{event_id}/messages", timeout=15)
        assert r2.status_code == 200
        texts = [m.get("text") for m in r2.json()]
        assert TEST_TEXT in texts

    def test_post_nonexistent_event_404(self, s, tourist_token):
        r = s.post(
            f"{API}/events/nonexistent-id-xxx/messages",
            headers={"Authorization": f"Bearer {tourist_token}"},
            json={"text": "x"},
            timeout=15,
        )
        assert r.status_code == 404


# ---------- Contest ----------
class TestContest:
    def test_get_contest_public_200(self, s):
        r = s.get(f"{API}/contest", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ["instagram_handle", "prize", "active", "winner_name", "winner_photo", "winner_week"]:
            assert k in data, f"missing key {k}"

    def test_put_contest_non_admin_403(self, s, tourist_token):
        r = s.put(
            f"{API}/contest",
            headers={"Authorization": f"Bearer {tourist_token}"},
            json={"prize": "hack"},
            timeout=15,
        )
        assert r.status_code == 403

    def test_put_contest_admin_updates(self, s, admin_token):
        payload = {"instagram_handle": "@lumi.test", "prize": "Cena per due", "winner_name": "Anna"}
        r = s.put(f"{API}/contest", headers={"Authorization": f"Bearer {admin_token}"}, json=payload, timeout=15)
        assert r.status_code == 200
        # confirm via GET
        r2 = s.get(f"{API}/contest", timeout=15)
        assert r2.status_code == 200
        d = r2.json()
        assert d["instagram_handle"] == "@lumi.test"
        assert d["prize"] == "Cena per due"
        assert d["winner_name"] == "Anna"


# ---------- Cleanup ----------
def test_zzz_cleanup_contest(admin_token):
    """Reset contest back to defaults."""
    s = requests.Session()
    r = s.put(
        f"{API}/contest",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"instagram_handle": "@lumi", "prize": "", "winner_name": "", "winner_photo": "", "winner_week": ""},
        timeout=15,
    )
    assert r.status_code == 200
    d = r.json()
    assert d["instagram_handle"] == "@lumi"
    assert d["prize"] == ""


def test_zzz_cleanup_thread_messages(tourist_token, event_id):
    """Attempt to remove test messages via db (no delete endpoint; leave note if unable)."""
    # No DELETE endpoint exposed; direct DB cleanup:
    try:
        import asyncio
        from motor.motor_asyncio import AsyncIOMotorClient
        mongo = os.environ.get("MONGO_URL")
        dbname = os.environ.get("DB_NAME", "test_database")
        if mongo:
            async def _clean():
                cli = AsyncIOMotorClient(mongo)
                res = await cli[dbname].event_messages.delete_many({"text": TEST_TEXT})
                cli.close()
                return res.deleted_count
            deleted = asyncio.get_event_loop().run_until_complete(_clean()) if not asyncio.get_event_loop().is_running() else 0
            print(f"cleanup deleted {deleted} test thread messages")
    except Exception as e:
        print(f"cleanup skipped: {e}")

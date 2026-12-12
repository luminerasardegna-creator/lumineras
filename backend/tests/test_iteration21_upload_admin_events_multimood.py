"""
Iteration 21: object-storage upload + admin published events + multi-mood filter.
Focus:
- /api/admin/upload-image (multipart) + /api/files/{path} public GET
- /api/admin/events/all (?q=, ?imported=1) + PATCH + DELETE
- /api/events?mood_id=A,B  (comma = OR)
"""
import io
import os
import struct
import zlib
import requests
import pytest


BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


def _tiny_png() -> bytes:
    """Return a valid 1x1 red PNG (~ few bytes)."""
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)  # 1x1, 8-bit, RGB
    raw = b"\x00\xff\x00\x00"  # filter byte + R,G,B
    idat = zlib.compress(raw)
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


# ---- fixtures ----

@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=30)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def tourist_token():
    r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=30)
    if r.status_code != 200:
        r = requests.post(f"{API}/auth/register", json={
            "email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""),
            "name": "Turista", "role": "tourist",
        }, timeout=30)
    assert r.status_code in (200, 201), f"tourist login/register failed: {r.status_code} {r.text}"
    return r.json()["token"]


def _h(tok): return {"Authorization": f"Bearer {tok}"}


# ------------------- upload-image -------------------

class TestUploadImage:
    def test_upload_requires_auth(self):
        r = requests.post(f"{API}/admin/upload-image", files={"file": ("x.png", b"12345", "image/png")}, timeout=30)
        assert r.status_code in (401, 403), r.text

    def test_tourist_cannot_upload(self, tourist_token):
        r = requests.post(
            f"{API}/admin/upload-image",
            files={"file": ("x.png", _tiny_png(), "image/png")},
            headers=_h(tourist_token), timeout=30,
        )
        assert r.status_code in (401, 403), r.text

    def test_admin_upload_and_public_read(self, admin_token):
        png = _tiny_png()
        r = requests.post(
            f"{API}/admin/upload-image",
            files={"file": ("hello.png", png, "image/png")},
            headers=_h(admin_token), timeout=60,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "url" in data and data["url"].startswith("/api/files/"), data
        # public GET, no auth
        full = f"{BASE_URL}{data['url']}"
        gr = requests.get(full, timeout=30)
        assert gr.status_code == 200, gr.text
        ct = gr.headers.get("Content-Type", "")
        assert ct.startswith("image/"), f"unexpected content-type: {ct}"
        assert len(gr.content) >= len(png) - 8, "returned image seems truncated"


# ------------------- admin/events/all -------------------

class TestAdminEventsAll:
    def test_unauth_gets_401_or_403(self):
        r = requests.get(f"{API}/admin/events/all", timeout=30)
        assert r.status_code in (401, 403), r.status_code

    def test_tourist_gets_403(self, tourist_token):
        r = requests.get(f"{API}/admin/events/all", headers=_h(tourist_token), timeout=30)
        assert r.status_code in (401, 403), r.status_code

    def test_admin_returns_approved(self, admin_token):
        r = requests.get(f"{API}/admin/events/all", headers=_h(admin_token), timeout=60)
        assert r.status_code == 200, r.text
        rows = r.json()
        assert isinstance(rows, list) and len(rows) > 0
        for e in rows[:50]:
            assert e.get("status") == "approved", e.get("status")
            assert "_id" not in e

    def test_search_q_filters(self, admin_token):
        r = requests.get(f"{API}/admin/events/all", params={"q": "festival"}, headers=_h(admin_token), timeout=60)
        assert r.status_code == 200
        rows = r.json()
        # returns only approved AND title/location matches (case-insensitive)
        for e in rows[:30]:
            hay = f"{e.get('title_it','')} {e.get('location_name','')}".lower()
            assert "festival" in hay, f"row does not match filter: {e.get('title_it')} / {e.get('location_name')}"

    def test_imported_only(self, admin_token):
        # Note: response_model=EventOut strips the "source" field, so we can only
        # verify that (a) imported list is non-empty, (b) it is a strict subset of
        # the full approved list (i.e. filter is actually being applied).
        r_all = requests.get(f"{API}/admin/events/all", headers=_h(admin_token), timeout=60)
        r_imp = requests.get(f"{API}/admin/events/all", params={"imported": "1"}, headers=_h(admin_token), timeout=60)
        assert r_all.status_code == 200 and r_imp.status_code == 200
        all_ids = {e["id"] for e in r_all.json()}
        imp_rows = r_imp.json()
        assert len(imp_rows) > 0, "no imported events found"
        imp_ids = {e["id"] for e in imp_rows}
        assert imp_ids.issubset(all_ids), "imported not a subset of all approved"
        assert len(imp_ids) <= len(all_ids), "imported filter did not narrow results"
        # Reasonable sanity: at least one difference OR all events are imported
        # (LUMI's DB has a mix of admin-created + imported, so we expect narrowing)
        assert len(imp_ids) < len(all_ids) or len(all_ids) < 5, (
            f"imported=1 returned all rows ({len(imp_ids)}/{len(all_ids)}) — filter may not be applied"
        )


# ------------------- admin PATCH + DELETE -------------------

class TestAdminEventPatchDelete:
    @pytest.fixture(scope="class")
    def created_event_id(self, admin_token):
        # Admin creates → auto-approved
        payload = {
            "title_it": "TEST_iter21_delete_me",
            "description_it": "temporary event for testing iter21",
            "start_datetime": "2030-01-01T20:00:00",
            "end_datetime": "2030-01-01T22:00:00",
            "location_name": "TestLoc",
            "latitude": 40.7, "longitude": 8.5,
            "mood_ids": ["mood-cinema"],
        }
        r = requests.post(f"{API}/events", json=payload, headers=_h(admin_token), timeout=30)
        assert r.status_code in (200, 201), r.text
        eid = r.json()["id"]
        yield eid
        # best-effort cleanup
        requests.delete(f"{API}/admin/events/{eid}", headers=_h(admin_token), timeout=30)

    def test_patch_image_url(self, admin_token, created_event_id):
        new_url = "/api/files/lumi/uploads/testpatch.png"
        r = requests.patch(
            f"{API}/admin/events/{created_event_id}",
            json={"image_url": new_url}, headers=_h(admin_token), timeout=30,
        )
        assert r.status_code == 200, r.text
        assert r.json().get("image_url") == new_url

        # verify via GET admin/events/all + explicit item search
        gr = requests.get(f"{API}/admin/events/all", params={"q": "TEST_iter21"}, headers=_h(admin_token), timeout=30)
        assert gr.status_code == 200
        rows = gr.json()
        match = [x for x in rows if x["id"] == created_event_id]
        assert match and match[0].get("image_url") == new_url

    def test_patch_requires_admin(self, tourist_token, created_event_id):
        r = requests.patch(
            f"{API}/admin/events/{created_event_id}",
            json={"image_url": "/api/files/x"}, headers=_h(tourist_token), timeout=30,
        )
        assert r.status_code in (401, 403)

    def test_delete_requires_admin(self, tourist_token, created_event_id):
        r = requests.delete(f"{API}/admin/events/{created_event_id}", headers=_h(tourist_token), timeout=30)
        assert r.status_code in (401, 403)

    def test_delete_removes(self, admin_token, created_event_id):
        r = requests.delete(f"{API}/admin/events/{created_event_id}", headers=_h(admin_token), timeout=30)
        assert r.status_code == 200, r.text
        assert r.json().get("deleted") is True
        # second delete → 404
        r2 = requests.delete(f"{API}/admin/events/{created_event_id}", headers=_h(admin_token), timeout=30)
        assert r2.status_code == 404


# ------------------- multi-mood filter -------------------

class TestMultiMoodFilter:
    def test_comma_or(self):
        r = requests.get(f"{API}/events", params={"mood_id": "mood-cinema,mood-enogastronomia", "when": "all"}, timeout=60)
        assert r.status_code == 200
        rows = r.json()
        assert isinstance(rows, list) and len(rows) > 0, "no events returned for multi-mood filter"
        allowed = {"mood-cinema", "mood-enogastronomia"}
        for e in rows[:200]:
            ids = set(e.get("mood_ids") or [])
            assert ids & allowed, f"event has no requested mood: {e.get('title_it')} moods={ids}"

    def test_single_still_works(self):
        r_multi = requests.get(f"{API}/events", params={"mood_id": "mood-cinema,mood-enogastronomia", "when": "all"}, timeout=60)
        r_a = requests.get(f"{API}/events", params={"mood_id": "mood-cinema", "when": "all"}, timeout=60)
        r_b = requests.get(f"{API}/events", params={"mood_id": "mood-enogastronomia", "when": "all"}, timeout=60)
        assert r_multi.status_code == r_a.status_code == r_b.status_code == 200
        # OR should be >= max(single), roughly union — allow equality if one set dominates
        assert len(r_multi.json()) >= max(len(r_a.json()), len(r_b.json())), (
            f"multi={len(r_multi.json())} a={len(r_a.json())} b={len(r_b.json())}"
        )

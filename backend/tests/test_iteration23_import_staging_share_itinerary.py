"""Iteration 23 backend tests:
- Approve-all pending imported events
- Import sources CRUD (admin custom sites)
- Social preview: Instagram/Facebook links → 422 with Italian hint
- Poster import (Gemini vision) preview
- Rich share pages HTML for events + mesa
- Multi-day AI itinerary (days 1..3, clamps/validation)
- Code review: imported events default to 'pending'
"""
import os
import io
import re
import uuid
import base64
import requests
import pytest
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


# ---- fixtures -----------------------------------------------------------
@pytest.fixture(scope="module")
def admin_headers():
    r = requests.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def tourist_headers():
    r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    if r.status_code != 200:
        requests.post(f"{API}/auth/register", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"}, timeout=15)
        r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


# ---- 1. approve-all ----------------------------------------------------
class TestApproveAll:
    def test_requires_auth(self):
        r = requests.post(f"{API}/admin/events/approve-all", timeout=10)
        assert r.status_code in (401, 403), r.text

    def test_requires_admin(self, tourist_headers):
        r = requests.post(f"{API}/admin/events/approve-all", headers=tourist_headers, timeout=10)
        assert r.status_code == 403, r.text

    def test_seed_pending_and_approve_all(self, admin_headers):
        # Seed one pending 'site_import' event directly via admin CRUD is not exposed; use the
        # public POST /events as admin, but that auto-approves. Instead, we approve whatever is
        # currently pending from imports and assert the shape.
        # First: peek at current pending imported count.
        pend = requests.get(f"{API}/admin/events/pending", headers=admin_headers, timeout=15)
        assert pend.status_code == 200
        r = requests.post(f"{API}/admin/events/approve-all", headers=admin_headers, timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "approved" in data
        assert isinstance(data["approved"], int)
        # After approve-all, pending imported events should be 0
        pend2 = requests.get(f"{API}/admin/events/pending", headers=admin_headers, timeout=15)
        remaining_imports = [
            e for e in pend2.json()
            if e.get("source") in ("site_import", "google_import", "social_import", "poster_import")
        ]
        assert remaining_imports == [], f"Still pending imports after approve-all: {remaining_imports}"


# ---- 2. import-sources CRUD --------------------------------------------
class TestImportSources:
    created_id = None

    def test_list_shape(self, admin_headers):
        r = requests.get(f"{API}/admin/import-sources", headers=admin_headers, timeout=10)
        assert r.status_code == 200, r.text
        j = r.json()
        assert "builtin" in j and "custom" in j
        assert isinstance(j["builtin"], list)
        assert isinstance(j["custom"], list)
        assert len(j["builtin"]) >= 30, f"expected ~34 builtin sources, got {len(j['builtin'])}"

    def test_add_bad_url(self, admin_headers):
        r = requests.post(
            f"{API}/admin/import-sources",
            headers=admin_headers,
            json={"name": "TEST_ badurl", "url": "ftp://not-http-url.example.org"},
            timeout=10,
        )
        assert r.status_code == 400, r.text

    def test_add_success(self, admin_headers):
        name = f"TEST_iter23_{uuid.uuid4().hex[:6]}"
        url = f"https://example.org/eventi-{uuid.uuid4().hex[:6]}"
        r = requests.post(f"{API}/admin/import-sources", headers=admin_headers,
                          json={"name": name, "url": url}, timeout=10)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["name"] == name
        assert d["url"] == url
        assert "id" in d
        TestImportSources.created_id = d["id"]
        TestImportSources.created_name = name

    def test_duplicate_rejected(self, admin_headers):
        assert TestImportSources.created_id
        # try adding same url again
        r = requests.post(f"{API}/admin/import-sources", headers=admin_headers,
                          json={"name": "TEST_dup", "url": f"https://example.org/eventi-does-not-matter"},
                          timeout=10)
        # different url, unlikely dup; check dedup on the just-created one
        r2 = requests.post(f"{API}/admin/import-sources", headers=admin_headers,
                           json={"name": "TEST_dup", "url": next(x["url"] for x in requests.get(f"{API}/admin/import-sources", headers=admin_headers, timeout=10).json()["custom"] if x["id"] == TestImportSources.created_id)},
                           timeout=10)
        assert r2.status_code == 409, r2.text

    def test_appears_in_status_sources(self, admin_headers):
        assert TestImportSources.created_id
        r = requests.get(f"{API}/admin/import-sites/status", headers=admin_headers, timeout=10)
        assert r.status_code == 200, r.text
        names = r.json().get("sources") or []
        # 'sources' may be list of strings or dicts; normalize
        flat = [s if isinstance(s, str) else (s.get("name") or "") for s in names]
        assert TestImportSources.created_name in flat, f"Created source not in status.sources: {flat}"

    def test_delete(self, admin_headers):
        assert TestImportSources.created_id
        r = requests.delete(f"{API}/admin/import-sources/{TestImportSources.created_id}",
                            headers=admin_headers, timeout=10)
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True}
        # verify gone
        lst = requests.get(f"{API}/admin/import-sources", headers=admin_headers, timeout=10).json()["custom"]
        assert not any(s["id"] == TestImportSources.created_id for s in lst)


# ---- 3. Social preview: instagram/facebook → 422 ----------------------
class TestSocialPreview422:
    def test_instagram_rejected(self, admin_headers):
        r = requests.post(f"{API}/admin/import-social/preview", headers=admin_headers,
                          json={"content": "https://www.instagram.com/p/abc/"}, timeout=15)
        assert r.status_code == 422, r.text
        assert "Carica locandina" in r.text or "locandina" in r.text.lower()

    def test_facebook_rejected(self, admin_headers):
        r = requests.post(f"{API}/admin/import-social/preview", headers=admin_headers,
                          json={"content": "https://www.facebook.com/events/12345"}, timeout=15)
        assert r.status_code == 422, r.text
        assert "locandina" in r.text.lower()


# ---- 4. Poster import (AI) --------------------------------------------
def _make_poster_jpeg() -> bytes:
    """Generate a JPEG poster with readable Italian event text (features + edges)."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (900, 1200), color=(24, 60, 120))
    d = ImageDraw.Draw(img)
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 62)
        font_mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except Exception:
        font_big = font_mid = font_small = ImageFont.load_default()
    # visible geometry: decorative bar (edges)
    d.rectangle([40, 40, 860, 1160], outline=(255, 200, 40), width=8)
    d.rectangle([80, 900, 820, 950], fill=(255, 200, 40))
    # text
    d.text((90, 120), "FESTA DEL MARE", fill=(255, 255, 255), font=font_big)
    d.text((90, 220), "Alghero - Sardegna", fill=(255, 220, 180), font=font_mid)
    future = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%d/%m/%Y")
    d.text((90, 340), f"Sabato {future}", fill=(255, 255, 255), font=font_mid)
    d.text((90, 420), "Ore 21:00", fill=(255, 255, 255), font=font_mid)
    d.text((90, 540), "Ingresso libero", fill=(255, 200, 40), font=font_mid)
    d.text((90, 700), "Musica dal vivo, cibo tipico,", fill=(230, 230, 230), font=font_small)
    d.text((90, 750), "spettacolo pirotecnico.", fill=(230, 230, 230), font=font_small)
    d.text((90, 970), "Piazza Porta Terra", fill=(24, 60, 120), font=font_mid)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


class TestPosterImport:
    def test_requires_admin(self):
        r = requests.post(f"{API}/admin/import-poster", files={"file": ("p.jpg", b"xx", "image/jpeg")}, timeout=15)
        assert r.status_code in (401, 403)

    def test_poster_extracts_drafts(self, admin_headers):
        payload = _make_poster_jpeg()
        assert payload[:2] == b"\xff\xd8", "not JPEG"
        # Auth header without Content-Type (multipart)
        hdrs = {k: v for k, v in admin_headers.items() if k != "Content-Type"}
        r = requests.post(f"{API}/admin/import-poster", headers=hdrs,
                          files={"file": ("poster.jpg", payload, "image/jpeg")}, timeout=60)
        assert r.status_code == 200, r.text
        j = r.json()
        assert "drafts" in j and "poster_url" in j
        assert isinstance(j["poster_url"], str) and j["poster_url"].startswith("/api/files/")
        assert isinstance(j["drafts"], list) and len(j["drafts"]) >= 1
        d = j["drafts"][0]
        # poster becomes the event photo
        assert d.get("image_url") == j["poster_url"], f"draft image_url != poster_url: {d.get('image_url')}"
        # geocoded lat/lon should be present when city readable
        assert d.get("latitude") is not None and d.get("longitude") is not None, f"draft not geocoded: {d}"


# ---- 5. Share pages ----------------------------------------------------
class TestSharePages:
    def test_event_share_404(self):
        r = requests.get(f"{API}/share/event/does-not-exist-{uuid.uuid4()}", timeout=10)
        assert r.status_code == 404

    def test_event_share_ok(self):
        # get a real approved event id
        evs = requests.get(f"{API}/events?status_filter=approved", timeout=10).json()
        assert isinstance(evs, list) and len(evs) > 0
        eid = evs[0]["id"]
        r = requests.get(f"{API}/share/event/{eid}", timeout=10)
        assert r.status_code == 200, r.text
        html = r.text
        assert "og:title" in html
        assert "og:description" in html
        assert "og:image" in html or "og:type" in html  # og:image only present if event has image
        # meta refresh
        assert re.search(r'meta[^>]+http-equiv=["\']refresh["\']', html), "missing meta refresh"
        assert f"/event/{eid}" in html
        # verify og:image (if present) is absolute
        m = re.search(r'og:image["\']\s+content=["\']([^"\']+)["\']', html)
        if m:
            assert m.group(1).startswith("http"), f"og:image not absolute: {m.group(1)}"

    def test_mesa_share_if_exists(self, tourist_headers):
        r = requests.get(f"{API}/mesa", timeout=10)
        if r.status_code == 200 and isinstance(r.json(), list) and len(r.json()) > 0:
            mid = r.json()[0]["id"]
            rr = requests.get(f"{API}/share/mesa/{mid}", timeout=10)
            assert rr.status_code == 200
            assert "og:title" in rr.text
            assert f"/mesa/{mid}" in rr.text
        else:
            pytest.skip("no mesa available to share")


# ---- 6. Multi-day itinerary -------------------------------------------
class TestItinerary:
    def test_days_2(self):
        r = requests.post(f"{API}/ai/itinerary",
                          json={"lang": "it", "days": 2, "lat": 40.55, "lon": 8.31},
                          timeout=60)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j.get("days") == 2
        steps = j.get("itinerary") or []
        assert len(steps) >= 1
        days_seen = [s.get("day") for s in steps]
        assert all(isinstance(x, int) and 1 <= x <= 2 for x in days_seen), f"bad days: {days_seen}"
        # sorted ascending
        assert days_seen == sorted(days_seen)

    def test_days_1(self):
        r = requests.post(f"{API}/ai/itinerary",
                          json={"lang": "it", "days": 1, "lat": 40.55, "lon": 8.31},
                          timeout=60)
        assert r.status_code == 200
        assert r.json().get("days") == 1

    def test_days_out_of_range_rejected(self):
        r_hi = requests.post(f"{API}/ai/itinerary",
                             json={"lang": "it", "days": 5, "lat": 40.55, "lon": 8.31},
                             timeout=15)
        r_lo = requests.post(f"{API}/ai/itinerary",
                             json={"lang": "it", "days": 0, "lat": 40.55, "lon": 8.31},
                             timeout=15)
        # Pydantic Field(ge=1, le=3) → 422
        assert r_hi.status_code == 422, r_hi.text
        assert r_lo.status_code == 422, r_lo.text


# ---- 7. Code review: imported events default to 'pending' -------------
class TestImportedEventsArePending:
    def test_code_paths_set_pending(self):
        """Static code inspection: _import_one/_ai_store_from_text/_import_ical_text set status='pending'."""
        with open("/app/backend/server.py", "r") as f:
            src = f.read()
        # find the 3 known site_import save blocks and ensure status is pending
        import re as _re
        for marker in (
            'site_import',  # multiple occurrences at 2764, 2864, 2999
            'social_import',
        ):
            # verify every insert with this source is 'pending'
            for m in _re.finditer(rf'"status":\s*"([^"]+)"[^}}]*"source":\s*"{marker}"', src):
                assert m.group(1) == "pending", f"{marker} block has non-pending status: {m.group(0)[:120]}"

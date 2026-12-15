"""
Iteration 5 backend tests:
- Multilingual sustainability, leaderboard, moods, events
- Site importer RBAC and status
- Google auth /api/auth/google invalid token
- Email/password login still works
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


@pytest.fixture(scope="module")
def admin_token(s):
    r = s.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=15)
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def tourist_token(s):
    r = s.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")}, timeout=15)
    if r.status_code != 200:
        r = s.post(f"{API}/auth/register", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"}, timeout=15)
    assert r.status_code in (200, 201), f"Tourist login/register failed: {r.status_code} {r.text}"
    return r.json()["token"]


# ---------------- Multilingual: sustainability ----------------

class TestSustainabilityMultilang:
    def test_sustainability_fr(self, s):
        r = s.get(f"{API}/sustainability", params={"lang": "fr"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "tips" in data and "articles" in data
        assert len(data["tips"]) >= 4
        assert len(data["articles"]) >= 3
        # verify FR content — known FR phrases from server hardcoded data
        titles_fr = [t["title"] for t in data["tips"]]
        assert any("Respectez" in t or "Emportez" in t or "Suivez" in t for t in titles_fr), f"No FR tip titles found: {titles_fr}"
        for tip in data["tips"]:
            assert tip["title"], "empty tip.title"
            assert tip["text"], "empty tip.text"
        arts = data["articles"]
        cat_fr = [a["category"] for a in arts]
        assert any(c in ("Principes", "Certifications", "Nature", "Comportements") for c in cat_fr), f"cats not FR: {cat_fr}"
        for a in arts:
            assert a["title"]
            assert a["summary"]

    def test_sustainability_es(self, s):
        r = s.get(f"{API}/sustainability", params={"lang": "es"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        titles_es = [t["title"] for t in data["tips"]]
        assert any("Respeta" in t or "Llévate" in t or "Sigue los senderos" in t for t in titles_es), f"No ES tip titles: {titles_es}"
        arts = data["articles"]
        cat_es = [a["category"] for a in arts]
        assert any(c in ("Principios", "Certificaciones", "Naturaleza", "Comportamientos") for c in cat_es), f"cats not ES: {cat_es}"
        for tip in data["tips"]:
            assert tip["title"] and tip["text"]
        for a in arts:
            assert a["title"] and a["summary"] and a["category"]


# ---------------- Multilingual: leaderboard level ----------------

class TestLeaderboardMultilang:
    def test_leaderboard_fr_level(self, s, tourist_token):
        r = s.get(f"{API}/leaderboard", params={"lang": "fr"}, headers={"Authorization": f"Bearer {tourist_token}"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "month" in data and "leaderboard" in data
        # leaderboard can be empty if no user has points; but usually iteration_4 seeded users
        if data["leaderboard"]:
            fr_levels = {"Explorateur", "Voyageur Vert", "Gardien du Territoire", "Ambassadeur Durable"}
            for row in data["leaderboard"]:
                assert row.get("level") in fr_levels, f"Level not FR-localised: {row.get('level')}"


# ---------------- Multilingual: moods ----------------

class TestMoodsMultilang:
    def test_moods_have_fr_es(self, s):
        r = s.get(f"{API}/moods", timeout=15)
        assert r.status_code == 200
        moods = r.json()
        assert len(moods) >= 4, f"Expected >=4 moods, got {len(moods)}"
        for m in moods:
            assert m.get("name_fr"), f"mood missing name_fr: {m}"
            assert m.get("name_es"), f"mood missing name_es: {m}"


# ---------------- Multilingual: events ----------------

class TestEventsMultilang:
    def test_events_have_fr_es(self, s):
        r = s.get(f"{API}/events", params={"status_filter": "approved"}, timeout=20)
        assert r.status_code == 200
        events = r.json()
        assert len(events) > 0, "no approved events"
        translated = [e for e in events if (e.get("title_fr") or "").strip() and (e.get("title_es") or "").strip()
                      and (e.get("description_fr") or "").strip() and (e.get("description_es") or "").strip()]
        ratio = len(translated) / len(events)
        print(f"[events multilang] total={len(events)} translated_fr_es={len(translated)} ratio={ratio:.2f}")
        # Allow partial (translations run in background) but most should be done
        assert ratio >= 0.5, f"Only {ratio:.1%} events translated for FR+ES (< 50%)"


# ---------------- Site importer ----------------

class TestImporter:
    def test_status_admin(self, s, admin_token):
        r = s.get(f"{API}/admin/import-sites/status", headers={"Authorization": f"Bearer {admin_token}"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "sources" in data and isinstance(data["sources"], list)
        assert len(data["sources"]) == 4, f"expected 4 sources, got {data['sources']}"
        assert "last_result" in data
        assert "interval_hours" in data

    def test_status_tourist_forbidden(self, s, tourist_token):
        r = s.get(f"{API}/admin/import-sites/status", headers={"Authorization": f"Bearer {tourist_token}"}, timeout=15)
        assert r.status_code == 403

    def test_run_tourist_forbidden(self, s, tourist_token):
        r = s.post(f"{API}/admin/import-sites/run", headers={"Authorization": f"Bearer {tourist_token}"}, timeout=15)
        assert r.status_code == 403

    def test_run_admin_ok(self, s, admin_token):
        r = s.post(f"{API}/admin/import-sites/run", headers={"Authorization": f"Bearer {admin_token}"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") in ("started", "already_running"), data

    def test_events_have_expected_sources(self, s):
        r = s.get(f"{API}/events", params={"status_filter": "approved"}, timeout=20)
        assert r.status_code == 200
        events = r.json()
        sources = {e.get("source_name") for e in events if e.get("source_name")}
        print(f"[importer] source_names present: {sources}")
        assert "Sardegna Turismo" in sources, f"Sardegna Turismo missing. Found: {sources}"
        assert "Turismo Sassari" in sources, f"Turismo Sassari missing. Found: {sources}"


# ---------------- Google auth session ----------------

class TestGoogleAuth:
    def test_invalid_google_token(self, s):
        r = s.post(f"{API}/auth/google", json={"id_token": "invalid123", "nonce": "x" * 32}, timeout=20)
        # 503 when GOOGLE_CLIENT_ID is not configured on the server
        assert r.status_code in (401, 503), f"expected 401/503, got {r.status_code} {r.text}"

    def test_email_login_still_works(self, s):
        r = s.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "token" in data and "user" in data
        assert data["user"]["email"] == "admin@lumi.app"
        assert data["user"]["role"] == "admin"

    def test_auth_me_admin(self, s, admin_token):
        r = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {admin_token}"}, timeout=15)
        assert r.status_code == 200
        u = r.json()
        assert u["email"] == "admin@lumi.app"
        assert u["role"] == "admin"

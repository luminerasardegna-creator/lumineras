"""
Iteration 6 tests:
- Events: >=100 approved events, expected source_names present, title_fr/title_es populated
- Importer: /admin/import-sites/status returns 10 sources + interval_hours (admin)
- RBAC: tourist -> 403 on POST /admin/import-sites/run and GET /admin/import-sites/status
- Regression: admin login (200)
NOTE: We do NOT trigger POST /admin/import-sites/run with admin (long-running).
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


# -------------- auth regression --------------
class TestAuthRegression:
    def test_admin_login_200(self):
        r = requests.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
        assert r.status_code == 200, r.text
        j = r.json()
        assert "token" in j and "user" in j
        assert j["user"]["role"] == "admin"

    def test_tourist_login_200(self):
        r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
        if r.status_code != 200:
            # ensure exists
            r2 = requests.post(f"{API}/auth/register", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"})
            assert r2.status_code in (200, 201), r2.text


# -------------- events feed --------------
class TestEventsFeed:
    @pytest.fixture(scope="class")
    def approved_events(self):
        r = requests.get(f"{API}/events", params={"status_filter": "approved"}, timeout=30)
        assert r.status_code == 200, r.text
        return r.json()

    def test_events_count_at_least_100(self, approved_events):
        assert isinstance(approved_events, list)
        assert len(approved_events) >= 100, f"Expected >=100 approved events, got {len(approved_events)}"

    def test_expected_source_names_present(self, approved_events):
        expected = {
            "Sagritaly Sardegna",
            "Salude & Trigu (live)",
            "BoxOffice Sardegna (concerto)",
            "Il Tacco di Bacco (San Pantaleo)",
            "Spettacoli Sardegna",
        }
        got = {e.get("source_name") for e in approved_events if e.get("source_name")}
        missing = expected - got
        assert not missing, f"Missing source_names: {missing}. Present sources: {sorted(got)}"

    def test_title_fr_es_translations_populated(self, approved_events):
        # background translations; expect majority to have title_fr AND title_es
        n = len(approved_events)
        fr_ok = sum(1 for e in approved_events if (e.get("title_fr") or "").strip())
        es_ok = sum(1 for e in approved_events if (e.get("title_es") or "").strip())
        # threshold: >=60% should have translations
        assert fr_ok / max(n, 1) >= 0.6, f"title_fr populated only {fr_ok}/{n}"
        assert es_ok / max(n, 1) >= 0.6, f"title_es populated only {es_ok}/{n}"


# -------------- importer status + RBAC --------------
class TestImporterAdmin:
    @pytest.fixture(scope="class")
    def admin_token(self):
        r = requests.post(f"{API}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
        assert r.status_code == 200, r.text
        return r.json()["token"]

    @pytest.fixture(scope="class")
    def tourist_token(self):
        r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
        if r.status_code != 200:
            requests.post(f"{API}/auth/register", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", ""), "name": "Turista", "role": "tourist"})
            r = requests.post(f"{API}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
        assert r.status_code == 200, r.text
        return r.json()["token"]

    def test_status_admin_returns_10_sources_and_interval(self, admin_token):
        r = requests.get(f"{API}/admin/import-sites/status", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        j = r.json()
        assert "sources" in j, j
        assert isinstance(j["sources"], list)
        assert len(j["sources"]) == 10, f"Expected 10 sources, got {len(j['sources'])}: {j['sources']}"
        assert "interval_hours" in j
        assert isinstance(j["interval_hours"], (int, float))
        # sanity: include the key ones
        for name in ["Sardegna Turismo", "Salude & Trigu (live)", "Spettacoli Sardegna", "Sagritaly Sardegna"]:
            assert name in j["sources"], f"Missing source: {name}"

    def test_status_tourist_forbidden(self, tourist_token):
        r = requests.get(f"{API}/admin/import-sites/status", headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text}"

    def test_run_tourist_forbidden(self, tourist_token):
        # RBAC check ONLY (do not test admin path — long-running)
        r = requests.post(f"{API}/admin/import-sites/run", headers={"Authorization": f"Bearer {tourist_token}"})
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text}"

    def test_run_no_token_401(self):
        r = requests.post(f"{API}/admin/import-sites/run")
        assert r.status_code in (401, 403), r.status_code

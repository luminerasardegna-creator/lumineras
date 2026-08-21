"""
Iteration 18: Sa Mesa local_food + sustainability rating (1-5), my_rating,
/api/me/mesas hosting/attending split, and /api/me/sustainability local_food bonus.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests


# ---------- fixtures ----------
@pytest.fixture(scope="module")
def guest_token(api):
    email = f"TEST_guest_{uuid.uuid4().hex[:8]}@lumi.app"
    r = requests.post(
        f"{api}/auth/register",
        json={"email": email, "password": "pw12345", "name": "Guest Rater", "role": "tourist"},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def guest2_token(api):
    email = f"TEST_guest2_{uuid.uuid4().hex[:8]}@lumi.app"
    r = requests.post(
        f"{api}/auth/register",
        json={"email": email, "password": "pw12345", "name": "Guest Rater 2", "role": "tourist"},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    return r.json()["token"]


def _create_mesa(api, token, local_food=False, offset_days=4):
    dt = (datetime.now(timezone.utc) + timedelta(days=offset_days)).replace(microsecond=0).isoformat()
    payload = {
        "restaurant_name": "TEST_ Mesa Sostenibile",
        "restaurant_lat": 40.5590,
        "restaurant_lon": 8.3190,
        "restaurant_address": "Via del Porto 1, Alghero",
        "datetime": dt,
        "seats_total": 4,
        "note": "TEST tavolo iter18",
        "local_food": local_food,
    }
    r = requests.post(
        f"{api}/mesa",
        json=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    return r.json()


# ---------- local_food flag on create + defaults on MesaOut ----------
class TestLocalFoodCreate:
    def test_create_local_food_true(self, api, tourist_token):
        m = _create_mesa(api, tourist_token, local_food=True)
        assert m["local_food"] is True
        # defaults exposed
        assert "sustainability_avg" in m and m["sustainability_avg"] == 0
        assert "sustainability_count" in m and m["sustainability_count"] == 0

    def test_create_local_food_false_defaults(self, api, tourist_token):
        m = _create_mesa(api, tourist_token, local_food=False)
        assert m["local_food"] is False
        assert m["sustainability_avg"] == 0 and m["sustainability_count"] == 0


# ---------- rating: happy path, validation, upsert, my_rating ----------
class TestMesaRating:
    def test_rate_ok_and_avg_recomputed(self, api, tourist_token, guest_token, guest2_token):
        m = _create_mesa(api, tourist_token, local_food=False)
        mid = m["id"]

        # Guest #1 rates 4
        r1 = requests.post(
            f"{api}/mesa/{mid}/rate",
            json={"stars": 4},
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r1.status_code == 200, r1.text
        d1 = r1.json()
        assert d1["my_rating"] == 4
        assert d1["sustainability_count"] == 1
        assert d1["sustainability_avg"] == 4.0

        # Guest #2 rates 5 -> avg = 4.5, count 2
        r2 = requests.post(
            f"{api}/mesa/{mid}/rate",
            json={"stars": 5},
            headers={"Authorization": f"Bearer {guest2_token}"},
            timeout=20,
        )
        assert r2.status_code == 200, r2.text
        d2 = r2.json()
        assert d2["my_rating"] == 5
        assert d2["sustainability_count"] == 2
        assert d2["sustainability_avg"] == 4.5

        # Guest #1 updates rating to 2 (upsert one per user) -> avg (2+5)/2=3.5, count still 2
        r3 = requests.post(
            f"{api}/mesa/{mid}/rate",
            json={"stars": 2},
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r3.status_code == 200, r3.text
        d3 = r3.json()
        assert d3["my_rating"] == 2
        assert d3["sustainability_count"] == 2, f"count should still be 2, got {d3['sustainability_count']}"
        assert d3["sustainability_avg"] == 3.5

    def test_invalid_stars_rejected(self, api, tourist_token, guest_token):
        m = _create_mesa(api, tourist_token, local_food=False)
        mid = m["id"]
        for bad in (0, 6, -1, 100):
            r = requests.post(
                f"{api}/mesa/{mid}/rate",
                json={"stars": bad},
                headers={"Authorization": f"Bearer {guest_token}"},
                timeout=20,
            )
            assert r.status_code == 422, f"stars={bad} should be 422, got {r.status_code}"

    def test_rate_requires_auth(self, api, tourist_token):
        m = _create_mesa(api, tourist_token, local_food=False)
        r = requests.post(f"{api}/mesa/{m['id']}/rate", json={"stars": 3}, timeout=20)
        assert r.status_code in (401, 403), r.text

    def test_rate_nonexistent_404(self, api, guest_token):
        r = requests.post(
            f"{api}/mesa/{uuid.uuid4()}/rate",
            json={"stars": 3},
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r.status_code == 404, r.text


# ---------- GET /api/mesa/{id} with & without auth returns my_rating ----------
class TestMesaDetailMyRating:
    def test_my_rating_present_for_authed(self, api, tourist_token, guest_token):
        m = _create_mesa(api, tourist_token, local_food=True)
        mid = m["id"]
        # rate as guest
        rr = requests.post(
            f"{api}/mesa/{mid}/rate",
            json={"stars": 3},
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert rr.status_code == 200

        # detail with guest auth -> my_rating = 3
        r = requests.get(
            f"{api}/mesa/{mid}",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r.status_code == 200
        d = r.json()
        assert d["my_rating"] == 3
        assert d["local_food"] is True
        assert d["sustainability_count"] >= 1

        # detail without auth -> my_rating null/absent
        r2 = requests.get(f"{api}/mesa/{mid}", timeout=20)
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2.get("my_rating") in (None, 0) or "my_rating" not in d2, f"expected null my_rating, got {d2.get('my_rating')}"

    def test_my_rating_null_when_never_rated(self, api, tourist_token, guest2_token):
        m = _create_mesa(api, tourist_token, local_food=False)
        r = requests.get(
            f"{api}/mesa/{m['id']}",
            headers={"Authorization": f"Bearer {guest2_token}"},
            timeout=20,
        )
        assert r.status_code == 200
        assert r.json().get("my_rating") in (None, 0) or "my_rating" not in r.json()


# ---------- /api/me/mesas hosting/attending split + is_past ----------
class TestMyMesas:
    def test_hosting_attending_split(self, api, tourist_token, guest_token):
        # tourist hosts
        m_host = _create_mesa(api, tourist_token, local_food=False, offset_days=5)
        # guest joins it
        rj = requests.post(
            f"{api}/mesa/{m_host['id']}/join",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert rj.status_code == 200, rj.text

        # host's /me/mesas
        r_host = requests.get(
            f"{api}/me/mesas",
            headers={"Authorization": f"Bearer {tourist_token}"},
            timeout=20,
        )
        assert r_host.status_code == 200, r_host.text
        d_host = r_host.json()
        assert set(d_host.keys()) >= {"hosting", "attending"}
        assert any(x["id"] == m_host["id"] for x in d_host["hosting"]), "host should see mesa in hosting"
        assert not any(x["id"] == m_host["id"] for x in d_host["attending"]), "host should not see own mesa in attending"
        # is_past flag on future
        h = next(x for x in d_host["hosting"] if x["id"] == m_host["id"])
        assert "is_past" in h and h["is_past"] is False

        # guest's /me/mesas
        r_g = requests.get(
            f"{api}/me/mesas",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r_g.status_code == 200, r_g.text
        d_g = r_g.json()
        assert any(x["id"] == m_host["id"] for x in d_g["attending"]), "guest should see joined mesa in attending"
        assert not any(x["id"] == m_host["id"] for x in d_g["hosting"]), "guest should not see it in hosting"

    def test_me_mesas_requires_auth(self, api):
        r = requests.get(f"{api}/me/mesas", timeout=20)
        assert r.status_code in (401, 403)


# ---------- /api/me/sustainability local_food bonus ----------
class TestSustainabilityLocalFood:
    def test_local_food_bonus_appears_after_join(self, api, tourist_token, guest_token):
        # baseline
        r0 = requests.get(
            f"{api}/me/sustainability",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r0.status_code == 200, r0.text
        d0 = r0.json()
        assert "breakdown" in d0 and "local_food" in d0["breakdown"], f"missing local_food key: {d0.get('breakdown')}"
        base_points = d0["points"]
        base_local = d0["breakdown"]["local_food"]
        base_mesa = d0["breakdown"]["mesa"]

        # host a local_food table
        m = _create_mesa(api, tourist_token, local_food=True, offset_days=6)
        # guest joins
        rj = requests.post(
            f"{api}/mesa/{m['id']}/join",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert rj.status_code == 200, rj.text

        r1 = requests.get(
            f"{api}/me/sustainability",
            headers={"Authorization": f"Bearer {guest_token}"},
            timeout=20,
        )
        assert r1.status_code == 200
        d1 = r1.json()
        # +10 mesa points (joined a table) + 5 local_food bonus
        assert d1["breakdown"]["mesa"] == base_mesa + 10, f"mesa points expected +10, got {d1['breakdown']['mesa']} vs base {base_mesa}"
        assert d1["breakdown"]["local_food"] == base_local + 5, f"local_food expected +5, got {d1['breakdown']['local_food']} vs base {base_local}"
        assert d1["points"] == base_points + 15

"""
Tests for new iteration: mesa chat, favorites, sustainability badge/pledge.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests


# -------- helpers --------

def _reg(api):
    email = f"TEST_it2_{uuid.uuid4().hex[:8]}@lumi.app"
    r = requests.post(f"{api}/auth/register", json={
        "email": email, "password": "pw12345", "name": "It2 User", "role": "tourist",
    }, timeout=30)
    assert r.status_code in (200, 201), r.text
    return r.json()["token"], r.json()["user"]["id"]


@pytest.fixture(scope="module")
def userA(api):
    return _reg(api)


@pytest.fixture(scope="module")
def userB(api):
    return _reg(api)


@pytest.fixture(scope="module")
def mesa_by_A(api, userA):
    tok, _ = userA
    dt = (datetime.now(timezone.utc) + timedelta(days=4)).replace(microsecond=0).isoformat()
    r = requests.post(f"{api}/mesa", json={
        "restaurant_name": "TEST_ Chat Mesa",
        "restaurant_lat": 40.5590, "restaurant_lon": 8.3190,
        "restaurant_address": "TEST",
        "datetime": dt, "seats_total": 4, "note": "TEST chat",
    }, headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    assert r.status_code in (200, 201), r.text
    return r.json()["id"]


# -------- mesa chat --------

class TestMesaChat:
    def test_non_attendee_cannot_read(self, api, mesa_by_A, userB):
        tok, _ = userB
        r = requests.get(f"{api}/mesa/{mesa_by_A}/messages",
                         headers={"Authorization": f"Bearer {tok}"}, timeout=20)
        assert r.status_code == 403, r.text

    def test_non_attendee_cannot_post(self, api, mesa_by_A, userB):
        tok, _ = userB
        r = requests.post(f"{api}/mesa/{mesa_by_A}/messages", json={"text": "hi"},
                          headers={"Authorization": f"Bearer {tok}"}, timeout=20)
        assert r.status_code == 403, r.text

    def test_attendee_can_post_and_read_in_order(self, api, mesa_by_A, userA):
        tok, _ = userA
        h = {"Authorization": f"Bearer {tok}"}
        for txt in ["ciao 1", "ciao 2", "ciao 3"]:
            r = requests.post(f"{api}/mesa/{mesa_by_A}/messages", json={"text": txt},
                              headers=h, timeout=20)
            assert r.status_code == 200, r.text
            d = r.json()
            assert d["text"] == txt
            assert d["mesa_id"] == mesa_by_A
        r = requests.get(f"{api}/mesa/{mesa_by_A}/messages", headers=h, timeout=20)
        assert r.status_code == 200
        arr = r.json()
        assert isinstance(arr, list) and len(arr) >= 3
        texts = [m["text"] for m in arr]
        # last 3 should end with our messages in order
        assert texts[-3:] == ["ciao 1", "ciao 2", "ciao 3"]
        # sorted by created_at asc
        cs = [m["created_at"] for m in arr]
        assert cs == sorted(cs)

    def test_after_join_can_read(self, api, mesa_by_A, userB):
        tok, _ = userB
        h = {"Authorization": f"Bearer {tok}"}
        rj = requests.post(f"{api}/mesa/{mesa_by_A}/join", headers=h, timeout=20)
        assert rj.status_code == 200, rj.text
        r = requests.get(f"{api}/mesa/{mesa_by_A}/messages", headers=h, timeout=20)
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# -------- favorites --------

class TestFavorites:
    def test_add_get_delete_event_favorite(self, api, userA):
        tok, _ = userA
        h = {"Authorization": f"Bearer {tok}"}
        # find some approved event
        ev = requests.get(f"{api}/events", timeout=30).json()
        assert ev, "no events available"
        eid = ev[0]["id"]

        # add
        r = requests.post(f"{api}/me/favorites", json={"item_type": "event", "item_id": eid},
                          headers=h, timeout=20)
        assert r.status_code == 200
        assert r.json().get("ok") is True

        # idempotent
        r2 = requests.post(f"{api}/me/favorites", json={"item_type": "event", "item_id": eid},
                           headers=h, timeout=20)
        assert r2.status_code == 200

        # get
        g = requests.get(f"{api}/me/favorites", headers=h, timeout=20).json()
        assert eid in g["event_ids"]
        assert any(e["id"] == eid for e in g["events"])
        assert isinstance(g["mesa_ids"], list)

        # delete
        d = requests.delete(f"{api}/me/favorites/event/{eid}", headers=h, timeout=20)
        assert d.status_code == 200
        g2 = requests.get(f"{api}/me/favorites", headers=h, timeout=20).json()
        assert eid not in g2["event_ids"]

    def test_add_mesa_favorite(self, api, userA, mesa_by_A):
        tok, _ = userA
        h = {"Authorization": f"Bearer {tok}"}
        r = requests.post(f"{api}/me/favorites", json={"item_type": "mesa", "item_id": mesa_by_A},
                          headers=h, timeout=20)
        assert r.status_code == 200
        g = requests.get(f"{api}/me/favorites", headers=h, timeout=20).json()
        assert mesa_by_A in g["mesa_ids"]
        assert any(m["id"] == mesa_by_A for m in g["mesa"])
        # cleanup
        requests.delete(f"{api}/me/favorites/mesa/{mesa_by_A}", headers=h, timeout=20)


# -------- sustainability badge --------

def _sust(api, tok):
    r = requests.get(f"{api}/me/sustainability",
                     headers={"Authorization": f"Bearer {tok}"}, timeout=20)
    assert r.status_code == 200, r.text
    return r.json()


class TestSustainability:
    def test_shape(self, api, userA):
        tok, _ = userA
        d = _sust(api, tok)
        for k in ("points", "level", "next_level", "pledges", "badges", "breakdown"):
            assert k in d, f"missing {k} in {d.keys()}"
        assert isinstance(d["points"], int)
        assert d["level"]["name_it"] in ("Esploratore", "Viaggiatore Green",
                                          "Custode del Territorio", "Ambasciatore Sostenibile")
        assert "threshold" in d["level"] and "icon" in d["level"]

    def test_pledge_toggle_delta(self, api, userA):
        tok, _ = userA
        h = {"Authorization": f"Bearer {tok}"}
        base = _sust(api, tok)
        idx = 99  # pick a stable, likely-unused index
        # Use a real toggle: check current pledges to decide
        pledges = set(base.get("pledges", []))
        tip = next((i for i in range(6) if i not in pledges), 0)
        r = requests.post(f"{api}/me/sustainability/pledge", json={"tip_index": tip},
                          headers=h, timeout=20)
        assert r.status_code == 200, r.text
        after_add = r.json()
        assert tip in after_add["pledges"]
        assert after_add["points"] - base["points"] == 5, \
            f"expected +5, got {after_add['points']} - {base['points']}"

        # toggle off
        r2 = requests.post(f"{api}/me/sustainability/pledge", json={"tip_index": tip},
                           headers=h, timeout=20)
        assert r2.status_code == 200
        after_rm = r2.json()
        assert tip not in after_rm["pledges"]
        assert after_rm["points"] - after_add["points"] == -5

    def test_mesa_join_gives_10(self, api, mesa_by_A):
        # fresh user, join mesa, expect +10 delta
        tok, _ = _reg(api)
        h = {"Authorization": f"Bearer {tok}"}
        base = _sust(api, tok)
        rj = requests.post(f"{api}/mesa/{mesa_by_A}/join", headers=h, timeout=20)
        # may fail if full; skip in that case
        if rj.status_code != 200:
            pytest.skip(f"join failed: {rj.status_code} {rj.text}")
        after = _sust(api, tok)
        assert after["points"] - base["points"] == 10, \
            f"expected +10, got {after['points']} - {base['points']}"
        assert after["breakdown"]["mesa"] >= 10

    def test_green_favorite_gives_10(self, api):
        tok, _ = _reg(api)
        h = {"Authorization": f"Bearer {tok}"}
        # find a wild event
        events = requests.get(f"{api}/events", timeout=30).json()
        green = next((e for e in events if "mood-wild" in (e.get("mood_ids") or [])), None)
        non_green = next((e for e in events if "mood-wild" not in (e.get("mood_ids") or [])), None)
        assert green, "no wild event to test green favorite"
        base = _sust(api, tok)
        r = requests.post(f"{api}/me/favorites",
                          json={"item_type": "event", "item_id": green["id"]},
                          headers=h, timeout=20)
        assert r.status_code == 200
        after = _sust(api, tok)
        assert after["points"] - base["points"] == 10, \
            f"expected +10 for green fav, got {after['points']}-{base['points']}"

        # non-green favorite should NOT change points
        if non_green:
            r2 = requests.post(f"{api}/me/favorites",
                               json={"item_type": "event", "item_id": non_green["id"]},
                               headers=h, timeout=20)
            assert r2.status_code == 200
            after2 = _sust(api, tok)
            assert after2["points"] == after["points"], \
                f"non-green fav should not add points; got {after2['points']} vs {after['points']}"

    def test_unauthenticated_401(self, api):
        r = requests.get(f"{api}/me/sustainability", timeout=15)
        assert r.status_code == 401

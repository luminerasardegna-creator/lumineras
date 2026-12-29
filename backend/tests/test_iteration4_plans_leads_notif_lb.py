"""
Iteration 4 backend tests:
- Business plans (GET /api/plans)
- Partner leads (POST /api/partner-leads, GET /api/admin/partner-leads)
- Leaderboard (GET /api/leaderboard)
- Notifications (mesa_join, mesa_chat, mark read, no self-notify)
"""
import os
import uuid
import time
from datetime import datetime, timezone, timedelta

import pytest
import requests

BASE_URL = os.environ.get(
    "EXPO_PUBLIC_BACKEND_URL", "http://localhost:8001"
).rstrip("/")
API = f"{BASE_URL}/api"


def _auth(client, token):
    return {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}


# ---------------- Plans ----------------

class TestPlans:
    def test_plans_returns_three_with_correct_prices(self, client):
        r = client.get(f"{API}/plans")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list) and len(data) == 3
        by_id = {p["id"]: p for p in data}
        assert set(by_id) == {"base", "premium", "partnership"}
        assert by_id["base"]["price"] == 49
        assert by_id["premium"]["price"] == 99
        assert by_id["partnership"]["price"] == 199
        # popular only for premium
        assert by_id["premium"]["popular"] is True
        assert by_id["base"]["popular"] is False
        assert by_id["partnership"]["popular"] is False
        # features present
        for p in data:
            assert isinstance(p.get("features"), list) and len(p["features"]) >= 3


    def test_plans_are_translated(self, client):
        it, de = (client.get(f"{API}/plans?lang={x}").json() for x in ("it", "de"))
        assert it[0]["features"][0] == "Profilo aziendale completo"
        assert de[0]["features"][0] == "Vollständiges Firmenprofil"
        assert client.get(f"{API}/plans?lang=xx").json() == it


# ---------------- Partner leads ----------------

class TestPartnerLeads:
    def test_create_lead_and_admin_can_list(self, client, admin_token):
        marker = f"TEST_it4_{uuid.uuid4().hex[:8]}"
        payload = {
            "company_name": f"{marker} Trattoria",
            "contact_name": "Mario Rossi",
            "email": f"{marker}@lumi.example.com",
            "phone": "+39 340 1234567",
            "plan": "premium",
            "message": "Interested in Vetrina Premium",
        }
        r = client.post(f"{API}/partner-leads", json=payload)
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True}

        # admin can list
        r2 = client.get(f"{API}/admin/partner-leads", headers=_auth(client, admin_token))
        assert r2.status_code == 200
        leads = r2.json()
        assert isinstance(leads, list)
        found = next((l for l in leads if l.get("company_name") == payload["company_name"]), None)
        assert found is not None, "Just-created lead not present in admin listing"
        assert found["email"] == payload["email"]
        assert found["plan"] == "premium"
        assert found.get("status") == "new"
        # no ObjectId leaked
        assert "_id" not in found

        # every admin gets a notification
        r3 = client.get(f"{API}/me/notifications", headers=_auth(client, admin_token))
        note = next((n for n in r3.json()["notifications"] if payload["company_name"] in n["body"]), None)
        assert note and note["type"] == "partner_lead" and not note["read"]

    def test_admin_endpoint_requires_admin(self, client, tourist_token):
        r = client.get(f"{API}/admin/partner-leads", headers=_auth(client, tourist_token))
        assert r.status_code in (401, 403)


# ---------------- Leaderboard ----------------

class TestLeaderboard:
    def test_leaderboard_structure_and_ordering(self, client, tourist_token):
        r = client.get(f"{API}/leaderboard", headers=_auth(client, tourist_token))
        assert r.status_code == 200
        d = r.json()
        assert "month" in d and "leaderboard" in d and "my_rank" in d
        # month format YYYY-MM
        assert len(d["month"]) == 7 and d["month"][4] == "-"
        lb = d["leaderboard"]
        assert isinstance(lb, list)
        # ordering by points desc, ranks strictly increasing 1..N
        for i, row in enumerate(lb):
            assert row["rank"] == i + 1
            for k in ("name", "points", "level", "is_me"):
                assert k in row
        pts = [r["points"] for r in lb]
        assert pts == sorted(pts, reverse=True)


# ---------------- Notifications ----------------

@pytest.fixture(scope="module")
def user_a(client):
    """Fresh host user (userA)."""
    tag = uuid.uuid4().hex[:8]
    email = f"TEST_it4_hostA_{tag}@lumi.example.com"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": "pw12345", "name": f"HostA_{tag}", "role": "tourist"
    })
    assert r.status_code in (200, 201), r.text
    j = r.json()
    return {"token": j["token"], "id": j["user"]["id"], "name": j["user"]["name"], "email": email}


@pytest.fixture(scope="module")
def user_b(client):
    """Joiner user (userB)."""
    tag = uuid.uuid4().hex[:8]
    email = f"TEST_it4_joinerB_{tag}@lumi.example.com"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": "pw12345", "name": f"JoinerB_{tag}", "role": "tourist"
    })
    assert r.status_code in (200, 201), r.text
    j = r.json()
    return {"token": j["token"], "id": j["user"]["id"], "name": j["user"]["name"], "email": email}


@pytest.fixture(scope="module")
def user_c(client):
    """Second joiner (userC) - to receive mesa_chat notifications from B."""
    tag = uuid.uuid4().hex[:8]
    email = f"TEST_it4_joinerC_{tag}@lumi.example.com"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": "pw12345", "name": f"JoinerC_{tag}", "role": "tourist"
    })
    assert r.status_code in (200, 201), r.text
    j = r.json()
    return {"token": j["token"], "id": j["user"]["id"], "name": j["user"]["name"], "email": email}


@pytest.fixture(scope="module")
def mesa(client, user_a):
    """A Sa Mesa hosted by userA."""
    future = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    payload = {
        "restaurant_name": f"TEST_it4 Osteria {uuid.uuid4().hex[:6]}",
        "restaurant_address": "Cagliari, Sardegna",
        "restaurant_lat": 39.2238,
        "restaurant_lon": 9.1217,
        "datetime": future,
        "seats_total": 4,
        "cuisine": "sardo",
        "vibe": "friendly",
        "note": "TEST it4 mesa for notifications",
    }
    r = client.post(f"{API}/mesa", json=payload, headers=_auth(client, user_a["token"]))
    assert r.status_code in (200, 201), r.text
    return r.json()


def _notifications(client, token):
    r = client.get(f"{API}/me/notifications", headers=_auth(client, token))
    assert r.status_code == 200, r.text
    return r.json()


class TestNotifications:
    def test_mesa_join_notifies_host_but_not_joiner(self, client, user_a, user_b, mesa):
        # baseline unread for A
        before_a = _notifications(client, user_a["token"])["unread"]
        before_b = _notifications(client, user_b["token"])["unread"]

        r = client.post(f"{API}/mesa/{mesa['id']}/join", headers=_auth(client, user_b["token"]))
        assert r.status_code == 200, r.text

        after_a = _notifications(client, user_a["token"])
        after_b = _notifications(client, user_b["token"])
        assert after_a["unread"] > before_a, "host A should have gotten a mesa_join notification"
        top = after_a["notifications"][0]
        assert top["type"] == "mesa_join"
        assert top["mesa_id"] == mesa["id"]
        assert top["read"] is False
        # B did not get notified about own join
        assert after_b["unread"] == before_b

    def test_mark_read_zeros_unread(self, client, user_a):
        r = client.post(f"{API}/me/notifications/read", headers=_auth(client, user_a["token"]))
        assert r.status_code == 200 and r.json().get("ok") is True
        after = _notifications(client, user_a["token"])
        assert after["unread"] == 0
        # notifications still listed but marked read
        assert all(n["read"] is True for n in after["notifications"])

    def test_mesa_chat_notifies_other_attendees_only(self, client, user_a, user_b, user_c, mesa):
        # Add user_c as another attendee
        r = client.post(f"{API}/mesa/{mesa['id']}/join", headers=_auth(client, user_c["token"]))
        assert r.status_code == 200, r.text
        # zero out A & C unread to isolate the chat effect
        client.post(f"{API}/me/notifications/read", headers=_auth(client, user_a["token"]))
        client.post(f"{API}/me/notifications/read", headers=_auth(client, user_c["token"]))
        client.post(f"{API}/me/notifications/read", headers=_auth(client, user_b["token"]))

        # user_b posts a chat message
        text = f"Ciao dal test {uuid.uuid4().hex[:6]}"
        r = client.post(
            f"{API}/mesa/{mesa['id']}/messages",
            json={"text": text},
            headers=_auth(client, user_b["token"]),
        )
        assert r.status_code == 200, r.text

        a = _notifications(client, user_a["token"])
        b = _notifications(client, user_b["token"])
        c = _notifications(client, user_c["token"])

        # A and C (other attendees) got mesa_chat, B (sender) did not
        assert a["unread"] >= 1
        assert c["unread"] >= 1
        assert b["unread"] == 0

        top_a = a["notifications"][0]
        top_c = c["notifications"][0]
        assert top_a["type"] == "mesa_chat" and top_a["mesa_id"] == mesa["id"]
        assert top_c["type"] == "mesa_chat" and top_c["mesa_id"] == mesa["id"]
        assert user_b["name"] in top_a["body"]

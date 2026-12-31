"""Rules, adults only for the assistant, public names, reports: runs alone, with a database in memory (pip install mongomock_motor)."""
import asyncio
import os
import sys
from pathlib import Path

import httpx
import pytest

pytest.importorskip("mongomock_motor")
for k, v in {"MONGO_URL": "mongodb://localhost", "DB_NAME": "test", "JWT_SECRET": "x" * 32}.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, str(Path(__file__).parent.parent))
import server  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

FORM = {"email": "maria@example.com", "password": "segreta1", "name": "Maria Rossi"}


@pytest.fixture(autouse=True)
def memory_db(monkeypatch):
    import ai
    import core
    import scraping
    db = AsyncMongoMockClient()["t"]
    for m in (ai, core, server, scraping):
        monkeypatch.setattr(m, "db", db)
    monkeypatch.setattr(server, "push_later", lambda docs: None)
    server._RL.clear()
    return db


def run(steps):
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t/api") as c:
            await steps(c)
    asyncio.run(go())


async def join(c, email="maria@example.com", name="Maria Rossi"):
    r = await c.post("/auth/register", json={**FORM, "email": email, "name": name, "accept_rules": True})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user"]


def test_registration_needs_the_rules():
    async def steps(c):
        assert (await c.post("/auth/register", json=FORM)).status_code == 400
        _, u = await join(c)
        assert u["rules_ok"] and not u["adult_ok"]
    run(steps)


def test_older_accounts_accept_the_rules_later(memory_db):
    async def steps(c):
        h, u = await join(c)
        await memory_db.users.update_one({"id": u["id"]}, {"$unset": {"rules_version": 1}})
        assert not (await c.get("/auth/me", headers=h)).json()["rules_ok"]
        assert (await c.post("/auth/me/consent", json={"rules": True}, headers=h)).json()["rules_ok"]
        assert (await c.get("/auth/me", headers=h)).json()["rules_ok"]
    run(steps)


def test_the_assistant_is_for_adults(monkeypatch):
    asked = []

    async def answer(*a, **k):
        asked.append(a)
        return "Ciao"
    monkeypatch.setattr(server, "AI_ENABLED", True)
    monkeypatch.setattr(server, "_gemini_ask", answer)

    async def steps(c):
        h, _ = await join(c)
        for path, body in (("/ai/chat", {"message": "ciao"}), ("/ai/itinerary", {}), ("/ai/describe", {"name": "Bosa"})):
            assert (await c.post(path, json=body, headers=h)).status_code == 403
        assert (await c.get("/ai/recommendations", headers=h)).json() == {"items": []}
        assert not asked
        await c.post("/auth/me/consent", json={"adult": True}, headers=h)
        assert (await c.post("/ai/chat", json={"message": "ciao"}, headers=h)).json()["reply"] == "Ciao"
    run(steps)


def test_real_names_stay_private(memory_db):
    async def steps(c):
        h, u = await join(c)
        await memory_db.events.insert_one({"id": "e1", "title_it": "Sagra"})
        await memory_db.event_messages.insert_one({"id": "old", "event_id": "e1", "user_id": u["id"], "user_name": "Maria Rossi", "text": "a", "created_at": "1"})
        await memory_db.event_messages.insert_one({"id": "gone", "event_id": "e1", "user_id": "x", "user_name": "Luca Bianchi", "text": "b", "created_at": "2"})
        await c.post("/me/sustainability/pledge", json={"tip_index": 0}, headers=h)
        sent = await c.post("/events/e1/messages", json={"text": "c"}, headers=h)
        thread, board = await c.get("/events/e1/messages"), await c.get("/leaderboard")
        assert len(thread.json()) == 3 and len(board.json()["leaderboard"]) == 1
        for r in (sent, thread, board):
            assert "Rossi" not in r.text and "Bianchi" not in r.text
        assert u["id"] not in board.text
        await memory_db.users.update_one({"id": u["id"]}, {"$set": {"show_real_name": True}})
        assert "Maria Rossi" in (await c.get("/leaderboard")).text
    run(steps)


def test_reports_reach_the_admin_and_close(memory_db):
    async def steps(c):
        author, a = await join(c)
        reader, _ = await join(c, "luca@example.com", "Luca Bianchi")
        admin, ad = await join(c, "capo@example.com", "Capo")
        await memory_db.users.update_one({"id": ad["id"]}, {"$set": {"role": "admin"}})
        await memory_db.events.insert_one({"id": "e1", "title_it": "Sagra", "status": "approved"})
        m = (await c.post("/events/e1/messages", json={"text": "brutta parola"}, headers=author)).json()
        body = {"kind": "event_message", "target_id": m["id"], "reason": "offensive"}
        assert (await c.post("/reports", json=body, headers=reader)).status_code == 200
        assert (await c.post("/reports", json=body, headers=reader)).status_code == 200   # twice: counted once
        assert (await c.post("/reports", json={**body, "email": "ospite@example.com"})).status_code == 200   # no account needed
        assert (await c.post("/reports", json={**body, "target_id": "no"})).status_code == 404
        assert (await c.get("/admin/reports", headers=reader)).status_code == 403
        rows = (await c.get("/admin/reports", headers=admin)).json()
        assert len(rows) == 2 and rows[0]["text"] == "brutta parola"
        assert await memory_db.notifications.count_documents({"user_id": ad["id"], "type": "content_report"}) == 2
        done = await c.post(f"/admin/reports/{rows[0]['id']}/decide", json={"remove": True}, headers=admin)
        assert done.json()["emails"] == ["ospite@example.com"]
        assert (await c.get("/events/e1/messages")).json() == []
        assert (await c.get("/admin/reports", headers=admin)).json() == []
        types = [n["type"] for n in await memory_db.notifications.find({"user_id": {"$ne": ad["id"]}}).to_list(20)]
        assert sorted(types) == ["content_removed", "report_closed"]
        # an event that is taken off cannot be opened any more; one that is kept stays
        for keep in (True, False):
            await c.post("/reports", json={"kind": "event", "target_id": "e1", "reason": "rights"})
            rid = (await c.get("/admin/reports", headers=admin)).json()[0]["id"]
            await c.post(f"/admin/reports/{rid}/decide", json={"remove": not keep}, headers=admin)
            assert (await c.get("/events/e1/messages")).status_code == (200 if keep else 404)
    run(steps)


def test_table_messages_only_from_who_sits_there(memory_db):
    async def steps(c):
        h, u = await join(c)
        other, _ = await join(c, "luca@example.com", "Luca Bianchi")
        await memory_db.mesa.insert_one({"id": "m1", "host_id": u["id"], "attendees": [{"id": u["id"]}]})
        await memory_db.mesa_messages.insert_one({"id": "g1", "mesa_id": "m1", "user_id": "x", "text": "ciao"})
        body = {"kind": "mesa_message", "target_id": "g1", "reason": "other"}
        assert (await c.post("/reports", json=body, headers=other)).status_code == 404
        assert (await c.post("/reports", json=body)).status_code == 404
        assert (await c.post("/reports", json=body, headers=h)).status_code == 200
    run(steps)

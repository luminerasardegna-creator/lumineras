"""Events sent by members without a link: they stay in Moderazione, open in "Modifica", and stay online once approved."""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

pytest.importorskip("mongomock_motor")
for k, v in {"MONGO_URL": "mongodb://localhost", "DB_NAME": "test", "JWT_SECRET": "x" * 32}.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, str(Path(__file__).parent.parent))
import server  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

START = datetime.now(timezone.utc) + timedelta(days=12)
EVENT = {"title_it": "Festa del falò", "start_datetime": START.isoformat(), "latitude": 40.0, "longitude": 8.65,
         "location_name": "Tramatza", "mood_ids": []}


@pytest.fixture(autouse=True)
def memory_db(monkeypatch):
    import ai
    import core
    import scraping
    db = AsyncMongoMockClient()["t"]
    for m in (ai, core, server, scraping):
        monkeypatch.setattr(m, "db", db)
    monkeypatch.setattr(server, "push_later", lambda docs: None)

    async def no_translation(*a, **k):
        return None
    monkeypatch.setattr(server, "translate_event_bg", no_translation)
    server._RL.clear()
    return db


def run(steps):
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t/api") as c:
            await steps(c)
    asyncio.run(go())


async def join(c, db, email="maria@example.com", admin=False):
    r = await c.post("/auth/register", json={"email": email, "password": "segreta1", "name": "Maria Rossi", "accept_rules": True})
    assert r.status_code == 200, r.text
    u = r.json()["user"]
    if admin:
        await db.users.update_one({"id": u["id"]}, {"$set": {"role": "admin"}})
    return {"Authorization": f"Bearer {r.json()['token']}"}, u


def test_waiting_event_without_link_can_be_edited(memory_db):
    async def steps(c):
        member, _ = await join(c, memory_db)
        boss, _ = await join(c, memory_db, "boss@example.com", admin=True)
        eid = (await c.post("/events", json=EVENT, headers=member)).json()["id"]
        # opening Moderazione loads both lists: the check on the links must leave waiting events alone
        assert eid not in [e["id"] for e in (await c.get("/admin/events/no-link", headers=boss)).json()["events"]]
        assert [e["id"] for e in (await c.get("/admin/events/pending", headers=boss)).json()] == [eid]
        assert (await c.get(f"/events/{eid}", headers=boss)).json()["title_it"] == EVENT["title_it"]
        r = await c.patch(f"/admin/events/{eid}", json={"location_name": "Piazza"}, headers=boss)
        assert r.status_code == 200 and r.json()["status"] == "pending"
    run(steps)


def test_event_approved_by_hand_stays_online_without_link(memory_db):
    async def steps(c):
        member, _ = await join(c, memory_db)
        boss, _ = await join(c, memory_db, "boss@example.com", admin=True)
        eid = (await c.post("/events", json=EVENT, headers=member)).json()["id"]
        own = (await c.post("/events", json={**EVENT, "title_it": "Messo da Lumi"}, headers=boss)).json()["id"]
        await c.post(f"/admin/events/{eid}/moderate", json={"action": "approve"}, headers=boss)
        await memory_db.events.insert_one({**EVENT, "id": "imported", "status": "approved", "source": "site_import", "created_at": START.isoformat()})
        listed = [e["id"] for e in (await c.get("/admin/events/no-link", headers=boss)).json()["events"]]
        assert listed == ["imported"]
        assert {eid, own} <= {e["id"] for e in (await c.get("/events")).json()}
    run(steps)


def test_flagged_event_still_opens(memory_db):
    async def steps(c):
        await memory_db.events.insert_one({**EVENT, "id": "flagged", "status": "no_link", "created_at": START.isoformat()})
        assert (await c.get("/events/flagged")).status_code == 200
    run(steps)


def test_events_taken_by_the_old_check_come_back(memory_db):
    async def steps(c):
        _, u = await join(c, memory_db)
        _, b = await join(c, memory_db, "boss@example.com", admin=True)
        base = {**EVENT, "status": "no_link", "created_at": START.isoformat()}
        await memory_db.events.insert_many([
            {**base, "id": "member", "created_by": u["id"]},
            {**base, "id": "broken", "created_by": u["id"], "link_broken": True},
            {**base, "id": "site", "created_by": None, "source": "site_import"},
            {**base, "id": "boss", "created_by": b["id"]},
        ])
        await server.return_member_events()
        assert [e["id"] async for e in memory_db.events.find({"status": "pending"})] == ["member"]
    run(steps)


def test_contacts_are_only_for_admins(memory_db):
    async def steps(c):
        member, u = await join(c, memory_db)
        boss, _ = await join(c, memory_db, "boss@example.com", admin=True)
        sent = await c.post("/events", json={**EVENT, "contact_email": "Festa@Example.com", "contact_whatsapp": "333 123 4567"}, headers=member)
        eid = sent.json()["id"]
        waiting = (await c.get("/admin/events/pending", headers=boss)).json()[0]
        assert waiting["sender"] == {"name": "Maria Rossi", "email": "festa@example.com", "whatsapp": "+393331234567"}
        await c.post(f"/admin/events/{eid}/moderate", json={"action": "approve"}, headers=boss)
        assert (await c.get(f"/admin/events/{eid}/sender", headers=boss)).json()["whatsapp"] == "+393331234567"
        assert (await c.get(f"/admin/events/{eid}/sender", headers=member)).status_code == 403
        assert (await c.get(f"/admin/events/{eid}/sender")).status_code in (401, 403)
        public = sent.text + (await c.get(f"/events/{eid}")).text + (await c.get("/events")).text + str(await memory_db.events.find_one({"id": eid}))
        assert "festa@example" not in public.lower() and "3331234567" not in public
        assert (await c.delete("/auth/me", headers=member)).status_code == 200
        assert await memory_db.event_contacts.count_documents({}) == 0
    run(steps)


def test_contacts_missing_or_wrong(memory_db):
    async def steps(c):
        member, _ = await join(c, memory_db)
        boss, _ = await join(c, memory_db, "boss@example.com", admin=True)
        for bad in ({"contact_email": "non-una-mail"}, {"contact_whatsapp": "chiamami"}):
            assert (await c.post("/events", json={**EVENT, **bad}, headers=member)).status_code == 422
        eid = (await c.post("/events", json=EVENT, headers=member)).json()["id"]   # an app still open from before: the email of the account
        assert (await c.get(f"/admin/events/{eid}/sender", headers=boss)).json()["email"] == "maria@example.com"
        late = START + timedelta(days=10)
        await c.patch(f"/admin/events/{eid}", json={"start_datetime": late.isoformat()}, headers=boss)
        kept = await memory_db.event_contacts.find_one({"event_id": eid})
        assert abs(kept["delete_at"].replace(tzinfo=timezone.utc) - late - timedelta(days=30)) < timedelta(minutes=1)
        await c.delete(f"/admin/events/{eid}", headers=boss)
        assert await memory_db.event_contacts.count_documents({}) == 0
    run(steps)

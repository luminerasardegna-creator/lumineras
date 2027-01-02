"""Sa Mesa, favourites and the notices to who published an event: what a person with an account does."""
from datetime import datetime, timedelta, timezone

from test_member_events import EVENT, join, memory_db, run  # noqa: F401

WHEN = datetime.now(timezone.utc) + timedelta(days=4)
TABLE = {"restaurant_name": "Trattoria", "restaurant_lat": 39.2, "restaurant_lon": 9.1, "datetime": WHEN.isoformat(), "seats_total": 3}


async def notices(c, h):
    return [(n["type"], n["url"]) for n in (await c.get("/me/notifications", headers=h)).json()["notifications"]]


def test_the_organiser_moves_the_table_and_the_guests_know(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        guest, _ = await join(c, memory_db, "gino@example.com")
        mid = (await c.post("/mesa", json=TABLE, headers=host)).json()["id"]
        assert (await c.post(f"/mesa/{mid}/join", headers=guest)).status_code == 200
        r = await c.patch(f"/mesa/{mid}", json={"note": "Solo la nota", "datetime": TABLE["datetime"]}, headers=host)
        assert r.status_code == 200, r.text
        assert ("mesa_changed", f"/mesa/{mid}") not in await notices(c, guest)
        later = (WHEN + timedelta(hours=1)).isoformat()
        r = await c.patch(f"/mesa/{mid}", json={"datetime": later}, headers=host)
        assert r.status_code == 200 and datetime.fromisoformat(r.json()["datetime"].replace("Z", "+00:00")) == WHEN + timedelta(hours=1)
        assert ("mesa_changed", f"/mesa/{mid}") in await notices(c, guest)
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        assert (await c.patch(f"/mesa/{mid}", json={"datetime": past}, headers=host)).status_code == 400
        await memory_db.mesa.update_one({"id": mid}, {"$set": {"datetime": past}})
        third, _ = await join(c, memory_db, "pia@example.com")
        assert (await c.post(f"/mesa/{mid}/join", headers=third)).status_code == 400
    run(steps)


def test_favourite_tables_show_nicknames_only(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        guest, _ = await join(c, memory_db, "gino@example.com")
        mid = (await c.post("/mesa", json=TABLE, headers=host)).json()["id"]
        await c.post("/me/favorites", json={"item_type": "mesa", "item_id": mid}, headers=guest)
        r = await c.get("/me/favorites", headers=guest)
        assert r.json()["mesa"][0]["id"] == mid and "Maria Rossi" not in r.text
    run(steps)


def test_who_published_hears_about_approval_and_questions(memory_db):  # noqa: F811
    async def steps(c):
        author, _ = await join(c, memory_db)
        boss, _ = await join(c, memory_db, "boss@example.com", admin=True)
        reader, _ = await join(c, memory_db, "gino@example.com")
        eid = (await c.post("/events", json=EVENT, headers=author)).json()["id"]
        for _ in range(2):   # twice: one notice only
            assert (await c.post(f"/admin/events/{eid}/moderate", json={"action": "approve"}, headers=boss)).status_code == 200
        assert await notices(c, author) == [("event_approved", f"/event/{eid}")]
        await c.post(f"/events/{eid}/messages", json={"text": "Si può portare il cane?"}, headers=reader)
        assert ("event_thread", f"/event/{eid}") in await notices(c, author)
        assert await notices(c, reader) == []
    run(steps)

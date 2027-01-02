"""Sa Mesa: theme, languages, the booking confirmed by the organiser, the waiting list and the tables around an event."""
from datetime import datetime, timedelta, timezone

from test_member_events import join, memory_db, run  # noqa: F401
from test_tables_and_favorites import TABLE, WHEN, notices


def test_theme_languages_and_budget(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        r = await c.post("/mesa", json={**TABLE, "title": "  Due chiacchiere ", "theme": "lingue", "languages": ["it", "en", "it"], "budget": 2}, headers=host)
        m = r.json()
        assert (m["title"], m["theme"], m["languages"], m["budget"], m["booked"]) == ("Due chiacchiere", "lingue", ["it", "en"], 2, False)
        assert (await c.post("/mesa", json={**TABLE, "theme": "altro"}, headers=host)).status_code == 422
        r = await c.patch(f"/mesa/{m['id']}", json={"theme": "", "budget": 0}, headers=host)
        assert (r.json()["theme"], r.json()["budget"], r.json()["title"]) == ("", 0, "Due chiacchiere")
        # a table saved before these fields existed still opens
        await memory_db.mesa.update_one({"id": m["id"]}, {"$unset": {k: "" for k in ("title", "theme", "languages", "budget", "booked", "event_id", "event_title")}})
        assert (await c.get(f"/mesa/{m['id']}")).json()["languages"] == []
    run(steps)


def test_only_the_organiser_confirms_and_moving_cancels_it(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        guest, _ = await join(c, memory_db, "gino@example.com")
        mid = (await c.post("/mesa", json=TABLE, headers=host)).json()["id"]
        await c.post(f"/mesa/{mid}/join", headers=guest)
        assert (await c.post(f"/mesa/{mid}/booked", json={"booked": True}, headers=guest)).status_code == 403
        for _ in range(2):   # twice: one notice only
            assert (await c.post(f"/mesa/{mid}/booked", json={"booked": True}, headers=host)).json()["booked"]
        assert (await notices(c, guest)).count(("mesa_booked", f"/mesa/{mid}")) == 1
        assert (await c.patch(f"/mesa/{mid}", json={"note": "x"}, headers=host)).json()["booked"]
        r = await c.patch(f"/mesa/{mid}", json={"datetime": (WHEN + timedelta(days=1)).isoformat()}, headers=host)
        assert not r.json()["booked"]
        assert not (await c.get(f"/mesa/{mid}")).json()["booked"]
    run(steps)


def test_waiting_list(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        guest, _ = await join(c, memory_db, "gino@example.com")
        third, _ = await join(c, memory_db, "pia@example.com")
        mid = (await c.post("/mesa", json={**TABLE, "seats_total": 2}, headers=host)).json()["id"]
        assert (await c.post(f"/mesa/{mid}/wait", headers=third)).status_code == 400   # there is room
        await c.post(f"/mesa/{mid}/join", headers=guest)
        assert (await c.post(f"/mesa/{mid}/join", headers=third)).status_code == 400
        r = (await c.post(f"/mesa/{mid}/wait", headers=third)).json()
        assert r["is_waiting"] and r["waiting_count"] == 1
        r = await c.get(f"/mesa/{mid}")
        assert "waiting_ids" not in r.text and r.json()["waiting_count"] == 1 and not r.json()["is_waiting"]
        seat = ("mesa_seat", f"/mesa/{mid}")
        assert seat not in await notices(c, third)
        assert (await c.post(f"/mesa/{mid}/leave", headers=guest)).status_code == 200
        assert seat in await notices(c, third)
        r = (await c.post(f"/mesa/{mid}/join", headers=third)).json()
        assert r["seats_taken"] == 2 and r["waiting_count"] == 0
        # on the list and off again
        assert (await c.post(f"/mesa/{mid}/wait", headers=guest)).json()["is_waiting"]
        assert not (await c.post(f"/mesa/{mid}/wait", headers=guest)).json()["is_waiting"]
        # one more chair
        await c.post(f"/mesa/{mid}/wait", headers=guest)
        await c.patch(f"/mesa/{mid}", json={"seats_total": 3}, headers=host)
        assert seat in await notices(c, guest)
    run(steps)


def test_tables_around_an_event(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        now = datetime.now(timezone.utc).isoformat()
        await memory_db.events.insert_many([{"id": "ev-1", "title_it": "Concerto", "status": "approved", "start_datetime": now},
                                            {"id": "ev-2", "title_it": "Bozza", "status": "pending", "start_datetime": now}])
        m = (await c.post("/mesa", json={**TABLE, "event_id": "ev-1"}, headers=host)).json()
        assert m["event_title"] == "Concerto"
        await c.post("/mesa", json=TABLE, headers=host)
        assert (await c.post("/mesa", json={**TABLE, "event_id": "ev-2"}, headers=host)).status_code == 404
        assert [x["id"] for x in (await c.get("/mesa?event_id=ev-1")).json()] == [m["id"]]
        assert len((await c.get("/mesa")).json()) == 2
    run(steps)

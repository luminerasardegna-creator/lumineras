"""The short addresses of what people share: luminerasardegna.it/<tavolo, evento, itinerario>/<name>-<code>."""
from seo_layout import SITE
from test_member_events import join, memory_db, run  # noqa: F401
from test_tables_and_favorites import TABLE


def test_short_link_and_old_link_open_the_same_table(memory_db):  # noqa: F811
    async def steps(c):
        host, _ = await join(c, memory_db)
        mid = (await c.post("/mesa", json={**TABLE, "restaurant_name": "Sa Mèsa & Co."}, headers=host)).json()["id"]
        path = f"sa-mesa-co-{mid[:8]}"
        new, old = await c.get(f"/share/tavolo/{path}"), await c.get(f"/share/mesa/{mid}")
        assert new.status_code == old.status_code == 200 and new.text == old.text
        assert f'og:url" content="{SITE}/tavolo/{path}"' in new.text and f'og:image" content="{SITE}/tavolo/{path}/card.png"' in new.text
        assert f'/mesa/{mid}?utm_source=link-tavolo"' in new.text and "onrender" not in new.text
        for p in (f"/share/tavolo/{path}/card.png", f"/share/mesa/{mid}/card.png"):
            r = await c.get(p)
            assert r.status_code == 200 and r.headers["content-type"] == "image/png"
        # the venue changes: the link already sent still opens
        await memory_db.mesa.update_one({"id": mid}, {"$set": {"restaurant_name": "Altro"}})
        assert f"/mesa/{mid}" in (await c.get(f"/share/tavolo/{path}")).text
    run(steps)


def test_unknown_links_lead_to_the_app(memory_db):  # noqa: F811
    async def steps(c):
        for name in ("trattoria-00000000", "trattoria", ".*", "x-.{8}"):
            r = await c.get(f"/share/tavolo/{name}")
            assert r.status_code == 200 and "Questo tavolo non è più disponibile" in r.text
            assert (await c.get(f"/share/tavolo/{name}/card.png")).status_code == 404
    run(steps)


def test_events_and_itineraries(memory_db):  # noqa: F811
    uid = "e2d0327b-3feb-4479-a58a-a11cb1ef0c44"

    async def steps(c):
        when = TABLE["datetime"]
        await memory_db.events.insert_many([
            {"id": uid, "title_it": "Sagra dell'Agrume", "start_datetime": when, "location_name": "Muravera", "status": "approved"},
            {"id": "manual-natale-busachi-20261230", "title_it": "Natale", "start_datetime": when, "location_name": "Busachi", "status": "approved"}])
        await memory_db.itineraries.insert_one({"id": uid, "city": "Cagliari", "days": 1, "steps": [{"title": "Bastione", "time": "Mattina"}], "user_id": "u"})
        for kind, path, old, app in (
            ("evento", "sagra-dell-agrume-e2d0327b", f"/share/event/{uid}", f"/event/{uid}?utm_source=link-evento"),
            ("evento", "natale-busachi-20261230", "/share/event/manual-natale-busachi-20261230", "/event/manual-natale-busachi-20261230?"),
            ("itinerario", "cagliari-e2d0327b3feb", f"/share/itinerary/{uid}", f"/itinerario/{uid}?utm_source=link-itinerario"),
        ):
            new, before = await c.get(f"/share/{kind}/{path}"), await c.get(old)
            assert new.status_code == before.status_code == 200 and new.text == before.text
            assert f'og:image" content="{SITE}/{kind}/{path}/card.png"' in new.text and app in new.text and "onrender" not in new.text
            for p in (f"/share/{kind}/{path}/card.png", f"{old}/card.png"):
                assert (await c.get(p)).headers["content-type"] == "image/png"
        # eight characters are not enough for an itinerary
        assert "Questo itinerario non è più disponibile" in (await c.get("/share/itinerario/cagliari-e2d0327b")).text
        assert "Questo evento non è più disponibile" in (await c.get("/share/evento/x-00000000")).text
    run(steps)

"""The short address of a shared table: luminerasardegna.it/tavolo/<name>-<code>."""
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

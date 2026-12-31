"""Pictures of the events: always drawn by LUMI, never a photo or a poster of somebody else."""
import asyncio
import io
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import own_cover as o
import pytest
from PIL import Image

BASE = {"title_it": "Concerto gospel", "location_name": "Teatro", "address_complete": "Via Roma, Bosa", "latitude": 40.297, "longitude": 8.499,
        "mood_ids": ["mood-nightlife"], "start_datetime": datetime(2027, 1, 5, tzinfo=timezone.utc), "created_at": datetime(2026, 12, 1, tzinfo=timezone.utc)}


def test_signs():
    assert o.sign_of("Capodanno in piazza", ["mood-newyear"]) == "festa"
    assert o.sign_of("Mercatino di Natale") == "mercato"
    assert o.sign_of("Bentornati al Sud", ["mood-cinema"]) == "cinema"
    assert o.sign_of("Senza indizi", []) == "festa"
    assert {s for s, _ in o._WORDS} | set(o._MOODS.values()) | set(o._PLACE_SIGNS.values()) <= set(o.SIGNS)


def test_every_name_can_be_drawn():
    for town in ("Bosa", "Sant'Antonio di Gallura", None, "Roma"):
        for site in (False, True):
            name = o.cover_name("x1", "Sagra", (), town, site)
            with Image.open(io.BytesIO(o.draw(name))) as im:
                assert im.size == o.SIZE and im.format == "JPEG"
    for wrong in ("bosa_festa_9.jpg", "roma_festa_1.jpg", "bosa_boh_1.jpg", "../server.py", "bosa_festa_1.png", ""):
        assert o.draw(wrong) is None


def test_answers_never_carry_the_picture_of_others():
    import server
    ev = server.EventOut(id="a", image_url="https://altri.it/locandina.jpg", **BASE)
    assert re.search(r"/api/copertine/bosa_canto_\d\.jpg$", ev.image_url)
    poi = server.POIOut(id="m", name="Museo", kind="museum", latitude=39.22, longitude=9.11, image_url="https://upload.wikimedia.org/x.jpg")
    assert re.search(r"/api/copertine/[a-z-]+_cultura_\d\.jpg$", poi.image_url)
    steps = server._our_steps({"steps": [{"title": "x", "event": {"id": "a", "image_url": "https://altri.it/a.jpg"}},
                                         {"place": {"id": "p", "latitude": 39.2, "longitude": 9.1, "image_url": "https://altri.it/b.jpg"}}]})
    assert "altri.it" not in str(steps)


def test_old_uploads_are_no_longer_served():
    import server
    from fastapi import HTTPException
    for path in (f"{server._APP_NAME}/uploads/u/x.jpg", "altro/x.jpg"):
        with pytest.raises(HTTPException) as e:
            asyncio.run(server.get_file(path))
        assert e.value.status_code == 404
    paths = {getattr(r, "path", "") for r in server.app.routes}
    assert not paths & {"/api/posters", "/api/upload-image", "/api/admin/upload-image"}


def test_nothing_new_is_stored():
    """No code writes the address of a picture found elsewhere."""
    root = Path(o.__file__).parent
    for f in ("server", "scraping", "importer", "screenshots", "manual_events"):
        text = (root / f"{f}.py").read_text()
        assert "unsplash" not in text
        for value in re.findall(r'"image_url": ([^,}\n]+)', text):
            assert value.startswith(("None", "event_picture", "place_picture", "1", "_poster(e)", "{", "se in fondo al testo", "urljoin(base")), (f, value)


def test_the_list_stays_quick():
    t = time.time()
    for i in range(500):
        o.event_picture({**BASE, "id": str(i), "title_it": f"Evento {i}"})
    assert time.time() - t < 3

"""Events are shown with words only: no photo or poster ever leaves the server, and none is stored."""
import asyncio
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

BASE = {"title_it": "Concerto gospel", "location_name": "Teatro", "address_complete": "Via Roma, Bosa", "latitude": 40.297, "longitude": 8.499,
        "mood_ids": ["mood-nightlife"], "start_datetime": datetime(2027, 1, 5, tzinfo=timezone.utc), "created_at": datetime(2026, 12, 1, tzinfo=timezone.utc)}


def test_answers_never_carry_a_picture():
    import server
    assert server.EventOut(id="a", image_url="https://altri.it/locandina.jpg", **BASE).image_url is None
    assert server.POIOut(id="m", name="Museo", kind="museum", latitude=39.22, longitude=9.11, image_url="https://altri.it/x.jpg").image_url is None
    steps = server._our_steps({"steps": [{"title": "x", "event": {"id": "a", "image_url": "https://altri.it/a.jpg"}},
                                         {"place": {"id": "p", "image_url": "https://altri.it/b.jpg"}}]})
    assert "altri.it" not in str(steps)


def test_old_uploads_are_no_longer_served():
    import server
    from fastapi import HTTPException
    for path in (f"{server._APP_NAME}/uploads/u/x.jpg", "altro/x.jpg"):
        with pytest.raises(HTTPException) as e:
            asyncio.run(server.get_file(path))
        assert e.value.status_code == 404
    paths = {getattr(r, "path", "") for r in server.app.routes}
    assert not paths & {"/api/posters", "/api/upload-image", "/api/admin/upload-image", "/api/copertine/{name}"}


def test_nothing_new_is_stored():
    """No code writes the address of a picture found elsewhere."""
    for f in ("server", "scraping", "importer", "screenshots", "manual_events", "recap"):
        text = (Path(__file__).resolve().parents[1] / f"{f}.py").read_text()
        assert "unsplash" not in text
        for value in re.findall(r'"image_url": ([^,}\n]+)', text):
            assert value.startswith(("None", "1", "_poster(e)", "{", "se in fondo al testo", "urljoin(base")), (f, value)

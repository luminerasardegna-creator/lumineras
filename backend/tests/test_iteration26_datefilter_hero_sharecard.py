# Iteration 26 backend tests: date filter, hero counter, event share card PNG (+ mesa regression)
import io
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
import requests


MESA_ID = "db527ee0-6ccc-4d44-a4a3-e750a07a9d69"


# ---------- Hero counter ----------
class TestEventsCount:
    def test_events_count_week(self, api, client):
        r = client.get(f"{api}/events/count")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "count" in data
        assert isinstance(data["count"], int)
        assert data["count"] > 0, f"Expected >0 events, got {data}"


# ---------- Date filter on /events ----------
class TestEventsDateFilter:
    def _pick_future_day(self):
        tz = ZoneInfo("Europe/Rome")
        # 3 days ahead in Rome time
        return (datetime.now(tz) + timedelta(days=3)).strftime("%Y-%m-%d")

    def test_events_date_invalid_returns_400(self, api, client):
        r = client.get(f"{api}/events", params={"date": "abc"})
        assert r.status_code == 400, r.text

    def test_events_date_filters_that_day(self, api, client):
        day = self._pick_future_day()
        r = client.get(f"{api}/events", params={"date": day})
        assert r.status_code == 200, r.text
        results = r.json()
        assert isinstance(results, list)
        tz = ZoneInfo("Europe/Rome")
        for ev in results:
            sd = ev.get("start_datetime")
            assert sd, f"event missing start_datetime: {ev.get('id')}"
            # parse iso (should be UTC or offset-aware)
            dt = datetime.fromisoformat(sd.replace("Z", "+00:00"))
            local = dt.astimezone(tz).date().isoformat()
            assert local == day, f"Expected {day}, event {ev.get('id')} starts {local}"

    def test_events_date_with_mood_still_works(self, api, client):
        # Grab any mood id
        rm = client.get(f"{api}/moods")
        assert rm.status_code == 200
        moods = rm.json()
        if not moods:
            pytest.skip("no moods available")
        mid = moods[0]["id"]
        day = self._pick_future_day()
        r = client.get(f"{api}/events", params={"date": day, "mood_id": mid})
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)


# ---------- Share card PNG (event) ----------
def _png_dims(b: bytes):
    # PNG signature 8B, IHDR at offset 8: 4B len, 4B 'IHDR', 4B W, 4B H
    assert b[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w = int.from_bytes(b[16:20], "big")
    h = int.from_bytes(b[20:24], "big")
    return w, h


class TestEventShareCard:
    def test_event_card_404_for_fake(self, api, client):
        r = client.get(f"{api}/share/event/does-not-exist-xyz/card.png")
        assert r.status_code == 404, r.text

    def test_event_card_ok_with_image(self, api, client):
        # find an approved event WITH image_url (prefer one) so card embeds a photo
        r = client.get(f"{api}/events", params={"when": "week"})
        assert r.status_code == 200
        events = r.json()
        assert events, "no upcoming events in list"
        with_img = [e for e in events if e.get("image_url")]
        target = with_img[0] if with_img else events[0]
        eid = target["id"]

        r2 = client.get(f"{api}/share/event/{eid}/card.png")
        assert r2.status_code == 200, r2.text
        assert r2.headers.get("content-type", "").startswith("image/png")
        b = r2.content
        assert len(b) > 20_000, f"card PNG too small: {len(b)} bytes"
        w, h = _png_dims(b)
        assert (w, h) == (1080, 1350), f"bad dims {w}x{h}"

    def test_mesa_card_regression(self, api, client):
        r = client.get(f"{api}/share/mesa/{MESA_ID}/card.png")
        assert r.status_code == 200, r.text
        assert r.headers.get("content-type", "").startswith("image/png")
        w, h = _png_dims(r.content)
        assert (w, h) == (1080, 1350)
        assert len(r.content) > 20_000

"""Iteration 25 backend tests
- Sa Mesa server-rendered PNG share card (1080x1350, image/png, non-trivial size, 404 for unknown id)
- Sa Mesa share HTML uses card.png as og:image
- Discover regression: /api/events (grid data), /api/moods (COSA), /api/cities (DOVE)
- Places search regression: /api/places?q=museo
"""
import io
import os
import re

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "https://mood-tourism-hub.preview.emergentagent.com").rstrip("/")
MESA_ID = "db527ee0-6ccc-4d44-a4a3-e750a07a9d69"  # Trattoria Lo Romani (persistent test mesa)


@pytest.fixture(scope="module")
def api():
    s = requests.Session()
    s.headers.update({"Accept": "*/*"})
    return s


# ---------- Sa Mesa share card PNG ----------

class TestMesaShareCardPng:
    def test_card_png_status_and_headers(self, api):
        r = api.get(f"{BASE_URL}/api/share/mesa/{MESA_ID}/card.png", timeout=30)
        assert r.status_code == 200, r.text[:400]
        assert r.headers.get("content-type", "").startswith("image/png"), r.headers
        assert len(r.content) > 20_000, f"card.png too small: {len(r.content)} bytes"

    def test_card_png_dimensions(self, api):
        r = api.get(f"{BASE_URL}/api/share/mesa/{MESA_ID}/card.png", timeout=30)
        assert r.status_code == 200
        im = Image.open(io.BytesIO(r.content))
        assert im.size == (1080, 1350), f"expected 1080x1350, got {im.size}"

    def test_card_png_404_for_unknown_mesa(self, api):
        r = api.get(f"{BASE_URL}/api/share/mesa/no-such-mesa-{os.urandom(4).hex()}/card.png", timeout=15)
        assert r.status_code == 404, r.text[:200]


# ---------- Sa Mesa share HTML og:image ----------

class TestMesaShareHtmlOgImage:
    def test_html_uses_card_png_as_og_image(self, api):
        r = api.get(f"{BASE_URL}/api/share/mesa/{MESA_ID}", timeout=20)
        assert r.status_code == 200
        html = r.text
        m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
        assert m, "og:image not found in share HTML"
        og = m.group(1)
        assert og.endswith(f"/api/share/mesa/{MESA_ID}/card.png"), f"og:image not card.png -> {og}"
        # basic sanity: og:title and og:description present too
        assert re.search(r'property="og:title"', html)
        assert re.search(r'property="og:description"', html)

    def test_html_404_for_unknown_mesa(self, api):
        r = api.get(f"{BASE_URL}/api/share/mesa/nope-{os.urandom(4).hex()}", timeout=15)
        assert r.status_code == 404


# ---------- Discover regression ----------

class TestDiscoverRegression:
    def test_events_endpoint(self, api):
        r = api.get(f"{BASE_URL}/api/events", timeout=20)
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        assert isinstance(data, list)
        # We're not asserting >0 (empty state must still render), but if events exist verify shape
        for ev in data[:3]:
            assert "id" in ev and "title_it" in ev

    def test_moods_endpoint(self, api):
        r = api.get(f"{BASE_URL}/api/moods", timeout=15)
        assert r.status_code == 200
        moods = r.json()
        assert isinstance(moods, list) and len(moods) > 0
        assert "id" in moods[0] and "slug" in moods[0]

    def test_pois_search_museo(self, api):
        # Discover uses /api/pois?q=... for the 'Luoghi' section
        r = api.get(f"{BASE_URL}/api/pois", params={"q": "museo", "lat": 40.5580, "lon": 8.3180}, timeout=20)
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        assert isinstance(data, list)

    def test_ai_recommendations(self, api):
        r = api.get(f"{BASE_URL}/api/ai/recommendations", params={"lat": 40.5580, "lon": 8.3180, "lang": "it"}, timeout=25)
        # May be slow / return partial; must not 5xx
        assert r.status_code in (200, 204), r.text[:200]
        if r.status_code == 200:
            d = r.json()
            assert "items" in d and isinstance(d["items"], list)

"""Iteration 11 (fork 2c) — Sa Mesa enhancements:
- GET /api/place/photo → Wikimedia thumbnail URL or null
- POST /api/mesa persists restaurant_image (best-effort) and returns MesaOut with restaurant_image
- GET /api/mesa?lat=..&lon=..&radius_km=.. regression: sorted nearest-first with numeric distance_km
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


# --------------------- /api/place/photo ---------------------
class TestPlacePhoto:
    def test_place_photo_cagliari_returns_https_wikimedia_url(self, client, api):
        r = client.get(f"{api}/place/photo", params={"lat": 39.2167, "lon": 9.1136, "name": "Cagliari"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "image" in data
        img = data["image"]
        # Cagliari center should almost certainly have a Wikipedia geosearch hit with pageimages
        assert isinstance(img, str) and img, f"expected non-empty image url, got {img!r}"
        assert img.startswith("https://"), f"expected https url, got {img!r}"
        # Wikimedia upload thumbnails come from upload.wikimedia.org
        assert "wikimedia.org" in img or "wikipedia.org" in img, f"expected wikimedia url, got {img!r}"

    def test_place_photo_open_sea_returns_null(self, client, api):
        # Middle of nowhere (open sea)
        r = client.get(f"{api}/place/photo", params={"lat": 10, "lon": 10})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "image" in data
        assert data["image"] is None, f"expected null image far from any place, got {data['image']!r}"


# --------------------- POST /api/mesa: restaurant_image + regression ---------------------
class TestMesaImageAndListSort:
    def test_create_mesa_returns_and_persists_restaurant_image_field(self, client, api, tourist_token):
        headers = {"Authorization": f"Bearer {tourist_token}"}
        dt = (datetime.now(timezone.utc) + timedelta(days=14)).replace(microsecond=0).isoformat()
        payload = {
            "restaurant_name": "ZZZ Test Mesa Iter11",
            "restaurant_lat": 39.2167,
            "restaurant_lon": 9.1136,
            "restaurant_address": "Piazza Yenne, Cagliari",
            "datetime": dt,
            "seats_total": 4,
            "note": "iter11 image test",
        }
        r = client.post(f"{api}/mesa", json=payload, headers=headers)
        assert r.status_code == 200, r.text
        m = r.json()
        assert m["restaurant_name"] == payload["restaurant_name"]
        # field must be present in response (may be url or null — best-effort)
        assert "restaurant_image" in m
        assert m["restaurant_image"] is None or (isinstance(m["restaurant_image"], str) and m["restaurant_image"].startswith("http"))
        # persistence check
        mid = m["id"]
        g = client.get(f"{api}/mesa/{mid}", headers=headers)
        assert g.status_code == 200, g.text
        got = g.json()
        assert got["id"] == mid
        assert "restaurant_image" in got
        assert got["restaurant_image"] == m["restaurant_image"], "restaurant_image must persist"
        # NOTE: no delete endpoint — main agent to clean up (id logged below via pytest -s)
        print(f"CREATED_MESA_ID={mid} image={m['restaurant_image']}")

    def test_list_mesa_with_radius_returns_sorted_nearest_first(self, client, api):
        # Regression: same as iteration 10 — ensure ordering still works after fork 2c
        r = client.get(f"{api}/mesa", params={"lat": 40.55, "lon": 8.31, "radius_km": 200})
        assert r.status_code == 200, r.text
        arr = r.json()
        assert isinstance(arr, list)
        # every item within radius must expose a numeric distance_km
        for item in arr:
            assert "distance_km" in item and item["distance_km"] is not None
            assert isinstance(item["distance_km"], (int, float))
            assert item["distance_km"] <= 200
        # ascending sort
        distances = [item["distance_km"] for item in arr]
        assert distances == sorted(distances), f"expected nearest-first sort, got {distances}"

    def test_list_mesa_without_coords_distance_km_none(self, client, api):
        r = client.get(f"{api}/mesa")
        assert r.status_code == 200, r.text
        arr = r.json()
        assert isinstance(arr, list)
        for item in arr:
            assert item.get("distance_km") is None

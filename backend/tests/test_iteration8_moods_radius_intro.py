import os
"""
Iteration 8 tests:
- Refined event mood-tag classifier (concerts no longer nightlife)
- Map radius extended up to 500km (backend accepts radius_km=500)
- Regression: admin login, tourist login, events endpoint OK
"""
import re
import pytest
from collections import Counter


# -------- Mood-tag classifier (refined) --------
class TestMoodTagsRefined:
    def test_events_endpoint_ok(self, client, api):
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list) and len(events) > 0

    def test_nightlife_count_zero_or_one(self, client, api):
        """After refined classifier + re-tag, mood-nightlife should be 0 or at most 1."""
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200
        events = r.json()
        counter: Counter = Counter()
        for e in events:
            for m in (e.get("mood_ids") or []):
                counter[m] += 1
        nightlife = counter.get("mood-nightlife", 0)
        print(f"Mood distribution across {len(events)} events: {dict(counter)}")
        assert nightlife <= 1, (
            f"Expected mood-nightlife <= 1 after refined classifier, got {nightlife}. "
            f"Distribution: {dict(counter)}"
        )

    def test_culture_events_have_tradition_not_nightlife(self, client, api):
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200
        events = r.json()
        patterns = ["Concerto", "Teatro", "Jazz", "Branduardi", "Biondi", "Capossela", "Danza"]
        rx = re.compile("|".join(patterns), flags=re.IGNORECASE)

        matched = []
        offenders_missing_tradition = []
        offenders_has_nightlife = []
        for e in events:
            title = (e.get("title_it") or e.get("title") or "") or ""
            if not rx.search(title):
                continue
            matched.append(title)
            moods = e.get("mood_ids") or []
            if "mood-tradition" not in moods:
                offenders_missing_tradition.append({"title": title, "moods": moods})
            if "mood-nightlife" in moods:
                offenders_has_nightlife.append({"title": title, "moods": moods})

        print(f"Culture-keyword events matched: {len(matched)}")
        assert len(matched) > 0, "No culture events found — data missing?"
        assert not offenders_missing_tradition, (
            f"Culture events MISSING 'mood-tradition': {offenders_missing_tradition[:10]}"
        )
        assert not offenders_has_nightlife, (
            f"Culture events wrongly tagged 'mood-nightlife': {offenders_has_nightlife[:10]}"
        )


# -------- Map radius (up to 500km) --------
class TestMapRadius500:
    def test_radius_500_returns_events(self, client, api):
        """500km around Sassari (40.55,8.31) should cover all of Sardinia."""
        r = client.get(f"{api}/events", params={
            "lat": 40.55, "lon": 8.31, "radius_km": 500, "when": "week"
        })
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list)
        print(f"radius_km=500 events count = {len(events)}")

    def test_radius_500_covers_or_exceeds_radius_30(self, client, api):
        r30 = client.get(f"{api}/events", params={
            "lat": 40.55, "lon": 8.31, "radius_km": 30, "when": "week"
        })
        r500 = client.get(f"{api}/events", params={
            "lat": 40.55, "lon": 8.31, "radius_km": 500, "when": "week"
        })
        assert r30.status_code == 200 and r500.status_code == 200
        n30 = len(r30.json())
        n500 = len(r500.json())
        print(f"radius_km=30 => {n30} events; radius_km=500 => {n500} events")
        assert n500 >= n30, f"radius=500 ({n500}) should cover >= radius=30 ({n30})"


# -------- Auth regression --------
class TestAuthRegression:
    def test_admin_login_200(self, client, api):
        r = client.post(f"{api}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "token" in body and isinstance(body["token"], str) and len(body["token"]) > 10
        assert body["user"].get("email") == "admin@lumi.app"

    def test_tourist_login_200(self, client, api):
        r = client.post(f"{api}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
        assert r.status_code == 200, r.text
        assert "token" in r.json()

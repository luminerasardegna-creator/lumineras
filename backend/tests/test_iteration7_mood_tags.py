import os
"""
Iteration 7 tests:
- Bug fix: event mood tags (_guess_moods) — concerts/theatre/dance/festival/jazz/cinema
  must map to 'mood-tradition' (Tradition & Culture), nightlife rare.
- Auth regression: admin login returns 200.
"""
import re
import pytest
from collections import Counter


# -------- Mood-tag classifier bug fix --------
class TestEventMoodTags:
    def test_events_endpoint_returns_events(self, client, api):
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200, r.text
        events = r.json()
        assert isinstance(events, list) and len(events) > 0, "No approved events returned"

    def test_nightlife_is_rare_tradition_is_most_common(self, client, api):
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200
        events = r.json()

        counter: Counter = Counter()
        for e in events:
            for m in (e.get("mood_ids") or []):
                counter[m] += 1

        print(f"Mood distribution across {len(events)} events: {dict(counter)}")

        nightlife = counter.get("mood-nightlife", 0)
        tradition = counter.get("mood-tradition", 0)
        assert nightlife <= 5, (
            f"Expected mood-nightlife count <= 5 (rare), got {nightlife}. "
            f"Full distribution: {dict(counter)}"
        )

        # mood-tradition should be the most common
        if counter:
            top_mood, top_count = counter.most_common(1)[0]
            assert top_mood == "mood-tradition", (
                f"Expected 'mood-tradition' to be most common; "
                f"got '{top_mood}' with {top_count}. Full: {dict(counter)}"
            )
            assert tradition >= nightlife

    def test_culture_events_tagged_tradition_not_nightlife(self, client, api):
        r = client.get(f"{api}/events?status_filter=approved")
        assert r.status_code == 200
        events = r.json()

        patterns = [
            "Mario Biondi", "Branduardi", "Jazz",
            "Teatro", "Concerto", "Danza",
        ]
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
        assert len(matched) > 0, "No events found matching culture keywords — data missing?"
        assert not offenders_missing_tradition, (
            f"These culture events are MISSING 'mood-tradition': {offenders_missing_tradition[:10]}"
        )
        assert not offenders_has_nightlife, (
            f"These culture events wrongly tagged 'mood-nightlife': {offenders_has_nightlife[:10]}"
        )


# -------- Auth regression --------
class TestAuthRegression:
    def test_admin_login_returns_200(self, client, api):
        r = client.post(f"{api}/auth/login", json={"email": "admin@lumi.app", "password": os.environ.get("TEST_ADMIN_PASSWORD", "")})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "token" in body and isinstance(body["token"], str) and len(body["token"]) > 10
        assert "user" in body
        assert body["user"].get("email") == "admin@lumi.app"

    def test_tourist_login_returns_200(self, client, api):
        r = client.post(f"{api}/auth/login", json={"email": "turista@lumi.app", "password": os.environ.get("TEST_TOURIST_PASSWORD", "")})
        assert r.status_code in (200,), r.text
        body = r.json()
        assert "token" in body

"""Events read from the Instagram posts of the venues: no network, no database, no AI."""
import asyncio
import json
import logging
import os
import sys
from datetime import date, datetime, timezone

import pytest

for k, v in (("MONGO_URL", "mongodb://localhost:1"), ("DB_NAME", "test"), ("JWT_SECRET", "test")):
    os.environ.setdefault(k, v)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import instagram as ig  # noqa: E402

VENUE = ig.PILOT["abetonemusicbar"]


def post(caption="", day="2027-01-07", image=True, **more):
    return {"id": "1", "caption": caption, "timestamp": f"{day}T18:00:00+0000", "media_type": "IMAGE", "permalink": "https://www.instagram.com/p/x/",
            **({"media_url": "https://scontent.cdninstagram.com/a.jpg"} if image else {}), **more}


def row(**more):
    return {"title": "Packers in concerto", "date": "2027-01-09", "time": "22:00", "weekday": "sabato", "sure": True, **more}


class Table:
    """The little of MongoDB that the module uses."""
    def __init__(self):
        self.rows = {}

    async def find_one(self, q, *_):
        return self.rows.get(q["_id"])

    async def update_one(self, q, change, upsert=False):
        d = self.rows.setdefault(q["_id"], {"_id": q["_id"]})
        d.update(change.get("$set", {}))
        for k, n in change.get("$inc", {}).items():
            d[k] = d.get(k, 0) + n


class Db:
    """Only the two tables of the trial: touching `events` is an error."""
    def __init__(self):
        self.instagram_state, self.instagram_trial = Table(), Table()


@pytest.fixture
def db(monkeypatch):
    d = Db()
    monkeypatch.setattr(ig, "db", d)
    monkeypatch.setenv("INSTAGRAM_TOKEN", "SECRET-TOKEN")
    monkeypatch.delenv("INSTAGRAM_ON", raising=False)
    monkeypatch.delenv("INSTAGRAM_AI_DAILY", raising=False)
    return d


# ---- dates

def test_good_event_has_no_doubts():
    e = ig.check_event(row(), post(), VENUE)
    assert (e["date"], e["time"], e["place"], e["town"], e["doubts"]) == ("2027-01-09", "22:00", "Abetone Music Bar", "Sassari", [])


@pytest.mark.parametrize("change,doubt", [
    ({"weekday": "venerdì"}, "il giorno della settimana non corrisponde"),
    ({"date": "2027-01-02"}, "data precedente al post"),
    ({"date": "2027-12-30", "weekday": None}, "data molto lontana"),
    ({"sure": False}, "poco leggibile"),
    ({"conflict": True}, "testo e locandina non coincidono"),
    ({"town": "Milano"}, "paese non riconosciuto in Sardegna"),
    ({"place": "Teatro Verdi"}, "altro luogo, paese non scritto"),
    ({"title": "Concerto live"}, "titolo generico"),
])
def test_doubts(change, doubt):
    assert ig.check_event(row(**change), post(), VENUE)["doubts"] == [doubt]


@pytest.mark.parametrize("time", [None, "", "25:00", "sera", 22])
def test_time_is_never_invented(time):
    assert ig.check_event(row(time=time), post(), VENUE)["time"] is None


@pytest.mark.parametrize("bad", [{"date": None}, {"date": "sabato"}, {"date": "2027-02-30"}, {"title": ""}, {"title": None}])
def test_without_day_or_title_it_is_not_an_event(bad):
    assert ig.check_event(row(**bad), post(), VENUE) is None


def test_the_prompt_counts_the_days_from_the_post():
    assert "giovedì 2027-01-07" in ig.ai_prompt(post("Stasera live"), VENUE)
    # 23:30 UTC is already the day after in Italy
    assert ig.taken_on({"timestamp": "2027-01-07T23:30:00+0000"}) == date(2027, 1, 8)


# ---- free filter

@pytest.mark.parametrize("p,read", [
    (post("Sabato 9 gennaio ore 22 live Packers"), True),
    (post("", image=True), True),                                             # everything is on the poster
    (post("Vi aspettiamo", image=False), False),
    (post("Il nostro menu di oggi: culurgiones"), False),
    (post("Cena e musica live venerdì"), True),
    (post("Concerto 12 dicembre 2026", day="2026-12-01"), False),             # over
    (post("", image=False), False),
    ({"caption": "Live sabato"}, False),                                      # no id, no day
    (post("Live sabato", timestamp=None), False),
])
def test_filter(p, read):
    assert ig.worth_reading(p, date(2027, 1, 2))[0] is read


def test_poster_of_reels_and_albums():
    assert ig.poster_of({"media_type": "VIDEO", "thumbnail_url": "t"}) == "t"
    assert ig.poster_of({"media_type": "VIDEO", "media_url": "film.mp4"}) is None
    assert ig.poster_of({"media_type": "CAROUSEL_ALBUM", "children": {"data": [{"media_type": "IMAGE", "media_url": "a"}]}}) == "a"


def test_pictures_only_from_instagram():
    for url in ("http://scontent.cdninstagram.com/a", "https://evil.com/a", "https://cdninstagram.com.evil.com/a", "https://127.0.0.1/a", None):
        assert asyncio.run(ig._image(url)) == (None, "")


# ---- AI answers

def test_answers():
    assert ig.parse_answer('{"events": []}') == []
    assert ig.parse_answer('```json\n{"events": [{"title": "A"}, 3]}\n```') == [{"title": "A"}]
    for bad in ("", "non so", '{"x": 1}'):
        with pytest.raises(ValueError):
            ig.parse_answer(bad)


# ---- doubles: the same event already on LUMI

def test_compare_with_the_card_made_by_hand():
    known = [{"title": "Packers e Diana live", "date": "2027-01-09", "time": "22:00", "town": "Sassari"}]
    e = ig.check_event(row(title="Packers + Diana"), post(), VENUE)
    assert ig.compare(e, known)["wrong"] == []
    assert ig.compare({**e, "time": None}, known)["wrong"] == ["ora"]
    assert ig.compare({**e, "date": "2027-01-10"}, known)["wrong"] == ["data"]
    assert ig.compare({**e, "title": "Karaoke"}, known) is None


def test_every_pilot_venue_has_cards_made_by_hand():
    assert all(ig.copied_by_hand(name) for name in ig.PILOT)


# ---- may phase 2 start?

def test_outcome():
    ok, no = [{"state": "ok"}], [{"state": "access"}]
    good, bad, open_ = [{"right": True}], [{"right": False}], [{"right": None, "twin": None}]
    step = lambda p, e: ig.outcome(p, e)["step"]  # noqa: E731
    assert step(ok * 4, good * 10) == "not_finished"
    assert step(ok * 2 + no * 3, good * 20) == "stop_profiles"
    assert step(ok * 3 + no * 2, good * 9) == "more_venues"
    assert step(ok * 5, good * 9 + open_) == "to_check"
    assert step(ok * 5, good * 9 + bad) == "go"
    assert step(ok * 5, good * 8 + bad * 2) == "stop_quality"


# ---- Meta

@pytest.mark.parametrize("code,kind", [(190, "token"), (102, "token"), (4, "limit"), (17, "limit"), (10, "access"), (200, "access"), (100, "unreadable"), (None, "unreadable")])
def test_errors_of_meta(code, kind):
    assert ig.meta_error(400, {"error": {"code": code, "message": "x"}}).kind == kind


def test_the_token_never_comes_out(db):
    e = ig.meta_error(400, {"error": {"code": 190, "message": "Bad SECRET-TOKEN access_token=abc"}})
    assert "SECRET-TOKEN" not in str(e) and "abc" not in str(e)
    line = logging.LogRecord("httpx", 20, "", 0, "GET https://graph.facebook.com/debug_token?input_token=SECRET", (), None)
    assert not any(f.filter(line) for f in logging.getLogger("httpx").filters if isinstance(f, ig._HideGraph))


def test_days_left():
    now = datetime(2027, 1, 2, tzinfo=timezone.utc)
    end = int(now.timestamp()) + 10 * 86400
    assert ig.days_left({"expires_at": 0, "data_access_expires_at": 0}, now) is None
    assert ig.days_left({"expires_at": end + 86400, "data_access_expires_at": end}, now) == 10


def test_profile_names_are_checked():
    assert "business_discovery.username(clubdeldisco.sassari)" in ig.profile_query("clubdeldisco.sassari")
    with pytest.raises(ValueError):
        ig.profile_query("a){id}")


# ---- the whole trial

def run(db, monkeypatch, read_profile, answer=None):
    asked = []

    async def ask(system, prompt, **_):
        asked.append(prompt)
        return answer or json.dumps({"events": [row()]})

    async def info():
        return {"granular_scopes": [{"scope": "instagram_basic", "target_ids": ["77"]}]}

    async def no_wait(_):
        return None

    async def picture(_):
        return "aaaa", "image/jpeg"
    monkeypatch.setattr(ig, "llm_ask", ask)
    monkeypatch.setattr(ig, "token_info", info)
    monkeypatch.setattr(ig, "read_profile", read_profile)
    monkeypatch.setattr(ig.asyncio, "sleep", no_wait)
    monkeypatch.setattr(ig, "_image", picture)
    asyncio.run(ig.run_trial())
    return asked


def today_post(name, n):
    return {**post("Live sabato", day=datetime.now(timezone.utc).date().isoformat()), "id": f"{name}-{n}"}


def test_one_closed_profile_does_not_stop_the_others_and_posts_are_read_once(db, monkeypatch):
    async def profile(me, name):
        assert me == "77"
        if name == "agrumi_gardenbar":
            raise ig.MetaError("non trovato")
        return [today_post(name, 1)]
    assert len(run(db, monkeypatch, profile)) == 4
    assert db.instagram_state.rows["trial-agrumi_gardenbar"]["state"] == "unreadable"
    assert db.instagram_state.rows["trial-carhiba_ristobar"]["state"] == "ok"
    assert "Live sabato" not in json.dumps(db.instagram_trial.rows)     # the text of the post is not kept
    assert run(db, monkeypatch, profile) == []


def test_expired_token_stops_everything(db, monkeypatch):
    seen = []

    async def profile(me, name):
        seen.append(name)
        raise ig.TokenError("scaduto")
    assert run(db, monkeypatch, profile) == []
    assert len(seen) == 1 and db.instagram_state.rows["trial"]["kind"] == "token"


def test_daily_ai_limit(db, monkeypatch):
    monkeypatch.setenv("INSTAGRAM_AI_DAILY", "3")

    async def profile(me, name):
        return [today_post(name, n) for n in range(5)]
    assert len(run(db, monkeypatch, profile)) == 3
    assert len(db.instagram_trial.rows) == 3      # the others wait for tomorrow


def test_a_failed_reading_is_tried_again(db, monkeypatch):
    async def profile(me, name):
        return [today_post(name, 1)]
    run(db, monkeypatch, profile, answer="boh")
    assert db.instagram_trial.rows == {}
    assert len(run(db, monkeypatch, profile)) == 5


def test_switch(db, monkeypatch):
    assert ig.is_on()
    monkeypatch.setenv("INSTAGRAM_ON", "0")
    assert not ig.is_on()

    async def profile(me, name):
        raise AssertionError("switched off")
    assert run(db, monkeypatch, profile) == []

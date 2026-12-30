"""Visit counter and admin visits page (needs the backend running, like the other tests)."""
import uuid

import pytest
import requests

PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile/15E148 Safari/604.1"


def _visit(api, path, ua=None, token=None, **body):
    headers = {"User-Agent": ua or f"{PHONE} {uuid.uuid4()}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = requests.post(f"{api}/visits", json={"path": path, **body}, headers=headers)
    assert r.status_code == 204, r.text


@pytest.fixture
def stats(api, admin_token):
    def get(days=1):
        r = requests.get(f"{api}/admin/visits?days={days}", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        return r.json()
    return get


def _count(rows, key):
    return next((r["count"] for r in rows if r["key"] == key), 0)


def test_only_admins_can_read(api, tourist_token):
    assert requests.get(f"{api}/admin/visits").status_code == 401
    r = requests.get(f"{api}/admin/visits", headers={"Authorization": f"Bearer {tourist_token}"})
    assert r.status_code == 403


def test_same_person_is_one_visitor(api, stats):
    before = stats()
    ua = f"{PHONE} {uuid.uuid4()}"
    _visit(api, "/discover", ua, entry=True, referrer="https://l.instagram.com/")
    _visit(api, "/map", ua)
    _visit(api, "/map", ua)
    after = stats()
    assert after["totals"]["visitors"] == before["totals"]["visitors"] + 1
    assert after["totals"]["opens"] == before["totals"]["opens"] + 1
    assert after["totals"]["views"] == before["totals"]["views"] + 3
    assert _count(after["sources"], "Instagram") == _count(before["sources"], "Instagram") + 1
    assert _count(after["devices"], "Telefono") == _count(before["devices"], "Telefono") + 1
    assert after["active_now"] >= 1


def test_admins_bots_and_unknown_pages_are_ignored(api, stats, admin_token):
    before = stats()["totals"]
    _visit(api, "/discover", token=admin_token)
    _visit(api, "/discover", ua="Googlebot/2.1")
    _visit(api, "/admin")
    _visit(api, "/wp-login.php")
    assert stats()["totals"] == before


def test_periods(stats):
    assert len(stats(1)["series"]) == 24
    for days in (7, 30, 90):
        d = stats(days)
        assert len(d["series"]) == days
        assert sum(p["views"] for p in d["series"]) == d["totals"]["views"]


def test_site_visits_are_kept_apart(api, stats):
    before = stats()
    ua = f"{PHONE} {uuid.uuid4()}"
    _visit(api, "/eventi/alghero", ua, site=True, entry=True, referrer="https://www.google.com/")
    _visit(api, "/discover", ua, entry=True, referrer="https://luminerasardegna.it/")
    _visit(api, "/wp-login.php", ua, site=True)
    after = stats()
    for key, more in (("site", 1), ("visitors", 1), ("opens", 1), ("views", 2)):
        assert after["totals"][key] == before["totals"][key] + more
    assert _count(after["screens"], "site-list") == _count(before["screens"], "site-list") + 1


def test_reading_time_and_links(api, stats):
    before = stats()
    ua = f"{PHONE} {uuid.uuid4()}"

    def signal(data):
        assert requests.post(f"{api}/visits/signal", data=data, headers={"User-Agent": ua}).status_code == 204

    _visit(api, "/map", ua, entry=True)
    signal('{"path": "/map", "seconds": 40}')
    signal('{"path": "/map", "seconds": 42, "action": "link", "target": "wa.me"}')
    signal('{"path": "/discover", "seconds": 9, "action": "share"}')      # never opened: ignored
    signal("not json")
    after = stats()
    assert _count(after["actions"], "WhatsApp") == _count(before["actions"], "WhatsApp") + 1
    assert _count(after["actions"], "Condivisione") == _count(before["actions"], "Condivisione")
    assert _count(after["stays"], "Da 10 secondi a 1 minuto") == _count(before["stays"], "Da 10 secondi a 1 minuto") + 1

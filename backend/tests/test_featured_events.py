"""Featured events: top of the map for 7 days, with numbers for the organiser (needs the backend running)."""
from datetime import datetime, timedelta, timezone

import pytest
import requests

PHONE = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile/15E148 Safari/604.1"}


@pytest.fixture
def admin(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def event(api, admin):
    start = datetime.now(timezone.utc) + timedelta(days=3)
    r = requests.post(f"{api}/events", headers=admin, json={
        "title_it": "Evento di prova", "start_datetime": start.isoformat(), "latitude": 40.1, "longitude": 9.0,
        "location_name": "Paese di prova"})
    assert r.status_code == 200, r.text
    ev = r.json()
    if ev["status"] != "approved":
        requests.post(f"{api}/admin/events/{ev['id']}/moderate", headers=admin, json={"action": "approve"})
    yield ev
    requests.delete(f"{api}/admin/events/{ev['id']}", headers=admin)


def _ids(api):
    return [e["id"] for e in requests.get(f"{api}/events/featured").json()]


def test_only_admins(api, event, tourist_token):
    url = f"{api}/admin/events/{event['id']}/featured"
    assert requests.put(url).status_code == 401
    assert requests.put(url, headers={"Authorization": f"Bearer {tourist_token}"}).status_code == 403
    assert event["id"] not in _ids(api)


def test_feature_report_and_remove(api, event, admin, tourist_token):
    url = f"{api}/admin/events/{event['id']}"
    assert requests.get(f"{url}/report", headers=admin).status_code == 404
    first = requests.put(f"{url}/featured", headers=admin).json()
    days = datetime.fromisoformat(first["featured_until"]) - datetime.fromisoformat(first["featured_from"])
    assert days == timedelta(days=7)
    assert requests.put(f"{url}/featured", headers=admin).json()["featured_until"] == first["featured_until"]
    assert event["id"] in _ids(api)

    click = f"{api}/events/{event['id']}/click"
    requests.post(f"{click}?kind=map", headers=PHONE)
    requests.post(f"{click}?kind=link", headers=PHONE)
    requests.post(f"{click}?kind=link", headers={**PHONE, **admin})      # admins are not counted
    requests.post(f"{click}?kind=link", headers={"User-Agent": "Googlebot/2.1"})
    requests.post(f"{api}/visits", json={"path": f"/event/{event['id']}"}, headers=PHONE)
    requests.post(f"{api}/me/favorites", json={"item_type": "event", "item_id": event["id"]},
                  headers={"Authorization": f"Bearer {tourist_token}"})
    rep = requests.get(f"{url}/report", headers=admin).json()
    assert rep["during"] == {"views": 1, "map": 1, "links": 1, "saves": 1}

    requests.delete(f"{url}/featured", headers=admin)
    assert event["id"] not in _ids(api)
    assert requests.get(f"{url}/report", headers=admin).json()["during"]["links"] == 1

"""Phone notifications: runs alone, with a database in memory (pip install mongomock_motor)."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("mongomock_motor")
for k, v in {"MONGO_URL": "mongodb://localhost", "DB_NAME": "test", "JWT_SECRET": "x" * 32}.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, str(Path(__file__).parent.parent))
import push  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

FCM = "https://fcm.googleapis.com/fcm/send/abc"


@pytest.fixture(autouse=True)
def memory_db(monkeypatch):
    monkeypatch.setattr(push, "db", AsyncMongoMockClient()["t"])
    push._keys.clear()


def notice(**k):
    return {"id": "n1", "user_id": "u1", "type": "event_pending", "title": "Nuovo evento da approvare", "body": "Sagra", "target_id": "e1", **k}


@pytest.mark.parametrize("url,ok", [
    (FCM, True), ("https://updates.push.services.mozilla.com/wpush/v2/x", True), ("https://web.push.apple.com/x", True),
    ("http://fcm.googleapis.com/x", False), ("https://fcm.googleapis.com.evil.it/x", False), ("https://evil.it/fcm.googleapis.com", False),
    ("https://a@fcm.googleapis.com/x", False), ("https://fcm.googleapis.com:8080/x", False), ("https://127.0.0.1/x", False), ("https://[x", False)])
def test_only_push_services(url, ok):
    assert push.allowed_endpoint(url) is ok


def test_message_can_be_read_by_the_phone(monkeypatch):
    import http_ece
    import requests
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    phone, secret, got = ec.generate_private_key(ec.SECP256R1()), os.urandom(16), {}

    def post(url, data=None, headers=None, **_):
        got.update(url=url, data=data, headers={k.lower(): v for k, v in headers.items()})
        r = requests.Response()
        r.status_code = 201
        return r
    monkeypatch.setattr("requests.post", post)

    async def go():
        await push.save_phone("u1", FCM, push._b64(phone.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)), push._b64(secret))
        return await push.push_now([notice(), notice(id="n2", user_id="other")])
    assert asyncio.run(go()) == 1
    assert got["url"] == FCM and got["headers"]["urgency"] == "high" and got["headers"]["authorization"].startswith("vapid ")
    data = json.loads(http_ece.decrypt(got["data"], private_key=phone, auth_secret=secret, version="aes128gcm"))
    assert data == {"id": "n1", "title": "Nuovo evento da approvare", "body": "Sagra", "url": "/admin"}


def test_gone_phone_is_forgotten_and_errors_do_not_stop_the_others(monkeypatch):
    def send(phone, *_):
        if phone["_id"].endswith("gone"):
            return 410
        if phone["_id"].endswith("broken"):
            raise ValueError
        return 201
    monkeypatch.setattr(push, "_send", send)

    async def go():
        for name in ("gone", "broken", "good"):
            await push.save_phone("u1", FCM + name, "p", "a")
        sent = await push.push_now([notice()])
        return sent, {d["_id"] async for d in push.db.push_phones.find({})}
    assert asyncio.run(go()) == (1, {FCM + "broken", FCM + "good"})


def test_phone_follows_who_is_signed_in_and_keys_stay_the_same():
    async def go():
        await push.save_phone("u1", FCM, "p", "a")
        await push.save_phone("u2", FCM, "p", "a")
        first = dict(await push.push_keys())
        push._keys.clear()
        return [d["user_id"] async for d in push.db.push_phones.find({})], first == dict(await push.push_keys())
    assert asyncio.run(go()) == (["u2"], True)

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_event_success(client):
    device_id = f"gw-{uuid4().hex[:8]}"
    resp = client.post(
        "/events",
        json={
            "device_id": device_id,
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    res_json = resp.json()
    assert resp.status_code == 200
    assert res_json["event_id"].startswith("evt_")
    assert res_json["trace_id"] == "asd"


def test_create_event_missing_device_id(client):
    resp = client.post(
        "/events",
        json={
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    assert resp.status_code == 422


def test_get_event_success(client):
    resp = client.get(
        f"/events/evt_not_exist",
    )
    assert resp.status_code == 404

    device_id = f"gw-{uuid4().hex[:8]}"
    resp = client.post(
        "/events",
        json={
            "device_id": device_id,
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    res_json = resp.json()
    event_id = res_json["event_id"]
    resp = client.get(
        f"/events/{event_id}",
    )
    assert resp.status_code == 200
    assert resp.json()["event_id"] == event_id


def test_get_event_db_down(client, monkeypatch):
    device_id = f"gw-{uuid4().hex[:8]}"
    resp = client.post(
        "/events",
        json={
            "device_id": device_id,
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    res_json = resp.json()
    event_id = res_json["event_id"]

    assert resp.status_code == 200
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://sre:sre_dev_password@127.0.0.1:1/sre_agent"
    )
    resp = client.get(
        f"/events/{event_id}",
    )
    assert resp.status_code == 503


def test_save_event_twice(client):
    device_id = f"gw-{uuid4().hex[:8]}"
    payload = {
        "device_id": device_id,
        "event_type": "hearttimeout",
        "alert_time": "2026-12-28T08:20:41.22Z",
        "trace_id": "asd",
    }
    resp = client.post("/events", json=payload)
    one_event_id = resp.json()["event_id"]
    assert resp.json()["status"] == "accepted"

    resp = client.post("/events", json=payload)
    two_event_id = resp.json()["event_id"]
    assert two_event_id == one_event_id
    assert resp.json()["status"] == "duplicate"


def test_database_connection_fail(client, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://sre:sre_dev_password@127.0.0.1:1/sre_agent"
    )
    device_id = f"gw-{uuid4().hex[:8]}"
    resp = client.post(
        "/events",
        json={
            "device_id": device_id,
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    assert resp.status_code == 503

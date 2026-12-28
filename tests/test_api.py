from fastapi.testclient import TestClient
from src.api import app

client = TestClient(app)


def test_health_check():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_event_success():
    resp = client.post(
        "/events",
        json={
            "device_id": "gw-001",
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    res_json = resp.json()
    assert resp.status_code == 200
    assert res_json["event_id"].startswith("evt_")
    assert res_json["trace_id"] == "asd"


def test_create_event_missing_device_id():
    resp = client.post(
        "/events",
        json={
            "event_type": "hearttimeout",
            "alert_time": "2026-12-28T08:20:41.22Z",
            "trace_id": "asd",
        },
    )
    assert resp.status_code == 422


# resp.status_code  -> HTTP 状态码（int，如 200、422）
# resp.json()       -> 返回的 JSON 自动转成 Python dict

# 2. 发 POST 请求（json= 传 Python 字典，TestClient 会自动序列化成 JSON Body）

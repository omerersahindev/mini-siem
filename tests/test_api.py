"""API testleri."""
import pytest
from fastapi.testclient import TestClient

LOG = {"source_ip": "10.1.1.1", "service": "nginx", "event_type": "http_request", "status": "404"}


def test_health_and_dashboard(client: TestClient) -> None:
    """Sağlık ve panel erişilebilir."""
    assert client.get("/health").json() == {"status": "ok", "rules": 3}
    assert client.get("/").status_code == 200


def test_ingest_alert_lifecycle(client: TestClient) -> None:
    """Toplu log alarm üretir; durum yalnızca sırayla ilerler."""
    assert client.post("/api/v1/logs", json={"logs": [LOG] * 12}).status_code == 201
    [alert] = client.get("/api/v1/alerts?severity=medium").json()
    assert alert["event_count"] == 12
    url = f"/api/v1/alerts/{alert['id']}/status"
    assert client.patch(url, json={"status": "resolved"}).status_code == 400
    assert client.patch(url, json={"status": "acknowledged"}).status_code == 200
    assert client.patch(url, json={"status": "resolved"}).status_code == 200
    assert client.patch("/api/v1/alerts/999/status", json={"status": "resolved"}).status_code == 404


def test_filters_and_errors(client: TestClient) -> None:
    """Filtreleme ve 422 yanıtları."""
    client.post("/api/v1/logs", json=LOG)
    assert len(client.get("/api/v1/logs?source_ip=10.1.1.1&limit=1").json()) == 1
    assert client.get("/api/v1/logs?status=200").json() == []
    assert client.post("/api/v1/logs", json={"raw_message": "bozuk"}).status_code == 422
    assert client.post("/api/v1/logs", json={**LOG, "source_ip": "abc"}).status_code == 422


@pytest.mark.parametrize("key", ["", "yanlis"])
def test_api_key_required(client: TestClient, key: str) -> None:
    """Anahtarsız veya yanlış anahtarlı istek 401 alır."""
    for path in ("/api/v1/logs", "/api/v1/alerts"):
        assert client.get(path, headers={"X-API-Key": key}).status_code == 401

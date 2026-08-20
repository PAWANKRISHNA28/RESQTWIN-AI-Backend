from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    with client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "online"


def test_route_avoids_risky_direct_path():
    with client:
        response = client.post(
            "/api/safe-route",
            json={"start": "Command Center", "destination": "Green Field Relief Camp"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["risk_level"] in {"LOW", "MEDIUM"}
        assert "West Junction" in body["path"]


def test_sos_roundtrip():
    with client:
        create = client.post("/api/sos", json={"latitude": 13.0827, "longitude": 80.2707, "message": "test"})
        assert create.status_code == 200
        listed = client.get("/api/sos")
        assert listed.status_code == 200
        assert len(listed.json()["items"]) >= 1

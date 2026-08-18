from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_shipments_available():
    response = client.get("/api/shipments")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_analysis_returns_three_recommendations():
    response = client.post("/api/analyze/1")
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["risk_probability"] <= 1
    assert body["predicted_delay_days"] > 0
    assert len(body["recommendations"]) == 3


def test_execute_decision_writes_back():
    analysis = client.post("/api/analyze/2").json()
    action = analysis["recommendations"][0]["action"]

    response = client.post(
        "/api/decisions/2/execute",
        json={
            "action": action,
            "actual_cost": analysis["recommendations"][0]["predicted_cost"] * 1.05,
            "actual_delay_days": analysis["recommendations"][0]["predicted_delay_days"] * 0.95,
        },
    )
    assert response.status_code == 200
    assert response.json()["executed"] is True

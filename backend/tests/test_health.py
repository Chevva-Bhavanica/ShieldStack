"""Smoke tests for the ShieldStack FastAPI application."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok_shape() -> None:
    """Health endpoint should respond with 200 and structured status fields."""
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app"] == "ShieldStack"
    assert "database_connected" in payload

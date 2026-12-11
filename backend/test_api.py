from fastapi.testclient import TestClient
from app import create_app
import pytest


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "test.db"), "test-key" * 6))


def login(client, email="ayush@example.org"):
    credentials = dict(email=email, password="testing123")
    assert client.post("/api/auth/register", json=credentials).status_code == 201
    response = client.post("/api/auth/login", json=credentials)
    return {"Authorization": "Bearer " + response.json()["token"]}


def test_auth(client):
    headers = login(client)
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events", headers=headers).json() == []
    assert client.post("/api/events", headers=headers, json={}).status_code == 403
    credentials = dict(email="AYUSH@example.org", password="wrongpass")
    assert client.post("/api/auth/register", json=credentials).status_code == 409
    assert client.post("/api/auth/login", json=credentials).status_code == 401

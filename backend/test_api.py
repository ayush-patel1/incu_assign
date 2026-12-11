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


from app import database

event = dict(
    code="EV1",
    name="Sunset",
    venue="Arena",
    category="Music",
    starts_at="2099-10-01T15:00:00Z",
    price=199.50,
    seats=3,
)


@pytest.fixture
def staff(client, tmp_path):
    headers = login(client, "admin@example.org")
    with database(str(tmp_path / "test.db"), True) as db:
        db.execute("UPDATE users SET admin=1")
    client.headers.update(headers)
    return headers


def test_catalog(client, staff):
    url = "/api/events"
    assert client.post(url, json=event).status_code == 201
    assert client.post(url, json=event).status_code == 409
    other = {**event, "code": "EV2", "name": "Dawn"}
    assert client.post(url, json=other).status_code == 201
    assert client.put(url + "/2", json=event).status_code == 409
    assert (
        client.put(url + "/2", json={**other, "venue": "Lake"}).json()["venue"]
        == "Lake"
    )
    assert (
        len(
            client.get(
                url
                + "/search?name=sun&venue=arena&category=music&min_price=190&max_price=200&date_from=2099-09-30&date_to=2099-10-01"
            ).json()
        )
        == 1
    )
    for query in [
        "name=bad",
        "venue=bad",
        "category=bad",
        "min_price=200",
        "max_price=180",
        "date_from=2100-01-01",
        "date_to=2099-09-30",
    ]:
        assert client.get(url + "/search?" + query).json() == []
    assert client.post(url + "/1/add-seats", json={"seats": 2}).json()["seats"] == 5
    assert client.delete(url + "/2").is_success
    assert len(client.get(url).json()) == 1

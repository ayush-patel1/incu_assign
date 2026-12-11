from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import create_app
from storage import database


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


book_url = "/api/events/1/book"
cancel_url = "/api/bookings/1/cancel"


def test_booking(client, staff):
    client.post("/api/events", json=event)
    member = login(client)
    for n in [0, -1, 1.5, True, "2", 4]:
        assert client.post(
            book_url, json={"tickets": n}, headers=member
        ).status_code in (409, 422)
        assert client.get("/api/events").json()[0]["seats"] == 3
    booking = client.post(book_url, json={"tickets": 2}, headers=member).json()
    assert booking["total"] == 399 and booking["status"] == "confirmed"
    assert client.get("/api/events").json()[0]["seats"] == 1
    assert client.get("/api/bookings/me").json() == []
    assert client.post(cancel_url).status_code == 403
    client.put("/api/events/1", json={**event, "price": 500, "seats": 1})
    assert client.get("/api/bookings/me", headers=member).json()[0]["total"] == 399
    assert client.post(cancel_url, headers=member).json()["status"] == "cancelled"
    assert client.post(cancel_url, headers=member).status_code == 409
    assert client.get("/api/events").json()[0]["seats"] == 3


def test_past(client, staff):
    client.post("/api/events", json=event)
    assert client.post(book_url, json={"tickets": 1}).is_success
    client.put("/api/events/1", json={**event, "starts_at": "2001-01-01T00:00:00Z"})
    assert client.get("/api/events").json() == []
    assert client.post(book_url, json={"tickets": 1}).status_code == 409
    assert client.post(cancel_url).status_code == 409


def test_race(client, staff):
    client.post("/api/events", json=event)
    with ThreadPoolExecutor(6) as pool:
        responses = list(
            pool.map(lambda _: client.post(book_url, json={"tickets": 1}), range(6))
        )
    assert sum(r.is_success for r in responses) == 3
    assert client.get("/api/events").json()[0]["seats"] == 0


def test_persistence(client, staff, tmp_path):
    client.post("/api/events", json={**event, "price": 0.1})
    client.post(book_url, json={"tickets": 3})
    other = TestClient(create_app(str(tmp_path / "test.db"), "test-key" * 6))
    assert other.get("/api/bookings/me", headers=staff).json()[0]["total"] == 0.3
    assert other.get("/api/events", headers=staff).json()[0]["seats"] == 0


def test_admin_permissions(client, staff):
    client.post("/api/events", json=event)
    member = login(client)
    for method, url, payload in [
        ("PUT", "/api/events/1", event),
        ("DELETE", "/api/events/1", None),
        ("POST", "/api/events/1/add-seats", {"seats": 10}),
    ]:
        assert (
            client.request(method, url, headers=member, json=payload).status_code == 403
        )
    assert client.get("/api/events").json()[0]["seats"] == 3


def test_invalid_inputs(client, staff):
    for changes in [
        {"code": "  "},
        {"seats": -1},
        {"price": 1.234},
        {"starts_at": "2030-03-05T12:00"},
    ]:
        assert client.post("/api/events", json={**event, **changes}).status_code == 422
    assert (
        client.post("/api/events/999/add-seats", json={"seats": 1}).status_code == 404
    )
    assert client.post("/api/bookings/999/cancel").status_code == 404
    assert (
        client.get(
            "/api/events", headers={"Authorization": "Bearer invalid"}
        ).status_code
        == 401
    )


def test_concurrent_cancel(client, staff):
    client.post("/api/events", json=event)
    client.post(book_url, json={"tickets": 2})
    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(lambda _: client.post(cancel_url).status_code, range(3))
        )
    assert sorted(results) == [200, 409, 409]
    assert client.get("/api/events").json()[0]["seats"] == 3


def test_stale_admin_form(client, staff):
    client.post("/api/events", json=event)
    client.post(book_url, json={"tickets": 1})
    response = client.put(
        "/api/events/1", json={**event, "name": "Edited"}, headers={"If-Match": '"3"'}
    )
    assert response.status_code == 409
    assert client.get("/api/events").json()[0]["seats"] == 2


def test_reject_short_secret(tmp_path):
    with pytest.raises(ValueError, match="32 characters"):
        create_app(str(tmp_path / "short.db"), "short")


def test_utf8_password_byte_limit(client):
    credentials = {"email": "a@example.org", "password": "é" * 37}
    assert client.post("/api/auth/register", json=credentials).status_code == 422


def test_reject_non_bearer_credentials(client):
    assert (
        client.get(
            "/api/events", headers={"Authorization": "Basic invalid"}
        ).status_code
        == 401
    )

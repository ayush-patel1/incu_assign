from fastapi.testclient import TestClient
from hosted import hosted_app


class FakeStore:
    data = None
    conflict = False

    async def read(self):
        return self.data, "tag" if self.data else None

    async def save(self, data, tag):
        if self.conflict or bool(tag) != bool(self.data):
            return False
        self.data = data
        return True


def test_shared_state_and_conflict(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "x" * 40)
    store = FakeStore()
    a = TestClient(hosted_app(store))
    b = TestClient(hosted_app(store))
    auth = {"email": "test@example.org", "password": "localdemo"}
    assert a.post("/api/auth/register", json=auth).status_code == 201
    token = b.post("/api/auth/login", json=auth).json()["token"]
    b.headers.update({"Authorization": "Bearer " + token})
    assert len(b.get("/api/events").json()) == 6
    store.conflict = True
    assert b.post("/api/events/1/book", json={"tickets": 1}).status_code == 409
    assert b.get("/api/bookings/me").json() == []

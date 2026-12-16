import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TODO_DB", str(tmp_path / "todo.sqlite3"))
    with TestClient(app) as client:
        yield client


CREDENTIALS = {"login": "anna", "password": "test-password"}
ACCOUNT = {**CREDENTIALS, "first_name": "Анна", "last_name": "Иванова"}


def test_registration(client):
    result = client.post("/auth/register", json=ACCOUNT)
    assert result.status_code == 201
    assert set(result.json()) == {"id", "login", "first_name", "last_name"}
    assert client.post("/auth/register", json=ACCOUNT).status_code == 409
    for change in ({"login": " "}, {"password": "a"}):
        assert client.post("/auth/register", json=ACCOUNT | change).status_code == 422


def test_session_lifecycle(client):
    client.post("/auth/register", json=ACCOUNT).raise_for_status()
    path = "/auth/login"
    assert client.post(path, json=CREDENTIALS | {"password": "incorrect"}).status_code == 401
    first = client.post(path, json=CREDENTIALS).json()
    other = client.post(path, json=CREDENTIALS).json()
    refresh = {"refresh_token": first["refresh_token"]}
    tokens = client.post("/auth/refresh", json=refresh).json()
    assert client.post("/auth/refresh", json=refresh).status_code == 401

    def headers(pair):
        return {"Authorization": "Bearer " + pair["access_token"]}

    assert client.get("/auth/me", headers=headers(first)).status_code == 401
    assert client.get("/auth/me", headers=headers(tokens)).json()["login"] == "anna"
    change = {"old_password": "incorrect", "new_password": "new-password"}
    assert client.post("/auth/password", headers=headers(tokens), json=change).status_code == 403
    change["old_password"] = CREDENTIALS["password"]
    assert client.post("/auth/password", headers=headers(tokens), json=change).status_code == 204
    for pair in (tokens, other):
        assert client.get("/auth/me", headers=headers(pair)).status_code == 401
        assert client.post("/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == 401
    assert client.post(path, json=CREDENTIALS).status_code == 401
    assert client.post(path, json=CREDENTIALS | {"password": "new-password"}).status_code == 200

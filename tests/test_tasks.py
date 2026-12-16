
def headers(client, login):
    credentials = {"login": login, "password": "test-password"}
    account = dict(credentials, first_name="А", last_name="Б")
    client.post("/auth/register", json=account).raise_for_status()
    tokens = client.post("/auth/login", json=credentials).json()
    return {"Authorization": "Bearer " + tokens["access_token"]}


def test_task_lifecycle(client):
    client.headers.update(headers(client, "anna"))
    category = client.post("/categories", json={"name": "Учёба"}).json()
    path = f"/categories/{category['id']}"
    assert client.get(path).json() == category
    assert client.get("/categories").json() == [category]
    assert client.post("/categories", json={"name": "Учёба"}).status_code == 409
    assert client.put(path, json={"name": "Курс"}).json()["name"] == "Курс"
    body = {"title": "Проект", "category_id": category["id"], "priority": 5}
    first = client.post("/tasks", json=body).json()
    url = f"/tasks/{first['id']}"
    second = client.post("/tasks", json={"title": "Тест", "due_date": "2027-01-01"}).json()
    assert client.get("/tasks?limit=1").json() == [first]
    assert client.get("/tasks?sort=due_date&offset=1").json() == [first]
    assert client.delete(path).status_code == 409
    result = client.patch(url + "/status", json={"actual_minutes": 30}).json()
    assert result["completed"] and result["actual_minutes"] == 30
    assert client.get("/tasks", params={"completed": "true", "category_id": category["id"]}).json() == [result]
    assert client.get("/tasks?completed=false").json() == [second]
    assert client.put(url, json={"title": "Защита"}).json()["completed"]
    assert client.get(url).json()["category_id"] is None
    assert not client.patch(url + "/status", json={"actual_minutes": None}).json()["completed"]
    assert client.delete(path).status_code == 204
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_foreign_resources(client):
    owner = headers(client, "anna")
    other = headers(client, "boris")
    category = client.post("/categories", headers=owner, json={"name": "Личное"}).json()
    task = client.post("/tasks", headers=owner, json={"title": "Задача"}).json()
    client.headers.update(other)
    assert client.get("/tasks").json() == []
    assert client.get("/categories").json() == []
    body = {"title": "Тест", "category_id": category["id"]}
    assert client.post("/tasks", json=body).status_code == 404
    for url, replacement in (
        (f"/tasks/{task['id']}", body),
        (f"/categories/{category['id']}", {"name": "Чужая"}),
    ):
        assert client.get(url).status_code == 404
        assert client.put(url, json=replacement).status_code == 404
        assert client.delete(url).status_code == 404
    status_url = f"/tasks/{task['id']}/status"
    assert client.patch(status_url, json={"actual_minutes": 1}).status_code == 404


def test_validation(client):
    assert client.get("/tasks").status_code == 401
    client.headers.update(headers(client, "anna"))
    for data in ({"title": " "}, {"title": "А", "priority": 6}, {"title": "А", "category_id": -1}):
        assert client.post("/tasks", json=data).status_code == 422
    for query in ("limit=0", "offset=-1", "sort=unknown"):
        assert client.get("/tasks?" + query).status_code == 422
    assert client.patch("/tasks/1/status", json={"actual_minutes": 0}).status_code == 422

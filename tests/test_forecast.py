def test_forecast(client):
    def sign_in(login):
        credentials = {"login": login, "password": "test-password"}
        account = dict(credentials, first_name="А", last_name="Б")
        client.post("/auth/register", json=account).raise_for_status()
        token = client.post("/auth/login", json=credentials).json()["access_token"]
        client.headers.update({"Authorization": f"Bearer {token}"})

    assert client.get("/forecast").status_code == 401
    sign_in("anna")
    empty = {"minutes": None, "sample_size": 0}
    assert client.get("/forecast").json() == empty
    category = client.post("/categories", json={"name": "Учёба"}).json()["id"]
    url = f"/forecast?category_id={category}"
    status_urls = []
    for group, minutes in ((category, 20), (category, 35), (None, 90)):
        body = {"title": "Задача", "category_id": group}
        task = client.post("/tasks", json=body).json()
        status_url = f"/tasks/{task['id']}/status"
        client.patch(status_url, json={"actual_minutes": minutes}).raise_for_status()
        status_urls.append(status_url)

    assert client.get(url).json() == {"minutes": 27.5, "sample_size": 2}
    assert client.get("/forecast").json() == {"minutes": 35, "sample_size": 3}
    for status_url in status_urls[:2]:
        client.patch(status_url, json={"actual_minutes": None}).raise_for_status()
    assert client.get(url).json() == {"minutes": 90, "sample_size": 1}

    sign_in("boris")
    assert client.get("/forecast").json() == empty
    assert client.get(url).status_code == 404
    assert client.get("/forecast?category_id=0").status_code == 422

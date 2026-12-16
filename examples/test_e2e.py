"""Сквозной сценарий через HTTP с перезапуском процесса Uvicorn."""

import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def running_api(database):
    # Порт 0 позволяет ОС выбрать свободный порт даже при параллельных тестах.
    log_path = database.with_suffix(".log")
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn", "app.main:app",
                "--host", "127.0.0.1", "--port", "0", "--no-use-colors",
            ],
            cwd=ROOT,
            env={**os.environ, "TODO_DB": str(database)},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and process.poll() is None:
                output = log_path.read_text()
                address = re.search(r"Uvicorn running on (http://127\.0\.0\.1:\d+)", output)
                if address:
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError(f"Uvicorn не запустился:\n{log_path.read_text()}")

            with httpx.Client(base_url=address[1], timeout=10, trust_env=False) as api:
                yield api
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def test_forecast_after_restart(tmp_path):
    database = tmp_path / "todo.sqlite3"
    credentials = {"login": "student", "password": "test-password"}
    with running_api(database) as api:
        profile = dict(credentials, first_name="Иван", last_name="Петров")
        assert api.post("/auth/register", json=profile).status_code == 201
        tokens = api.post("/auth/login", json=credentials).raise_for_status().json()
        authorization = {"Authorization": f"Bearer {tokens['access_token']}"}
        api.headers.update(authorization)

        category = api.post("/categories", json={"name": "Учёба"}).raise_for_status().json()
        body = {"title": "Подготовить доклад", "category_id": category["id"]}
        task = api.post("/tasks", json=body).raise_for_status().json()
        url = f"/tasks/{task['id']}"
        assert api.get("/forecast").raise_for_status().json()["sample_size"] == 0
        api.patch(url + "/status", json={"actual_minutes": 40}).raise_for_status()

    # Второй процесс читает ту же базу и повторно запускает Alembic.
    with running_api(database) as api:
        api.headers.update(authorization)
        saved = api.get(url).raise_for_status().json()
        assert saved["title"] == body["title"]
        assert saved["completed"] and saved["actual_minutes"] == 40
        forecast = api.get("/forecast", params={"category_id": category["id"]})
        assert forecast.raise_for_status().json() == {"minutes": 40, "sample_size": 1}

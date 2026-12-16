"""Подключение к локальной базе и применение миграций при старте."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, event
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[2]


def database_path():
    return Path(os.getenv("TODO_DB", ROOT / "data" / "todo.sqlite3")).resolve()


def migrate():
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


def migration_engine():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(URL.create("sqlite", database=str(path)))


def application_engine():
    url = URL.create("sqlite+aiosqlite", database=str(database_path()))
    engine = create_async_engine(url)

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine

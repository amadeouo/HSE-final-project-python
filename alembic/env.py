"""Окружение Alembic для локальной SQLite."""

from alembic import context

from app.db.connection import migration_engine
from app.models import Base


engine = migration_engine()
try:
    with engine.connect() as connection:
        # Явная транзакция включает DDL в откат при ошибке миграции.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        context.configure(connection=connection, target_metadata=Base.metadata)
        context.run_migrations()
        connection.commit()
finally:
    engine.dispose()

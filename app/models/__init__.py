"""Модель данных личного планировщика."""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(unique=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    password_hash: Mapped[str]


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        UniqueConstraint("user_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str]


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        # Составной ключ запрещает выбрать категорию другого пользователя.
        ForeignKeyConstraint(
            ["user_id", "category_id"], ["categories.user_id", "categories.id"]
        ),
        CheckConstraint("priority BETWEEN 1 AND 5"),
        CheckConstraint("actual_minutes > 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category_id: Mapped[int | None]
    title: Mapped[str]
    description: Mapped[str] = mapped_column(default="")
    priority: Mapped[int] = mapped_column(default=1)
    due_date: Mapped[date | None]
    # NULL обозначает открытую задачу, число — длительность завершённой.
    actual_minutes: Mapped[int | None]


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    access_hash: Mapped[str] = mapped_column(primary_key=True)
    refresh_hash: Mapped[str] = mapped_column(unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    issued_at: Mapped[int]
